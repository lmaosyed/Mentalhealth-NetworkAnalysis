from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .pipeline import run_pipeline
from .preprocessing import normalize_text

REDDIT_COLUMNS = {
    "post_id",
    "author",
    "parent_author",
    "subreddit",
    "created_utc",
    "text",
}
JIGSAW_COLUMNS = {
    "id",
    "comment_text",
    "toxic",
    "severe_toxic",
    "obscene",
    "threat",
    "insult",
    "identity_hate",
}
JIGSAW_LABELS = [
    "toxic",
    "severe_toxic",
    "obscene",
    "threat",
    "insult",
    "identity_hate",
]
TEXT_COLUMN_CANDIDATES = ["text", "comment_text", "comment", "body", "content"]
ID_COLUMN_CANDIDATES = ["post_id", "id", "comment_id"]
AUTHOR_COLUMN_CANDIDATES = ["author", "username", "user", "user_id"]
PARENT_COLUMN_CANDIDATES = ["parent_author", "reply_to", "parent_user"]
SOURCE_COLUMN_CANDIDATES = ["subreddit", "source", "community", "forum"]
TIME_COLUMN_CANDIDATES = ["created_utc", "timestamp", "created_at", "date"]
RISK_LABEL_COLUMN_CANDIDATES = ["label", "risk_label", "risk_level"]


def detect_schema(fieldnames: list[str]) -> str:
    columns = set(fieldnames)
    if REDDIT_COLUMNS.issubset(columns):
        return "reddit"
    if JIGSAW_COLUMNS.issubset(columns):
        return "jigsaw_toxic_comments"
    if columns.intersection(TEXT_COLUMN_CANDIDATES):
        return "generic_text"
    raise ValueError(
        "No supported text column found. Expected one of: "
        + ", ".join(TEXT_COLUMN_CANDIDATES)
    )


def first_present(fieldnames: list[str], candidates: list[str]) -> str | None:
    return next((candidate for candidate in candidates if candidate in fieldnames), None)


def is_positive_label(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "1.0", "true", "yes"}


def safe_average(total: int, count: int) -> float:
    return round(total / count, 2) if count else 0.0


def adapt_dataset(
    input_path: str | Path,
    output_path: str | Path,
    max_rows: int = 2500,
) -> dict[str, Any]:
    input_path = Path(input_path).expanduser()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not input_path.exists():
        raise FileNotFoundError(f"Dataset not found: {input_path}")

    csv.field_size_limit(10 * 1024 * 1024)
    with input_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as source:
        reader = csv.DictReader(source)
        fieldnames = reader.fieldnames or []
        schema = detect_schema(fieldnames)

        text_column = first_present(fieldnames, TEXT_COLUMN_CANDIDATES)
        id_column = first_present(fieldnames, ID_COLUMN_CANDIDATES)
        author_column = first_present(fieldnames, AUTHOR_COLUMN_CANDIDATES)
        parent_column = first_present(fieldnames, PARENT_COLUMN_CANDIDATES)
        source_column = first_present(fieldnames, SOURCE_COLUMN_CANDIDATES)
        time_column = first_present(fieldnames, TIME_COLUMN_CANDIDATES)
        risk_label_column = first_present(fieldnames, RISK_LABEL_COLUMN_CANDIDATES)

        imported_rows = 0
        scanned_rows = 0
        empty_text_count = 0
        duplicate_text_count = 0
        total_characters = 0
        maximum_characters = 0
        seen_texts: set[str] = set()
        toxicity_counts: Counter[str] = Counter()
        any_toxic_count = 0

        with output_path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(
                target,
                fieldnames=[
                    "post_id",
                    "author",
                    "parent_author",
                    "subreddit",
                    "created_utc",
                    "text",
                    "label",
                ],
            )
            writer.writeheader()

            for index, row in enumerate(reader, start=1):
                if max_rows > 0 and imported_rows >= max_rows:
                    break
                scanned_rows += 1
                raw_text = row.get(text_column or "", "") or ""
                clean_text = normalize_text(raw_text)
                if not clean_text:
                    empty_text_count += 1
                    continue

                text_key = clean_text.lower()
                if text_key in seen_texts:
                    duplicate_text_count += 1
                else:
                    seen_texts.add(text_key)

                text_length = len(clean_text)
                total_characters += text_length
                maximum_characters = max(maximum_characters, text_length)

                if schema == "jigsaw_toxic_comments":
                    active_labels = [
                        label for label in JIGSAW_LABELS if is_positive_label(row.get(label))
                    ]
                    toxicity_counts.update(active_labels)
                    any_toxic_count += int(bool(active_labels))
                    author = "dataset_anonymous"
                    parent_author = ""
                    subreddit = "wikipedia_talk"
                    created_utc = ""
                    risk_label = ""
                else:
                    author = (row.get(author_column or "", "") or "dataset_anonymous").strip()
                    parent_author = (row.get(parent_column or "", "") or "").strip()
                    subreddit = (row.get(source_column or "", "") or schema).strip()
                    created_utc = (row.get(time_column or "", "") or "").strip()
                    risk_label = (row.get(risk_label_column or "", "") or "").strip().lower()
                    if risk_label not in {"low", "moderate", "high"}:
                        risk_label = ""

                writer.writerow(
                    {
                        "post_id": (row.get(id_column or "", "") or f"row_{index:07d}").strip(),
                        "author": author,
                        "parent_author": parent_author,
                        "subreddit": subreddit,
                        "created_utc": created_utc,
                        "text": clean_text,
                        "label": risk_label,
                    }
                )
                imported_rows += 1

    profile: dict[str, Any] = {
        "source_path": str(input_path),
        "schema": schema,
        "source_columns": fieldnames,
        "sample_limit": max_rows,
        "scanned_row_count": scanned_rows,
        "imported_row_count": imported_rows,
        "empty_text_count": empty_text_count,
        "duplicate_text_count": duplicate_text_count,
        "average_character_count": safe_average(total_characters, imported_rows),
        "maximum_character_count": maximum_characters,
        "has_author_data": author_column is not None and schema != "jigsaw_toxic_comments",
        "has_reply_data": parent_column is not None and schema != "jigsaw_toxic_comments",
        "has_risk_labels": risk_label_column is not None and schema != "jigsaw_toxic_comments",
    }
    if schema == "jigsaw_toxic_comments":
        profile["toxicity_labels"] = {
            label: toxicity_counts[label] for label in JIGSAW_LABELS
        }
        profile["any_toxic_count"] = any_toxic_count
        profile["any_toxic_rate"] = round(
            any_toxic_count / imported_rows, 4
        ) if imported_rows else 0.0
        profile["compatibility_note"] = (
            "Jigsaw labels describe toxicity, not mental-health risk. They are shown "
            "for dataset profiling and are intentionally excluded from risk evaluation."
        )
    return profile


def analyze_dataset(
    input_path: str | Path,
    output_dir: str | Path,
    max_rows: int = 2500,
    salt: str = "webmining-demo",
) -> dict[str, Any]:
    input_path = Path(input_path).expanduser()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    adapted_path = output_dir / "adapted_input.csv"
    profile_path = output_dir / "dataset_profile.json"

    profile = adapt_dataset(input_path, adapted_path, max_rows=max_rows)
    profile_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    summary = run_pipeline(adapted_path, output_dir, salt=salt)
    summary["source_input"] = str(input_path)
    summary["adapted_input"] = str(adapted_path)
    summary["dataset_schema"] = profile["schema"]
    summary["dataset_profile"] = profile
    summary["artifacts"]["dataset_profile"] = str(profile_path)
    (output_dir / "run_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Adapt a supported CSV dataset and run the project analysis pipeline."
    )
    parser.add_argument("--input", required=True, help="Source CSV dataset.")
    parser.add_argument("--output", required=True, help="Output run directory.")
    parser.add_argument(
        "--limit",
        type=int,
        default=2500,
        help="Maximum usable rows to import. Use 0 for all rows.",
    )
    parser.add_argument("--salt", default="webmining-demo")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    summary = analyze_dataset(
        input_path=args.input,
        output_dir=args.output,
        max_rows=args.limit,
        salt=args.salt,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

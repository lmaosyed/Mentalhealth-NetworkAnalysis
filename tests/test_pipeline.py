from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from mental_health_mining.dataset_adapters import adapt_dataset, analyze_dataset
from mental_health_mining.outreach import build_outreach_draft
from mental_health_mining.pipeline import run_pipeline
from mental_health_mining.preprocessing import anonymize_user, is_usable_text, normalize_text


class PreprocessingTests(unittest.TestCase):
    def test_normalize_text_removes_urls_and_extra_space(self) -> None:
        self.assertEqual(normalize_text("hello   https://example.com  world"), "hello world")

    def test_deleted_text_is_not_usable(self) -> None:
        self.assertFalse(is_usable_text("[deleted]"))

    def test_anonymization_is_deterministic(self) -> None:
        self.assertEqual(anonymize_user("Alice"), anonymize_user("alice"))


class PipelineTests(unittest.TestCase):
    def test_pipeline_writes_demo_artifacts(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        input_path = repo_root / "data" / "sample_reddit_posts.csv"

        with tempfile.TemporaryDirectory() as tmp:
            summary = run_pipeline(input_path, tmp)
            output_dir = Path(tmp)

            self.assertEqual(summary["raw_post_count"], 14)
            self.assertEqual(summary["usable_post_count"], 14)
            self.assertGreater(summary["interaction_count"], 0)
            self.assertGreater(summary["high_risk_post_count"], 0)

            expected_files = [
                "cleaned_posts.csv",
                "post_signals.csv",
                "interactions.csv",
                "user_summary.csv",
                "communities.json",
                "evaluation.json",
                "run_summary.json",
            ]
            for filename in expected_files:
                self.assertTrue((output_dir / filename).exists(), filename)

            run_summary = json.loads((output_dir / "run_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(run_summary["user_count"], summary["user_count"])
            self.assertIn("baseline_macro_f1", run_summary)


class DatasetAdapterTests(unittest.TestCase):
    def test_jigsaw_dataset_is_profiled_without_risk_labels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source_path = Path(tmp) / "toxic.csv"
            adapted_path = Path(tmp) / "adapted.csv"
            with source_path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "id",
                        "comment_text",
                        "toxic",
                        "severe_toxic",
                        "obscene",
                        "threat",
                        "insult",
                        "identity_hate",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "id": "a",
                        "comment_text": "I feel exhausted and overwhelmed.",
                        "toxic": "0",
                        "severe_toxic": "0",
                        "obscene": "0",
                        "threat": "0",
                        "insult": "0",
                        "identity_hate": "0",
                    }
                )
                writer.writerow(
                    {
                        "id": "b",
                        "comment_text": "You are an idiot.",
                        "toxic": "1",
                        "severe_toxic": "0",
                        "obscene": "0",
                        "threat": "0",
                        "insult": "1",
                        "identity_hate": "0",
                    }
                )

            profile = adapt_dataset(source_path, adapted_path, max_rows=10)
            self.assertEqual(profile["schema"], "jigsaw_toxic_comments")
            self.assertEqual(profile["imported_row_count"], 2)
            self.assertEqual(profile["any_toxic_count"], 1)
            self.assertFalse(profile["has_reply_data"])

            with adapted_path.open("r", encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["label"], "")
            self.assertEqual(rows[0]["author"], "dataset_anonymous")

    def test_adapter_can_create_a_complete_analysis_run(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        source_path = repo_root / "data" / "sample_reddit_posts.csv"
        with tempfile.TemporaryDirectory() as tmp:
            summary = analyze_dataset(source_path, tmp, max_rows=5)
            self.assertEqual(summary["dataset_schema"], "reddit")
            self.assertEqual(summary["usable_post_count"], 5)
            self.assertTrue((Path(tmp) / "dataset_profile.json").exists())


class OutreachTests(unittest.TestCase):
    def test_outreach_draft_is_consent_based_and_non_diagnostic(self) -> None:
        draft = build_outreach_draft(
            "user_123",
            ["anxiety", "social_isolation"],
            "anxiety",
        )
        self.assertIn("not a diagnosis", draft.body)
        self.assertIn("opt out", draft.body)
        self.assertTrue(any("Consented" in channel for channel in draft.permitted_channels))
        self.assertTrue(any("No email address" in check for check in draft.review_checks))


if __name__ == "__main__":
    unittest.main()

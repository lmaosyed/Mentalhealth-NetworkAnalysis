from __future__ import annotations

import csv
import hashlib
import re
from pathlib import Path

from .models import CleanPost, RawPost

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")
DELETED_MARKERS = {"", "[deleted]", "[removed]", "deleted", "removed"}


def normalize_text(text: str) -> str:
    text = URL_RE.sub(" ", text or "")
    text = text.replace("&amp;", " and ")
    text = WHITESPACE_RE.sub(" ", text)
    return text.strip()


def is_usable_text(text: str) -> bool:
    normalized = normalize_text(text).strip().lower()
    return normalized not in DELETED_MARKERS and len(normalized) >= 3


def anonymize_user(author: str, salt: str = "webmining-demo") -> str:
    normalized = (author or "unknown").strip().lower()
    digest = hashlib.sha256(f"{salt}:{normalized}".encode("utf-8")).hexdigest()
    return f"user_{digest[:10]}"


def load_posts(path: str | Path) -> list[RawPost]:
    with Path(path).open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required = {"post_id", "author", "parent_author", "subreddit", "created_utc", "text"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            missing_columns = ", ".join(sorted(missing))
            raise ValueError(f"Input CSV is missing required columns: {missing_columns}")

        posts: list[RawPost] = []
        for row in reader:
            posts.append(
                RawPost(
                    post_id=(row.get("post_id") or "").strip(),
                    author=(row.get("author") or "").strip(),
                    parent_author=(row.get("parent_author") or "").strip() or None,
                    subreddit=(row.get("subreddit") or "").strip(),
                    created_utc=(row.get("created_utc") or "").strip(),
                    text=row.get("text") or "",
                    label=(row.get("label") or "").strip(),
                )
            )
        return posts


def prepare_posts(posts: list[RawPost], salt: str = "webmining-demo") -> list[CleanPost]:
    prepared: list[CleanPost] = []
    for post in posts:
        if not post.post_id:
            continue
        clean_text = normalize_text(post.text)
        if not is_usable_text(clean_text):
            continue
        parent_user_id = anonymize_user(post.parent_author, salt) if post.parent_author else None
        prepared.append(
            CleanPost(
                post_id=post.post_id,
                user_id=anonymize_user(post.author, salt),
                parent_user_id=parent_user_id,
                subreddit=post.subreddit,
                created_utc=post.created_utc,
                clean_text=clean_text,
                label=post.label,
            )
        )
    return prepared


def write_cleaned_posts(posts: list[CleanPost], path: str | Path) -> None:
    fieldnames = ["post_id", "user_id", "parent_user_id", "subreddit", "created_utc", "clean_text", "label"]
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for post in posts:
            writer.writerow(
                {
                    "post_id": post.post_id,
                    "user_id": post.user_id,
                    "parent_user_id": post.parent_user_id or "",
                    "subreddit": post.subreddit,
                    "created_utc": post.created_utc,
                    "clean_text": post.clean_text,
                    "label": post.label,
                }
            )

from __future__ import annotations

import json
from pathlib import Path

from .models import CleanPost, PostSignal

LABELS = ["low", "moderate", "high"]


def evaluate_predictions(posts: list[CleanPost], signals: list[PostSignal]) -> dict[str, object]:
    labels_by_post = {
        post.post_id: post.label.strip().lower()
        for post in posts
        if post.label.strip().lower() in LABELS
    }
    predictions_by_post = {signal.post_id: signal.risk_level for signal in signals}
    evaluated_ids = sorted(set(labels_by_post).intersection(predictions_by_post))

    confusion = {
        actual: {predicted: 0 for predicted in LABELS}
        for actual in LABELS
    }
    for post_id in evaluated_ids:
        confusion[labels_by_post[post_id]][predictions_by_post[post_id]] += 1

    per_label = {}
    for label in LABELS:
        true_positive = confusion[label][label]
        false_positive = sum(confusion[actual][label] for actual in LABELS if actual != label)
        false_negative = sum(confusion[label][predicted] for predicted in LABELS if predicted != label)
        precision = true_positive / max(1, true_positive + false_positive)
        recall = true_positive / max(1, true_positive + false_negative)
        f1 = 2 * precision * recall / max(0.000001, precision + recall)
        per_label[label] = {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }

    accuracy = sum(confusion[label][label] for label in LABELS) / max(1, len(evaluated_ids))
    macro_f1 = sum(metrics["f1"] for metrics in per_label.values()) / len(LABELS)
    return {
        "evaluated_post_count": len(evaluated_ids),
        "labels": LABELS,
        "accuracy": round(accuracy, 3),
        "macro_f1": round(macro_f1, 3),
        "per_label": per_label,
        "confusion_matrix": confusion,
    }


def write_evaluation(payload: dict[str, object], path: str | Path) -> None:
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

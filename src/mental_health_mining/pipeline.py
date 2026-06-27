from __future__ import annotations

import argparse
import json
from pathlib import Path

from .content import ContentAnalyzer, write_post_signals
from .evaluation import evaluate_predictions, write_evaluation
from .graph import aggregate_users, build_interactions, write_communities, write_interactions, write_user_summary
from .preprocessing import load_posts, prepare_posts, write_cleaned_posts


def run_pipeline(input_path: str | Path, output_dir: str | Path, salt: str = "webmining-demo") -> dict[str, object]:
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_posts = load_posts(input_path)
    cleaned_posts = prepare_posts(raw_posts, salt=salt)
    signals = ContentAnalyzer().analyze(cleaned_posts)
    interactions = build_interactions(cleaned_posts)
    user_summaries, communities = aggregate_users(cleaned_posts, signals, interactions)
    evaluation = evaluate_predictions(cleaned_posts, signals)

    paths = {
        "cleaned_posts": output_dir / "cleaned_posts.csv",
        "post_signals": output_dir / "post_signals.csv",
        "interactions": output_dir / "interactions.csv",
        "user_summary": output_dir / "user_summary.csv",
        "communities": output_dir / "communities.json",
        "evaluation": output_dir / "evaluation.json",
        "run_summary": output_dir / "run_summary.json",
    }

    write_cleaned_posts(cleaned_posts, paths["cleaned_posts"])
    write_post_signals(signals, paths["post_signals"])
    write_interactions(interactions, paths["interactions"])
    write_user_summary(user_summaries, paths["user_summary"])
    write_communities(communities, paths["communities"])
    write_evaluation(evaluation, paths["evaluation"])

    high_risk_posts = [signal for signal in signals if signal.risk_level == "high"]
    high_risk_users = [summary for summary in user_summaries if summary.highest_risk_level == "high"]
    top_bridge_users = sorted(user_summaries, key=lambda summary: summary.betweenness, reverse=True)[:5]
    top_communities = sorted(
        communities["communities"],
        key=lambda community: community["average_risk_score"],
        reverse=True,
    )

    summary = {
        "source_input": str(input_path),
        "output_dir": str(output_dir),
        "raw_post_count": len(raw_posts),
        "usable_post_count": len(cleaned_posts),
        "user_count": len(user_summaries),
        "interaction_count": len(interactions),
        "high_risk_post_count": len(high_risk_posts),
        "high_risk_user_count": len(high_risk_users),
        "baseline_macro_f1": evaluation["macro_f1"],
        "top_bridge_users": [
            {
                "user_id": user.user_id,
                "betweenness": user.betweenness,
                "average_risk_score": user.average_risk_score,
            }
            for user in top_bridge_users
            if user.betweenness > 0
        ],
        "highest_risk_community": top_communities[0] if top_communities else None,
        "artifacts": {name: str(path) for name, path in paths.items() if name != "run_summary"},
    }
    paths["run_summary"].write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the mental health risk mining prototype pipeline.")
    parser.add_argument("--input", required=True, help="Path to a prepared Reddit-style CSV snapshot.")
    parser.add_argument("--output", required=True, help="Directory where output artifacts should be written.")
    parser.add_argument("--salt", default="webmining-demo", help="Salt used for deterministic user anonymization.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    summary = run_pipeline(args.input, args.output, salt=args.salt)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

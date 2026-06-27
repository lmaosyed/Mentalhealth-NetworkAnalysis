from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

import joblib
import networkx as nx
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from .content import dominant_emotion, score_indicators, sentiment_score, tokenize
from .preprocessing import anonymize_user, normalize_text

DREADDIT_SOURCE = "https://aclanthology.org/D19-6213/"
NETWORK_SOURCE = (
    "https://github.com/lewisc4/Mental-Health-Disorder-Classifier"
)
SOCIAL_FEATURES = [
    "social_karma",
    "social_upvote_ratio",
    "social_num_comments",
    "sentiment",
    "syntax_ari",
    "syntax_fk_grade",
]
INTERPRETABLE_FEATURES = [
    ("sentiment", "Sentiment"),
    ("social_num_comments", "Comment engagement"),
    ("social_karma", "Karma"),
    ("social_upvote_ratio", "Upvote ratio"),
    ("lex_liwc_anx", "Anxiety language"),
    ("lex_liwc_sad", "Sadness language"),
    ("lex_liwc_negemo", "Negative emotion"),
    ("lex_liwc_social", "Social language"),
    ("lex_liwc_health", "Health language"),
    ("lex_liwc_risk", "Risk language"),
    ("lex_liwc_i", "First-person singular"),
    ("lex_liwc_we", "First-person plural"),
]


def write_json(payload: Any, path: Path) -> None:
    path.write_text(
        json.dumps(
            payload,
            indent=2,
            default=lambda value: value.item()
            if isinstance(value, np.generic)
            else str(value),
        ),
        encoding="utf-8",
    )


def model_scores(actual: pd.Series, predicted: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(actual, predicted)), 4),
        "precision": round(float(precision_score(actual, predicted, zero_division=0)), 4),
        "recall": round(float(recall_score(actual, predicted, zero_division=0)), 4),
        "f1": round(float(f1_score(actual, predicted, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(actual, scores)), 4),
    }


def get_model_scores(model: Pipeline, frame: Any) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        return model.predict_proba(frame)[:, 1]
    decision = model.decision_function(frame)
    return 1 / (1 + np.exp(-decision))


def text_pipeline(classifier: Any) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    max_features=25_000,
                    ngram_range=(1, 2),
                    min_df=2,
                    max_df=0.98,
                    sublinear_tf=True,
                    stop_words="english",
                ),
            ),
            ("classifier", classifier),
        ]
    )


def hybrid_pipeline() -> Pipeline:
    return Pipeline(
        [
            (
                "features",
                ColumnTransformer(
                    [
                        (
                            "text",
                            TfidfVectorizer(
                                max_features=25_000,
                                ngram_range=(1, 2),
                                min_df=2,
                                max_df=0.98,
                                sublinear_tf=True,
                                stop_words="english",
                            ),
                            "text",
                        ),
                        (
                            "social",
                            StandardScaler(),
                            SOCIAL_FEATURES,
                        ),
                    ]
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    max_iter=2_000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )


def fit_benchmark_models(
    train: pd.DataFrame,
    test: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Pipeline], dict[str, np.ndarray]]:
    models: dict[str, Pipeline] = {
        "Majority baseline": Pipeline(
            [
                ("vectorizer", TfidfVectorizer(max_features=1_000)),
                ("classifier", DummyClassifier(strategy="most_frequent")),
            ]
        ),
        "TF-IDF + Naive Bayes": text_pipeline(MultinomialNB(alpha=0.7)),
        "TF-IDF + Logistic Regression": text_pipeline(
            LogisticRegression(
                max_iter=2_000,
                class_weight="balanced",
                random_state=42,
            )
        ),
        "TF-IDF + Linear SVM": text_pipeline(
            LinearSVC(class_weight="balanced", random_state=42)
        ),
        "Hybrid text + social context": hybrid_pipeline(),
    }
    fitted: dict[str, Pipeline] = {}
    score_vectors: dict[str, np.ndarray] = {}
    rows: list[dict[str, Any]] = []

    for name, model in models.items():
        training_input = train if name == "Hybrid text + social context" else train["text"]
        test_input = test if name == "Hybrid text + social context" else test["text"]
        model.fit(training_input, train["label"])
        predicted = model.predict(test_input)
        scores = get_model_scores(model, test_input)
        fitted[name] = model
        score_vectors[name] = scores
        rows.append({"model": name, **model_scores(test["label"], predicted, scores)})

    comparison = pd.DataFrame(rows).sort_values("f1", ascending=False).reset_index(drop=True)
    return comparison, fitted, score_vectors


def top_logistic_terms(model: Pipeline, limit: int = 30) -> pd.DataFrame:
    vectorizer: TfidfVectorizer = model.named_steps["tfidf"]
    classifier: LogisticRegression = model.named_steps["classifier"]
    terms = vectorizer.get_feature_names_out()
    coefficients = classifier.coef_[0]
    positive_indices = np.argsort(coefficients)[-limit:][::-1]
    negative_indices = np.argsort(coefficients)[:limit]
    rows = [
        {
            "term": terms[index],
            "coefficient": round(float(coefficients[index]), 5),
            "direction": "stress",
        }
        for index in positive_indices
    ]
    rows.extend(
        {
            "term": terms[index],
            "coefficient": round(float(coefficients[index]), 5),
            "direction": "non_stress",
        }
        for index in negative_indices
    )
    return pd.DataFrame(rows)


def threshold_analysis(actual: pd.Series, scores: np.ndarray) -> pd.DataFrame:
    rows = []
    for threshold in np.arange(0.2, 0.81, 0.05):
        predicted = (scores >= threshold).astype(int)
        rows.append(
            {
                "threshold": round(float(threshold), 2),
                "precision": round(float(precision_score(actual, predicted, zero_division=0)), 4),
                "recall": round(float(recall_score(actual, predicted, zero_division=0)), 4),
                "f1": round(float(f1_score(actual, predicted, zero_division=0)), 4),
            }
        )
    return pd.DataFrame(rows)


def feature_lift(frame: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    stressed = frame[frame["label"] == 1]
    non_stressed = frame[frame["label"] == 0]
    for column, label in INTERPRETABLE_FEATURES:
        if column not in frame:
            continue
        stressed_mean = float(stressed[column].mean())
        non_stressed_mean = float(non_stressed[column].mean())
        pooled_std = float(frame[column].std()) or 1.0
        rows.append(
            {
                "feature": label,
                "stressed_mean": round(stressed_mean, 4),
                "non_stressed_mean": round(non_stressed_mean, 4),
                "standardized_difference": round(
                    (stressed_mean - non_stressed_mean) / pooled_std,
                    4,
                ),
            }
        )
    return pd.DataFrame(rows).sort_values(
        "standardized_difference",
        key=lambda values: values.abs(),
        ascending=False,
    )


def analyze_dreaddit(
    train_path: Path,
    test_path: Path,
    output_dir: Path,
) -> tuple[dict[str, Any], Pipeline]:
    train = pd.read_csv(train_path)
    test = pd.read_csv(test_path)
    combined = (
        pd.concat(
            {"train": train, "test": test},
            names=["split", "row"],
        )
        .reset_index(level="split")
        .reset_index(drop=True)
    )
    combined["text"] = combined["text"].fillna("").map(normalize_text)

    comparison, fitted, score_vectors = fit_benchmark_models(train, test)
    logistic_name = "TF-IDF + Logistic Regression"
    logistic_model = fitted[logistic_name]
    logistic_scores = score_vectors[logistic_name]
    logistic_predictions = logistic_model.predict(test["text"])
    best_model_name = str(comparison.iloc[0]["model"])

    prediction_frame = test[
        [
            "post_id",
            "subreddit",
            "text",
            "label",
            "confidence",
            "social_karma",
            "social_upvote_ratio",
            "social_num_comments",
            "sentiment",
        ]
    ].copy()
    prediction_frame["predicted_label"] = logistic_predictions
    prediction_frame["stress_probability"] = np.round(logistic_scores, 5)
    prediction_frame["error_type"] = np.select(
        [
            (prediction_frame["label"] == 0) & (prediction_frame["predicted_label"] == 1),
            (prediction_frame["label"] == 1) & (prediction_frame["predicted_label"] == 0),
        ],
        ["false_positive", "false_negative"],
        default="correct",
    )

    subreddit_rows = []
    for subreddit, group in prediction_frame.groupby("subreddit"):
        subreddit_rows.append(
            {
                "subreddit": subreddit,
                "test_posts": len(group),
                "actual_stress_rate": round(float(group["label"].mean()), 4),
                "predicted_stress_rate": round(float(group["predicted_label"].mean()), 4),
                "average_probability": round(float(group["stress_probability"].mean()), 4),
                "f1": round(
                    float(f1_score(group["label"], group["predicted_label"], zero_division=0)),
                    4,
                ),
                "average_karma": round(float(group["social_karma"].mean()), 2),
                "average_comments": round(float(group["social_num_comments"].mean()), 2),
                "average_sentiment": round(float(group["sentiment"].mean()), 4),
            }
        )
    subreddit_performance = pd.DataFrame(subreddit_rows).sort_values(
        "actual_stress_rate",
        ascending=False,
    )

    class_balance = (
        combined.groupby(["split", "label"])
        .size()
        .reset_index(name="count")
    )
    model_comparison_path = output_dir / "model_comparison.csv"
    predictions_path = output_dir / "dreaddit_predictions.csv"
    subreddit_path = output_dir / "subreddit_performance.csv"
    top_terms_path = output_dir / "top_model_terms.csv"
    threshold_path = output_dir / "threshold_analysis.csv"
    feature_lift_path = output_dir / "feature_lift.csv"
    class_balance_path = output_dir / "class_balance.csv"
    model_path = output_dir / "stress_text_model.joblib"

    comparison.to_csv(model_comparison_path, index=False)
    prediction_frame.to_csv(predictions_path, index=False)
    subreddit_performance.to_csv(subreddit_path, index=False)
    top_logistic_terms(logistic_model).to_csv(top_terms_path, index=False)
    threshold_analysis(test["label"], logistic_scores).to_csv(threshold_path, index=False)
    feature_lift(combined).to_csv(feature_lift_path, index=False)
    class_balance.to_csv(class_balance_path, index=False)
    joblib.dump(logistic_model, model_path)

    confusion = confusion_matrix(test["label"], logistic_predictions).tolist()
    errors = prediction_frame[prediction_frame["error_type"] != "correct"]
    summary = {
        "dataset": "Dreaddit",
        "source": DREADDIT_SOURCE,
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "total_rows": int(len(combined)),
        "subreddit_count": int(combined["subreddit"].nunique()),
        "stress_rate": round(float(combined["label"].mean()), 4),
        "best_model": best_model_name,
        "best_f1": round(float(comparison.iloc[0]["f1"]), 4),
        "text_logistic_metrics": model_scores(
            test["label"],
            logistic_predictions,
            logistic_scores,
        ),
        "confusion_matrix": {
            "labels": ["non_stress", "stress"],
            "values": confusion,
        },
        "false_positive_count": int((errors["error_type"] == "false_positive").sum()),
        "false_negative_count": int((errors["error_type"] == "false_negative").sum()),
        "artifacts": {
            "model_comparison": str(model_comparison_path),
            "predictions": str(predictions_path),
            "subreddit_performance": str(subreddit_path),
            "top_model_terms": str(top_terms_path),
            "threshold_analysis": str(threshold_path),
            "feature_lift": str(feature_lift_path),
            "class_balance": str(class_balance_path),
            "model": str(model_path),
        },
    }
    write_json(summary, output_dir / "benchmark_summary.json")
    return summary, logistic_model


def normalized_entropy(counts: pd.Series) -> float:
    probabilities = counts / counts.sum()
    entropy = -float(sum(value * math.log(value) for value in probabilities if value > 0))
    maximum = math.log(len(probabilities)) if len(probabilities) > 1 else 1.0
    return entropy / maximum if maximum else 0.0


def lexical_context(text: str) -> tuple[float, str, str]:
    tokens = tokenize(text)
    _, indicators = score_indicators(text, tokens)
    return (
        sentiment_score(tokens),
        dominant_emotion(tokens),
        "|".join(sorted(indicators)),
    )


def analyze_network(
    network_path: Path,
    output_dir: Path,
    stress_model: Pipeline,
    salt: str = "research-network",
) -> dict[str, Any]:
    comments = pd.read_csv(network_path)
    comments["comments"] = comments["comments"].fillna("").map(normalize_text)
    user_map = {
        user: anonymize_user(str(user), salt)
        for user in comments["users"].unique()
    }
    comments["user_id"] = comments["users"].map(user_map)
    comments["stress_probability"] = np.round(
        stress_model.predict_proba(comments["comments"])[:, 1],
        5,
    )
    contexts = comments["comments"].map(lexical_context)
    comments["sentiment_score"] = contexts.map(lambda item: item[0])
    comments["emotion"] = contexts.map(lambda item: item[1])
    comments["indicators"] = contexts.map(lambda item: item[2])
    comments["text_length"] = comments["comments"].str.len()

    affiliations = (
        comments.groupby(["user_id", "subreddits"])
        .agg(
            comment_count=("node_ids", "count"),
            average_stress_probability=("stress_probability", "mean"),
        )
        .reset_index()
    )

    graph = nx.Graph()
    for row in affiliations.itertuples(index=False):
        user_node = f"user::{row.user_id}"
        community_node = f"community::{row.subreddits}"
        graph.add_node(user_node, node_type="user")
        graph.add_node(community_node, node_type="community")
        graph.add_edge(
            user_node,
            community_node,
            weight=int(row.comment_count),
        )

    pagerank = nx.pagerank(graph, weight="weight")
    directed = graph.to_directed()
    hubs, authorities = nx.hits(directed, max_iter=500, normalized=True)
    betweenness = nx.betweenness_centrality(
        graph,
        k=min(220, len(graph)),
        normalized=True,
        seed=42,
    )

    user_rows = []
    for user_id, group in comments.groupby("user_id"):
        community_counts = group["subreddits"].value_counts()
        emotion_counts = group["emotion"].value_counts()
        indicator_counts: Counter[str] = Counter()
        for value in group["indicators"]:
            indicator_counts.update(
                indicator for indicator in str(value).split("|") if indicator
            )
        user_node = f"user::{user_id}"
        user_rows.append(
            {
                "user_id": user_id,
                "comment_count": int(len(group)),
                "community_count": int(group["subreddits"].nunique()),
                "primary_community": str(community_counts.index[0]),
                "community_entropy": round(normalized_entropy(community_counts), 5),
                "average_stress_probability": round(
                    float(group["stress_probability"].mean()),
                    5,
                ),
                "high_stress_comment_rate": round(
                    float((group["stress_probability"] >= 0.7).mean()),
                    5,
                ),
                "average_sentiment": round(float(group["sentiment_score"].mean()), 5),
                "dominant_emotion": (
                    str(emotion_counts.index[0]) if not emotion_counts.empty else "neutral"
                ),
                "dominant_indicators": "|".join(
                    indicator for indicator, _ in indicator_counts.most_common(3)
                ),
                "pagerank": round(float(pagerank.get(user_node, 0)), 8),
                "hub_score": round(float(hubs.get(user_node, 0)), 8),
                "authority_score": round(float(authorities.get(user_node, 0)), 8),
                "betweenness": round(float(betweenness.get(user_node, 0)), 8),
            }
        )
    users = pd.DataFrame(user_rows)
    max_betweenness = float(users["betweenness"].max()) or 1.0
    max_communities = float(users["community_count"].max()) or 1.0
    users["normalized_betweenness"] = users["betweenness"] / max_betweenness
    users["community_span"] = users["community_count"] / max_communities
    users["bridge_risk_index"] = np.round(
        users["average_stress_probability"]
        * (
            0.55 * users["normalized_betweenness"]
            + 0.25 * users["community_span"]
            + 0.20 * users["community_entropy"]
        ),
        5,
    )
    users["is_cross_community_bridge"] = users["community_count"] > 1

    bridge_users = set(
        users.loc[users["is_cross_community_bridge"], "user_id"]
    )
    community_rows = []
    for community, group in comments.groupby("subreddits"):
        community_rows.append(
            {
                "community": community,
                "comment_count": int(len(group)),
                "user_count": int(group["user_id"].nunique()),
                "predicted_high_stress_rate": round(
                    float((group["stress_probability"] >= 0.7).mean()),
                    5,
                ),
                "average_stress_probability": round(
                    float(group["stress_probability"].mean()),
                    5,
                ),
                "average_sentiment": round(float(group["sentiment_score"].mean()), 5),
                "bridge_user_count": int(
                    group.loc[group["user_id"].isin(bridge_users), "user_id"].nunique()
                ),
                "average_comment_length": round(float(group["text_length"].mean()), 2),
            }
        )
    communities = pd.DataFrame(community_rows).sort_values(
        "average_stress_probability",
        ascending=False,
    )

    user_communities = (
        affiliations.groupby("user_id")["subreddits"]
        .apply(lambda values: sorted(set(values)))
    )
    overlap_counts: dict[tuple[str, str], int] = {}
    for community_list in user_communities:
        for left, right in combinations(community_list, 2):
            overlap_counts[(left, right)] = overlap_counts.get((left, right), 0) + 1
    community_names = sorted(comments["subreddits"].unique())
    overlap_rows = []
    for left in community_names:
        for right in community_names:
            if left == right:
                count = int(
                    affiliations.loc[affiliations["subreddits"] == left, "user_id"].nunique()
                )
            else:
                count = overlap_counts.get(tuple(sorted((left, right))), 0)
            overlap_rows.append(
                {"source": left, "target": right, "shared_users": count}
            )
    overlaps = pd.DataFrame(overlap_rows)

    top_bridge_users = users.nlargest(30, "bridge_risk_index")
    visualization_edges = affiliations[
        affiliations["user_id"].isin(top_bridge_users["user_id"])
    ].copy()

    at_risk_candidates = users[users["comment_count"] >= 3]
    at_risk_user = at_risk_candidates.nlargest(
        1,
        "average_stress_probability",
    ).iloc[0]
    bridge_user = users.nlargest(1, "bridge_risk_index").iloc[0]
    highest_risk_community = communities.iloc[0]

    selected_users = {str(at_risk_user["user_id"]), str(bridge_user["user_id"])}
    case_comments = comments[
        comments["user_id"].isin(selected_users)
        | (comments["subreddits"] == highest_risk_community["community"])
    ].nlargest(250, "stress_probability")
    case_comments = case_comments[
        [
            "node_ids",
            "user_id",
            "subreddits",
            "comments",
            "stress_probability",
            "sentiment_score",
            "emotion",
            "indicators",
        ]
    ]

    users_path = output_dir / "network_users.csv"
    communities_path = output_dir / "network_communities.csv"
    affiliations_path = output_dir / "network_affiliations.csv"
    overlaps_path = output_dir / "community_overlap.csv"
    visualization_path = output_dir / "network_visualization_edges.csv"
    case_comments_path = output_dir / "case_study_comments.csv"

    users.sort_values("bridge_risk_index", ascending=False).to_csv(users_path, index=False)
    communities.to_csv(communities_path, index=False)
    affiliations.to_csv(affiliations_path, index=False)
    overlaps.to_csv(overlaps_path, index=False)
    visualization_edges.to_csv(visualization_path, index=False)
    case_comments.to_csv(case_comments_path, index=False)

    summary = {
        "dataset": "Reddit Mental Health Disorder Graph",
        "source": NETWORK_SOURCE,
        "network_type": "user-community affiliation network",
        "comment_count": int(len(comments)),
        "user_count": int(comments["user_id"].nunique()),
        "community_count": int(comments["subreddits"].nunique()),
        "affiliation_edge_count": int(len(affiliations)),
        "cross_community_user_count": int(users["is_cross_community_bridge"].sum()),
        "cross_community_user_rate": round(
            float(users["is_cross_community_bridge"].mean()),
            5,
        ),
        "transfer_note": (
            "Stress probabilities are exploratory transfer estimates from the Dreaddit "
            "text model and are not ground-truth evaluation labels for this corpus."
        ),
        "at_risk_user": at_risk_user.to_dict(),
        "top_bridge_user": bridge_user.to_dict(),
        "highest_risk_community": highest_risk_community.to_dict(),
        "artifacts": {
            "users": str(users_path),
            "communities": str(communities_path),
            "affiliations": str(affiliations_path),
            "community_overlap": str(overlaps_path),
            "visualization_edges": str(visualization_path),
            "case_study_comments": str(case_comments_path),
        },
    }
    write_json(summary, output_dir / "network_summary.json")
    return summary


def build_research_bundle(
    dreaddit_train: str | Path,
    dreaddit_test: str | Path,
    network_csv: str | Path,
    output_dir: str | Path,
) -> dict[str, Any]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    benchmark, stress_model = analyze_dreaddit(
        Path(dreaddit_train),
        Path(dreaddit_test),
        output_dir,
    )
    network = analyze_network(
        Path(network_csv),
        output_dir,
        stress_model,
    )
    novelty = {
        "headline": (
            "From isolated stress prediction to explainable community risk intelligence"
        ),
        "problem": (
            "Most demos stop at a text label. This project connects a validated stress "
            "classifier to user-level patterns, community context, and cross-community bridges."
        ),
        "contributions": [
            {
                "title": "Separated analytical roles",
                "detail": (
                    "Stress prediction, sentiment, emotions, and indicator categories are "
                    "measured separately instead of being conflated."
                ),
            },
            {
                "title": "Benchmark plus social context",
                "detail": (
                    "A fixed Dreaddit train/test benchmark is paired with a real 99k-comment "
                    "mental-health community corpus."
                ),
            },
            {
                "title": "Bridge–Risk Index",
                "detail": (
                    "Exploratory stress probability is combined with betweenness, community "
                    "span, and participation entropy to surface socially important bridge users."
                ),
            },
            {
                "title": "Auditable case studies",
                "detail": (
                    "The dashboard answers who, where, why, and model-performance questions "
                    "with one higher-signal profile, one community profile, and one bridge profile."
                ),
            },
        ],
        "validated_evidence": {
            "best_model": benchmark["best_model"],
            "best_f1": benchmark["best_f1"],
            "test_rows": benchmark["test_rows"],
        },
        "network_evidence": {
            "comments": network["comment_count"],
            "users": network["user_count"],
            "communities": network["community_count"],
            "cross_community_users": network["cross_community_user_count"],
        },
        "limitations": [
            "The network corpus is evaluated structurally, not with stress ground truth.",
            "Transfer probabilities are exploratory and may be affected by domain shift.",
            "The affiliation network captures shared community participation, not replies.",
            "All user identifiers are anonymized and outputs are for aggregate research only.",
        ],
    }
    write_json(novelty, output_dir / "novelty_summary.json")
    bundle = {
        "benchmark": benchmark,
        "network": network,
        "novelty": novelty,
        "output_dir": str(output_dir),
    }
    write_json(bundle, output_dir / "research_summary.json")
    return bundle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build the full research analytics bundle."
    )
    parser.add_argument("--dreaddit-train", required=True)
    parser.add_argument("--dreaddit-test", required=True)
    parser.add_argument("--network-csv", required=True)
    parser.add_argument("--output", required=True)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    summary = build_research_bundle(
        args.dreaddit_train,
        args.dreaddit_test,
        args.network_csv,
        args.output,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

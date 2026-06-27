from __future__ import annotations

import argparse
import html
import io
import json
import sys
from pathlib import Path
from typing import Any

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mental_health_mining.content import (
    dominant_emotion,
    score_indicators,
    sentiment_score,
    tokenize,
)
from mental_health_mining.outreach import build_outreach_draft
from mental_health_mining.preprocessing import normalize_text

COLORS = {
    "navy": "#102A43",
    "blue": "#2563EB",
    "cyan": "#0891B2",
    "green": "#159D76",
    "amber": "#D97706",
    "red": "#DC4C64",
    "purple": "#7C3AED",
    "muted": "#64748B",
    "grid": "#DCE4EF",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--run-dir", default="outputs/research_demo")
    args, _ = parser.parse_known_args()
    return args


def resolve_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, keep_default_na=False)


@st.cache_resource
def load_model(path: str):
    return joblib.load(path)


@st.cache_data
def load_bundle(run_dir_value: str) -> dict[str, Any]:
    run_dir = Path(run_dir_value)
    return {
        "summary": load_json(run_dir / "research_summary.json"),
        "novelty": load_json(run_dir / "novelty_summary.json"),
        "benchmark": load_json(run_dir / "benchmark_summary.json"),
        "network": load_json(run_dir / "network_summary.json"),
        "models": load_csv(run_dir / "model_comparison.csv"),
        "predictions": load_csv(run_dir / "dreaddit_predictions.csv"),
        "subreddits": load_csv(run_dir / "subreddit_performance.csv"),
        "terms": load_csv(run_dir / "top_model_terms.csv"),
        "thresholds": load_csv(run_dir / "threshold_analysis.csv"),
        "feature_lift": load_csv(run_dir / "feature_lift.csv"),
        "class_balance": load_csv(run_dir / "class_balance.csv"),
        "network_users": load_csv(run_dir / "network_users.csv"),
        "affiliations": load_csv(run_dir / "network_affiliations.csv"),
        "communities": load_csv(run_dir / "network_communities.csv"),
        "overlap": load_csv(run_dir / "community_overlap.csv"),
        "network_edges": load_csv(run_dir / "network_visualization_edges.csv"),
        "case_comments": load_csv(run_dir / "case_study_comments.csv"),
        "model_path": str(run_dir / "stress_text_model.joblib"),
    }


@st.cache_data
def read_uploaded_csv(file_bytes: bytes) -> pd.DataFrame:
    return pd.read_csv(
        io.BytesIO(file_bytes),
        encoding_errors="replace",
        low_memory=False,
    )


def chart_style(chart: alt.Chart, height: int = 330) -> alt.Chart:
    return (
        chart.properties(height=height, background="#FFFFFF")
        .configure_view(stroke="#E2E8F0", fill="#FFFFFF")
        .configure_axis(
            labelColor=COLORS["navy"],
            titleColor=COLORS["navy"],
            gridColor=COLORS["grid"],
            domainColor=COLORS["grid"],
            tickColor=COLORS["grid"],
            labelFontSize=12,
            titleFontSize=12,
        )
        .configure_title(color=COLORS["navy"], fontSize=15)
        .configure_legend(
            labelColor=COLORS["navy"],
            titleColor=COLORS["navy"],
            symbolStrokeColor=COLORS["navy"],
            labelFontSize=12,
            titleFontSize=12,
            orient="top",
        )
    )


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def metric_card(label: str, value: str, note: str, accent: str) -> str:
    return f"""
    <div class="metric-card" style="border-top-color:{accent}">
      <div class="metric-label">{label}</div>
      <div class="metric-value">{value}</div>
      <div class="metric-note">{note}</div>
    </div>
    """


def model_score_board(models: pd.DataFrame) -> str:
    metric_styles = {
        "f1": ("F1", COLORS["blue"]),
        "precision": ("Precision", COLORS["green"]),
        "recall": ("Recall", COLORS["amber"]),
        "roc_auc": ("ROC AUC", COLORS["purple"]),
    }
    rows = []
    ranked = models.copy()
    for metric in metric_styles:
        ranked[metric] = pd.to_numeric(ranked[metric], errors="coerce").fillna(0)
    ranked = ranked.sort_values("f1", ascending=False).reset_index(drop=True)

    for index, row in ranked.iterrows():
        chips = []
        for metric, (label, color) in metric_styles.items():
            score = float(row[metric])
            width = max(0, min(score * 100, 100))
            chips.append(
                '<div class="model-metric">'
                '<div class="model-metric-top">'
                f"<span>{label}</span><strong>{score:.3f}</strong>"
                "</div>"
                '<div class="model-track">'
                f'<span style="width:{width:.1f}%; background:{color};"></span>'
                "</div>"
                "</div>"
            )
        badge = '<span class="best-model-badge">Best</span>' if index == 0 else ""
        rows.append(
            '<div class="model-row">'
            '<div class="model-name">'
            f"<span>{index + 1}</span>"
            f'<strong>{html.escape(str(row["model"]))}</strong>'
            f"{badge}"
            "</div>"
            f'<div class="model-metrics">{"".join(chips)}</div>'
            "</div>"
        )
    return f'<div class="model-score-board">{"".join(rows)}</div>'


def section_heading(kicker: str, title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="section-heading">
          <div class="section-kicker">{kicker}</div>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def analysis_method(
    title: str,
    method: str,
    connection: str,
    interpretation: str,
    limitation: str,
) -> None:
    with st.expander(f"Methodology · {title}", expanded=False):
        left, right = st.columns(2)
        left.markdown(f"**How it was computed**\n\n{method}")
        left.markdown(f"**How records were connected**\n\n{connection}")
        right.markdown(f"**How to interpret it**\n\n{interpretation}")
        right.markdown(f"**Important limitation**\n\n{limitation}")


def render_header(novelty: dict[str, Any]) -> None:
    st.markdown(
        """
        <section class="hero">
          <div class="hero-kicker">RESEARCH ANALYTICS · WEB MINING + SOCIAL NETWORK ANALYSIS</div>
          <h1>Mental Health Signal & Network Analysis</h1>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_research_story(data: dict[str, Any]) -> None:
    novelty = data["novelty"]
    benchmark = data["benchmark"]
    network = data["network"]

    metrics = [
        (
            "Held-out F1",
            f'{benchmark["best_f1"]:.3f}',
            f'{benchmark["best_model"]} · {0.78 - benchmark["best_f1"]:.3f} below proposal target',
            COLORS["blue"],
        ),
        (
            "Labeled benchmark",
            f'{benchmark["total_rows"]:,}',
            "Dreaddit train + test segments",
            COLORS["green"],
        ),
        (
            "Network comments",
            f'{network["comment_count"]:,}',
            "Real mental-health community corpus",
            COLORS["cyan"],
        ),
        (
            "Anonymized users",
            f'{network["user_count"]:,}',
            "Across six communities",
            COLORS["purple"],
        ),
        (
            "Cross-community users",
            f'{network["cross_community_user_count"]:,}',
            format_percent(network["cross_community_user_rate"]),
            COLORS["amber"],
        ),
    ]
    columns = st.columns(5)
    for column, (label, value, note, accent) in zip(columns, metrics, strict=True):
        column.markdown(metric_card(label, value, note, accent), unsafe_allow_html=True)

    st.markdown("### What this project adds")
    contribution_columns = st.columns(4)
    accents = [COLORS["blue"], COLORS["green"], COLORS["red"], COLORS["amber"]]
    for column, contribution, accent in zip(
        contribution_columns,
        novelty["contributions"],
        accents,
        strict=True,
    ):
        column.markdown(
            f"""
            <div class="contribution-card">
              <div class="contribution-index" style="color:{accent}">CONTRIBUTION</div>
              <h3>{contribution["title"]}</h3>
              <p>{contribution["detail"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### How the project works, step by step")
    flow = [
        (
            "01",
            "Train and test the classifier",
            "Use labeled Dreaddit examples to measure whether the model can separate stress from non-stress text.",
            COLORS["blue"],
        ),
        (
            "02",
            "Explain each prediction",
            "Show which words and social features influenced the model, plus where it makes mistakes.",
            COLORS["green"],
        ),
        (
            "03",
            "Create anonymized user profiles",
            "Group comments by hashed user ID and calculate participation and centrality measures.",
            COLORS["purple"],
        ),
        (
            "04",
            "Compare communities and bridge users",
            "Find community-level patterns and users who participate across several communities.",
            COLORS["amber"],
        ),
    ]
    flow_columns = st.columns(4)
    for column, (number, title, body, accent) in zip(flow_columns, flow, strict=True):
        column.markdown(
            f"""
            <div class="flow-card">
              <span style="background:{accent}">{number}</span>
              <h4>{title}</h4>
              <p>{body}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### What the final system can demonstrate")
    at_risk = network["at_risk_user"]
    bridge = network["top_bridge_user"]
    community = network["highest_risk_community"]
    answers = pd.DataFrame(
        [
            {
                "System output": "An anonymized user profile",
                "Selected evidence": at_risk["user_id"],
                "Meaning": (
                    f'{at_risk["comment_count"]} comments · '
                    f'{at_risk["average_stress_probability"]:.3f} average model signal'
                ),
            },
            {
                "System output": "A community comparison",
                "Selected evidence": str(community["community"]).title(),
                "Meaning": (
                    f'{community["average_stress_probability"]:.3f} average model signal · '
                    f'{community["user_count"]:,} users'
                ),
            },
            {
                "System output": "A cross-community bridge profile",
                "Selected evidence": bridge["user_id"],
                "Meaning": (
                    f'{bridge["community_count"]} communities · '
                    f'{bridge["bridge_risk_index"]:.3f} Bridge–Risk Index'
                ),
            },
            {
                "System output": "A measured model result",
                "Selected evidence": benchmark["best_model"],
                "Meaning": (
                    f'{benchmark["best_f1"]:.3f} F1 on {benchmark["test_rows"]} held-out examples'
                ),
            },
        ]
    )
    st.dataframe(answers, hide_index=True, width="stretch")
    analysis_method(
        "Research design",
        "The project uses a labeled stress benchmark for model evaluation and a separate Reddit mental-health corpus for network analysis.",
        "The evaluated text model is transferred to network comments only for exploratory aggregation. User and community metrics are computed from anonymized participation records.",
        "Validated model claims and exploratory network claims are displayed separately so the demo does not overstate evidence.",
        "The network corpus has no stress ground truth, so its probabilities cannot be reported as accuracy or clinical risk.",
    )


def render_benchmark(data: dict[str, Any]) -> None:
    models = data["models"].copy()
    benchmark = data["benchmark"]
    class_balance = data["class_balance"].copy()
    subreddits = data["subreddits"].copy()
    predictions = data["predictions"].copy()

    section_heading(
        "VALIDATED MODELING",
        "Stress-detection benchmark",
        "Five models are compared on Dreaddit's fixed held-out test split using precision, recall, F1, and ROC AUC.",
    )

    left, right = st.columns([1.35, 1])
    with left:
        st.markdown("#### Model comparison")
        st.markdown(model_score_board(models), unsafe_allow_html=True)
        display_models = models.copy()
        for column in ["accuracy", "precision", "recall", "f1", "roc_auc"]:
            display_models[column] = display_models[column].map(lambda value: f"{value:.3f}")
        st.dataframe(
            display_models,
            hide_index=True,
            width="stretch",
        )
        analysis_method(
            "Model comparison",
            "Each model was trained on 2,838 Dreaddit training segments and evaluated once on 715 held-out test segments. The hybrid model combines TF-IDF text features with standardized social-context features.",
            "Rows are connected only through the fixed train/test protocol; no test record is used during fitting.",
            "Higher F1 indicates a better balance between detecting stressed posts and avoiding false alarms. ROC AUC measures ranking quality across thresholds.",
            "Performance is specific to Dreaddit and may change on other platforms or populations.",
        )

    with right:
        st.markdown("#### Benchmark composition")
        class_balance["label_name"] = class_balance["label"].map(
            {0: "Non-stress", 1: "Stress"}
        )
        chart = (
            alt.Chart(class_balance)
            .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
            .encode(
                x=alt.X("split:N", title=None),
                y=alt.Y("count:Q", title="Segments"),
                color=alt.Color(
                    "label_name:N",
                    scale=alt.Scale(
                        domain=["Non-stress", "Stress"],
                        range=[COLORS["cyan"], COLORS["red"]],
                    ),
                    title=None,
                ),
                xOffset="label_name:N",
                tooltip=["split", "label_name", "count"],
            )
        )
        st.altair_chart(chart_style(chart, 350), width="stretch", theme=None)
        analysis_method(
            "Benchmark composition",
            "Counts are grouped by dataset split and human-provided binary stress label.",
            "Training and test segments retain the original Dreaddit split; no synthetic users or inferred labels are introduced.",
            "Similar class proportions reduce the chance that evaluation is dominated by one class.",
            "Balanced labels do not guarantee demographic or linguistic representativeness.",
        )

    metric_columns = st.columns(5)
    logistic = benchmark["text_logistic_metrics"]
    metric_columns[0].metric("Best model F1", f'{benchmark["best_f1"]:.3f}')
    metric_columns[1].metric("Text model F1", f'{logistic["f1"]:.3f}')
    metric_columns[2].metric("Text ROC AUC", f'{logistic["roc_auc"]:.3f}')
    metric_columns[3].metric("False positives", benchmark["false_positive_count"])
    metric_columns[4].metric("False negatives", benchmark["false_negative_count"])

    st.markdown("#### Community-level model behavior")
    scatter_points = (
        alt.Chart(subreddits)
        .mark_circle(opacity=0.82, stroke="white", strokeWidth=1)
        .encode(
            x=alt.X(
                "actual_stress_rate:Q",
                title="Actual stress rate",
                axis=alt.Axis(format="%"),
            ),
            y=alt.Y("f1:Q", title="F1", scale=alt.Scale(domain=[0, 1])),
            size=alt.Size("test_posts:Q", title="Test posts"),
            color=alt.Color(
                "average_sentiment:Q",
                scale=alt.Scale(scheme="redblue", reverse=True),
                title="Avg sentiment",
            ),
            tooltip=[
                "subreddit",
                "test_posts",
                alt.Tooltip("actual_stress_rate:Q", format=".1%"),
                alt.Tooltip("predicted_stress_rate:Q", format=".1%"),
                alt.Tooltip("f1:Q", format=".3f"),
                alt.Tooltip("average_comments:Q", format=".1f"),
            ],
        )
    )
    scatter_labels = (
        alt.Chart(subreddits)
        .mark_text(
            align="left",
            baseline="middle",
            dx=8,
            fontSize=11,
            color=COLORS["navy"],
        )
        .encode(
            x="actual_stress_rate:Q",
            y="f1:Q",
            text="subreddit:N",
        )
    )
    st.altair_chart(
        chart_style(scatter_points + scatter_labels, 420),
        width="stretch",
        theme=None,
    )
    st.dataframe(
        subreddits[
            [
                "subreddit",
                "test_posts",
                "actual_stress_rate",
                "predicted_stress_rate",
                "f1",
                "average_sentiment",
                "average_comments",
            ]
        ].sort_values("f1", ascending=False),
        hide_index=True,
        width="stretch",
    )
    analysis_method(
        "Community-level model behavior",
        "Predictions are grouped by subreddit. F1 is calculated independently within each group; bubble size represents held-out sample count and color represents average sentiment.",
        "Each point connects test examples sharing the same subreddit label.",
        "The chart reveals where model performance and actual stress prevalence vary across community contexts.",
        "Small subreddit test groups produce less stable F1 estimates and should be interpreted cautiously.",
    )

    left, right = st.columns([1, 1.3])
    with left:
        st.markdown("#### Confusion matrix")
        st.caption(
            "Rows are the true human label; columns are the model prediction. "
            "The two diagonal cells are correct predictions."
        )
        values = benchmark["confusion_matrix"]["values"]
        confusion = pd.DataFrame(
            values,
            index=["Actual non-stress", "Actual stress"],
            columns=["Predicted non-stress", "Predicted stress"],
        )
        st.dataframe(confusion, width="stretch")
    with right:
        st.markdown("#### Social response around labeled posts")
        sampled = predictions.sample(min(500, len(predictions)), random_state=42)
        engagement = (
            alt.Chart(sampled)
            .mark_circle(opacity=0.45)
            .encode(
                x=alt.X(
                    "stress_probability:Q",
                    title="Predicted stress probability",
                ),
                y=alt.Y(
                    "social_num_comments:Q",
                    title="Number of comments",
                    scale=alt.Scale(type="sqrt"),
                ),
                color=alt.Color(
                    "label:N",
                    scale=alt.Scale(
                        domain=[0, 1],
                        range=[COLORS["cyan"], COLORS["red"]],
                    ),
                    title="Actual label",
                ),
                tooltip=[
                    "subreddit",
                    "label",
                    alt.Tooltip("stress_probability:Q", format=".3f"),
                    "social_num_comments",
                    "social_karma",
                ],
            )
        )
        st.altair_chart(chart_style(engagement, 300), width="stretch", theme=None)
    analysis_method(
        "Confusion and engagement analysis",
        "The confusion matrix compares human labels with text-model predictions. The scatter plot samples test posts and relates predicted stress probability to comment engagement.",
        "Both views use the same held-out Dreaddit records, joined by their post identifiers.",
        "False negatives are stressed posts missed by the model; false positives are non-stress posts flagged by it. Engagement is contextual, not evidence of stress.",
        "Comment counts may reflect subreddit popularity or controversy rather than wellbeing.",
    )


def render_explainability(data: dict[str, Any]) -> None:
    terms = data["terms"].copy()
    lift = data["feature_lift"].copy()
    thresholds = data["thresholds"].copy()
    predictions = data["predictions"].copy()

    section_heading(
        "MODEL INTERPRETATION",
        "Explainability and error analysis",
        "The interface shows what influenced the classifier, how social features differ, and where prediction errors occur.",
    )
    left, right = st.columns(2)
    with left:
        st.markdown("#### Strongest text-model terms")
        terms["signed_weight"] = terms["coefficient"]
        term_chart = (
            alt.Chart(terms.groupby("direction").head(15))
            .mark_bar()
            .encode(
                x=alt.X("signed_weight:Q", title="Logistic coefficient"),
                y=alt.Y(
                    "term:N",
                    sort=alt.EncodingSortField("signed_weight", order="descending"),
                    title=None,
                ),
                color=alt.Color(
                    "direction:N",
                    scale=alt.Scale(
                        domain=["stress", "non_stress"],
                        range=[COLORS["red"], COLORS["cyan"]],
                    ),
                    title=None,
                ),
                tooltip=["term", "direction", "coefficient"],
            )
        )
        st.altair_chart(chart_style(term_chart, 500), width="stretch", theme=None)
        analysis_method(
            "Text-model terms",
            "TF-IDF features are multiplied by Logistic Regression coefficients. Positive coefficients push predictions toward stress; negative coefficients push toward non-stress.",
            "Terms are learned from the Dreaddit training corpus and matched to held-out text through the same fitted vocabulary.",
            "Large coefficients identify language patterns that most strongly influence the linear model.",
            "Coefficients show model association, not causal or clinical importance.",
        )

    with right:
        st.markdown("#### Feature differences in labeled data")
        lift_chart = (
            alt.Chart(lift)
            .mark_bar()
            .encode(
                x=alt.X(
                    "standardized_difference:Q",
                    title="Standardized difference (stress − non-stress)",
                ),
                y=alt.Y(
                    "feature:N",
                    sort=alt.EncodingSortField(
                        "standardized_difference",
                        order="descending",
                    ),
                    title=None,
                ),
                color=alt.condition(
                    "datum.standardized_difference > 0",
                    alt.value(COLORS["red"]),
                    alt.value(COLORS["cyan"]),
                ),
                tooltip=[
                    "feature",
                    "stressed_mean",
                    "non_stressed_mean",
                    "standardized_difference",
                ],
            )
        )
        st.altair_chart(chart_style(lift_chart, 500), width="stretch", theme=None)
        analysis_method(
            "Feature differences",
            "For each interpretable LIWC or social feature, the mean for stressed records is compared with the mean for non-stressed records and divided by the pooled standard deviation.",
            "Features and labels come from the same Dreaddit records and are joined row by row.",
            "Positive values are higher in the stressed group; negative values are higher in the non-stressed group.",
            "These are descriptive group differences, not proof that a feature causes stress.",
        )

    st.markdown("#### Decision-threshold trade-off")
    threshold_long = thresholds.melt(
        id_vars="threshold",
        value_vars=["precision", "recall", "f1"],
        var_name="metric",
        value_name="score",
    )
    threshold_chart = (
        alt.Chart(threshold_long)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("threshold:Q", title="Stress threshold"),
            y=alt.Y("score:Q", title="Score", scale=alt.Scale(domain=[0, 1])),
            color=alt.Color(
                "metric:N",
                scale=alt.Scale(
                    domain=["precision", "recall", "f1"],
                    range=[COLORS["green"], COLORS["amber"], COLORS["blue"]],
                ),
                title=None,
            ),
            tooltip=[
                alt.Tooltip("threshold:Q", format=".2f"),
                "metric",
                alt.Tooltip("score:Q", format=".3f"),
            ],
        )
    )
    st.altair_chart(chart_style(threshold_chart, 300), width="stretch", theme=None)
    analysis_method(
        "Decision-threshold trade-off",
        "The text model's probability threshold is varied from 0.20 to 0.80. Precision, recall, and F1 are recomputed at every threshold on the held-out test set.",
        "All points use the same predicted probabilities and human labels; only the decision cutoff changes.",
        "Lower thresholds usually increase recall, while higher thresholds usually increase precision.",
        "A threshold should be chosen by an approved use case and human-review capacity, not by the dashboard alone.",
    )

    st.markdown("#### Where the text model fails")
    errors = predictions[predictions["error_type"] != "correct"].copy()
    error_counts = (
        errors.groupby(["subreddit", "error_type"])
        .size()
        .reset_index(name="count")
    )
    left, right = st.columns([1, 1.5])
    with left:
        error_chart = (
            alt.Chart(error_counts)
            .mark_bar()
            .encode(
                x=alt.X("count:Q", title="Errors"),
                y=alt.Y("subreddit:N", sort="-x", title=None),
                color=alt.Color(
                    "error_type:N",
                    scale=alt.Scale(
                        domain=["false_positive", "false_negative"],
                        range=[COLORS["amber"], COLORS["red"]],
                    ),
                    title=None,
                ),
                tooltip=["subreddit", "error_type", "count"],
            )
        )
        st.altair_chart(chart_style(error_chart, 380), width="stretch", theme=None)
        analysis_method(
            "Error distribution",
            "False positives and false negatives are counted within each subreddit on the held-out test split.",
            "Errors are connected to subreddit context using each post's original community label.",
            "This helps locate contexts where the model is overly sensitive or misses stressed language.",
            "The chart does not explain every error; the adjacent text table is required for qualitative review.",
        )
    with right:
        error_filter = st.selectbox(
            "Inspect error type",
            ["false_negative", "false_positive"],
        )
        selected = errors[errors["error_type"] == error_filter].copy()
        if error_filter == "false_negative":
            selected = selected.sort_values("stress_probability")
        else:
            selected = selected.sort_values("stress_probability", ascending=False)
        st.dataframe(
            selected[
                [
                    "subreddit",
                    "text",
                    "label",
                    "predicted_label",
                    "stress_probability",
                    "social_num_comments",
                    "sentiment",
                ]
            ].head(20),
            hide_index=True,
            width="stretch",
            height=390,
        )


def render_network(data: dict[str, Any]) -> None:
    network = data["network"]
    communities = data["communities"].copy()
    users = data["network_users"].copy()
    overlap = data["overlap"].copy()
    edges = data["network_edges"].copy()

    section_heading(
        "SOCIAL NETWORK ANALYSIS",
        "Community structure and bridge users",
        "A weighted user–community affiliation graph connects anonymized users to the communities in which they posted.",
    )
    st.info(network["transfer_note"])

    columns = st.columns(6)
    columns[0].metric("Comments", f'{network["comment_count"]:,}')
    columns[1].metric("Users", f'{network["user_count"]:,}')
    columns[2].metric("Communities", network["community_count"])
    columns[3].metric("Affiliation edges", f'{network["affiliation_edge_count"]:,}')
    columns[4].metric("Cross-community", f'{network["cross_community_user_count"]:,}')
    columns[5].metric(
        "Bridge rate",
        format_percent(network["cross_community_user_rate"]),
    )

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("#### Community risk and scale")
        chart = (
            alt.Chart(communities)
            .mark_circle(opacity=0.9, stroke="white", strokeWidth=1.5)
            .encode(
                x=alt.X(
                    "average_stress_probability:Q",
                    title="Exploratory average stress probability",
                    scale=alt.Scale(domain=[0, 1]),
                ),
                y=alt.Y("community:N", sort="-x", title=None),
                size=alt.Size("comment_count:Q", title="Comments"),
                color=alt.Color(
                    "predicted_high_stress_rate:Q",
                    scale=alt.Scale(scheme="yelloworangered"),
                    title="High-stress rate",
                ),
                tooltip=[
                    "community",
                    "comment_count",
                    "user_count",
                    "bridge_user_count",
                    alt.Tooltip("average_stress_probability:Q", format=".3f"),
                    alt.Tooltip("predicted_high_stress_rate:Q", format=".1%"),
                    alt.Tooltip("average_sentiment:Q", format=".3f"),
                ],
            )
        )
        st.altair_chart(chart_style(chart, 350), width="stretch", theme=None)
        st.dataframe(
            communities[
                [
                    "community",
                    "comment_count",
                    "user_count",
                    "average_stress_probability",
                    "predicted_high_stress_rate",
                    "bridge_user_count",
                ]
            ],
            hide_index=True,
            width="stretch",
        )
        analysis_method(
            "Community signal and scale",
            "Network comments are scored by the evaluated text model, then aggregated by subreddit. Bubble size is comment volume; horizontal position is average transferred probability; color is the share above 0.70.",
            "Comments connect to communities through their original subreddit field. Users connect to communities through their participation records.",
            "The chart compares aggregate language signals and community scale without claiming that every member is distressed.",
            "Transferred probabilities are exploratory because this corpus has no stress labels.",
        )

    with right:
        st.markdown("#### Cross-community overlap")
        heatmap = (
            alt.Chart(overlap)
            .mark_rect(cornerRadius=2)
            .encode(
                x=alt.X("source:N", title=None),
                y=alt.Y("target:N", title=None),
                color=alt.Color(
                    "shared_users:Q",
                    scale=alt.Scale(scheme="blues"),
                    title="Shared users",
                ),
                tooltip=["source", "target", "shared_users"],
            )
        )
        labels = (
            alt.Chart(overlap)
            .mark_text(fontSize=11)
            .encode(
                x="source:N",
                y="target:N",
                text="shared_users:Q",
                color=alt.condition(
                    "datum.shared_users > 1000",
                    alt.value("white"),
                    alt.value(COLORS["navy"]),
                ),
            )
        )
        st.altair_chart(chart_style(heatmap + labels, 350), width="stretch", theme=None)
        analysis_method(
            "Cross-community overlap",
            "For every anonymized user, the set of communities they participated in is collected. Each matrix cell counts users shared by a pair of communities.",
            "The same one-way hashed user identifier is used across comments, allowing repeated participation to be linked without exposing the username.",
            "Large off-diagonal values show stronger audience overlap and potential pathways between community contexts.",
            "Shared participation does not prove direct communication or influence between users.",
        )

    st.markdown("#### Bridge–Risk Index")
    st.write(
        "A project-specific ranking that combines exploratory stress probability with "
        "betweenness, number of communities, and participation entropy. It highlights "
        "users who are both contextually relevant and structurally important."
    )
    display_users = users[
        [
            "user_id",
            "comment_count",
            "community_count",
            "primary_community",
            "average_stress_probability",
            "community_entropy",
            "pagerank",
            "betweenness",
            "bridge_risk_index",
        ]
    ].head(30)
    st.dataframe(
        display_users,
        hide_index=True,
        width="stretch",
        height=420,
    )
    analysis_method(
        "Bridge–Risk Index",
        "The index multiplies average transferred stress probability by a weighted combination of normalized betweenness, community span, and participation entropy.",
        "Comments are grouped into anonymized users; users are connected to communities; centrality is then calculated on the affiliation graph.",
        "Higher values surface users who combine stronger language signals with structurally important cross-community positions.",
        "The index is a research prioritization score, not a diagnosis and not permission to contact a person.",
    )

    st.markdown("#### Top bridge-user affiliation map")
    graph_lines = [
        "graph G {",
        'layout="neato"; overlap="false"; splines="true";',
        'node [fontname="Arial", fontsize="10"];',
    ]
    community_palette = {
        "anxiety": "#DC4C64",
        "depression": "#7C3AED",
        "adhd": "#2563EB",
        "ocd": "#D97706",
        "eating_disorders": "#159D76",
        "gaming": "#64748B",
    }
    for community in sorted(edges["subreddits"].unique()):
        graph_lines.append(
            f'"community::{community}" [label="{community}", shape="box", '
            f'style="filled,rounded", fillcolor="{community_palette.get(community, "#CBD5E1")}", '
            'fontcolor="white", width="1.4"];'
        )
    top_users = users.head(18)
    user_scores = dict(zip(top_users["user_id"], top_users["bridge_risk_index"]))
    selected_edges = edges[edges["user_id"].isin(top_users["user_id"])]
    for user_id, score in user_scores.items():
        size = 0.35 + min(0.75, float(score))
        graph_lines.append(
            f'"user::{user_id}" [label="{user_id[-6:]}", shape="circle", '
            f'style="filled", fillcolor="#E8F0FF", color="#2563EB", '
            f'width="{size:.2f}", height="{size:.2f}"];'
        )
    for row in selected_edges.itertuples(index=False):
        width = 0.6 + min(4.0, np.log1p(float(row.comment_count)))
        graph_lines.append(
            f'"user::{row.user_id}" -- "community::{row.subreddits}" '
            f'[penwidth="{width:.2f}", color="#AFC1D8"];'
        )
    graph_lines.append("}")
    st.graphviz_chart("\n".join(graph_lines), width="stretch")
    analysis_method(
        "Affiliation network map",
        "The visualization shows the 18 highest Bridge–Risk users. Circle nodes are anonymized users; rectangular nodes are communities; line width is proportional to comment count.",
        "An edge exists when a user authored at least one comment in that community. Multiple comments increase edge weight.",
        "Users connected to several community nodes are cross-community bridges; larger structural scores indicate stronger bridging roles.",
        "Only a small ranked subset is visualized for readability, and the graph represents affiliation rather than replies.",
    )


def render_user_explorer(data: dict[str, Any]) -> None:
    users = data["network_users"].copy()
    affiliations = data["affiliations"].copy()
    comments = data["case_comments"].copy()

    section_heading(
        "INDIVIDUAL-LEVEL DERIVATION",
        "Anonymized user explorer",
        "Inspect how comment-level model outputs are grouped into one user profile and connected to community-level network measures.",
    )

    control_left, control_middle, control_right = st.columns([1, 1, 1.4])
    communities = ["All"] + sorted(users["primary_community"].unique().tolist())
    selected_community = control_left.selectbox(
        "Primary community",
        communities,
        key="user_community_filter",
    )
    ranking = control_middle.selectbox(
        "Rank users by",
        [
            "Bridge–Risk Index",
            "Average stress probability",
            "Betweenness",
            "PageRank",
        ],
    )
    ranking_column = {
        "Bridge–Risk Index": "bridge_risk_index",
        "Average stress probability": "average_stress_probability",
        "Betweenness": "betweenness",
        "PageRank": "pagerank",
    }[ranking]
    filtered = users.copy()
    if selected_community != "All":
        filtered = filtered[filtered["primary_community"] == selected_community]
    filtered = filtered.sort_values(ranking_column, ascending=False)
    selected_user = control_right.selectbox(
        "Anonymized user ID",
        filtered["user_id"].head(500).tolist(),
    )

    row = users.loc[users["user_id"] == selected_user].iloc[0]
    user_affiliations = affiliations[
        affiliations["user_id"] == selected_user
    ].sort_values("comment_count", ascending=False)
    indicators = [
        value.replace("_", " ").title()
        for value in str(row.get("dominant_indicators", "")).split("|")
        if value
    ]

    metric_columns = st.columns(6)
    metric_columns[0].metric("Comments", int(row["comment_count"]))
    metric_columns[1].metric("Communities", int(row["community_count"]))
    metric_columns[2].metric(
        "Average signal",
        f'{float(row["average_stress_probability"]):.3f}',
    )
    metric_columns[3].metric(
        "High-signal comments",
        format_percent(float(row["high_stress_comment_rate"])),
    )
    metric_columns[4].metric(
        "Betweenness",
        f'{float(row["betweenness"]):.5f}',
    )
    metric_columns[5].metric(
        "Bridge–Risk",
        f'{float(row["bridge_risk_index"]):.3f}',
    )

    left, right = st.columns([1, 1.1])
    with left:
        st.markdown("#### Derived user profile")
        profile = pd.DataFrame(
            [
                {
                    "dimension": "Stress language",
                    "value": float(row["average_stress_probability"]),
                },
                {
                    "dimension": "Bridge structure",
                    "value": float(row["normalized_betweenness"]),
                },
                {
                    "dimension": "Community span",
                    "value": float(row["community_span"]),
                },
                {
                    "dimension": "Participation diversity",
                    "value": float(row["community_entropy"]),
                },
            ]
        )
        profile_chart = (
            alt.Chart(profile)
            .mark_bar(cornerRadiusEnd=5, color=COLORS["blue"])
            .encode(
                x=alt.X("value:Q", scale=alt.Scale(domain=[0, 1]), title="Normalized value"),
                y=alt.Y("dimension:N", title=None, sort=None),
                tooltip=["dimension", alt.Tooltip("value:Q", format=".3f")],
            )
        )
        st.altair_chart(chart_style(profile_chart, 250), width="stretch", theme=None)
        st.markdown(
            f"""
            **Primary community:** {str(row["primary_community"]).title()}  
            **Dominant emotion:** {str(row.get("dominant_emotion", "neutral")).title()}  
            **Language indicators:** {", ".join(indicators) if indicators else "No dominant lexical category"}
            """
        )

    with right:
        st.markdown("#### Community connections")
        affiliation_chart = (
            alt.Chart(user_affiliations)
            .mark_bar(cornerRadiusEnd=5)
            .encode(
                x=alt.X("comment_count:Q", title="Comments"),
                y=alt.Y("subreddits:N", title=None, sort="-x"),
                color=alt.Color(
                    "average_stress_probability:Q",
                    scale=alt.Scale(scheme="yelloworangered"),
                    title="Avg signal",
                ),
                tooltip=[
                    "subreddits",
                    "comment_count",
                    alt.Tooltip("average_stress_probability:Q", format=".3f"),
                ],
            )
        )
        st.altair_chart(chart_style(affiliation_chart, 250), width="stretch", theme=None)
        st.dataframe(
            user_affiliations,
            hide_index=True,
            width="stretch",
        )

    analysis_method(
        "Individual user profile",
        "Each original username is normalized and converted to a salted SHA-256 identifier. All comments with the same resulting ID are grouped. Comment probabilities, sentiment, emotion, and language indicators are then aggregated.",
        "The anonymized ID is the join key between comment records, community affiliations, and graph centrality metrics.",
        "This provides a reproducible explanation of how one user row was created without showing the username.",
        "The hash is intentionally one-way. It cannot reveal a Gmail address, identity, or contact channel.",
    )

    evidence = comments[comments["user_id"] == selected_user]
    if not evidence.empty:
        st.markdown("#### Saved qualitative evidence")
        st.dataframe(
            evidence[
                [
                    "subreddits",
                    "comments",
                    "stress_probability",
                    "sentiment_score",
                    "emotion",
                    "indicators",
                ]
            ].head(15),
            hide_index=True,
            width="stretch",
        )
    else:
        st.info(
            "Raw excerpts were retained only for predefined case studies. "
            "This profile is computed from aggregate signals and network structure."
        )


def preferred_column(columns: list[str], candidates: list[str]) -> int:
    lowered = {column.lower(): index for index, column in enumerate(columns)}
    for candidate in candidates:
        if candidate in lowered:
            return lowered[candidate]
    return 0


def render_csv_upload(data: dict[str, Any], uploaded_file: Any) -> None:
    section_heading(
        "CUSTOM DATA",
        "Upload and analyze a CSV",
        "Map your own text, user, community, and optional label columns to the evaluated text model.",
    )
    if uploaded_file is None:
        st.info(
            "Upload a CSV from the sidebar. The file is analyzed in memory and is not "
            "added to the research bundle."
        )
        st.markdown(
            """
            **Minimum requirement**
            - One text or comment column

            **Optional columns**
            - User or author identifier for user aggregation
            - Community, subreddit, or source for group comparison
            - Binary label for evaluation
            """
        )
        return

    try:
        raw = read_uploaded_csv(uploaded_file.getvalue())
    except Exception as error:
        st.error(f"Could not read this CSV: {error}")
        return
    if raw.empty:
        st.warning("The uploaded CSV has no rows.")
        return

    columns = raw.columns.astype(str).tolist()
    none_option = "<none>"
    map_columns = st.columns(4)
    text_column = map_columns[0].selectbox(
        "Text column",
        columns,
        index=preferred_column(
            columns,
            ["text", "comment_text", "comments", "comment", "body", "content"],
        ),
    )
    optional_columns = [none_option] + columns
    user_column = map_columns[1].selectbox(
        "User column",
        optional_columns,
        index=(
            preferred_column(
                optional_columns,
                ["user", "users", "author", "username", "user_id"],
            )
        ),
    )
    community_column = map_columns[2].selectbox(
        "Community column",
        optional_columns,
        index=preferred_column(
            optional_columns,
            ["subreddit", "community", "source", "forum", "category"],
        ),
    )
    label_column = map_columns[3].selectbox(
        "Binary label column",
        optional_columns,
        index=preferred_column(
            optional_columns,
            ["label", "target", "stress", "is_stressed", "class"],
        ),
    )

    maximum_rows = min(len(raw), 50_000)
    if maximum_rows <= 100:
        row_limit = maximum_rows
        st.caption(f"All {maximum_rows:,} rows will be analyzed.")
    else:
        row_limit = st.slider(
            "Rows to analyze",
            min_value=100,
            max_value=maximum_rows,
            value=min(5_000, maximum_rows),
            step=max(1, min(500, maximum_rows)),
        )
    frame = raw.head(row_limit).copy()
    frame[text_column] = frame[text_column].fillna("").astype(str).map(normalize_text)
    frame = frame[frame[text_column].str.len() >= 3].copy()
    if frame.empty:
        st.warning("No usable text remained after cleaning.")
        return

    model = load_model(data["model_path"])
    probabilities = model.predict_proba(frame[text_column].tolist())[:, 1]
    frame["stress_probability"] = np.round(probabilities, 5)
    frame["signal_band"] = pd.cut(
        frame["stress_probability"],
        bins=[-0.01, 0.5, 0.7, 1.01],
        labels=["low", "elevated", "high"],
    ).astype(str)

    metric_columns = st.columns(5)
    metric_columns[0].metric("Rows analyzed", f"{len(frame):,}")
    metric_columns[1].metric(
        "Average signal",
        f'{frame["stress_probability"].mean():.3f}',
    )
    metric_columns[2].metric(
        "High-signal rate",
        format_percent(float((frame["stress_probability"] >= 0.7).mean())),
    )
    metric_columns[3].metric(
        "Users",
        (
            f'{frame[user_column].nunique():,}'
            if user_column != none_option
            else "Not mapped"
        ),
    )
    metric_columns[4].metric(
        "Communities",
        (
            f'{frame[community_column].nunique():,}'
            if community_column != none_option
            else "Not mapped"
        ),
    )

    left, right = st.columns(2)
    with left:
        st.markdown("#### Probability distribution")
        distribution = (
            alt.Chart(frame)
            .mark_bar(color=COLORS["blue"])
            .encode(
                x=alt.X(
                    "stress_probability:Q",
                    bin=alt.Bin(maxbins=25),
                    title="Stress-language probability",
                ),
                y=alt.Y("count():Q", title="Rows"),
                tooltip=["count():Q"],
            )
        )
        st.altair_chart(
            chart_style(distribution, 320),
            width="stretch",
            theme=None,
        )
        analysis_method(
            "Uploaded probability distribution",
            "The evaluated TF-IDF and Logistic Regression text model scores each cleaned text row. Scores are grouped into histogram bins.",
            "No rows are connected unless a user or community column is explicitly mapped.",
            "The histogram describes model outputs in this uploaded sample.",
            "Domain shift may make these probabilities less reliable than the Dreaddit held-out metrics.",
        )

    with right:
        st.markdown("#### Signal bands")
        bands = (
            frame["signal_band"]
            .value_counts()
            .reindex(["low", "elevated", "high"], fill_value=0)
            .rename_axis("band")
            .reset_index(name="count")
        )
        band_chart = (
            alt.Chart(bands)
            .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
            .encode(
                x=alt.X("band:N", sort=["low", "elevated", "high"], title=None),
                y=alt.Y("count:Q", title="Rows"),
                color=alt.Color(
                    "band:N",
                    scale=alt.Scale(
                        domain=["low", "elevated", "high"],
                        range=[COLORS["cyan"], COLORS["amber"], COLORS["red"]],
                    ),
                    legend=None,
                ),
                tooltip=["band", "count"],
            )
        )
        st.altair_chart(
            chart_style(band_chart, 320),
            width="stretch",
            theme=None,
        )

    if community_column != none_option:
        st.markdown("#### Community comparison")
        community_summary = (
            frame.groupby(community_column)
            .agg(
                rows=(text_column, "size"),
                average_signal=("stress_probability", "mean"),
                high_signal_rate=(
                    "stress_probability",
                    lambda values: float((values >= 0.7).mean()),
                ),
            )
            .reset_index()
            .sort_values("average_signal", ascending=False)
            .head(30)
        )
        community_chart = (
            alt.Chart(community_summary)
            .mark_circle(opacity=0.85, stroke="white", strokeWidth=1)
            .encode(
                x=alt.X(
                    "average_signal:Q",
                    title="Average stress-language probability",
                    scale=alt.Scale(domain=[0, 1]),
                ),
                y=alt.Y(f"{community_column}:N", sort="-x", title=None),
                size=alt.Size("rows:Q", title="Rows"),
                color=alt.Color(
                    "high_signal_rate:Q",
                    scale=alt.Scale(scheme="yelloworangered"),
                    title="High-signal rate",
                ),
                tooltip=[
                    community_column,
                    "rows",
                    alt.Tooltip("average_signal:Q", format=".3f"),
                    alt.Tooltip("high_signal_rate:Q", format=".1%"),
                ],
            )
        )
        st.altair_chart(
            chart_style(community_chart, 420),
            width="stretch",
            theme=None,
        )

    if user_column != none_option:
        st.markdown("#### Derived user summaries")
        user_summary = (
            frame.groupby(user_column)
            .agg(
                comment_count=(text_column, "size"),
                average_signal=("stress_probability", "mean"),
                high_signal_rate=(
                    "stress_probability",
                    lambda values: float((values >= 0.7).mean()),
                ),
            )
            .reset_index()
            .sort_values(
                ["average_signal", "comment_count"],
                ascending=False,
            )
        )
        st.dataframe(
            user_summary.head(100),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Network metrics require an explicit relationship or affiliation column. "
            "The upload analyzer does not fabricate edges from unrelated rows."
        )

    if label_column != none_option:
        label_values = frame[label_column].dropna().astype(str).unique().tolist()
        if len(label_values) >= 2:
            sorted_labels = sorted(label_values)
            preferred_positive = next(
                (
                    value
                    for value in sorted_labels
                    if value.strip().lower()
                    in {"1", "1.0", "true", "yes", "stress", "stressed", "positive"}
                ),
                sorted_labels[-1],
            )
            positive_value = st.selectbox(
                "Which label value means stress/positive?",
                sorted_labels,
                index=sorted_labels.index(preferred_positive),
            )
            actual = (frame[label_column].astype(str) == positive_value).astype(int)
            predicted = (frame["stress_probability"] >= 0.5).astype(int)
            evaluation_columns = st.columns(4)
            evaluation_columns[0].metric(
                "Accuracy",
                f"{accuracy_score(actual, predicted):.3f}",
            )
            evaluation_columns[1].metric(
                "Precision",
                f"{precision_score(actual, predicted, zero_division=0):.3f}",
            )
            evaluation_columns[2].metric(
                "Recall",
                f"{recall_score(actual, predicted, zero_division=0):.3f}",
            )
            evaluation_columns[3].metric(
                "F1",
                f"{f1_score(actual, predicted, zero_division=0):.3f}",
            )
        else:
            st.warning("The selected label column does not contain two distinct values.")

    st.markdown("#### Analyzed rows")
    display_columns = [text_column, "stress_probability", "signal_band"]
    for optional in [user_column, community_column, label_column]:
        if optional != none_option and optional not in display_columns:
            display_columns.insert(0, optional)
    st.dataframe(
        frame[display_columns].sort_values(
            "stress_probability",
            ascending=False,
        ).head(500),
        hide_index=True,
        width="stretch",
        height=430,
    )
    st.download_button(
        "Download analyzed CSV",
        frame.to_csv(index=False).encode("utf-8"),
        file_name=f"analyzed_{uploaded_file.name}",
        mime="text/csv",
    )


def render_responsible_outreach(data: dict[str, Any]) -> None:
    users = data["network_users"].copy()
    section_heading(
        "ETHICAL RESPONSE DESIGN",
        "Human-reviewed resource outreach",
        "A demonstration of how aggregate analytics could support consent-based wellbeing resources without identifying or automatically targeting people.",
    )

    st.error(
        "The anonymized ID is not a Reddit handle, email address, or Gmail account. "
        "This system intentionally cannot reverse it or discover personal contact details."
    )

    flow = [
        ("1", "Model signal", "A user profile enters a review queue."),
        ("2", "Human review", "A trained reviewer reads context and checks for model error."),
        ("3", "Governance", "A moderator or ethics-approved team selects an allowed channel."),
        ("4", "Consent", "Only opted-in or moderator-mediated communication is permitted."),
        ("5", "Resource message", "A non-diagnostic template is shared and logged."),
    ]
    flow_columns = st.columns(5)
    for column, (number, title, body) in zip(flow_columns, flow, strict=True):
        column.markdown(
            f"""
            <div class="protocol-card">
              <span>{number}</span>
              <h4>{title}</h4>
              <p>{body}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    candidates = users.sort_values(
        ["bridge_risk_index", "average_stress_probability"],
        ascending=False,
    ).head(250)
    selected_user = st.selectbox(
        "Select a profile for outreach simulation",
        candidates["user_id"].tolist(),
        key="outreach_user",
    )
    row = users.loc[users["user_id"] == selected_user].iloc[0]
    indicators = [
        value
        for value in str(row.get("dominant_indicators", "")).split("|")
        if value
    ]
    draft = build_outreach_draft(
        user_id=selected_user,
        indicators=indicators,
        community=str(row["primary_community"]),
    )

    left, right = st.columns([1, 1.2])
    with left:
        st.markdown("#### Review context")
        st.dataframe(
            pd.DataFrame(
                [
                    ["Anonymized ID", str(selected_user)],
                    ["Primary community", str(row["primary_community"]).title()],
                    ["Comments", str(int(row["comment_count"]))],
                    ["Average model signal", f'{float(row["average_stress_probability"]):.3f}'],
                    ["Dominant emotion", str(row.get("dominant_emotion", "neutral")).title()],
                    [
                        "Language indicators",
                        ", ".join(
                            value.replace("_", " ").title()
                            for value in indicators
                        )
                        or "None",
                    ],
                    ["Contact data stored", "No"],
                ],
                columns=["Field", "Value"],
            ),
            hide_index=True,
            width="stretch",
        )
        selected_channel = st.selectbox(
            "Permitted communication route",
            draft.permitted_channels,
        )
        st.caption(
            "An email route is valid only when the recipient directly supplied and consented "
            "to that address. It cannot be inferred from this dataset."
        )

    with right:
        st.markdown("#### Resource-message draft")
        st.text_input("Subject", value=draft.subject, disabled=True)
        st.text_area(
            "Body",
            value=draft.body,
            height=330,
            disabled=True,
        )

    st.markdown("#### Required human approval")
    checks = [
        st.checkbox(check, key=f"review_{index}")
        for index, check in enumerate(draft.review_checks)
    ]
    if all(checks):
        st.success(
            f"Draft is ready for institutional review through: {selected_channel}. "
            "This prototype does not transmit messages."
        )
        export_text = (
            f"Channel: {selected_channel}\nSubject: {draft.subject}\n\n{draft.body}"
        )
        st.download_button(
            "Download reviewed draft",
            export_text,
            file_name=f"{selected_user}_resource_draft.txt",
            mime="text/plain",
        )
    else:
        st.info("Complete every review condition before a draft can be exported.")

    analysis_method(
        "Responsible outreach protocol",
        "Profiles are queued by aggregate signals, but a trained person must verify context before any communication is considered. The generated text offers optional resources and avoids diagnostic claims.",
        "The internal user ID connects only to aggregate records. Contact requires a separately governed, consented platform or moderator channel.",
        "The workflow demonstrates how analytics could support resource distribution while preserving privacy and human oversight.",
        "No automated sending, email discovery, identity resolution, or crisis decision is implemented.",
    )


def case_metrics(payload: dict[str, Any], kind: str) -> None:
    if kind == "community":
        columns = st.columns(4)
        columns[0].metric("Community", str(payload["community"]).title())
        columns[1].metric("Comments", f'{int(payload["comment_count"]):,}')
        columns[2].metric("Users", f'{int(payload["user_count"]):,}')
        columns[3].metric(
            "Average probability",
            f'{float(payload["average_stress_probability"]):.3f}',
        )
    else:
        columns = st.columns(5)
        columns[0].metric("User", payload["user_id"])
        columns[1].metric("Comments", int(payload["comment_count"]))
        columns[2].metric("Communities", int(payload["community_count"]))
        columns[3].metric(
            "Average probability",
            f'{float(payload["average_stress_probability"]):.3f}',
        )
        columns[4].metric(
            "Bridge–Risk",
            f'{float(payload["bridge_risk_index"]):.3f}',
        )


def render_case_studies(data: dict[str, Any]) -> None:
    network = data["network"]
    comments = data["case_comments"].copy()
    section_heading(
        "QUALITATIVE VALIDATION",
        "Explainable case studies",
        "Three anonymized examples connect model output, textual evidence, community context, and graph position.",
    )
    st.warning(
        "These are anonymized research examples. Transfer probabilities are not diagnoses "
        "and should not be used for individual intervention."
    )
    selected = st.radio(
        "Case study",
        [
            "User example: repeated high model signals",
            "Community example: highest average signal",
            "Bridge example: strongest cross-community position",
        ],
        horizontal=True,
    )

    if selected == "User example: repeated high model signals":
        payload = network["at_risk_user"]
        case_metrics(payload, "user")
        subset = comments[comments["user_id"] == payload["user_id"]]
        st.markdown(
            "**Why surfaced:** consistently high stress probabilities across multiple comments, "
            "combined with negative sentiment."
        )
    elif selected == "Bridge example: strongest cross-community position":
        payload = network["top_bridge_user"]
        case_metrics(payload, "user")
        subset = comments[comments["user_id"] == payload["user_id"]]
        st.markdown(
            "**Why surfaced:** participation across four communities plus high betweenness "
            "and a non-trivial stress signal."
        )
    else:
        payload = network["highest_risk_community"]
        case_metrics(payload, "community")
        subset = comments[comments["subreddits"] == payload["community"]]
        st.markdown(
            "**Why surfaced:** highest average transferred stress probability among the six "
            "communities, with substantial user and bridge participation."
        )

    if subset.empty:
        st.info("No saved excerpts are available for this case.")
        return
    st.markdown("#### Supporting comment evidence")
    st.dataframe(
        subset[
            [
                "user_id",
                "subreddits",
                "comments",
                "stress_probability",
                "sentiment_score",
                "emotion",
                "indicators",
            ]
        ].sort_values("stress_probability", ascending=False).head(30),
        hide_index=True,
        width="stretch",
        height=500,
    )
    analysis_method(
        "Case-study selection",
        "The higher-signal profile requires at least three comments and ranks by average transferred probability. The community profile ranks community averages. The bridge profile ranks the Bridge–Risk Index.",
        "Each case joins anonymized user aggregates, community affiliation, graph metrics, and a limited set of retained comment excerpts.",
        "Case studies make the pipeline auditable by connecting a headline metric to the evidence that produced it.",
        "These examples are selected for demonstration and are not representative clinical cases.",
    )


def live_explanation(model, text: str) -> pd.DataFrame:
    vectorizer = model.named_steps["tfidf"]
    classifier = model.named_steps["classifier"]
    vector = vectorizer.transform([text])
    feature_names = vectorizer.get_feature_names_out()
    contributions = vector.multiply(classifier.coef_[0]).toarray()[0]
    nonzero = np.flatnonzero(contributions)
    rows = [
        {"term": feature_names[index], "contribution": contributions[index]}
        for index in nonzero
    ]
    return pd.DataFrame(rows).sort_values("contribution", ascending=False)


def render_live_lab(data: dict[str, Any]) -> None:
    model = load_model(data["model_path"])
    section_heading(
        "INTERACTIVE DEMONSTRATION",
        "Live text-signal analyzer",
        "Paste a comment to run the evaluated TF-IDF and Logistic Regression text model with term-level explanation.",
    )
    examples = {
        "Write my own": "",
        "Likely stress": (
            "I feel trapped and overwhelmed. I cannot sleep, everything keeps piling up, "
            "and I do not know how much longer I can handle this."
        ),
        "Likely non-stress": (
            "I finished the project today and I am looking forward to spending the weekend "
            "with friends."
        ),
        "Ambiguous": (
            "Work has been busy and I am tired, but I think the deadline will be manageable."
        ),
    }
    choice = st.selectbox("Example", list(examples))
    if choice != "Write my own" and st.session_state.get("research_example") != choice:
        st.session_state["research_comment"] = examples[choice]
        st.session_state["research_example"] = choice

    with st.form("research_live_form"):
        text = st.text_area(
            "Comment",
            key="research_comment",
            height=160,
            placeholder="Paste a comment to analyze...",
        )
        submitted = st.form_submit_button("Analyze", type="primary")
    if not submitted:
        return
    if len(text.strip()) < 10:
        st.warning("Please provide a longer comment for meaningful analysis.")
        return

    probability = float(model.predict_proba([text])[0, 1])
    band = "High signal" if probability >= 0.7 else "Elevated" if probability >= 0.5 else "Low signal"
    tokens = tokenize(text)
    lexical_score, indicators = score_indicators(text, tokens)
    sentiment = sentiment_score(tokens)
    emotion = dominant_emotion(tokens)
    explanation = live_explanation(model, text)

    columns = st.columns(5)
    columns[0].metric("Stress probability", f"{probability:.3f}")
    columns[1].metric("Interpretation band", band)
    columns[2].metric("Sentiment", f"{sentiment:.3f}")
    columns[3].metric("Emotion", emotion.title())
    columns[4].metric("Lexical signal", f"{lexical_score:.3f}")
    st.progress(probability)

    left, right = st.columns(2)
    with left:
        st.markdown("#### Terms pushing toward stress")
        positive = explanation[explanation["contribution"] > 0].head(12)
        if positive.empty:
            st.info("No strong stress-direction terms were active.")
        else:
            chart = (
                alt.Chart(positive)
                .mark_bar(color=COLORS["red"])
                .encode(
                    x=alt.X("contribution:Q", title="Model contribution"),
                    y=alt.Y("term:N", sort="-x", title=None),
                    tooltip=["term", alt.Tooltip("contribution:Q", format=".4f")],
                )
            )
            st.altair_chart(chart_style(chart, 300), width="stretch", theme=None)
            analysis_method(
                "Positive term contributions",
                "The submitted text is transformed using the fitted TF-IDF vocabulary. Each active feature value is multiplied by its Logistic Regression coefficient.",
                "Terms connect to the prediction through their exact position in the fitted feature vector.",
                "Positive contributions move the model toward the stress label.",
                "A strong term contribution is a model explanation, not evidence of a symptom or diagnosis.",
            )
    with right:
        st.markdown("#### Terms pushing away from stress")
        negative = explanation[explanation["contribution"] < 0].tail(12)
        if negative.empty:
            st.info("No strong non-stress terms were active.")
        else:
            chart = (
                alt.Chart(negative)
                .mark_bar(color=COLORS["cyan"])
                .encode(
                    x=alt.X("contribution:Q", title="Model contribution"),
                    y=alt.Y("term:N", sort="x", title=None),
                    tooltip=["term", alt.Tooltip("contribution:Q", format=".4f")],
                )
            )
            st.altair_chart(chart_style(chart, 300), width="stretch", theme=None)
            analysis_method(
                "Negative term contributions",
                "The same TF-IDF contribution calculation is used, but only features with negative products are displayed.",
                "Terms connect to the prediction through the fitted training vocabulary and classifier coefficients.",
                "Negative contributions move the model away from the stress label.",
                "The absence of stress-language features does not establish wellbeing.",
            )
    st.write(
        "**Indicator categories:** "
        + (
            ", ".join(item.replace("_", " ").title() for item in indicators)
            if indicators
            else "No lexical indicator category matched."
        )
    )
    st.warning(
        "This is a research classification output, not a mental-health diagnosis or crisis assessment."
    )


def render_data_methods(data: dict[str, Any], run_dir: Path) -> None:
    novelty = data["novelty"]
    benchmark = data["benchmark"]
    network = data["network"]
    section_heading(
        "REPRODUCIBILITY",
        "Data, methods, governance, and limitations",
        "The complete research provenance and the boundaries of each claim are documented here.",
    )

    left, right = st.columns(2)
    with left:
        st.markdown("#### Dataset provenance")
        st.markdown(
            f"""
            - **Dreaddit benchmark:** {benchmark["total_rows"]:,} labeled segments,
              ten subreddits, fixed train/test split. [Paper]({benchmark["source"]})
            - **Mental-health graph corpus:** {network["comment_count"]:,} comments,
              {network["user_count"]:,} users, six communities.
              [Source repository]({network["source"]})
            - Usernames are transformed into deterministic internal identifiers.
            - Raw toxicity data is no longer used as the project benchmark.
            """
        )
    with right:
        st.markdown("#### Analytical architecture")
        st.markdown(
            """
            1. Train classical text and hybrid stress models on Dreaddit.
            2. Compare precision, recall, F1, ROC AUC, and threshold behavior.
            3. Explain predictions through terms, social features, and error analysis.
            4. Transfer the text model to the network corpus for exploratory aggregation.
            5. Construct a weighted user–community affiliation network.
            6. Compute PageRank, HITS, approximate betweenness, overlap, and entropy.
            7. Rank cross-community actors using the Bridge–Risk Index.
            8. Produce user, community, and bridge case studies.
            """
        )

    st.markdown("#### Limitations that remain visible")
    for limitation in novelty["limitations"]:
        st.markdown(f"- {limitation}")

    st.markdown("#### Generated research artifacts")
    artifacts = sorted(
        path
        for path in run_dir.iterdir()
        if path.suffix in {".csv", ".json", ".joblib"}
    )
    columns = st.columns(3)
    for index, path in enumerate(artifacts):
        mime = (
            "text/csv"
            if path.suffix == ".csv"
            else "application/json"
            if path.suffix == ".json"
            else "application/octet-stream"
        )
        columns[index % 3].download_button(
            f"Download {path.name}",
            path.read_bytes(),
            file_name=path.name,
            mime=mime,
            width="stretch",
        )


def render_dataset_sources(data: dict[str, Any]) -> None:
    benchmark = data["benchmark"]
    network = data["network"]
    section_heading(
        "DATA PROVENANCE",
        "Dataset sources",
        "The exact research paper, public files, and network repository used to build the current dashboard.",
    )

    left, right = st.columns(2)
    with left:
        st.markdown(
            """
            <div class="source-card">
              <div class="source-type">LABELED MODEL BENCHMARK</div>
              <h3>Dreaddit</h3>
              <p>A Reddit dataset containing human-labeled stress and non-stress text
              segments, social features, and a predefined train/test split.</p>
              <ul>
                <li>2,838 training segments</li>
                <li>715 test segments</li>
                <li>10 subreddit categories</li>
                <li>Binary stress label</li>
              </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.link_button(
            "Open the Dreaddit research paper",
            "https://aclanthology.org/D19-6213/",
            width="stretch",
        )
        st.link_button(
            "Open the public dataset mirror used",
            "https://github.com/Charlotteaoxue/dreaddit-dataset",
            width="stretch",
        )
        st.caption(
            "The ACL Anthology paper is the authoritative research citation. "
            "The GitHub repository is the public file mirror used for this prototype."
        )
        st.markdown(
            """
            **Direct links**
            - Dreaddit paper: https://aclanthology.org/D19-6213/
            - Dreaddit files used: https://github.com/Charlotteaoxue/dreaddit-dataset
            """
        )

    with right:
        st.markdown(
            """
            <div class="source-card">
              <div class="source-type">NETWORK ANALYSIS CORPUS</div>
              <h3>Reddit Mental Health Disorder Graph</h3>
              <p>A public Reddit comment and user-affiliation corpus covering five
              mental-health communities plus a gaming control community.</p>
              <ul>
                <li>99,147 comments</li>
                <li>8,034 unique users before anonymized display</li>
                <li>6 communities</li>
                <li>User and comment affiliation data</li>
              </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.link_button(
            "Open the network dataset repository",
            "https://github.com/lewisc4/Mental-Health-Disorder-Classifier",
            width="stretch",
        )
        st.caption(
            "The dashboard creates a user–community affiliation network from this "
            "repository's comment, user, and subreddit records."
        )
        st.markdown(
            """
            **Direct link**
            - Network corpus used: https://github.com/lewisc4/Mental-Health-Disorder-Classifier
            """
        )

    st.markdown("### Which dataset is used for which claim?")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Claim or analysis": "Model accuracy, precision, recall, F1 and ROC AUC",
                    "Dataset": benchmark["dataset"],
                    "Reason": "It contains human stress labels and a held-out test split.",
                },
                {
                    "Claim or analysis": "Model words, feature differences and error analysis",
                    "Dataset": benchmark["dataset"],
                    "Reason": "These require labeled examples and fitted model features.",
                },
                {
                    "Claim or analysis": "Anonymized users and community participation",
                    "Dataset": network["dataset"],
                    "Reason": "It contains repeated usernames and subreddit membership.",
                },
                {
                    "Claim or analysis": "PageRank, HITS, betweenness and bridge users",
                    "Dataset": network["dataset"],
                    "Reason": "These require a graph constructed from user–community links.",
                },
                {
                    "Claim or analysis": "Community stress-language estimates",
                    "Dataset": network["dataset"],
                    "Reason": "The Dreaddit text model is transferred to these comments for exploratory aggregation.",
                },
            ]
        ),
        hide_index=True,
        width="stretch",
    )
    st.warning(
        "Only Dreaddit supports validated stress-classification metrics. "
        "The network corpus has no stress ground truth, so its stress-language values "
        "are exploratory model estimates."
    )


def sidebar(run_dir: Path, data: dict[str, Any]) -> tuple[str, Any]:
    st.sidebar.markdown("## MH Signal Atlas")
    st.sidebar.caption("Faculty demonstration console")
    page = st.sidebar.radio(
        "Presentation flow",
        [
            "Executive Summary",
            "Model Validation",
            "Explainability",
            "Network Analysis",
            "User Explorer",
            "Dataset Sources",
            "Upload CSV",
            "Case Studies",
            "Responsible Outreach",
            "Live Demonstration",
        ],
    )
    uploaded_file = st.sidebar.file_uploader(
        "Upload a CSV dataset",
        type=["csv"],
        help="Map the text, user, community, and optional binary-label columns on the Upload CSV page.",
    )
    return page, uploaded_file


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
          --ink: #102A43;
          --muted: #64748B;
          --line: #DCE4EF;
          --surface: #FFFFFF;
          --page: #F4F7FB;
        }
        .stApp {
          background:
            radial-gradient(circle at 90% 4%, rgba(32,93,167,.10), transparent 28rem),
            linear-gradient(180deg, #F8FAFC 0%, #F2F5F9 100%);
          color: var(--ink);
        }
        #MainMenu, footer, header { visibility: hidden; }
        .block-container { max-width: 1420px; padding-top: .9rem; padding-bottom: 4rem; }
        h1, h2, h3, h4, p, label, [data-testid="stMarkdownContainer"] { color: var(--ink); }
        .hero {
          border-radius: 22px;
          padding: 1.75rem 2rem;
          margin-bottom: 1.4rem;
          color: white;
          background:
            radial-gradient(circle at 90% 10%, rgba(94,234,212,.24), transparent 20rem),
            linear-gradient(125deg, rgba(9,30,50,.99), rgba(22,72,116,.97)),
            #102A43;
          box-shadow: 0 20px 48px rgba(15, 42, 67, .16);
        }
        .hero h1 { color: white; font-size: clamp(2rem, 3.2vw, 3.45rem); line-height: 1.03; letter-spacing: -.045em; margin: .4rem 0 .55rem; }
        .hero p { color: #C9E6F5; font-size: 1.06rem; margin: 0 0 .9rem; }
        .hero-kicker { color: #5EEAD4; font-size: .7rem; font-weight: 800; letter-spacing: .15em; }
        .hero-thesis { border-left: 4px solid #5EEAD4; background: rgba(255,255,255,.075); color: #F8FAFC; border-radius: 0 10px 10px 0; padding: .65rem .9rem; max-width: 1100px; }
        .section-heading {
          margin: .8rem 0 1.35rem;
          padding-bottom: 1rem;
          border-bottom: 1px solid var(--line);
        }
        .section-heading h2 { font-size: 2rem; margin: .18rem 0 .35rem; letter-spacing: -.035em; }
        .section-heading p { color: var(--muted); max-width: 950px; margin: 0; }
        .section-kicker { color: #0F766E; font-size: .7rem; font-weight: 900; letter-spacing: .14em; }
        .metric-card {
          min-height: 135px;
          background: white;
          border: 1px solid var(--line);
          border-top: 5px solid;
          border-radius: 17px;
          padding: 1rem;
          box-shadow: 0 10px 28px rgba(16,42,67,.07);
        }
        .metric-label { color: var(--muted); font-size: .72rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; }
        .metric-value { color: var(--ink); font-size: 2rem; font-weight: 850; line-height: 1.05; margin: .5rem 0; }
        .metric-note { color: var(--muted); font-size: .78rem; line-height: 1.25; }
        .contribution-card, .flow-card {
          height: 100%;
          min-height: 190px;
          background: white;
          border: 1px solid var(--line);
          border-radius: 18px;
          padding: 1.15rem;
          box-shadow: 0 8px 24px rgba(16,42,67,.055);
        }
        .contribution-card h3, .flow-card h4 { margin: .4rem 0; color: var(--ink); }
        .contribution-card p, .flow-card p { color: var(--muted); font-size: .9rem; }
        .contribution-index { font-size: .68rem; font-weight: 900; letter-spacing: .12em; }
        .flow-card { min-height: 145px; }
        .flow-card > span { display: inline-block; color: white; font-weight: 800; padding: .28rem .5rem; border-radius: 8px; }
        .model-score-board {
          display: grid;
          gap: .85rem;
          margin-bottom: 1rem;
        }
        .model-row {
          background: #FFFFFF;
          border: 1px solid var(--line);
          border-radius: 16px;
          padding: 1rem;
          box-shadow: 0 8px 22px rgba(16,42,67,.055);
        }
        .model-name {
          display: flex;
          align-items: center;
          gap: .65rem;
          margin-bottom: .8rem;
        }
        .model-name > span:first-child {
          display: inline-flex;
          width: 28px;
          height: 28px;
          align-items: center;
          justify-content: center;
          border-radius: 999px;
          background: #E0F2FE;
          color: #075985;
          font-weight: 900;
          font-size: .82rem;
        }
        .model-name strong { color: var(--ink); font-size: 1rem; }
        .best-model-badge {
          background: #DCFCE7;
          color: #166534;
          border: 1px solid #BBF7D0;
          border-radius: 999px;
          padding: .12rem .5rem;
          font-size: .72rem;
          font-weight: 900;
          text-transform: uppercase;
          letter-spacing: .06em;
        }
        .model-metrics {
          display: grid;
          grid-template-columns: repeat(4, minmax(0, 1fr));
          gap: .75rem;
        }
        .model-metric-top {
          display: flex;
          justify-content: space-between;
          gap: .6rem;
          color: var(--ink);
          font-size: .78rem;
          margin-bottom: .35rem;
        }
        .model-metric-top span { color: var(--muted); font-weight: 800; }
        .model-metric-top strong { color: var(--ink); }
        .model-track {
          height: 9px;
          background: #EAF0F7;
          border-radius: 999px;
          overflow: hidden;
        }
        .model-track span {
          display: block;
          height: 100%;
          border-radius: 999px;
        }
        .protocol-card {
          min-height: 170px;
          padding: 1rem;
          background: #FFFFFF;
          border: 1px solid var(--line);
          border-radius: 16px;
          box-shadow: 0 7px 20px rgba(16,42,67,.05);
        }
        .protocol-card > span {
          display: inline-flex;
          width: 28px;
          height: 28px;
          align-items: center;
          justify-content: center;
          border-radius: 50%;
          background: #0F766E;
          color: white;
          font-weight: 800;
        }
        .protocol-card h4 { margin: .7rem 0 .35rem; }
        .protocol-card p { color: var(--muted); font-size: .86rem; }
        .source-card {
          min-height: 285px;
          background: #FFFFFF;
          border: 1px solid var(--line);
          border-radius: 18px;
          padding: 1.3rem;
          box-shadow: 0 8px 24px rgba(16,42,67,.055);
          margin-bottom: .75rem;
        }
        .source-card h3 { font-size: 1.45rem; margin: .4rem 0 .65rem; }
        .source-card p, .source-card li { color: var(--muted); }
        .source-type { color: #0F766E; font-size: .7rem; font-weight: 900; letter-spacing: .13em; }
        [data-testid="stMetric"] { background: white; border: 1px solid var(--line); border-radius: 15px; padding: .8rem 1rem; box-shadow: 0 6px 18px rgba(16,42,67,.05); }
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color: var(--ink); }
        [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 14px; overflow: hidden; }
        [data-testid="stAlert"] p { color: var(--ink); }
        [data-testid="stExpander"] {
          background: rgba(255,255,255,.72);
          border: 1px solid var(--line);
          border-radius: 12px;
          margin-top: .45rem;
        }
        [data-testid="stSidebar"] {
          background:
            radial-gradient(circle at 20% 5%, rgba(94,234,212,.14), transparent 14rem),
            #0A2033;
          border-right: 1px solid rgba(255,255,255,.08);
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
          color: #E6F0F7 !important;
        }
        [data-testid="stSidebar"] [data-testid="stMetric"] {
          background: rgba(255,255,255,.065);
          border-color: rgba(255,255,255,.1);
          box-shadow: none;
        }
        [data-testid="stSidebar"] [data-testid="stMetricLabel"],
        [data-testid="stSidebar"] [data-testid="stMetricValue"] {
          color: #F8FAFC;
        }
        @media (max-width: 900px) {
          .hero { padding: 1.5rem; }
          .metric-card { min-height: auto; }
          .model-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    args = parse_args()
    st.set_page_config(
        page_title="Mental Health Risk & Social Context Observatory",
        page_icon="◉",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_styles()
    run_dir = resolve_path(args.run_dir)
    summary_path = run_dir / "research_summary.json"
    if not summary_path.exists():
        st.error("The research bundle has not been generated.")
        st.code(
            "PYTHONPATH=src python -m mental_health_mining.research_pipeline "
            "--dreaddit-train data/external/dreaddit-train.csv "
            "--dreaddit-test data/external/dreaddit-test.csv "
            "--network-csv data/external/reddit_mental_health_graph/data/dataset/network.csv "
            "--output outputs/research_demo"
        )
        st.stop()

    data = load_bundle(str(run_dir))
    page, uploaded_file = sidebar(run_dir, data)
    render_header(data["novelty"])
    if page == "Executive Summary":
        render_research_story(data)
    elif page == "Model Validation":
        render_benchmark(data)
    elif page == "Explainability":
        render_explainability(data)
    elif page == "Network Analysis":
        render_network(data)
    elif page == "User Explorer":
        render_user_explorer(data)
    elif page == "Dataset Sources":
        render_dataset_sources(data)
    elif page == "Upload CSV":
        render_csv_upload(data, uploaded_file)
    elif page == "Case Studies":
        render_case_studies(data)
    elif page == "Responsible Outreach":
        render_responsible_outreach(data)
    else:
        render_live_lab(data)


if __name__ == "__main__":
    main()

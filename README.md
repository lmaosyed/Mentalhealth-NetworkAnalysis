# Mental Health Risk & Social Context Observatory

This repository implements the proposal described in `webminrev2ppt.pptx`: an
offline, reproducible research prototype that combines validated stress detection,
explainability, user/community analytics, and social network analysis.

## Fresh-clone demo

Python 3.12 is recommended. This small synthetic example runs without external datasets or API keys:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[app,ml,dev]"
python -m mental_health_mining.pipeline --input data/sample_reddit_posts.csv --output outputs/demo
python -m pytest -q
```

Inspect `outputs/demo/run_summary.json` and the generated tables. The full research dashboard below requires separately prepared research artifacts and authorized datasets; those are not bundled. Previously reported benchmark numbers describe earlier experiments and are not claims about the synthetic demo. See [verification notes](docs/VERIFICATION.md).

## Research Novelty

The project does not stop at assigning a text label. It explains:

- **Who** shows stronger stress-related language.
- **Why** the model produced that estimate.
- **Where** that user sits across mental-health communities.
- **Which communities** show stronger aggregate signals.
- **Which bridge users** connect otherwise separate contexts.

The project-specific **Bridge–Risk Index** combines exploratory stress probability,
betweenness, community span, and participation entropy. It is a research ranking,
not a clinical score.

## Ethics Note

This prototype is for academic analysis and faculty demonstration only. It is not a diagnostic tool, should not identify real people, and should not be used for intervention decisions without human review, consent, and a stronger ethics process.

## Aligned Datasets

- **Dreaddit:** 3,553 human-labeled stress segments with a fixed train/test split
  and social-context features.
- **Reddit Mental Health Disorder Graph:** 99,147 comments from 8,034 users across
  anxiety, depression, ADHD, OCD, eating-disorder, and gaming communities.

The toxicity CSV is no longer used as the project benchmark because its labels and
missing user/network fields do not match the research question.

## Build the Research Bundle

The downloaded public files are expected at:

```bash
data/external/dreaddit-train.csv
data/external/dreaddit-test.csv
data/external/reddit_mental_health_graph/data/dataset/network.csv
```

Build all model, explainability, network, and case-study artifacts:

```bash
PYTHONPATH=src python -m mental_health_mining.research_pipeline \
  --dreaddit-train data/external/dreaddit-train.csv \
  --dreaddit-test data/external/dreaddit-test.csv \
  --network-csv data/external/reddit_mental_health_graph/data/dataset/network.csv \
  --output outputs/research_demo
```

Run tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

## Interactive Frontend

Install the dashboard dependencies:

```bash
python -m pip install -e ".[app]"
```

Launch the research dashboard:

```bash
PYTHONPATH=src streamlit run app/streamlit_dashboard.py -- \
  --run-dir outputs/research_demo
```

The frontend includes:

- Research-story and novelty summary.
- Five-model benchmark comparison with held-out metrics.
- Class balance, confusion matrix, threshold analysis, and subreddit performance.
- Model-term explanations and social-feature differences.
- False-positive and false-negative analysis.
- Community risk, cross-community overlap, PageRank, HITS, and betweenness.
- Bridge–Risk Index rankings and affiliation-network visualization.
- At-risk user, high-risk community, and bridge-user case studies.
- Live stress analysis with token-level model contributions.
- Faculty-oriented navigation and a methodology panel beneath every graph.
- An anonymized user explorer showing how user-level metrics are derived.
- A consent-based outreach simulation with no identity or email discovery.
- A flexible CSV upload page with column mapping, scoring, optional evaluation,
  user aggregation, community comparison, and analyzed-file export.

The complete presentation and visual specification is documented in
`docs/faculty_frontend_spec.md`.

A complete spoken explanation for the faculty demonstration is available in
`docs/viva_guide.md`.

## Optional API

FastAPI:

```bash
uvicorn mental_health_mining.api:app --reload
```

## Input Schema

CSV snapshots should include these columns:

| Column | Description |
| --- | --- |
| `post_id` | Stable post or comment identifier |
| `author` | Raw username to anonymize |
| `parent_author` | User being replied to, blank for root posts |
| `subreddit` | Community/source label |
| `created_utc` | Timestamp string |
| `text` | Raw post text |
| `label` | Optional evaluation label such as `low`, `moderate`, or `high` |

## Implementation Notes

The benchmark compares majority, Naive Bayes, Logistic Regression, Linear SVM,
and hybrid text-plus-social-context models. The current best model reaches about
0.772 F1 on the fixed Dreaddit test split.

The network layer is a weighted **user–community affiliation graph**, not a reply
graph. It computes PageRank, HITS, approximate betweenness, participation entropy,
community overlap, and the Bridge–Risk Index.

Stress probabilities on the graph corpus are exploratory transfer estimates. They
are deliberately separated from Dreaddit's validated held-out evaluation.

## Next Milestones

- Add SQLite/PostgreSQL persistence with SQLAlchemy models.
- Add a transformer comparison on the same Dreaddit split.
- Add SMHD or RSDD after completing their controlled-access requirements.
- Add temporal user trajectories when timestamp-complete data is available.
- Add FastAPI endpoints for run history and artifact retrieval.

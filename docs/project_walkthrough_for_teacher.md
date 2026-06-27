# Project Walkthrough for Teacher

## 1. Short Introduction

This project is a research prototype for **mental-health signal detection using web mining and social network analysis**.

The key idea is:

1. Use a **validated text classification benchmark** to detect stress-related language.
2. Explain **why** the model predicted stress.
3. Extend the analysis from individual text to **users, communities, and bridge users**.
4. Keep the entire workflow **privacy-aware, reproducible, and non-diagnostic**.

The frontend is a **Streamlit faculty demo dashboard**, and the backend is a **Python research pipeline** that generates the CSV/JSON artifacts used by the dashboard.

## 2. High-Level Architecture

There are two main layers in the implementation.

### Frontend layer

File: `app/streamlit_dashboard.py`

This file:

- Loads precomputed results from `outputs/research_demo`
- Shows them in a faculty-friendly dashboard
- Organizes the demo into 9 pages through the sidebar
- Adds charts, metric cards, tables, and methodology panels
- Supports one live analysis page and one CSV upload page

### Backend layer

Main file: `src/mental_health_mining/research_pipeline.py`

This file:

- Trains and evaluates multiple models on the Dreaddit dataset
- Saves benchmark artifacts such as model comparison and threshold analysis
- Transfers the selected text model to a larger Reddit mental-health corpus
- Builds a **user-community affiliation network**
- Computes network metrics like PageRank, HITS, betweenness, entropy, and the Bridge-Risk Index
- Saves all outputs as CSV/JSON files for the frontend

Supporting modules:

- `src/mental_health_mining/preprocessing.py`: cleaning and anonymization
- `src/mental_health_mining/content.py`: tokenization, sentiment, emotion, lexical indicators
- `src/mental_health_mining/outreach.py`: safe outreach message drafting
- `src/mental_health_mining/api.py`: optional FastAPI wrapper
- `src/mental_health_mining/pipeline.py`: smaller legacy pipeline for generic CSV runs

## 3. What Happens End-to-End

You can explain the full system in this order:

1. Input benchmark data is read from **Dreaddit**.
2. Multiple classical ML models are trained and compared.
3. The best evidence is summarized into benchmark files.
4. The text model is then applied to a separate Reddit mental-health graph dataset.
5. Usernames are anonymized using **salted SHA-256 hashing**.
6. Comments are grouped by user and community.
7. A **user-community affiliation graph** is built.
8. Network metrics are computed.
9. All results are saved in `outputs/research_demo`.
10. The Streamlit dashboard loads those saved files and displays them page by page.

## 4. Current Results from Your Demo Bundle

These are the actual outputs currently stored in `outputs/research_demo`.

- Best benchmark model: **Hybrid text + social context**
- Best F1 score: **0.7717**
- Dreaddit train rows: **2,838**
- Dreaddit test rows: **715**
- Network comments analyzed: **99,147**
- Anonymized users: **8,034**
- Communities: **6**
- Cross-community users: **3,787**

These numbers help make your explanation sound concrete and implementation-based.

## 5. Page-by-Page Explanation

## Page 1: Executive Summary

Function: `render_research_story()`

Purpose:
This page gives the teacher a fast overview of the entire project.

What it shows:

- Research objective
- Main contributions
- Dataset scale
- Best benchmark result
- End-to-end analytical flow
- Demonstration outcomes

How it is implemented:

- It reads from:
  - `novelty_summary.json`
  - `benchmark_summary.json`
  - `network_summary.json`
- It creates metric cards for:
  - held-out F1
  - dataset size
  - network comment count
  - anonymized users
  - cross-community users
- It also shows four contribution cards and a four-step analytical flow

How to explain it:

"This page is the research overview. I use it to explain the problem, what is novel in my project, how large the datasets are, and what the final validated performance is before going into technical pages."

## Page 2: Model Validation

Function: `render_benchmark()`

Purpose:
This page proves that the model is not just an idea; it is actually evaluated on labeled data.

What it shows:

- Five-model comparison
- Class balance in train and test
- Community-level performance by subreddit
- Confusion matrix
- Social engagement context around labeled posts

How it is implemented:

- It reads:
  - `model_comparison.csv`
  - `class_balance.csv`
  - `subreddit_performance.csv`
  - `dreaddit_predictions.csv`
- The backend function `fit_benchmark_models()` trains:
  - Majority baseline
  - TF-IDF + Naive Bayes
  - TF-IDF + Logistic Regression
  - TF-IDF + Linear SVM
  - Hybrid text + social context
- The hybrid model uses a `ColumnTransformer`:
  - TF-IDF on text
  - `StandardScaler` on social features

Important implementation detail:

The social features are:

- `social_karma`
- `social_upvote_ratio`
- `social_num_comments`
- `sentiment`
- `syntax_ari`
- `syntax_fk_grade`

How to explain it:

"This page validates the machine learning part. Instead of using one model blindly, I compare five models on the fixed Dreaddit train/test split. The best model is the hybrid model, which combines text with social-context features and achieved an F1 of 0.7717."

## Page 3: Explainability

Function: `render_explainability()`

Purpose:
This page answers the question: **why did the model predict stress?**

What it shows:

- Strongest positive and negative terms from Logistic Regression
- Feature differences between stressed and non-stressed groups
- Threshold trade-off
- Error analysis

How it is implemented:

- It reads:
  - `top_model_terms.csv`
  - `feature_lift.csv`
  - `threshold_analysis.csv`
  - `dreaddit_predictions.csv`
- `top_logistic_terms()` extracts the strongest coefficients from the logistic model
- `feature_lift()` computes standardized differences between stressed and non-stressed records
- `threshold_analysis()` recalculates precision, recall, and F1 across multiple thresholds
- Error types are labeled as:
  - `false_positive`
  - `false_negative`
  - `correct`

How to explain it:

"This page makes the model interpretable. I do not just show a prediction score. I show which words are pushing the prediction toward stress, how the features differ between classes, and where the model fails through false positives and false negatives."

## Page 4: Network Analysis

Function: `render_network()`

Purpose:
This is the social network analysis part of the project.

What it shows:

- Number of comments, users, communities, and affiliation edges
- Community-level stress signal comparison
- Cross-community overlap heatmap
- Bridge-Risk Index table
- Top bridge-user affiliation graph

How it is implemented:

- The backend `analyze_network()` loads the Reddit mental-health graph CSV
- It normalizes comment text and anonymizes usernames
- It predicts stress probability for each comment using the trained text model
- It groups comments by `(user_id, subreddit)` into affiliations
- Then it builds a NetworkX graph where:
  - one node type is `user::<id>`
  - another node type is `community::<subreddit>`
- An edge exists if a user posted in that community
- Edge weight = number of comments

Network metrics used:

- PageRank
- HITS hubs and authorities
- Betweenness centrality
- Community entropy
- Community span

Bridge-Risk Index formula:

`average_stress_probability * (0.55 * normalized_betweenness + 0.25 * community_span + 0.20 * community_entropy)`

Current implementation result:

- Highest-risk community in your run: **anxiety**
- Top bridge user: `user_414de5731f`

How to explain it:

"This page extends the project from text mining into network mining. I build a user-community affiliation graph, then compute centrality and cross-community behavior. That lets me identify not just high-signal users, but also bridge users who connect multiple communities."

## Page 5: User Explorer

Function: `render_user_explorer()`

Purpose:
This page explains how one anonymized user profile is derived from many comments.

What it shows:

- Filter by primary community
- Rank users by Bridge-Risk, stress probability, betweenness, or PageRank
- Detailed user metrics
- Derived user profile chart
- Community affiliation table
- Saved qualitative evidence if available

How it is implemented:

- It reads:
  - `network_users.csv`
  - `network_affiliations.csv`
  - `case_study_comments.csv`
- Users are selected from the precomputed table and displayed with:
  - comment count
  - community count
  - average stress probability
  - high-stress comment rate
  - betweenness
  - Bridge-Risk Index

Important privacy detail:

User IDs are generated by `anonymize_user()` in `preprocessing.py`, which creates a deterministic salted SHA-256 hash prefix like `user_xxxxxxxxxx`.

How to explain it:

"This page shows how the project moves from comment-level predictions to user-level analytics. Multiple comments from the same anonymized user are grouped, then I aggregate their stress probability, emotion, indicator categories, and community participation."

## Page 6: Upload CSV

Function: `render_csv_upload()`

Purpose:
This page lets a teacher or evaluator test the trained model on a new CSV file.

What it shows:

- Column mapping for text, user, community, and optional label
- Probability distribution
- Signal-band counts
- Community comparison
- User summaries
- Optional evaluation metrics
- Download analyzed CSV

How it is implemented:

- File is uploaded from the sidebar
- `read_uploaded_csv()` reads it in memory
- The user maps columns through Streamlit select boxes
- The trained model from `stress_text_model.joblib` is loaded with `joblib`
- Each row gets:
  - `stress_probability`
  - `signal_band` as low/elevated/high
- If a label column exists, it computes:
  - accuracy
  - precision
  - recall
  - F1

Important design choice:

This page **does not fabricate network edges**. It only aggregates users or communities when those columns are actually provided.

How to explain it:

"This page makes the project reusable. I can upload a new CSV, map the columns, run the trained text model on it, inspect the probability distribution, compare communities, and even evaluate the predictions if true labels are present."

## Page 7: Case Studies

Function: `render_case_studies()`

Purpose:
This page turns the analytics into explainable qualitative examples.

What it shows:

- Higher-signal profile
- Community profile
- Bridge profile
- Supporting anonymized comments

How it is implemented:

- It uses:
  - `network_summary.json`
  - `case_study_comments.csv`
- The three cases come from:
  - `at_risk_user`
  - `top_bridge_user`
  - `highest_risk_community`
- Supporting comments are shown with:
  - stress probability
  - sentiment
  - emotion
  - indicator categories

How to explain it:

"This page helps make the outputs auditable. Instead of only showing abstract metrics, I connect the metric to a concrete anonymized case so the teacher can see why a profile or community was surfaced."

## Page 8: Responsible Outreach

Function: `render_responsible_outreach()`

Purpose:
This page shows the ethical boundary of the project.

What it shows:

- Human-review workflow
- Safe communication channels
- Resource-message draft
- Required review checklist
- Downloadable reviewed draft

How it is implemented:

- It uses `build_outreach_draft()` from `outreach.py`
- That function returns:
  - subject
  - body
  - permitted channels
  - review checklist
- The UI explicitly blocks identity resolution and automatic messaging

Very important implementation message:

The system **cannot reverse the anonymized ID** into a Reddit username or email. It is intentionally designed that way.

How to explain it:

"This page is here to show that the system is not built for surveillance or automatic intervention. Even if analytics surface a profile, a human must review it, consent is required, and the system never discovers personal contact information by itself."

## Page 9: Live Demonstration

Function: `render_live_lab()`

Purpose:
This is the interactive demo page.

What it shows:

- User-entered comment
- Stress probability
- Interpretation band
- Sentiment
- Dominant emotion
- Lexical signal
- Positive and negative term contributions

How it is implemented:

- The trained model is loaded from `stress_text_model.joblib`
- User text is scored live
- `live_explanation()` extracts active TF-IDF features and multiplies them by logistic coefficients
- `tokenize()`, `score_indicators()`, `sentiment_score()`, and `dominant_emotion()` generate extra explanation signals

How to explain it:

"This page is the live prototype. I can paste any comment and the system immediately returns a stress probability, sentiment, emotion, indicator categories, and the exact terms that pushed the classifier toward or away from stress."

## 6. Backend Implementation in Simple Words

If your teacher asks "What is the backend actually doing?", explain it like this.

### Step 1: Preprocessing

File: `src/mental_health_mining/preprocessing.py`

It:

- removes URLs
- normalizes whitespace
- filters deleted or unusable text
- anonymizes usernames with salted SHA-256

### Step 2: Benchmark modeling

File: `src/mental_health_mining/research_pipeline.py`

It:

- reads Dreaddit train and test CSV files
- trains five models
- evaluates them with accuracy, precision, recall, F1, and ROC AUC
- saves benchmark artifacts for the dashboard

### Step 3: Explainability outputs

Still in `research_pipeline.py`, it also:

- extracts top Logistic Regression terms
- computes threshold trade-offs
- computes feature differences
- saves prediction-level errors

### Step 4: Network analysis

Also in `research_pipeline.py`, it:

- scores the large network corpus with the trained text model
- groups users by community
- builds the user-community graph
- computes overlap and bridge behavior

### Step 5: Dashboard loading

File: `app/streamlit_dashboard.py`

It:

- loads all CSV and JSON artifacts using `load_bundle()`
- lets the user move through pages via a sidebar
- creates Altair charts and Streamlit tables
- documents methodology below graphs using `analysis_method()`

## 7. Why This Project Is Technically Strong

These are good points to mention to your teacher.

- It separates **validated model evaluation** from **exploratory network analysis**
- It does not claim diagnosis
- It uses **reproducible offline artifacts**
- It includes **explainability**
- It includes **privacy-preserving anonymization**
- It includes **ethical boundary design**
- It supports **custom CSV upload and live demo**

## 8. Simple Viva Script

You can say this almost directly:

"My project is a research dashboard that combines web mining, machine learning, and social network analysis for mental-health signal detection. First, I validate the stress-detection model using the Dreaddit benchmark. Then I use the trained model to score a larger Reddit mental-health community dataset. After that, I aggregate comment-level results into anonymized user profiles and build a user-community affiliation network. This allows me to analyze not only what the text says, but also which users bridge multiple communities and which communities show stronger aggregate signals. The frontend is implemented in Streamlit, while the backend is a Python research pipeline that generates CSV and JSON artifacts for every dashboard page."

## 9. Common Teacher Questions and Good Answers

### Why did you use Dreaddit?

Because it provides a fixed train/test split with human-labeled stress data, which makes model evaluation more reliable.

### Why did you not evaluate the network dataset the same way?

Because the network dataset does not contain stress ground-truth labels. So I use it only for exploratory transfer analysis, not for validated accuracy claims.

### Why is the Bridge-Risk Index useful?

Because it combines text-based stress signal with graph structure, so I can identify users who are not only high-signal but also structurally important across communities.

### Why anonymize users?

To preserve privacy and ensure the system supports research analysis rather than identity resolution.

### Why is this not a diagnostic tool?

Because the model predicts stress-related language patterns from text. That is not equivalent to a clinical diagnosis or crisis assessment.

## 10. Technical Note

The project declares Python `>=3.11` in `pyproject.toml`.

In the current shell, `python3 --version` is `3.9.6`, so the included unit tests do not fully run here because the code uses `zip(..., strict=True)`, which requires a newer Python version.

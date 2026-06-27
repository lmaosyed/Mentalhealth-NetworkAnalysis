# Viva Guide: Mental Health Signal and Network Analysis

## 1. Project in One Sentence

This project detects stress-related language in Reddit text, explains why the model
made its prediction, and then studies how anonymized users participate across
different mental-health communities.

The system is an academic language- and network-analysis prototype. It is not a
clinical diagnosis system.

## 2. Where the Dashboard Numbers Come From

The current prototype does not use a live database.

The research pipeline processes the downloaded datasets and creates CSV and JSON
files inside `outputs/research_demo`. The Streamlit frontend reads those generated
analysis files.

- `model_comparison.csv` contains model scores.
- `dreaddit_predictions.csv` contains held-out predictions.
- `network_users.csv` contains anonymized user summaries.
- `network_communities.csv` contains community summaries.
- `network_affiliations.csv` contains user-to-community connections.
- `community_overlap.csv` contains shared-user counts.
- `research_summary.json` contains the headline dashboard numbers.

## 3. Dataset Sources

### Dreaddit

- Paper: https://aclanthology.org/D19-6213/
- Public file mirror used: https://github.com/Charlotteaoxue/dreaddit-dataset
- 2,838 training segments
- 715 held-out test segments
- 3,553 total labeled segments
- Ten subreddit categories
- Human-provided binary stress labels

Dreaddit is used for model training, model comparison, F1, precision, recall,
ROC AUC, explainability, and error analysis.

### Reddit Mental Health Disorder Graph

- Repository: https://github.com/lewisc4/Mental-Health-Disorder-Classifier
- 99,147 comments
- 8,034 users
- Six communities: anxiety, depression, ADHD, OCD, eating disorders, and gaming

This dataset is used for anonymized user profiles, community analysis, PageRank,
HITS, betweenness, shared-community analysis, and bridge-user analysis.

It has no stress ground-truth labels. Therefore, stress-language values on this
dataset are exploratory model estimates, not validated accuracy claims.

## 4. Home Page Metrics

### Held-out F1: 0.772

This is the F1 score of the best model on 715 examples that were not used to train
the model. F1 balances precision and recall.

### Labeled benchmark: 3,553

This is the total number of Dreaddit text segments: 2,838 training plus 715 test.

### Network comments: 99,147

This is the number of Reddit comments in the separate network-analysis corpus.

### Anonymized users: 8,034

The network dataset originally contains usernames. Each username is converted into
a salted SHA-256 identifier such as `user_414de5731f`. Repeated comments by the same
original username receive the same internal ID.

### Cross-community users: 3,787

These are users who posted in more than one of the six communities. They are useful
for studying community overlap and bridge positions.

## 5. Research Contributions

These are the project's technical contributions. They are informed by previous
research, but they are not copied literature-review conclusions.

### Separate analytical tasks

Stress classification, sentiment, emotion, and lexical indicator categories are
kept separate. Negative sentiment is not automatically treated as stress.

### Two-dataset architecture

Dreaddit is used for valid prediction evaluation. The larger Reddit corpus is used
for user and network analysis. One unsuitable dataset is not forced to perform both
tasks.

### Bridge–Risk Index

The project combines exploratory stress-language probability with network position:

`Bridge–Risk = Average Signal × (0.55 × Normalized Betweenness + 0.25 × Community Span + 0.20 × Participation Entropy)`

This ranks users who have both a meaningful text signal and a cross-community
position. It is a project-specific research index, not a diagnosis.

### Auditable case studies

The dashboard can trace a result from an aggregate score back to anonymized comments,
community participation, and graph measurements.

## 6. End-to-End Pipeline

1. Train models on Dreaddit's training split.
2. Evaluate them on the untouched Dreaddit test split.
3. Explain the text model using coefficients and feature differences.
4. Apply the evaluated text model to comments in the network corpus.
5. Convert usernames into consistent anonymized IDs.
6. Group each user's comments and calculate average signals.
7. Connect every user to every community in which they posted.
8. Calculate PageRank, HITS, betweenness, entropy, and overlap.
9. Compare communities and identify bridge users.
10. Present anonymized case studies and a human-reviewed resource workflow.

## 7. Model Validation Page

### Model Comparison

Each row represents a different model. The measured values are:

- **Accuracy:** percentage of all predictions that were correct.
- **Precision:** among posts predicted as stress, how many were actually stress.
- **Recall:** among actual stress posts, how many the model detected.
- **F1:** balance between precision and recall.
- **ROC AUC:** how well the model ranks stress above non-stress across thresholds.

Results:

| Model | Precision | Recall | F1 | ROC AUC |
| --- | ---: | ---: | ---: | ---: |
| Hybrid text + social context | 0.748 | 0.797 | 0.772 | 0.826 |
| TF-IDF + Naive Bayes | 0.637 | 0.900 | 0.746 | 0.814 |
| TF-IDF + Logistic Regression | 0.703 | 0.762 | 0.731 | 0.807 |
| TF-IDF + Linear SVM | 0.703 | 0.756 | 0.729 | 0.794 |
| Majority baseline | 0.516 | 1.000 | 0.681 | 0.500 |

The hybrid model performs best because it combines the text representation with
social-context features such as karma, upvote ratio, number of comments, sentiment,
and readability.

The majority baseline predicts every example as stress. This gives recall 1.0 but
poor precision and ROC AUC 0.5. It demonstrates why recall alone is misleading.

### Benchmark Composition

The train and test charts show counts of stress and non-stress labels. Both sets are
reasonably balanced, so the model is not evaluated on a dataset dominated by one
class.

### Community-Level Model Behavior

This is not a separate community model. It is the same Logistic Regression text model
evaluated separately inside every Dreaddit subreddit.

- Each dot is a subreddit.
- X-axis: actual fraction of stress labels in that subreddit.
- Y-axis: F1 score within that subreddit.
- Dot size: number of test examples.
- Dot color: average sentiment.

Examples:

- PTSD: F1 0.810 on 127 examples.
- Anxiety: F1 0.802 on 147 examples.
- Domestic violence: F1 0.774 on 72 examples.
- Relationships: F1 0.609 on 142 examples.

This shows that model performance changes across community contexts.

### Confusion Matrix

| | Predicted non-stress | Predicted stress |
| --- | ---: | ---: |
| Actual non-stress | 227 | 119 |
| Actual stress | 88 | 281 |

- 227 true negatives
- 281 true positives
- 119 false positives
- 88 false negatives

### Social Response Plot

Each dot is one Dreaddit test post.

- X-axis: predicted stress probability
- Y-axis: number of comments/replies
- Color: actual human label

The plot checks whether engagement varies with model score. Engagement is contextual
information and is not treated as proof of stress.

## 8. Explainability Page

### Strongest Text Terms

The text is converted to TF-IDF features. Logistic Regression learns a coefficient
for each word or phrase.

- Positive coefficients move the prediction toward stress.
- Negative coefficients move it toward non-stress.
- Larger absolute values have more model influence.

Strong stress-direction terms include `feel`, `anxiety`, `don't know`, `scared`,
`hate`, `anxious`, `afraid`, and `worried`.

Non-stress-direction terms include `thank`, `great`, `survey`, `helped`, `good`,
`support`, and `amazing`.

These are model associations, not medical symptoms.

### Feature Differences

The chart compares average feature values between human-labeled stress and non-stress
examples. The difference is divided by the feature's standard deviation so features
on different scales can be compared.

Largest positive differences:

- Negative emotion: +0.791
- First-person singular language: +0.776
- Anxiety language: +0.543
- Sadness language: +0.405

Largest negative differences:

- Sentiment: -0.616
- Social language: -0.491
- First-person plural language: -0.280

Positive values mean the feature is higher in stressed examples. Negative values mean
it is higher in non-stress examples.

### Threshold Trade-Off

The model produces a probability. A cutoff converts it into a yes/no label.

- At 0.20: recall 1.000, precision 0.526.
- At 0.45: F1 is highest at approximately 0.741.
- At 0.70: precision 0.932, recall 0.298.

Lower thresholds detect more stress examples but create more false positives. Higher
thresholds produce fewer false positives but miss many actual stress examples.

### Error Analysis

- False positive: model predicts stress but the human label is non-stress.
- False negative: human label is stress but the model predicts non-stress.

The subreddit bar chart shows where these errors occur. The table displays the actual
text so errors can be qualitatively reviewed.

## 9. Network Analysis Page

### How the Network Is Constructed

This is a bipartite user–community affiliation network.

- One type of node is an anonymized user.
- The other type is a subreddit/community.
- An edge exists when that user posted in that community.
- Edge weight is the number of comments the user posted there.

It is not a reply network and does not claim that two users directly communicated.

### Network Metrics

- **PageRank:** users connected through stronger or more important participation
  patterns receive a higher visibility score.
- **HITS hub score:** identifies users with broad links to communities.
- **HITS authority score:** represents prominence in the graph's link structure.
- **Betweenness:** measures how often a node lies on shortest paths connecting other
  nodes. High values indicate bridge positions.
- **Community span:** number of communities used, normalized by the maximum.
- **Participation entropy:** whether participation is distributed across communities
  instead of concentrated in one.

### Community Signal and Scale

- Each bubble is one community.
- X-axis: average transferred stress-language probability.
- Bubble size: number of comments.
- Color: fraction of comments with probability at least 0.70.

Results:

| Community | Comments | Users | Average signal | High-signal rate |
| --- | ---: | ---: | ---: | ---: |
| Anxiety | 13,392 | 1,937 | 0.502 | 11.38% |
| Depression | 19,490 | 2,755 | 0.493 | 9.37% |
| OCD | 8,258 | 1,066 | 0.479 | 7.34% |
| ADHD | 20,698 | 2,057 | 0.455 | 4.06% |
| Eating disorders | 13,483 | 1,068 | 0.454 | 4.71% |
| Gaming | 23,826 | 3,252 | 0.398 | 1.23% |

These are model estimates, not measured prevalence of mental-health conditions.

### Cross-Community Overlap

Each heatmap cell counts users who posted in both communities.

Largest overlaps:

- Gaming and depression: 1,237 shared users.
- Gaming and ADHD: 683.
- Gaming and anxiety: 464.
- Anxiety and depression: 455.
- ADHD and depression: 310.

This measures shared participation, not direct communication.

### Bridge–Risk Table

The table ranks users using the Bridge–Risk Index. A high score requires both:

- a stronger average text-model signal, and
- a structurally important cross-community position.

### Affiliation Map

- Circles are anonymized users.
- Rectangles are communities.
- A line means the user posted in that community.
- Thicker lines mean more comments.
- Users connected to several rectangles are cross-community users.

Only the top-ranked users are displayed so the diagram remains readable.

## 10. User Explorer

The original username is normalized and hashed. All comments with the same hashed ID
are grouped.

For each user, the project calculates:

- Comment count
- Number of communities
- Average stress-language probability
- Fraction of comments above 0.70
- Average sentiment
- Dominant emotion
- Dominant lexical indicators
- PageRank
- HITS hub and authority
- Betweenness
- Community entropy
- Bridge–Risk Index

The user ID is one-way and cannot reveal a username, Gmail address, or identity.

## 11. Case Studies

### User Example: Repeated High Model Signals

Selection rule: users must have at least three comments and are ranked by average
transferred probability.

Current example:

- User ID: `user_3359027780`
- Three comments
- Anxiety community
- Average model signal: 0.778
- All three comments above 0.70
- Average sentiment: -0.333

This demonstrates how repeated comment-level predictions are aggregated into one
anonymized profile.

### Community Example: Highest Average Signal

Current example: anxiety.

- 13,392 comments
- 1,937 users
- Average model signal: 0.502
- High-signal rate: 11.38%

This demonstrates community-level aggregation.

### Bridge Example: Strongest Cross-Community Position

Current example:

- User ID: `user_414de5731f`
- 13 comments
- Four communities
- Average model signal: 0.572
- Very high normalized betweenness: 0.988
- Bridge–Risk Index: 0.532

This user is selected because of network position, not because they have the highest
stress-language probability.

## 12. Responsible Outreach

The system does not send messages and does not discover emails.

The workflow demonstrates:

1. A profile enters a review queue.
2. A human reviews the comments and model errors.
3. A moderator or approved team chooses a permitted channel.
4. Contact occurs only through an opted-in or moderator-mediated route.
5. A non-diagnostic resource message is reviewed and exported.

An anonymized ID cannot be converted into Gmail. Email is permitted only when a
person separately and directly supplied that address and consented to contact.


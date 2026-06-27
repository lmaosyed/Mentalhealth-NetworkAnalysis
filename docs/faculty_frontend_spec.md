# Faculty Frontend Specification

## Design Goal

Create a polished academic research console, not a generic business dashboard.
The interface must help a faculty reviewer understand the research question,
methodology, evidence, novelty, limitations, and reproducibility within a short demo.

## Visual Direction

- Deep navy and teal academic palette with warm amber accents.
- Light neutral canvas, white analytical cards, restrained shadows.
- Strong editorial typography and generous spacing.
- Sidebar-based presentation flow instead of crowded horizontal tabs.
- Avoid informal headings such as “What is actually new here?” or “Faculty questions.”
- Use terms such as “Research Contributions,” “Validated Evidence,” and
  “Demonstration Outcomes.”

## Presentation Flow

1. **Executive Summary**
   - Research objective
   - Research contributions
   - Dataset scale
   - Validated benchmark result
   - End-to-end analytical design

2. **Model Validation**
   - Five-model comparison
   - Train/test class composition
   - Held-out metrics
   - Subreddit-level performance
   - Confusion matrix
   - Social engagement context

3. **Explainability**
   - Positive and negative model terms
   - Standardized feature differences
   - Threshold trade-off
   - False-positive and false-negative analysis

4. **Network Analysis**
   - Network construction definition
   - Community signal comparison
   - Cross-community overlap matrix
   - Bridge–Risk Index ranking
   - User–community affiliation graph

5. **User Explorer**
   - Anonymized user ID
   - Comment and community counts
   - Aggregated signal profile
   - Dominant language indicators
   - PageRank, HITS, betweenness, entropy
   - Community affiliation evidence

6. **Upload CSV**
   - Select text, user, community, and optional binary-label columns
   - Run the evaluated text model on an in-memory sample
   - Compare communities and aggregate users
   - Evaluate against uploaded labels when present
   - Download analyzed results

7. **Case Studies**
   - Higher-signal profile
   - Community profile
   - Cross-community bridge profile
   - Supporting anonymized excerpts

8. **Responsible Outreach**
   - Human-review workflow
   - Consent and moderator-mediated channels
   - Non-diagnostic resource-message template
   - Approval checklist and audit-ready export
   - Explicitly no email discovery, identity resolution, or automatic sending

9. **Live Demonstration**
   - User-entered comment
   - Stress-language probability
   - Sentiment and emotion
   - Positive and negative term contributions

## Mandatory Graph Documentation

Every graph must include a collapsible methodology panel describing:

- How the values were calculated
- How records or users were connected
- How the graph should be interpreted
- The main limitation or validity threat

## Individual User Derivation

1. Normalize the original username.
2. Generate a salted SHA-256 internal identifier.
3. Group all comments sharing that identifier.
4. Aggregate text-model probability, sentiment, emotion, and language indicators.
5. Connect the identifier to communities through posting activity.
6. Calculate PageRank, HITS, betweenness, participation entropy, and community span.
7. Combine selected measures into the exploratory Bridge–Risk Index.

The identifier is one-way and cannot reveal a username, Gmail address, or identity.

## Outreach Safety Boundary

The system may generate a draft resource message only after human review. It must
never automatically contact a person, infer an email address, reverse an anonymized
identifier, make a diagnosis, or make a crisis decision. Permitted routes are:

- Moderator-approved public resource post
- Consented platform inbox message
- Opt-in email supplied directly by the recipient

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RawPost:
    post_id: str
    author: str
    parent_author: str | None
    subreddit: str
    created_utc: str
    text: str
    label: str = ""


@dataclass(frozen=True)
class CleanPost:
    post_id: str
    user_id: str
    parent_user_id: str | None
    subreddit: str
    created_utc: str
    clean_text: str
    label: str = ""


@dataclass(frozen=True)
class PostSignal:
    post_id: str
    user_id: str
    risk_score: float
    risk_level: str
    sentiment_score: float
    emotion: str
    indicators: list[str] = field(default_factory=list)
    top_terms: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Interaction:
    source_user_id: str
    target_user_id: str
    weight: int


@dataclass(frozen=True)
class UserSummary:
    user_id: str
    post_count: int
    average_risk_score: float
    highest_risk_level: str
    dominant_indicators: list[str]
    community_id: int
    degree: int
    pagerank: float
    hub_score: float
    authority_score: float
    betweenness: float
    is_bridge_user: bool

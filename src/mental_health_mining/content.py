from __future__ import annotations

import csv
import math
import re
from collections import Counter
from pathlib import Path

from .models import CleanPost, PostSignal

TOKEN_RE = re.compile(r"[a-z][a-z']+", re.IGNORECASE)

STOPWORDS = {
    "a",
    "about",
    "and",
    "are",
    "around",
    "at",
    "be",
    "but",
    "can",
    "do",
    "every",
    "for",
    "from",
    "has",
    "have",
    "here",
    "i",
    "in",
    "is",
    "it",
    "me",
    "most",
    "my",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "too",
    "when",
    "with",
    "you",
}

INDICATOR_LEXICON = {
    "depression": {
        "empty": 0.12,
        "hopeless": 0.18,
        "numb": 0.14,
        "sadness": 0.1,
        "worthless": 0.18,
        "heavy": 0.08,
    },
    "anxiety": {
        "anxiety": 0.14,
        "anxious": 0.14,
        "panic": 0.18,
        "worrying": 0.12,
        "dreading": 0.12,
        "fear": 0.1,
        "tight": 0.08,
    },
    "loneliness": {
        "alone": 0.16,
        "lonely": 0.16,
        "loneliness": 0.16,
        "isolated": 0.14,
        "nobody": 0.14,
        "invisible": 0.12,
    },
    "burnout": {
        "burnout": 0.16,
        "drained": 0.14,
        "exhausted": 0.14,
        "overwhelmed": 0.12,
        "tired": 0.1,
    },
    "social_isolation": {
        "avoid": 0.12,
        "checking": 0.05,
        "disconnected": 0.14,
        "isolated": 0.1,
        "stopped answering": 0.16,
        "withdrew": 0.14,
    },
}

NEGATIVE_WORDS = {
    "alone",
    "anxiety",
    "anxious",
    "avoid",
    "burnout",
    "disconnected",
    "dreading",
    "drained",
    "empty",
    "exhausted",
    "fear",
    "heavy",
    "hopeless",
    "isolated",
    "lonely",
    "numb",
    "overwhelmed",
    "panic",
    "sadness",
    "tight",
    "tired",
    "worrying",
}

POSITIVE_WORDS = {
    "better",
    "checking",
    "helped",
    "hope",
    "relate",
    "support",
    "trusted",
}

EMOTION_LEXICON = {
    "sadness": {"empty", "hopeless", "numb", "sadness", "heavy", "lonely", "alone"},
    "fear": {"anxiety", "anxious", "panic", "worrying", "dreading", "fear", "tight"},
    "stress": {"burnout", "drained", "exhausted", "overwhelmed", "tired", "focus"},
    "connection": {"support", "trusted", "checking", "helped", "relate", "hope"},
}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text) if token.lower() not in STOPWORDS]


def sentiment_score(tokens: list[str]) -> float:
    if not tokens:
        return 0.0
    positives = sum(1 for token in tokens if token in POSITIVE_WORDS)
    negatives = sum(1 for token in tokens if token in NEGATIVE_WORDS)
    return round((positives - negatives) / max(1, positives + negatives), 3)


def dominant_emotion(tokens: list[str]) -> str:
    counts = {
        emotion: sum(1 for token in tokens if token in lexicon)
        for emotion, lexicon in EMOTION_LEXICON.items()
    }
    emotion, count = max(counts.items(), key=lambda item: item[1])
    return emotion if count else "neutral"


def score_indicators(text: str, tokens: list[str]) -> tuple[float, list[str]]:
    token_counts = Counter(tokens)
    indicators: list[str] = []
    score = 0.0
    lower_text = text.lower()

    for indicator, weighted_terms in INDICATOR_LEXICON.items():
        indicator_score = 0.0
        for term, weight in weighted_terms.items():
            if " " in term:
                if term in lower_text:
                    indicator_score += weight
            else:
                indicator_score += min(token_counts.get(term, 0), 2) * weight
        if indicator_score > 0:
            indicators.append(indicator)
            score += min(indicator_score, 0.32)

    return min(score, 0.85), indicators


def risk_level(score: float) -> str:
    if score >= 0.55:
        return "high"
    if score >= 0.35:
        return "moderate"
    return "low"


def inverse_document_frequency(documents: list[list[str]]) -> dict[str, float]:
    document_count = max(1, len(documents))
    document_frequency: Counter[str] = Counter()
    for tokens in documents:
        document_frequency.update(set(tokens))
    return {
        term: math.log((1 + document_count) / (1 + frequency)) + 1
        for term, frequency in document_frequency.items()
    }


def top_tfidf_terms(tokens: list[str], idf: dict[str, float], limit: int = 5) -> list[str]:
    term_counts = Counter(tokens)
    scored = [
        (term, count * idf.get(term, 0.0))
        for term, count in term_counts.items()
        if len(term) > 2
    ]
    scored.sort(key=lambda item: (-item[1], item[0]))
    return [term for term, _ in scored[:limit]]


class ContentAnalyzer:
    def analyze(self, posts: list[CleanPost]) -> list[PostSignal]:
        tokenized = [tokenize(post.clean_text) for post in posts]
        idf = inverse_document_frequency(tokenized)
        signals: list[PostSignal] = []

        for post, tokens in zip(posts, tokenized, strict=True):
            lexical_score, indicators = score_indicators(post.clean_text, tokens)
            sentiment = sentiment_score(tokens)
            score = min(1.0, lexical_score + max(0.0, -sentiment) * 0.18)
            signals.append(
                PostSignal(
                    post_id=post.post_id,
                    user_id=post.user_id,
                    risk_score=round(score, 3),
                    risk_level=risk_level(score),
                    sentiment_score=sentiment,
                    emotion=dominant_emotion(tokens),
                    indicators=sorted(indicators),
                    top_terms=top_tfidf_terms(tokens, idf),
                )
            )

        return signals


def write_post_signals(signals: list[PostSignal], path: str | Path) -> None:
    fieldnames = [
        "post_id",
        "user_id",
        "risk_score",
        "risk_level",
        "sentiment_score",
        "emotion",
        "indicators",
        "top_terms",
    ]
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for signal in signals:
            writer.writerow(
                {
                    "post_id": signal.post_id,
                    "user_id": signal.user_id,
                    "risk_score": f"{signal.risk_score:.3f}",
                    "risk_level": signal.risk_level,
                    "sentiment_score": f"{signal.sentiment_score:.3f}",
                    "emotion": signal.emotion,
                    "indicators": "|".join(signal.indicators),
                    "top_terms": "|".join(signal.top_terms),
                }
            )

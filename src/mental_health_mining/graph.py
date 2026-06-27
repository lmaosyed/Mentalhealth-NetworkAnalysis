from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict, deque
from pathlib import Path

from .models import CleanPost, Interaction, PostSignal, UserSummary

RISK_RANK = {"low": 0, "moderate": 1, "high": 2}


def build_interactions(posts: list[CleanPost]) -> list[Interaction]:
    edge_counts: Counter[tuple[str, str]] = Counter()
    for post in posts:
        if post.parent_user_id and post.parent_user_id != post.user_id:
            edge_counts[(post.user_id, post.parent_user_id)] += 1
    return [
        Interaction(source_user_id=source, target_user_id=target, weight=weight)
        for (source, target), weight in sorted(edge_counts.items())
    ]


def all_users(posts: list[CleanPost], interactions: list[Interaction]) -> set[str]:
    users = {post.user_id for post in posts}
    for interaction in interactions:
        users.add(interaction.source_user_id)
        users.add(interaction.target_user_id)
    return users


def directed_adjacency(interactions: list[Interaction]) -> dict[str, dict[str, int]]:
    adjacency: dict[str, dict[str, int]] = defaultdict(dict)
    for interaction in interactions:
        adjacency[interaction.source_user_id][interaction.target_user_id] = interaction.weight
    return dict(adjacency)


def undirected_adjacency(interactions: list[Interaction]) -> dict[str, set[str]]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    for interaction in interactions:
        adjacency[interaction.source_user_id].add(interaction.target_user_id)
        adjacency[interaction.target_user_id].add(interaction.source_user_id)
    return dict(adjacency)


def pagerank_scores(users: set[str], interactions: list[Interaction], damping: float = 0.85, iterations: int = 60) -> dict[str, float]:
    if not users:
        return {}

    adjacency = directed_adjacency(interactions)
    user_count = len(users)
    scores = {user: 1.0 / user_count for user in users}
    outgoing_weight = {
        user: sum(targets.values())
        for user, targets in adjacency.items()
    }

    for _ in range(iterations):
        next_scores = {user: (1.0 - damping) / user_count for user in users}
        sink_score = sum(scores[user] for user in users if outgoing_weight.get(user, 0) == 0)
        sink_share = damping * sink_score / user_count
        for user in users:
            next_scores[user] += sink_share
        for source, targets in adjacency.items():
            total_weight = outgoing_weight.get(source, 0)
            if total_weight == 0:
                continue
            for target, weight in targets.items():
                next_scores[target] += damping * scores[source] * (weight / total_weight)
        scores = next_scores

    return {user: round(score, 6) for user, score in scores.items()}


def hits_scores(users: set[str], interactions: list[Interaction], iterations: int = 40) -> tuple[dict[str, float], dict[str, float]]:
    hubs = {user: 1.0 for user in users}
    authorities = {user: 1.0 for user in users}
    adjacency = directed_adjacency(interactions)

    for _ in range(iterations):
        next_authorities = {user: 0.0 for user in users}
        next_hubs = {user: 0.0 for user in users}
        for source, targets in adjacency.items():
            for target, weight in targets.items():
                next_authorities[target] += hubs[source] * weight
                next_hubs[source] += authorities[target] * weight

        auth_norm = sum(value * value for value in next_authorities.values()) ** 0.5 or 1.0
        hub_norm = sum(value * value for value in next_hubs.values()) ** 0.5 or 1.0
        authorities = {user: value / auth_norm for user, value in next_authorities.items()}
        hubs = {user: value / hub_norm for user, value in next_hubs.items()}

    return (
        {user: round(score, 6) for user, score in hubs.items()},
        {user: round(score, 6) for user, score in authorities.items()},
    )


def connected_components(users: set[str], interactions: list[Interaction]) -> dict[str, int]:
    adjacency = undirected_adjacency(interactions)
    for user in users:
        adjacency.setdefault(user, set())

    community_by_user: dict[str, int] = {}
    community_id = 0
    for start in sorted(users):
        if start in community_by_user:
            continue
        queue = deque([start])
        community_by_user[start] = community_id
        while queue:
            user = queue.popleft()
            for neighbor in sorted(adjacency[user]):
                if neighbor not in community_by_user:
                    community_by_user[neighbor] = community_id
                    queue.append(neighbor)
        community_id += 1
    return community_by_user


def betweenness_scores(users: set[str], interactions: list[Interaction]) -> dict[str, float]:
    adjacency = undirected_adjacency(interactions)
    for user in users:
        adjacency.setdefault(user, set())

    betweenness = {user: 0.0 for user in users}
    for source in users:
        stack: list[str] = []
        predecessors: dict[str, list[str]] = {user: [] for user in users}
        sigma = dict.fromkeys(users, 0.0)
        distance = dict.fromkeys(users, -1)
        sigma[source] = 1.0
        distance[source] = 0
        queue = deque([source])

        while queue:
            vertex = queue.popleft()
            stack.append(vertex)
            for neighbor in adjacency[vertex]:
                if distance[neighbor] < 0:
                    queue.append(neighbor)
                    distance[neighbor] = distance[vertex] + 1
                if distance[neighbor] == distance[vertex] + 1:
                    sigma[neighbor] += sigma[vertex]
                    predecessors[neighbor].append(vertex)

        dependency = dict.fromkeys(users, 0.0)
        while stack:
            vertex = stack.pop()
            for predecessor in predecessors[vertex]:
                if sigma[vertex]:
                    dependency[predecessor] += (sigma[predecessor] / sigma[vertex]) * (1 + dependency[vertex])
            if vertex != source:
                betweenness[vertex] += dependency[vertex]

    if len(users) > 2:
        scale = 1 / ((len(users) - 1) * (len(users) - 2))
    else:
        scale = 1.0
    return {user: round(score * scale, 6) for user, score in betweenness.items()}


def aggregate_users(posts: list[CleanPost], signals: list[PostSignal], interactions: list[Interaction]) -> tuple[list[UserSummary], dict[str, object]]:
    users = all_users(posts, interactions)
    posts_by_user: dict[str, list[CleanPost]] = defaultdict(list)
    signals_by_user: dict[str, list[PostSignal]] = defaultdict(list)
    indicator_counts_by_user: dict[str, Counter[str]] = defaultdict(Counter)

    for post in posts:
        posts_by_user[post.user_id].append(post)
    for signal in signals:
        signals_by_user[signal.user_id].append(signal)
        indicator_counts_by_user[signal.user_id].update(signal.indicators)

    pagerank = pagerank_scores(users, interactions)
    hubs, authorities = hits_scores(users, interactions)
    betweenness = betweenness_scores(users, interactions)
    communities = connected_components(users, interactions)
    undirected = undirected_adjacency(interactions)

    summaries: list[UserSummary] = []
    for user in sorted(users):
        user_signals = signals_by_user.get(user, [])
        post_count = len(posts_by_user.get(user, []))
        average_risk = (
            sum(signal.risk_score for signal in user_signals) / len(user_signals)
            if user_signals
            else 0.0
        )
        highest_level = max((signal.risk_level for signal in user_signals), key=lambda level: RISK_RANK[level], default="low")
        dominant_indicators = [
            indicator
            for indicator, _ in indicator_counts_by_user[user].most_common(3)
        ]
        summaries.append(
            UserSummary(
                user_id=user,
                post_count=post_count,
                average_risk_score=round(average_risk, 3),
                highest_risk_level=highest_level,
                dominant_indicators=dominant_indicators,
                community_id=communities.get(user, -1),
                degree=len(undirected.get(user, set())),
                pagerank=pagerank.get(user, 0.0),
                hub_score=hubs.get(user, 0.0),
                authority_score=authorities.get(user, 0.0),
                betweenness=betweenness.get(user, 0.0),
                is_bridge_user=betweenness.get(user, 0.0) > 0,
            )
        )

    community_payload = build_community_payload(summaries)
    return summaries, community_payload


def build_community_payload(summaries: list[UserSummary]) -> dict[str, object]:
    grouped: dict[int, list[UserSummary]] = defaultdict(list)
    for summary in summaries:
        grouped[summary.community_id].append(summary)

    communities = []
    for community_id, users in sorted(grouped.items()):
        average_risk = sum(user.average_risk_score for user in users) / max(1, len(users))
        communities.append(
            {
                "community_id": community_id,
                "user_count": len(users),
                "average_risk_score": round(average_risk, 3),
                "bridge_users": [user.user_id for user in users if user.is_bridge_user],
                "top_authorities": [
                    user.user_id
                    for user in sorted(users, key=lambda item: item.authority_score, reverse=True)[:3]
                ],
            }
        )

    return {"communities": communities}


def write_interactions(interactions: list[Interaction], path: str | Path) -> None:
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["source_user_id", "target_user_id", "weight"])
        writer.writeheader()
        for interaction in interactions:
            writer.writerow(
                {
                    "source_user_id": interaction.source_user_id,
                    "target_user_id": interaction.target_user_id,
                    "weight": interaction.weight,
                }
            )


def write_user_summary(summaries: list[UserSummary], path: str | Path) -> None:
    fieldnames = [
        "user_id",
        "post_count",
        "average_risk_score",
        "highest_risk_level",
        "dominant_indicators",
        "community_id",
        "degree",
        "pagerank",
        "hub_score",
        "authority_score",
        "betweenness",
        "is_bridge_user",
    ]
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for summary in summaries:
            writer.writerow(
                {
                    "user_id": summary.user_id,
                    "post_count": summary.post_count,
                    "average_risk_score": f"{summary.average_risk_score:.3f}",
                    "highest_risk_level": summary.highest_risk_level,
                    "dominant_indicators": "|".join(summary.dominant_indicators),
                    "community_id": summary.community_id,
                    "degree": summary.degree,
                    "pagerank": f"{summary.pagerank:.6f}",
                    "hub_score": f"{summary.hub_score:.6f}",
                    "authority_score": f"{summary.authority_score:.6f}",
                    "betweenness": f"{summary.betweenness:.6f}",
                    "is_bridge_user": str(summary.is_bridge_user).lower(),
                }
            )


def write_communities(payload: dict[str, object], path: str | Path) -> None:
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

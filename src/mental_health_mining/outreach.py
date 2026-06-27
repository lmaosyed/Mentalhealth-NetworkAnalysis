from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OutreachDraft:
    subject: str
    body: str
    permitted_channels: list[str]
    review_checks: list[str]


def display_indicator(value: str) -> str:
    return value.replace("_", " ").strip().title()


def build_outreach_draft(
    user_id: str,
    indicators: list[str],
    community: str,
) -> OutreachDraft:
    readable_indicators = [
        display_indicator(indicator)
        for indicator in indicators
        if indicator.strip()
    ]
    context = (
        ", ".join(readable_indicators)
        if readable_indicators
        else "stress-related language"
    )
    subject = "Optional wellbeing resources"
    body = (
        "Hello,\n\n"
        "We are sharing optional wellbeing resources with members of this community. "
        "Some recent discussion themes may relate to "
        f"{context.lower()}, but this message is not a diagnosis and no response is required.\n\n"
        "If you would find it useful, consider reaching out to a trusted person or a "
        "qualified mental-health professional. If you feel in immediate danger, contact "
        "your local emergency service or crisis-support provider.\n\n"
        "You may ignore this message or opt out of future resource messages. "
        "No personal contact details should be inferred or collected from the analysis.\n\n"
        f"Reference: {user_id} · Community context: {community}"
    )
    return OutreachDraft(
        subject=subject,
        body=body,
        permitted_channels=[
            "Moderator-approved public resource post",
            "Consented platform inbox message",
            "Opt-in email supplied directly by the recipient",
        ],
        review_checks=[
            "A trained human reviewed the underlying posts in context.",
            "The message contains no diagnosis, accusation, or certainty claim.",
            "The recipient has consented to the selected communication channel.",
            "No email address or identity was inferred from an anonymized identifier.",
            "The message includes opt-out and appropriate crisis-resource language.",
        ],
    )

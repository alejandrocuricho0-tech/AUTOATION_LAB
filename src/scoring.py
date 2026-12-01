"""Transparent heuristic scoring for editorial candidate selection."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def score_repository(facts: dict[str, Any], readme: str) -> tuple[int, list[str]]:
    score = 0
    reasons: list[str] = []

    stars = int(facts.get("stars") or 0)
    if stars >= 1000:
        score += 25
        reasons.append("Strong community adoption (1,000+ stars)")
    elif stars >= 250:
        score += 20
        reasons.append("Good community interest (250+ stars)")
    elif stars >= 50:
        score += 12
        reasons.append("Some community interest (50+ stars)")

    pushed_at = facts.get("pushed_at")
    if pushed_at:
        try:
            pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
            if pushed.tzinfo is None:
                pushed = pushed.replace(tzinfo=timezone.utc)
            days = (datetime.now(timezone.utc) - pushed).days
            if 0 <= days <= 30:
                score += 25
                reasons.append("Updated in the last 30 days")
            elif 31 <= days <= 180:
                score += 15
                reasons.append("Updated in the last 6 months")
            elif days < 0:
                reasons.append("Push timestamp is in the future; recency not scored")
        except (ValueError, TypeError):
            pass

    if facts.get("description"):
        score += 10
        reasons.append("Has a project description")
    if len(readme.strip()) >= 500:
        score += 20
        reasons.append("README contains useful documentation")
    if facts.get("license_spdx") not in (None, "", "NOASSERTION"):
        score += 10
        reasons.append(f"License metadata: {facts['license_spdx']}")
    if facts.get("topics"):
        score += 10
        reasons.append("Has GitHub topics")

    if facts.get("archived"):
        score -= 50
        reasons.append("Archived repository: avoid recommending as active")
    if facts.get("fork"):
        score -= 5
        reasons.append("Fork: check upstream project before featuring")

    return max(0, min(score, 100)), reasons

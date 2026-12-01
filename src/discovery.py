"""Discover public GitHub repositories without executing their code."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests


class GitHubDiscoveryError(RuntimeError):
    """Raised when GitHub discovery fails."""


def search_repositories(
    query: str,
    limit: int = 5,
    token: str | None = None,
    api_base: str = "https://api.github.com",
) -> list[dict[str, Any]]:
    if not query.strip():
        raise ValueError("The GitHub search query cannot be empty.")
    if not 1 <= limit <= 30:
        raise ValueError("limit must be between 1 and 30.")

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "automation-lab/0.1",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.get(
            f"{api_base.rstrip('/')}/search/repositories",
            params={"q": query, "sort": "updated", "order": "desc", "per_page": limit},
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise GitHubDiscoveryError(f"GitHub API request failed: {exc}") from exc
    except ValueError as exc:
        raise GitHubDiscoveryError("GitHub returned invalid JSON.") from exc

    items = payload.get("items")
    if not isinstance(items, list):
        raise GitHubDiscoveryError("Unexpected GitHub API response.")

    return items[:limit]


def repository_facts(item: dict[str, Any]) -> dict[str, Any]:
    license_info = item.get("license") or {}
    return {
        "full_name": item.get("full_name", ""),
        "url": item.get("html_url", ""),
        "description": item.get("description") or "",
        "stars": int(item.get("stargazers_count") or 0),
        "language": item.get("language") or "Not specified",
        "pushed_at": item.get("pushed_at"),
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "license_spdx": license_info.get("spdx_id") or "NOASSERTION",
        "archived": bool(item.get("archived")),
        "fork": bool(item.get("fork")),
        "default_branch": item.get("default_branch") or "main",
        "topics": item.get("topics") or [],
        "discovered_at": datetime.now(timezone.utc).isoformat(),
    }


def fetch_readme(
    full_name: str,
    token: str | None = None,
    api_base: str = "https://api.github.com",
    max_chars: int = 12000,
) -> str:
    headers = {
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "automation-lab/0.1",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.get(
            f"{api_base.rstrip('/')}/repos/{full_name}/readme",
            headers=headers,
            timeout=20,
        )
        if response.status_code == 404:
            return ""
        response.raise_for_status()
        return response.text[:max_chars]
    except requests.RequestException:
        return ""

"""AUTOMATION LAB: discover, rank, and draft bilingual educational briefs."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from src.discovery import fetch_readme, repository_facts, search_repositories
from src.scoring import score_repository
from src.script_generator import generate_bilingual, render_markdown


def load_json(path: str) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover GitHub projects and draft bilingual educational scripts.")
    parser.add_argument("--query", default=None, help="GitHub repository search query.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum total repositories to turn into scripts.")
    parser.add_argument("--language", choices=("es", "en", "both"), default=None)
    args = parser.parse_args()

    settings = load_json("config/settings.json")
    topics = load_json("config/topics.json")
    queries = [args.query] if args.query else topics["queries"]
    limit = args.limit if args.limit is not None else int(settings.get("default_limit", 5))
    if not 1 <= limit <= 30:
        parser.error("--limit must be between 1 and 30")
    languages = ("es", "en") if (args.language or settings["default_language"]) == "both" else (args.language or settings["default_language"],)
    token = os.getenv("GITHUB_TOKEN")
    api_base = settings["github_api_base"]
    output_dir = Path(settings["output_directory"])

    seen: set[str] = set()
    reports: list[dict[str, Any]] = []
    # Gather and score candidates first. The limit is global across all configured queries,
    # not repeated once per query, so the video stage has a predictable workload.
    for query in queries:
        for item in search_repositories(query, limit=limit, token=token, api_base=api_base):
            name = item.get("full_name")
            if not name or name in seen:
                continue
            seen.add(name)
            facts = repository_facts(item)
            if topics.get("exclude_archived", True) and facts["archived"]:
                continue
            if topics.get("exclude_forks", True) and facts["fork"]:
                continue
            if facts["stars"] < int(settings.get("minimum_stars", 0)):
                continue
            readme = fetch_readme(name, token=token, api_base=api_base,
                                  max_chars=int(settings["max_readme_chars"]))
            score, reasons = score_repository(facts, readme)
            facts.update({"readme_excerpt": readme[:3000], "score": score,
                          "score_reasons": reasons})
            reports.append(facts)

    reports.sort(key=lambda item: (item["score"], item["stars"]), reverse=True)
    selected = reports[:limit]
    for facts in selected:
        scripts = generate_bilingual(facts)
        slug = facts["full_name"].replace("/", "__")
        for language in languages:
            script_path = output_dir / "scripts" / language / f"{slug}.json"
            write_json(script_path, scripts[language])
            markdown_path = output_dir / "scripts" / language / f"{slug}.md"
            markdown_path.parent.mkdir(parents=True, exist_ok=True)
            markdown_path.write_text(render_markdown(scripts[language]), encoding="utf-8")

    write_json(output_dir / "research.json", reports)
    print(f"Discovered {len(reports)} candidates; generated scripts for {len(selected)} top-ranked repositories. Output: {output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

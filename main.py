"""AUTOMATION LAB MVP: discover repositories and draft bilingual scripts."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from src.discovery import fetch_readme, repository_facts, search_repositories
from src.scoring import score_repository
from src.script_generator import generate_bilingual


def load_json(path: str) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover GitHub projects and draft bilingual scripts.")
    parser.add_argument("--query", default=None, help="GitHub repository search query.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum repositories per query.")
    parser.add_argument("--language", choices=("es", "en", "both"), default=None)
    args = parser.parse_args()

    settings = load_json("config/settings.json")
    topics = load_json("config/topics.json")
    queries = [args.query] if args.query else topics["queries"]
    limit = args.limit or int(settings.get("default_limit", 5))
    languages = ("es", "en") if (args.language or settings["default_language"]) == "both" else (args.language or settings["default_language"],)
    token = os.getenv("GITHUB_TOKEN")
    api_base = settings["github_api_base"]
    output_dir = Path(settings["output_directory"])

    seen: set[str] = set()
    reports: list[dict[str, Any]] = []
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
            readme = fetch_readme(name, token=token, api_base=api_base, max_chars=int(settings["max_readme_chars"]))
            score, reasons = score_repository(facts, readme)
            facts.update({"readme_excerpt": readme[:3000], "score": score, "score_reasons": reasons})
            reports.append(facts)

            scripts = generate_bilingual(facts)
            for language in languages:
                slug = name.replace("/", "__")
                script_path = output_dir / "scripts" / language / f"{slug}.json"
                write_json(script_path, scripts[language])
                markdown = (
                    f"# {scripts[language]['title']}\n\n"
                    f"**Hook:** {scripts[language]['hook']}\n\n"
                    f"**Context:** {scripts[language]['problem']}\n\n"
                    f"**Narration:** {scripts[language]['body']}\n\n"
                    f"**Closing:** {scripts[language]['closing']}\n\n"
                    f"**Source:** {scripts[language]['source_url']}\n\n"
                    f"> {scripts[language]['disclaimer']}\n"
                )
                md_path = output_dir / "scripts" / language / f"{slug}.md"
                md_path.parent.mkdir(parents=True, exist_ok=True)
                md_path.write_text(markdown, encoding="utf-8")

    reports.sort(key=lambda x: x["score"], reverse=True)
    write_json(output_dir / "research.json", reports)
    print(f"Processed {len(reports)} repositories. Output: {output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

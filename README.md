# AUTOMATION LAB

Automated discovery of useful GitHub repositories and bilingual educational short-form content briefs.

## Current pipeline

1. Searches public GitHub repositories through the GitHub Search API.
2. Scores candidates using repository metadata and README signals.
3. Retrieves repository metadata and a bounded README excerpt.
4. Generates Spanish and English editorial briefs in Markdown and JSON.
5. Adds narration segments, a visual plan, and a pre-publication fact-check list.
6. Stores the research report and scripts as a downloadable GitHub Actions artifact.

## What the generated scripts contain

- A project-specific opening hook.
- The repository's public description and a limited README signal, when available.
- Facts such as primary language, star count, topics, and SPDX license metadata.
- An educational angle framed as questions or things to inspect, rather than unverified feature claims.
- Narration split into approximate time segments.
- A simple visual plan and a human fact-check checklist.

The output is a **draft for editorial review**, not a finished video and not a technical audit. Star counts can change. License metadata should be checked against the repository's actual LICENSE file. README excerpts are limited and may omit important context.

## MVP limitations

This version does **not** execute discovered code, independently verify runtime behavior, generate audio/video, copy third-party assets, or publish to social networks. Those are separate stages and require review and, where applicable, platform authorization.

## Requirements

- Python 3.11+
- `requests` (installed from `requirements.txt`)
- No paid API key is required for basic public repository discovery.
- GitHub Actions is used for scheduled and manual runs.

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py --query "automation AI tools" --language both --limit 5
```

The unauthenticated GitHub API has rate limits. GitHub Actions supplies its built-in GITHUB_TOKEN to the workflow.

## Configuration

Edit `config/settings.json` and `config/topics.json`. Search queries are intentionally conservative; adjust them to match the channel's subject.

## Output

Generated files are written to `output/`:
- `research.json`: repository facts, README excerpt, score, and score reasons.
- `scripts/es/`: Spanish Markdown and JSON briefs.
- `scripts/en/`: English Markdown and JSON briefs.

## Safety, accuracy, and attribution

- The analyzer reads repository metadata and README text only; it never executes third-party code.
- License metadata is a discovery signal, not legal advice. Check the actual license file and attribution requirements before reusing code or assets.
- Scripts must not claim that a feature was tested unless a human or a dedicated sandbox test confirms it.
- Never commit API tokens, passwords, OAuth secrets, or platform credentials.
- Social publishing is intentionally disabled in this MVP.
- Human editorial review remains required before publication.

## Roadmap

1. Repository discovery and bilingual educational briefs (implemented; tests run through GitHub Actions).
2. Human-readable editorial review and fact checks (included in each draft).
3. Original/licensed visual scenes and subtitle rendering with FFmpeg.
4. Optional narration after validating a TTS provider's terms and availability.
5. Official platform publishing integrations with OAuth and explicit approval.
6. Performance analytics.

## License

The AUTOMATION LAB project code is released under the MIT License. Content discovered from third-party repositories remains subject to its own license.

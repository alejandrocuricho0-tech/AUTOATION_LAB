# AUTOMATION LAB

Automated discovery of useful GitHub repositories and bilingual short-form video script generation.

## MVP scope

This first version:
1. Searches GitHub repositories using the public GitHub Search API.
2. Scores candidates using stars, recent push activity, description and README availability.
3. Retrieves repository metadata and README.
4. Checks the repository license metadata (this is a signal, not legal advice).
5. Generates Spanish and English short-video scripts as Markdown and JSON.
6. Stores the research report and scripts as workflow artifacts.

It does **not** run arbitrary discovered code, copy third-party assets, generate audio/video, or publish to social networks. Those require separate review and platform authorization.

## Requirements

- Python 3.11+
- No paid API key required for public repository discovery.
- GitHub Actions is used for scheduled/ manual runs.

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
python main.py --query "automation AI tools" --language both --limit 5
```

The unauthenticated GitHub API has rate limits. For scheduled Actions runs, the workflow uses the built-in `GITHUB_TOKEN` for API requests.

## Configuration

Edit `config/settings.json` and `config/topics.json`. Search queries are intentionally conservative; change them to match the channel's niche.

## Output

Generated files are written to `output/`:
- `research.json`: repository facts and scoring
- `scripts/`: Spanish and English scripts

## Safety and attribution

- The analyzer reads repository metadata and README text only; it never executes third-party code.
- It records license metadata, but users must verify the license and attribution requirements before reusing assets or code.
- Scripts describe the repository and link to its source. They must not claim a feature was tested unless a human or a dedicated sandbox test confirms it.
- Never commit API tokens, passwords, OAuth secrets, or platform credentials.
- Social publishing is intentionally disabled in this MVP.

## Roadmap

1. Discovery and script generation (current).
2. Human-readable editorial review and fact checks.
3. Licensed/original visual scene generation and subtitle rendering with FFmpeg.
4. Optional narration, after validating a suitable TTS provider's terms.
5. Official platform publishing integrations with OAuth and explicit approval.
6. Performance analytics.

## License

The project code is released under the MIT License. Repository content discovered by this tool remains subject to its own license.

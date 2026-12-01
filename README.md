# AUTOMATION LAB

Automated discovery of useful GitHub repositories and bilingual educational short-form content.

## Current pipeline

1. Searches public GitHub repositories through the GitHub Search API.
2. Scores candidates using repository metadata and README signals.
3. Retrieves repository metadata and a bounded README excerpt.
4. Generates Spanish and English editorial briefs in Markdown and JSON.
5. Renders each script as a vertical MP4 (720x1280, H.264) with original typographic scene cards and offline bilingual voice narration.
6. Stores research, scripts, and videos as a downloadable GitHub Actions artifact.

## Video generation

The renderer uses Pillow to create original scene cards, eSpeak NG for offline Spanish/English synthetic narration, and FFmpeg to assemble MP4s. Each narration segment becomes a scene whose duration follows the generated speech, keeping on-screen text aligned with the spoken segment. Scenes use a mobile-first editorial layout with a high-contrast caption panel, progress indicator, and original geometric background. The voice is free and local but synthetic, not studio-quality. There is no music, external footage, or social publishing. Human review is required before publication.

Run locally after installing FFmpeg and Python dependencies:

```bash
python -m pip install -r requirements.txt
python -m src.video_generator output/scripts/es/owner__repository.json --voice
```

Optional settings:

```bash
python -m src.video_generator script.json --output output/videos/demo.mp4 --width 1080 --height 1920 --fps 30
```

## Editorial accuracy and limitations

- The analyzer reads repository metadata and README text only; it never executes third-party code.
- The score is a transparent heuristic, not a quality or security audit.
- Star counts change. License metadata is a discovery signal, not legal advice; check the actual LICENSE file.
- Scripts must not claim that a feature works unless a human or dedicated sandbox test confirms it.
- The renderer creates original text-based scenes; it does not copy third-party visuals or music.
- Music, advanced motion graphics, and social publishing are not implemented yet.
- Never commit API tokens, passwords, OAuth secrets, or platform credentials.
- Human editorial review remains required before publication.

## Requirements

- Python 3.11+
- Pillow and requests (installed from `requirements.txt`)
- FFmpeg installed on the system
- No paid API key is required for basic public repository discovery.
- GitHub Actions is used for scheduled and manual runs.

## Repository output

Generated files are written to `output/`:
- `research.json`: repository facts, README excerpt, score, and score reasons.
- `scripts/es/` and `scripts/en/`: Markdown and JSON editorial briefs.
- `videos/es/` and `videos/en/`: vertical MP4 scene videos.

## Roadmap

1. Repository discovery and bilingual scripts (implemented).
2. Unit tests and editorial checks (implemented).
3. Silent vertical MP4 generation with original scenes (implemented; verify each workflow artifact).
4. Optional narration after validating a free TTS provider's terms and availability.
5. Improved motion graphics and caption timing.
6. Official social publishing integrations with OAuth and explicit approval.
7. Performance analytics.

## License

The AUTOMATION LAB project code is released under the MIT License. Content discovered from third-party repositories remains subject to its own license.

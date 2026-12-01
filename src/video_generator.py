"""Render reviewed script JSON files as vertical MP4 videos using Pillow and FFmpeg."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = str(text).split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def _draw_centered(draw: ImageDraw.ImageDraw, lines: list[str], font: ImageFont.ImageFont,
                   center_x: int, top: int, fill: tuple[int, int, int], spacing: int = 18) -> int:
    y = top
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        width = box[2] - box[0]
        height = box[3] - box[1]
        draw.text((center_x - width // 2, y), line, font=font, fill=fill)
        y += height + spacing
    return y


def render_scene(script: dict[str, Any], segment: dict[str, Any], index: int,
                 total: int, width: int, height: int, path: Path) -> None:
    image = Image.new("RGB", (width, height), (12, 18, 34))
    draw = ImageDraw.Draw(image)
    # Original geometric background; no third-party visual assets.
    draw.rounded_rectangle((42, 42, width - 42, height - 42), radius=42,
                           outline=(55, 75, 112), width=3)
    draw.rounded_rectangle((72, 150, width - 72, 166), radius=8, fill=(61, 216, 190))
    title_font = _font(max(34, width // 19), True)
    body_font = _font(max(28, width // 25))
    label_font = _font(max(22, width // 38), True)

    draw.text((86, 205), "AUTOMATION LAB", font=label_font, fill=(91, 226, 205))
    draw.text((width - 190, 205), f"{index + 1:02d}/{total:02d}",
              font=label_font, fill=(170, 184, 210))

    title = str(script.get("title") or "Un proyecto para explorar")
    title_lines = _wrap(draw, title, title_font, width - 190)[:4]
    title_end = _draw_centered(draw, title_lines, title_font, width // 2, height // 3,
                               (245, 248, 255), spacing=22)

    section = str(segment.get("section") or "Idea")
    section_box = draw.textbbox((0, 0), section.upper(), font=label_font)
    section_w = section_box[2] - section_box[0]
    pill_y = min(title_end + 70, height // 2 + 80)
    draw.rounded_rectangle((width // 2 - section_w // 2 - 34, pill_y,
                            width // 2 + section_w // 2 + 34, pill_y + 64),
                           radius=24, fill=(28, 47, 75))
    draw.text((width // 2 - section_w // 2, pill_y + 15), section.upper(),
              font=label_font, fill=(91, 226, 205))

    narration = str(segment.get("text") or "")
    body_lines = _wrap(draw, narration, body_font, width - 190)
    if len(body_lines) > 9:
        body_lines = body_lines[:8]
        body_lines.append("…")
    body_height = sum(draw.textbbox((0, 0), line, font=body_font)[3] + 16 for line in body_lines)
    body_y = min(pill_y + 120, height - body_height - 300)
    _draw_centered(draw, body_lines, body_font, width // 2, body_y,
                   (226, 233, 246), spacing=20)

    footer_y = height - 220
    draw.line((100, footer_y - 35, width - 100, footer_y - 35), fill=(55, 75, 112), width=2)
    draw.text((100, footer_y), "PROYECTOS REALES · APRENDIZAJE PRÁCTICO",
              font=_font(max(18, width // 48), True), fill=(151, 168, 197))
    image.save(path, format="PNG", optimize=True)


def _duration(segment: dict[str, Any]) -> float:
    value = str(segment.get("seconds") or "")
    try:
        start, end = value.split("-", 1)
        duration = float(end) - float(start)
    except (ValueError, TypeError):
        duration = 10.0
    if duration <= 0 or duration > 120:
        raise ValueError(f"Invalid segment duration: {value!r}")
    return duration



def _synthesize_segment(text: str, language: str, output: Path, speed: int = 165) -> float:
    engine = shutil.which("espeak-ng") or shutil.which("espeak")
    if not engine:
        raise RuntimeError("Voice narration requires espeak-ng (or espeak) on PATH.")
    voice = "es" if language == "es" else "en-us"
    completed = subprocess.run(
        [engine, "-v", voice, "-s", str(speed), "-w", str(output), text],
        capture_output=True, text=True, timeout=90,
    )
    if completed.returncode != 0 or not output.exists():
        raise RuntimeError(f"Speech synthesis failed: {completed.stderr[-1000:]}")
    with wave.open(str(output), "rb") as audio:
        return audio.getnframes() / float(audio.getframerate())


def _join_wav_files(files: list[Path], destination: Path, silence_seconds: float = 0.25) -> None:
    with wave.open(str(files[0]), "rb") as first:
        params = first.getparams()
        silence = b"\x00" * int(params.framerate * silence_seconds) * params.nchannels * params.sampwidth
    with wave.open(str(destination), "wb") as combined:
        combined.setparams(params)
        for index, file in enumerate(files):
            with wave.open(str(file), "rb") as source:
                if source.getparams()[:3] != params[:3]:
                    raise ValueError("Narration WAV files have incompatible audio formats.")
                combined.writeframes(source.readframes(source.getnframes()))
            if index < len(files) - 1:
                combined.writeframes(silence)

def render_video(script_path: str | Path, output_path: str | Path,
                 width: int = 1080, height: int = 1920, fps: int = 30,
                 voice: bool = False) -> Path:
    if width < 360 or height < 640 or width % 2 or height % 2:
        raise ValueError("Video dimensions must be even and at least 360x640.")
    if fps < 1 or fps > 60:
        raise ValueError("fps must be between 1 and 60.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required but was not found on PATH.")

    source = Path(script_path)
    script = json.loads(source.read_text(encoding="utf-8"))
    segments = script.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ValueError("The script must contain a non-empty segments list.")
    durations = [_duration(item) for item in segments]
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="automation-lab-") as temporary:
        work = Path(temporary)
        concat_file = work / "scenes.txt"
        audio_file = None
        if voice:
            audio_parts: list[Path] = []
            language = script.get("language", "es")
            for index, segment in enumerate(segments):
                audio_part = work / f"voice_{index:03d}.wav"
                audio_duration = _synthesize_segment(str(segment.get("text") or ""), language, audio_part)
                durations[index] = audio_duration + (0.25 if index < len(segments) - 1 else 0.0)
                audio_parts.append(audio_part)
            audio_file = work / "narration.wav"
            _join_wav_files(audio_parts, audio_file)

        with concat_file.open("w", encoding="utf-8") as listing:
            for index, (segment, duration) in enumerate(zip(segments, durations)):
                frame = work / f"scene_{index:03d}.png"
                render_scene(script, segment, index, len(segments), width, height, frame)
                listing.write(f"file '{frame.as_posix()}'\n")
                listing.write(f"duration {duration:.3f}\n")
            listing.write(f"file '{(work / f'scene_{len(segments)-1:03d}.png').as_posix()}'\n")

        command = [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
        ]
        if audio_file:
            command.extend(["-i", str(audio_file), "-c:a", "aac", "-b:a", "96k", "-shortest"])
        else:
            command.append("-an")
        command.extend([
            "-vf", f"fps={fps},format=yuv420p",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-threads", "2",
            "-movflags", "+faststart", str(destination),
        ])
        completed = subprocess.run(command, capture_output=True, text=True, timeout=600)
        if completed.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {completed.stderr[-2000:]}")
    if not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError("FFmpeg completed without producing a video file.")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a script JSON as a vertical MP4.")
    parser.add_argument("script", help="Path to a generated script JSON file.")
    parser.add_argument("--output", default=None, help="Output MP4 path.")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--voice", action="store_true", help="Add offline narration using espeak-ng.")
    args = parser.parse_args()
    source = Path(args.script)
    output = Path(args.output) if args.output else Path("output/videos") / f"{source.stem}.mp4"
    result = render_video(source, output, args.width, args.height, args.fps, voice=args.voice)
    print(f"Rendered video: {result} ({result.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

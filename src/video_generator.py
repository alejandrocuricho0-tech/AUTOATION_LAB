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
    # Editorial card system: original gradients, geometric accents, and a clear caption panel.
    image = Image.new("RGB", (width, height), (8, 13, 28))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        blend = y / max(1, height - 1)
        color = (int(8 + 10 * blend), int(13 + 11 * blend), int(28 + 23 * blend))
        draw.line((0, y, width, y), fill=color)

    margin = max(28, width // 15)
    accent = (73, 226, 201)
    muted = (156, 174, 203)
    white = (245, 248, 255)
    # Abstract rings give the background depth without relying on external images.
    draw.ellipse((width - margin - width // 2, -width // 3,
                  width + width // 5, width // 2), outline=(30, 59, 82), width=max(2, width // 180))
    draw.ellipse((-width // 3, height // 2,
                  width // 3, height // 2 + width // 2), outline=(24, 48, 72), width=max(2, width // 180))

    brand_font = _font(max(16, width // 34), True)
    label_font = _font(max(17, width // 31), True)
    title_font = _font(max(30, width // 17), True)
    body_font = _font(max(23, width // 23))
    small_font = _font(max(15, width // 42), True)

    top = max(54, height // 17)
    draw.rounded_rectangle((margin, top, margin + 9, top + 38), radius=4, fill=accent)
    draw.text((margin + 24, top + 2), "AUTOMATION LAB", font=brand_font, fill=white)
    counter = f"{index + 1:02d} / {total:02d}"
    counter_box = draw.textbbox((0, 0), counter, font=small_font)
    draw.text((width - margin - (counter_box[2] - counter_box[0]), top + 7),
              counter, font=small_font, fill=muted)

    title = str(script.get("title") or "Un proyecto para explorar")
    title_lines = _wrap(draw, title, title_font, width - 2 * margin)[:4]
    title_y = top + 112
    title_end = _draw_centered(draw, title_lines, title_font, width // 2,
                               title_y, white, spacing=max(8, width // 55))

    section = str(segment.get("section") or "Idea").upper()
    section_box = draw.textbbox((0, 0), section, font=label_font)
    section_w = section_box[2] - section_box[0]
    pill_y = min(title_end + 54, height // 2 - 55)
    pill_left = width // 2 - section_w // 2 - 24
    draw.rounded_rectangle((pill_left, pill_y, pill_left + section_w + 48, pill_y + 48),
                           radius=18, fill=(22, 49, 68), outline=(42, 105, 112), width=1)
    draw.text((width // 2 - section_w // 2, pill_y + 11), section,
              font=label_font, fill=accent)

    # Captions sit inside a high-contrast panel and remain legible on phone screens.
    panel_top = max(pill_y + 100, int(height * 0.52))
    panel_bottom = min(height - int(height * 0.20), panel_top + int(height * 0.31))
    draw.rounded_rectangle((margin, panel_top, width - margin, panel_bottom),
                           radius=26, fill=(19, 29, 49), outline=(49, 70, 99), width=2)
    draw.rounded_rectangle((margin + 24, panel_top + 26, margin + 31, panel_top + 75),
                           radius=3, fill=accent)
    narration = str(segment.get("text") or "")
    max_text_width = width - 2 * margin - 88
    panel_inner_height = panel_bottom - panel_top - 104
    caption_font = body_font
    body_lines = _wrap(draw, narration, caption_font, max_text_width)
    line_spacing = max(7, width // 65)
    # Shrink long captions before truncating; keep every word whenever practical.
    while len(body_lines) > 1:
        heights = [draw.textbbox((0, 0), line, font=caption_font)[3] -
                   draw.textbbox((0, 0), line, font=caption_font)[1] for line in body_lines]
        required = sum(heights) + line_spacing * (len(body_lines) - 1)
        if required <= panel_inner_height or caption_font.size <= max(16, width // 32):
            break
        caption_font = _font(caption_font.size - 2)
        body_lines = _wrap(draw, narration, caption_font, max_text_width)
    heights = [draw.textbbox((0, 0), line, font=caption_font)[3] -
               draw.textbbox((0, 0), line, font=caption_font)[1] for line in body_lines]
    required = sum(heights) + line_spacing * max(0, len(body_lines) - 1)
    if required > panel_inner_height:
        while len(body_lines) > 1 and required > panel_inner_height:
            body_lines.pop()
            heights.pop()
            required = sum(heights) + line_spacing * max(0, len(body_lines) - 1)
        if body_lines:
            body_lines[-1] = body_lines[-1].rstrip(" .,;:") + "…"
    text_y = panel_top + max(52, (panel_bottom - panel_top - required) // 2)
    _draw_centered(draw, body_lines, caption_font, width // 2, text_y,
                   white, spacing=line_spacing)

    footer_y = height - max(92, height // 13)
    footer = ("IDEAS TO PUT INTO PRACTICE" if script.get("language") == "en"
              else "IDEAS QUE PUEDES PONER A PRUEBA")
    draw.text((margin, footer_y), footer, font=small_font, fill=muted)
    bar_y = height - max(42, height // 28)
    draw.rounded_rectangle((margin, bar_y, width - margin, bar_y + 7),
                           radius=4, fill=(37, 53, 77))
    progress = (index + 1) / max(1, total)
    draw.rounded_rectangle((margin, bar_y, margin + int((width - 2 * margin) * progress), bar_y + 7),
                           radius=4, fill=accent)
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

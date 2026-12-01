import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.video_generator import _duration, _wrap, render_video


class VideoGeneratorTests(unittest.TestCase):
    def test_duration_uses_segment_time_range(self):
        self.assertEqual(_duration({"seconds": "5-18"}), 13.0)

    def test_duration_rejects_invalid_ranges(self):
        with self.assertRaises(ValueError):
            _duration({"seconds": "18-5"})

    def test_duration_has_safe_default_for_missing_range(self):
        self.assertEqual(_duration({}), 10.0)

    def test_wrap_keeps_all_words(self):
        from PIL import Image, ImageDraw, ImageFont
        draw = ImageDraw.Draw(Image.new("RGB", (400, 200)))
        lines = _wrap(draw, "AUTOMATION LAB creates useful educational content", ImageFont.load_default(), 90)
        self.assertGreater(len(lines), 1)
        self.assertEqual(" ".join(lines), "AUTOMATION LAB creates useful educational content")

    def test_render_rejects_odd_video_dimensions(self):
        with self.assertRaises(ValueError):
            render_video("unused.json", "unused.mp4", 1081, 1920)

    def test_render_rejects_missing_ffmpeg(self):
        with patch("src.video_generator.shutil.which", return_value=None):
            with self.assertRaises(RuntimeError):
                render_video("unused.json", "unused.mp4")

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg is not installed")
    def test_render_creates_a_real_mp4(self):
        script = {
            "title": "Demo project",
            "language": "en",
            "segments": [
                {"section": "Hook", "seconds": "0-2", "text": "A short test scene."},
                {"section": "Closing", "seconds": "2-4", "text": "The renderer creates an MP4."}
            ]
        }
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "script.json"
            output = Path(folder) / "demo.mp4"
            source.write_text(json.dumps(script), encoding="utf-8")
            result = render_video(source, output, width=360, height=640, fps=5)
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 1000)
            self.assertEqual(result.suffix, ".mp4")

    @unittest.skipUnless(shutil.which("espeak-ng") or shutil.which("espeak"), "eSpeak is not installed")
    def test_render_creates_mp4_with_offline_voice(self):
        script = {
            "title": "Prueba de voz",
            "language": "es",
            "segments": [
                {"section": "Inicio", "seconds": "0-2", "text": "Este es un proyecto de prueba."},
                {"section": "Cierre", "seconds": "2-4", "text": "La narración se genera sin servicios de pago."}
            ]
        }
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "script.json"
            output = Path(folder) / "voice.mp4"
            source.write_text(json.dumps(script), encoding="utf-8")
            result = render_video(source, output, width=360, height=640, fps=5, voice=True)
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 1000)

    def test_render_rejects_script_without_segments(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "script.json"
            source.write_text(json.dumps({"title": "Test", "segments": []}), encoding="utf-8")
            with patch("src.video_generator.shutil.which", return_value="ffmpeg"):
                with self.assertRaises(ValueError):
                    render_video(source, Path(folder) / "out.mp4")


if __name__ == "__main__":
    unittest.main()

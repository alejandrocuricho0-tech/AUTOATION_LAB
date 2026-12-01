"""Mux neural dialogue and accurately timed subtitles into the final MP4."""
import json
import subprocess
from pathlib import Path

ROOT=Path("/tmp/automation-lab-pilot")
timing=json.loads((ROOT/"timing.json").read_text(encoding="utf-8"))
Path("output/pilot").mkdir(parents=True,exist_ok=True)
video=ROOT/"frames"
audio=Path(timing["voice_file"])
srt=Path(timing["subtitle_file"])
duration=float(timing["duration_seconds"])
frame_rate=int(timing["fps"])
frames=int(timing["frames"])
output=Path("output/pilot/la-segunda-opinion.mp4")
command=[
    "ffmpeg","-y",
    "-framerate",str(frame_rate),"-i",str(video/"frame_%04d.png"),
    "-i",str(audio),
    "-vf",f"subtitles={srt.as_posix()}:force_style='FontName=DejaVu Sans,FontSize=30,Bold=1,BorderStyle=3,Outline=0,Shadow=0,MarginL=48,MarginR=48,MarginV=104,Alignment=2,PrimaryColour=&H00FFFFFF,BackColour=&H8808111F'",
    "-map","0:v:0","-map","1:a:0",
    "-frames:v",str(frames),"-r","30",
    "-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",
    "-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(output)
]
subprocess.run(command,check=True)
if not output.exists() or output.stat().st_size<100_000:
    raise RuntimeError("The final pilot video is missing or unexpectedly small.")
print(f"Pilot ready: {output} | {duration:.1f}s | {output.stat().st_size:,} bytes")

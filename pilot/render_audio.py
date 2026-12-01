"""Create Piper neural narration and assemble the vertical pilot."""
import json, subprocess
from pathlib import Path
ROOT=Path("/tmp/automation-lab-pilot")
ROOT.mkdir(parents=True,exist_ok=True)
Path("output/pilot").mkdir(parents=True,exist_ok=True)
story=json.loads(Path("pilot/story_es.json").read_text(encoding="utf-8"))
voice=story["voice"]; model=ROOT/"voice.onnx"; config=ROOT/"voice.onnx.json"
for url,dest in ((voice["model_url"],model),(voice["config_url"],config)):
    subprocess.run(["curl","-fL","--retry","3",url,"-o",str(dest)],check=True)
parts=[]
for i,line in enumerate(story["lines"]):
    out=ROOT/f"line_{i:02d}.wav"
    subprocess.run(["piper","--model",str(model),"--config",str(config),
                    "--output_file",str(out)],input=line["text"],text=True,check=True)
    parts.append(out)
def stamp(v):
    ms=round(v*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
srt=[]
for i,line in enumerate(story["lines"],1):
    srt.extend([str(i),f'{stamp(line["start"])} --> {stamp(line["end"])}',line["text"],""])
(ROOT/"captions.srt").write_text("\n".join(srt),encoding="utf-8")
(ROOT/"concat.txt").write_text("\n".join(f"file '{p.as_posix()}'" for p in parts),encoding="utf-8")
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(ROOT/"concat.txt"),
                "-c:a","pcm_s16le",str(ROOT/"voice_raw.wav")],check=True)
subprocess.run(["ffmpeg","-y","-i",str(ROOT/"voice_raw.wav"),"-af",
                "apad=pad_dur=1,atrim=0:30,afade=t=out:st=28:d=2",
                "-ar","44100",str(ROOT/"voice.wav")],check=True)
subprocess.run(["ffmpeg","-y","-framerate","15","-i",str(ROOT/"frames/frame_%04d.png"),
                "-i",str(ROOT/"voice.wav"),"-vf",
                "subtitles=/tmp/automation-lab-pilot/captions.srt:force_style='FontName=DejaVu Sans,FontSize=18,Bold=1,Outline=2,Shadow=1,MarginV=105,Alignment=2'",
                "-map","0:v:0","-map","1:a:0","-t","30","-r","30","-c:v","libx264",
                "-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-c:a","aac",
                "-b:a","160k","-movflags","+faststart","output/pilot/la-segunda-opinion.mp4"],check=True)
print("Pilot rendered: output/pilot/la-segunda-opinion.mp4")

"""Synthesize dialogue with natural neural voices and derive exact subtitle timing."""
import asyncio
import json
import subprocess
from pathlib import Path
import textwrap

import edge_tts

ROOT=Path("/tmp/automation-lab-pilot")
ROOT.mkdir(parents=True,exist_ok=True)
story=json.loads(Path("pilot/story_es.json").read_text(encoding="utf-8"))
voices=story["voices"]
lines=story["lines"]
PAUSE=0.22

def probe_duration(path: Path) -> float:
    raw=subprocess.check_output([
        "ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=noprint_wrappers=1:nokey=1",str(path)
    ],text=True).strip()
    duration=float(raw)
    if duration <= 0:
        raise RuntimeError(f"Invalid audio duration for {path}")
    return duration

def srt_time(seconds: float) -> str:
    milliseconds=round(seconds*1000)
    hours,milliseconds=divmod(milliseconds,3600000)
    minutes,milliseconds=divmod(milliseconds,60000)
    seconds_part,milliseconds=divmod(milliseconds,1000)
    return f"{hours:02d}:{minutes:02d}:{seconds_part:02d},{milliseconds:03d}"

def caption_wrap(text: str, width: int=38) -> str:
    return "\\n".join(textwrap.wrap(text,width=width,break_long_words=False,break_on_hyphens=False))

async def synthesize() -> None:
    audio=[]
    cues=[]
    clock=0.0
    for index,line in enumerate(lines,1):
        speaker=line["speaker"]
        if speaker not in voices:
            raise ValueError(f"Unknown voice role: {speaker}")
        voice=voices[speaker]
        output=ROOT/f"dialogue_{index:02d}.mp3"
        speech=edge_tts.Communicate(
            text=line["text"],
            voice=voice["name"],
            rate=voice.get("rate","+0%"),
            pitch=voice.get("pitch","+0Hz"),
        )
        await speech.save(str(output))
        duration=probe_duration(output)
        start=clock
        end=start+duration
        cues.append({
            "index":index,"speaker":speaker,"text":line["text"],
            "start":round(start,3),"end":round(end,3),"audio":str(output)
        })
        audio.append(output)
        clock=end+PAUSE

    # Place all dialogue files and short silence files in one concat sequence.
    silence=ROOT/"pause.wav"
    subprocess.run([
        "ffmpeg","-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo",
        "-t",str(PAUSE),"-c:a","pcm_s16le",str(silence)
    ],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    concat_entries=[]
    for i,path in enumerate(audio):
        concat_entries.append(f"file '{path.as_posix()}'")
        if i<len(audio)-1:
            concat_entries.append(f"file '{silence.as_posix()}'")
    concat_file=ROOT/"voice_concat.txt"
    concat_file.write_text("\\n".join(concat_entries),encoding="utf-8")
    voice_out=ROOT/"voice.m4a"
    subprocess.run([
        "ffmpeg","-y","-f","concat","-safe","0","-i",str(concat_file),
        "-vn","-c:a","aac","-b:a","160k","-ar","44100",str(voice_out)
    ],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)

    # SRT cue boundaries are measured from the actual neural audio, not guessed.
    srt=[]
    for cue in cues:
        srt.extend([
            str(cue["index"]),
            f'{srt_time(cue["start"])} --> {srt_time(cue["end"])}',
            caption_wrap(cue["text"]),
            ""
        ])
    (ROOT/"captions.srt").write_text("\\n".join(srt),encoding="utf-8")
    timing={
        "duration_seconds":round(clock-PAUSE,3),
        "fps":int(story["fps"]),
        "frames":int(round((clock-PAUSE)*int(story["fps"]))),
        "cues":cues,
        "voice_file":str(voice_out),
        "subtitle_file":str(ROOT/"captions.srt")
    }
    (ROOT/"timing.json").write_text(json.dumps(timing,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"duration_seconds":timing["duration_seconds"],"voice":str(voice_out),"cues":len(cues)},ensure_ascii=False))

if __name__=="__main__":
    asyncio.run(synthesize())

"""Synthesize natural neural dialogue, normalize audio, and time subtitles to speech."""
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
PAUSE=0.24

def run(args):
    subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)

def probe_duration(path: Path) -> float:
    raw=subprocess.check_output([
        "ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=noprint_wrappers=1:nokey=1",str(path)
    ],text=True).strip()
    duration=float(raw)
    if duration<=0:
        raise RuntimeError(f"Invalid audio duration for {path}")
    return duration

def srt_time(seconds: float) -> str:
    milliseconds=round(seconds*1000)
    hours,milliseconds=divmod(milliseconds,3600000)
    minutes,milliseconds=divmod(milliseconds,60000)
    seconds_part,milliseconds=divmod(milliseconds,1000)
    return f"{hours:02d}:{minutes:02d}:{seconds_part:02d},{milliseconds:03d}"

def caption_wrap(text: str, width: int=36) -> str:
    return "\\n".join(textwrap.wrap(text,width=width,break_long_words=False,break_on_hyphens=False))

async def synthesize() -> None:
    normalized=[]
    cues=[]
    clock=0.0
    for index,line in enumerate(lines,1):
        speaker=line["speaker"]
        if speaker not in voices:
            raise ValueError(f"Unknown voice role: {speaker}")
        voice=voices[speaker]
        mp3=ROOT/f"dialogue_{index:02d}.mp3"
        wav=ROOT/f"dialogue_{index:02d}.wav"
        speech=edge_tts.Communicate(
            text=line["text"],
            voice=voice["name"],
            rate=voice.get("rate","+0%"),
            pitch=voice.get("pitch","+0Hz"),
        )
        await speech.save(str(mp3))
        # Normalize every clip so FFmpeg can concatenate without codec mismatches.
        run(["ffmpeg","-y","-i",str(mp3),"-ar","44100","-ac","2",
             "-c:a","pcm_s16le",str(wav)])
        duration=probe_duration(wav)
        cues.append({
            "index":index,"speaker":speaker,"text":line["text"],
            "start":round(clock,3),"end":round(clock+duration,3),
            "audio":str(wav)
        })
        normalized.append(wav)
        clock += duration + (PAUSE if index<len(lines) else 0)

    silence=ROOT/"pause.wav"
    run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo",
         "-t",str(PAUSE),"-c:a","pcm_s16le",str(silence)])
    entries=[]
    for i,path in enumerate(normalized):
        entries.append(f"file '{path.as_posix()}'")
        if i<len(normalized)-1:
            entries.append(f"file '{silence.as_posix()}'")
    concat=ROOT/"voice_concat.txt"
    concat.write_text("\\n".join(entries),encoding="utf-8")
    raw_voice=ROOT/"voice.wav"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),
         "-c:a","pcm_s16le",str(raw_voice)])
    voice_out=ROOT/"voice.m4a"
    run(["ffmpeg","-y","-i",str(raw_voice),"-c:a","aac","-b:a","160k",str(voice_out)])

    srt=[]
    for cue in cues:
        srt.extend([
            str(cue["index"]),
            f'{srt_time(cue["start"])} --> {srt_time(cue["end"])}',
            caption_wrap(cue["text"]),
            ""
        ])
    subtitle=ROOT/"captions.srt"
    subtitle.write_text("\\n".join(srt),encoding="utf-8")
    duration=clock-PAUSE if lines else 0.0
    fps=int(story["fps"])
    timing={
        "duration_seconds":round(duration,3),
        "fps":fps,
        "frames":int(round(duration*fps)),
        "cues":cues,
        "voice_file":str(voice_out),
        "subtitle_file":str(subtitle)
    }
    (ROOT/"timing.json").write_text(json.dumps(timing,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"duration_seconds":timing["duration_seconds"],"voice":str(voice_out),"cues":len(cues)},ensure_ascii=False))

if __name__=="__main__":
    asyncio.run(synthesize())

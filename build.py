"""A step-by-step build Short ("can a cycle become a boat?") from build.json: each step adds a part to one 3D scene."""
import asyncio, json, os, subprocess, tempfile
from pathlib import Path

import long
import main as bot
import media
from studio import render as studio

OUT = Path("out")


def build(script, tmp):
    scenes = script["scenes"]
    audio = long.voices([dict(x, who="boy") for x in scenes], tmp / "v")
    lengths = [max(bot.duration(a), 1.9) for a in audio]  # short lines still need time for the action to be seen
    padded = []
    for i, (clip, length) in enumerate(zip(audio, lengths)):
        out = tmp / f"p{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-af", f"aresample=24000,apad,atrim=0:{length}",
                        "-ac", "1", str(out)], check=True)
        padded.append(out)
    joined, mixed = tmp / "voice.wav", tmp / "mix.wav"
    inputs = [y for a in padded for y in ("-i", str(a))]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", f"concat=n={len(padded)}:v=0:a=1",
                    str(joined)], check=True)
    sounds = [dict(x, env="none", action="slam" if x.get("add") else "bounce" if x.get("tone") == "red" else "")
              for x in scenes]
    media.soundtrack(joined, lengths, mixed, sounds, "story")
    shots = [dict({k: x.get(k, "") for k in ("caption", "label", "tone", "add", "act", "cam", "arrows")},
                  d=length, levels=bot.mouth(a)) for x, a, length in zip(scenes, padded, lengths)]
    OUT.mkdir(exist_ok=True)
    studio.render({"build": True, "headline": script["headline"], "shots": shots}, mixed, OUT / "build.mp4")
    meta = {k: script[k] for k in ("title", "description", "tags")}
    (OUT / "build.json").write_text(json.dumps(meta, ensure_ascii=False))
    print("Built", round(sum(lengths)), "s", flush=True)
    return meta


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        made = build(json.loads(Path("build.json").read_text()), Path(t))
    if os.getenv("PREVIEW") != "true":
        bot.PRIVACY = "private"
        bot.upload(OUT / "build.mp4", dict(made, for_kids=False), os.environ["YT_REFRESH_TOKEN"])

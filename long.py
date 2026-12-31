"""One long 16:9 video from a fact-checked script (long.json): voices, footage, 3D presenters, chapters, thumbnail."""
import json, os, subprocess, tempfile, time
from pathlib import Path

import broll
import main as bot
import media
from studio import render as studio

OUT = Path("out")


def acted(lines, tmp, depth=0):
    """Acted AI voices; a chapter that will not split cleanly is tried again in two halves.
    No robot backup voice here: better to stop than to publish a chapter that sounds different."""
    audio = media.dramatic_voice(lines, tmp, "hi")
    if audio:
        return audio
    if depth < 2 and len(lines) > 2:
        time.sleep(30)
        out = []
        for n, half in enumerate((lines[:len(lines) // 2], lines[len(lines) // 2:])):
            (tmp / f"h{n}").mkdir()
            out += acted(half, tmp / f"h{n}", depth + 1)
        return out
    raise RuntimeError("the acted voice is not available right now")


def voices(chapter, tmp):
    """AI voices for one chapter; the owner's recordings replace their lines when the files exist."""
    lines = [dict(x, who="bolt" if x["who"] == "girl" else "host") for x in chapter]
    tmp.mkdir()
    audio = acted(lines, tmp)
    for i, x in enumerate(chapter):
        mine = Path("voice") / f"{x.get('voice')}.wav"
        if x.get("voice") and mine.exists():
            audio[i] = mine.resolve()
    return audio


def stamp(seconds):
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def build(script, tmp):
    scenes, audio, marks = [], [], []
    for number, part in enumerate(script["chapters"]):
        for i, x in enumerate(part["scenes"]):
            x.update(chapter=part["screen"], chapter_start=i == 0 and number > 0, number=number)
        audio += voices(part["scenes"], tmp / f"c{number}")
        marks.append((len(scenes), part["title"]))
        scenes += part["scenes"]
    lengths = [bot.duration(a) for a in audio]
    inputs = [y for a in audio for y in ("-i", str(a))]
    joined, mixed = tmp / "voice.wav", tmp / "mix.wav"
    graph = "".join(f"[{i}:a]aresample=24000,aformat=channel_layouts=mono[a{i}];" for i in range(len(audio)))
    graph += "".join(f"[a{i}]" for i in range(len(audio))) + f"concat=n={len(audio)}:v=0:a=1[out]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[out]", str(joined)], check=True)
    names = broll.attach(scenes, lengths, tmp, (1920, 1080))
    media.soundtrack(joined, lengths, mixed, scenes, "story")
    keys = ("caption", "who", "env", "camera", "prop", "move", "label", "chapter", "chapter_start", "number")
    shots = [dict({k: x.get(k, "") for k in keys}, d=length, levels=bot.mouth(clip), clip_dir=x.get("clip_dir", ""))
             for x, clip, length in zip(scenes, audio, lengths)]
    OUT.mkdir(exist_ok=True)
    studio.render({"wide": True, "shots": shots}, mixed, OUT / "long.mp4")
    thumb = dict(shots[0], thumb=True, lines=script.get("thumb"), d=3, clip_dir="", env="space", camera="push", prop="rocket", label="", chapter="")
    studio.render({"wide": True, "shots": [thumb]}, None, OUT / "thumb", stills=[1.5])
    chapters = "\n".join(f"{stamp(sum(lengths[:at]))} {title}" for at, title in marks)
    description = script["description"] + "\n\n" + chapters + "\n\n" + script["sources"]
    if names:
        description += "\nStock footage from Pixabay: " + ", ".join(names)
    description += "\nAI voices with some lines in my own voice; 3D animation made with code.\n\n" + script["hashtags"]
    meta = {"title": script["title"], "description": description, "tags": script["tags"], "for_kids": False}
    (OUT / "long.json").write_text(json.dumps(meta, ensure_ascii=False))
    print("Built", stamp(sum(lengths)), "long video", flush=True)
    return meta


def upload(meta):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as service
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    youtube = service("youtube", "v3", credentials=creds)
    body = {"snippet": {"title": meta["title"][:100], "description": meta["description"][:4900], "tags": meta["tags"],
                        "categoryId": "28", "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    request = youtube.videos().insert(part="snippet,status", body=body,
                                      media_body=MediaFileUpload(str(OUT / "long.mp4"), chunksize=-1, resumable=True))
    response = None
    while response is None:
        _, response = request.next_chunk()
    print(f"Uploaded: https://youtu.be/{response['id']} private", flush=True)
    try:
        youtube.thumbnails().set(videoId=response["id"], media_body=MediaFileUpload(str(OUT / "thumb_0.jpg"))).execute()
        print("Thumbnail set", flush=True)
    except Exception as e:  # needs a phone-verified channel
        print("Thumbnail not set:", str(e)[:200], flush=True)


if __name__ == "__main__":
    if os.getenv("PUBLISH"):  # upload a video that an earlier run already built
        upload(json.loads((OUT / "long.json").read_text()))
        raise SystemExit
    with tempfile.TemporaryDirectory() as t:
        made = build(json.loads(Path("long.json").read_text()), Path(t))
    if os.getenv("PREVIEW") != "true":
        upload(made)

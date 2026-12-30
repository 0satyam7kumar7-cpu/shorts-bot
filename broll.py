"""Real stock clips (Pixabay) that play behind the narration on some shots. Free licence, no match or TV footage."""
import os
import subprocess

import requests

FPS = 24


def find(query, used, tmp):
    """Download the best unused clip whose tags match the search. Returns (file, credit) or None."""
    key = os.getenv("PIXABAY_API_KEY")
    if not key or not query:
        return None
    try:
        r = requests.get("https://pixabay.com/api/videos/", timeout=60,
                         params={"key": key, "q": query[:90], "safesearch": "true", "per_page": 20, "video_type": "film"})
        if not r.ok:
            print("Pixabay said", r.status_code, "for", query, flush=True)
            return None
        words = [w for w in query.lower().split() if len(w) > 2]
        hits = [h for h in r.json().get("hits", [])
                if h["id"] not in used and h.get("duration", 0) >= 3 and words and words[0] in h.get("tags", "").lower()]  # the first word is the subject
        if not hits:
            print("No clip for", query, flush=True)
            return None
        # most matching words first, then the sharpest
        hit = max(hits[:10], key=lambda h: (sum(w in h["tags"].lower() for w in words), h["videos"]["medium"]["height"]))
        used.add(hit["id"])
        path = tmp / f"clip{hit['id']}.mp4"
        path.write_bytes(requests.get(hit["videos"]["medium"]["url"], timeout=120).content)
        print("Clip for", query, "->", hit.get("pageURL"), flush=True)
        return path, hit.get("user", "")
    except Exception as e:  # a missing clip just means the animation is used; never print the request (it has the key)
        print("Clip failed for", query, type(e).__name__, flush=True)
        return None


def frames(path, seconds, out):
    """Cut the clip into upright 1080x1920 pictures, looping it if it is shorter than the shot."""
    out.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(path), "-t", f"{seconds + .1:.2f}",
                    "-vf", f"fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                    "-q:v", "4", str(out / "%05d.jpg")], check=True)
    return str(out)


def attach(scenes, lengths, tmp):
    """For each scene that asks for a clip: fetch it, set scene['clip_dir'] and return the videographers' names."""
    used, names = set(), []
    for i, (scene, length) in enumerate(zip(scenes, lengths)):
        scene.pop("clip_dir", None)
        if scene.get("mechanism"):
            continue
        found = find(str(scene.get("clip") or ""), used, tmp)
        if found:
            try:
                scene["clip_dir"] = frames(found[0], length, tmp / f"frames{i}")
                names.append(found[1])
            except subprocess.CalledProcessError:
                print("Could not read the clip for scene", i, flush=True)
    return sorted(set(x for x in names if x))

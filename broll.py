"""Real stock clips (Pixabay) that play behind the narration on some shots. Free licence, no match or TV footage.
Search words alone are not enough ("cricket" also finds insects), so every clip's picture is looked at first."""
import base64
import json
import os
import subprocess
import time

import requests

FPS = 24
MOVING = 2.0  # average brightness change (0-255) that counts as a moving picture
MODELS = ("gemini-3.8-flash", "gemini-3.5-flash-lite")


def candidates(query):
    key = os.getenv("PIXABAY_API_KEY")
    try:
        r = requests.get("https://pixabay.com/api/videos/", timeout=60,
                         params={"key": key, "q": query[:90], "safesearch": "true", "per_page": 30, "video_type": "film"})
        if not r.ok:
            print("Pixabay said", r.status_code, "for", query, flush=True)
            return []
        words = [w for w in query.lower().split() if len(w) > 2]
        insects = ("insect", "grasshopper", "locust", "beetle", "bug")
        hits = [h for h in r.json().get("hits", []) if h.get("duration", 0) >= 3
                and not (words[:1] == ["cricket"] and any(x in h.get("tags", "").lower() for x in insects))]
        hits.sort(key=lambda h: -sum(w in h.get("tags", "").lower() for w in words))
        return hits[:4]
    except Exception as e:  # never print the request itself (it holds the key)
        print("Clip search failed for", query, type(e).__name__, flush=True)
        return []


def by_id(number):
    try:
        r = requests.get("https://pixabay.com/api/videos/", timeout=60,
                         params={"key": os.environ["PIXABAY_API_KEY"], "id": number})
        return r.json().get("hits", []) if r.ok else []
    except Exception as e:
        print("Clip lookup failed", type(e).__name__, flush=True)
        return []


def approve(wanted):
    """wanted: [(line, query, hits)]. Returns for each the positions of the pictures that really fit, best first."""
    parts = [{"text": "For each numbered request, look at its candidate pictures (frames of stock videos) and list the "
              "ones that clearly show what the search asks for and suit the narration line, best first. The sport "
              "cricket is not the insect. Reject anything unrelated, misleading, gloomy, showing a brand or a famous "
              "person, or looking like a TV broadcast. An empty list is better than a weak picture. Return JSON "
              '{"choices": [[int]]} with one list per request.'}]
    for n, (line, query, hits) in enumerate(wanted):
        parts.append({"text": f"REQUEST {n}: search '{query}'; narration: {line}"})
        for i, h in enumerate(hits):
            try:
                picture = requests.get(h["videos"]["medium"]["thumbnail"], timeout=30).content
            except Exception:
                continue
            parts += [{"text": f"candidate {i}"},
                      {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(picture).decode()}}]
    for attempt, model in enumerate(MODELS * 3):
        if attempt >= len(MODELS) and attempt % len(MODELS) == 0:
            time.sleep(60 * attempt // len(MODELS))  # busy, or a per-minute free limit
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
                              json={"contents": [{"role": "user", "parts": parts}],
                                    "generationConfig": {"responseMimeType": "application/json"}})
            r.raise_for_status()
            return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])["choices"]
        except Exception as e:
            print(model, "could not check the clips:", type(e).__name__, flush=True)
    return []  # unchecked clips are never used


def motion(path):
    """How much the picture changes from moment to moment; a still shot looks like a photo and scores near zero."""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-t", "6", "-i", str(path), "-vf",
                                   "fps=4,scale=64:36,format=gray", "-f", "rawvideo", "-"])
    size = 64 * 36
    shots = [raw[i:i + size] for i in range(0, len(raw) - size + 1, size)]
    if len(shots) < 2:
        return 0
    return sum(sum(abs(x - y) for x, y in zip(a, b)) / size for a, b in zip(shots, shots[1:])) / (len(shots) - 1)


def frames(path, seconds, out, size=(1080, 1920)):
    """Cut the clip into upright 1080x1920 pictures, looping it if it is shorter than the shot."""
    out.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(path), "-t", f"{seconds + .1:.2f}",
                    "-vf", f"fps={FPS},scale={size[0]}:{size[1]}:force_original_aspect_ratio=increase,crop={size[0]}:{size[1]}",
                    "-q:v", "4", str(out / "%05d.jpg")], check=True)
    return str(out)


def attach(scenes, lengths, tmp, size=(1080, 1920)):
    """For each scene that asks for a clip: set scene['clip_dir'] and return the videographers' names."""
    asking, found = [], {}
    for i, scene in enumerate(scenes):
        scene.pop("clip_dir", None)
        if scene.get("clip_id") and os.getenv("PIXABAY_API_KEY"):  # a clip already looked at and chosen
            found[f"id {scene['clip_id']}"] = by_id(scene["clip_id"])
            asking.append((i, f"id {scene['clip_id']}"))
            continue
        query = str(scene.get("clip") or "")
        if query and not scene.get("mechanism") and os.getenv("PIXABAY_API_KEY"):
            found[query] = found[query] if query in found else candidates(query)
            if found[query]:
                asking.append((i, query))
    if not asking:
        return []
    queries = list(dict.fromkeys(q for _, q in asking if not q.startswith("id ")))
    lines = {q: " / ".join(str(scenes[i].get("caption")) for i, x in asking if x == q) for q in queries}
    choices = []
    for start in range(0, len(queries), 8):  # a few at a time, so a long video's check is not too big
        group = queries[start:start + 8]
        answer = approve([(lines[q], q, found[q]) for q in group])
        choices += (list(answer) + [[]] * len(group))[:len(group)]
    good = {q: [found[q][j] for j in c if isinstance(j, int) and 0 <= j < len(found[q])] for q, c in zip(queries, choices)}
    good.update({q: found[q] for _, q in asking if q.startswith("id ")})
    used, names = set(), []
    for i, query in asking:
        chosen = None
        for hit in [h for h in good.get(query, []) if h["id"] not in used][:3]:
            try:
                path = tmp / f"clip{hit['id']}.mp4"
                path.write_bytes(requests.get(hit["videos"]["medium"]["url"], timeout=120).content)
                if motion(path) < MOVING:
                    print("Skipped a still clip", hit.get("pageURL"), flush=True)
                    continue
                scenes[i]["clip_dir"] = frames(path, lengths[i], tmp / f"frames{i}", size)
                chosen = hit
                break
            except Exception as e:
                print("Could not use a clip for", query, type(e).__name__, flush=True)
        if chosen:
            used.add(chosen["id"])
            names.append(chosen.get("user", ""))
            print("Clip for", query, "->", chosen.get("pageURL"), flush=True)
        else:
            print("No suitable clip for", query, "- using animation", flush=True)
    return sorted(set(x for x in names if x))

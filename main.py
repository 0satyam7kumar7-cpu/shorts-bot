"""Daily YouTube Short: topic -> script -> voice -> video -> upload."""
import asyncio, json, math, os, random, re, subprocess, sys, tempfile, time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

import media

W, H, FPS = 1080, 1920, 30
VOICE = os.getenv("VOICE", "en-US-AndrewNeural")
MODELS = [os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), "gemini-3.5-flash-lite"]
PRIVACY = os.getenv("PRIVACY") or "private"
NICHE = os.getenv("NICHE", "surprising money, economy and history facts for a US audience")
HISTORY = Path("history.json")
UA = {"User-Agent": "shorts-bot/1.0 (https://github.com/0satyam7kumar7-cpu/shorts-bot)"}
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def ask(prompt):
    """Call Gemini and return parsed JSON."""
    err = None
    for attempt, model in enumerate(MODELS * 3):
        if attempt >= len(MODELS):
            time.sleep(20)  # busy or rate-limited: wait, then retry
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json"}},
                timeout=120)
            if r.ok:
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            err = f"{model}: {r.status_code} {r.text[:300]}"
        except (requests.RequestException, KeyError, IndexError, ValueError) as e:
            err = f"{model}: {type(e).__name__}: {e}"
        print(err, flush=True)
    raise RuntimeError(err)


def wiki(title):
    for attempt in range(4):
        time.sleep(2)
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=30, params={
            "action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1,
            "titles": title, "format": "json"})
        if r.status_code != 429:
            break
        wait = r.headers.get("retry-after", "")
        time.sleep(min(int(wait) if wait.isdigit() else 30 * (attempt + 1), 120))
    r.raise_for_status()
    return next(iter(r.json()["query"]["pages"].values())).get("extract", "")[:12000]


def make_script(done):
    topics = ask(f"Niche: {NICHE}. Suggest 8 specific English Wikipedia article titles "
                 f"with a surprising story. Avoid: {done[-200:]}. Return a JSON list of strings.")
    random.shuffle(topics)
    for title in topics:
        source = wiki(title)
        if title in done or len(source) < 2000:
            continue
        s = ask(
            "Write a 35-50 second YouTube Short narration using ONLY facts in SOURCE. "
            "Start with a concrete hook, tell one story, end with why it matters to the viewer today. "
            "Plain spoken English. 7-10 sentences, each under 18 words. No 'did you know'. "
            'Return JSON: {"title": str (max 80 chars), "description": str, "tags": [str], '
            '"scenes": [{"say": str, "big": str (a number or 1-3 word label from that sentence), "image": str (a vivid description of the exact action in that sentence: who, what they are doing, place, era, lighting; never name or depict a real identifiable person; no text in the picture)}]}\n'
            f"SOURCE ({title}):\n{source}")
        check = ask('Fact-check. Is every claim in SCRIPT supported by SOURCE? Return JSON {"ok": bool, "problems": [str]}.\n'
                    f"SCRIPT: {json.dumps([s.get('title')] + [x.get('say') for x in s.get('scenes', [])])}\nSOURCE: {source}")
        if check.get("ok") is True and s.get("scenes"):
            s["topic"] = title
            s["description"] += (f"\n\nSource: https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                                 " (CC BY-SA 4.0)\nAI voice; pictures are AI-generated illustrations, not real footage. #Shorts")
            return s
        print("Rejected", title, check.get("problems"))
    raise RuntimeError("No script passed the fact check; nothing uploaded.")


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out)


async def speak(scenes, tmp):
    import edge_tts
    for attempt in range(3):
        try:
            files = []
            for i, sc in enumerate(scenes):
                f = tmp / f"{i}.mp3"
                await edge_tts.Communicate(sc["say"], VOICE, rate="+5%").save(str(f))
                files.append(f)
            return files
        except Exception as e:  # unofficial service: any failure is retried
            print("edge-tts failed:", e, flush=True)
            await asyncio.sleep(15 * (attempt + 1))
    return speak_offline(scenes, tmp)


def speak_offline(scenes, tmp):
    """Backup voice (Piper) that runs on the GitHub machine itself."""
    voice = "en_US-ljspeech-medium"
    subprocess.run([sys.executable, "-m", "piper.download_voices", voice, "--data-dir", str(tmp)], check=True)
    files = []
    for i, sc in enumerate(scenes):
        f = tmp / f"{i}.wav"
        subprocess.run([sys.executable, "-m", "piper", "-m", voice, "--data-dir", str(tmp), "-f", str(f)],
                       input=sc["say"], text=True, check=True)
        files.append(f)
    return files


def font(size):
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def wrap(d, text, f, width):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if line and d.textlength(test, font=f) > width:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line]


def fit(d, text, size, width, max_lines):
    while True:
        f = font(size)
        lines = wrap(d, text, f, width)
        if size <= 30 or (len(lines) <= max_lines and all(d.textlength(x, font=f) <= width for x in lines)):
            return f, lines
        size -= 6


PALETTES = [((13, 17, 38), (255, 196, 0)), ((8, 40, 36), (80, 240, 170)),
            ((40, 10, 30), (255, 110, 130)), ((10, 25, 50), (90, 200, 255))]


def frame(scene, i, n, t, dur, total_t, total, pal):
    bg, accent = pal
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    faint = tuple(int(b * .82 + a * .18) for b, a in zip(bg, accent))
    for k in range(7):  # drifting rings
        x = (k * 397 + total_t * (20 + k * 7)) % (W + 400) - 200
        y = (k * 613) % H + math.sin(total_t + k) * 60
        r = 60 + k * 25
        d.ellipse([x - r, y - r, x + r, y + r], outline=faint, width=5)
    ease = 1 - (1 - min(t / .35, 1)) ** 3
    f, lines = fit(d, scene["big"].upper(), 190, 920, 3)
    y = 600 - len(lines) * f.size * .55 + (1 - ease) * 120
    for line in lines:
        d.text((W / 2, y), line, font=f, fill=accent, anchor="ma")
        y += f.size * 1.1
    d.rounded_rectangle([W / 2 - 200 * ease, 900, W / 2 + 200 * ease, 914], 7, fill=accent)
    # captions: highlight the word being spoken (timing estimated by word length)
    words = scene["say"].split()
    weights = [len(w) + 2 for w in words]
    goal, acc, current = t / dur * sum(weights), 0, len(words) - 1
    for k, wt in enumerate(weights):
        acc += wt
        if acc >= goal:
            current = k
            break
    f, lines = fit(d, scene["say"], 72, 900, 5)
    y, k = 1040, 0
    for line in lines:
        x = (W - d.textlength(line, font=f)) / 2
        for word in line.split():
            d.text((x, y), word, font=f, fill=accent if k == current else (255, 255, 255))
            x += d.textlength(word + " ", font=f)
            k += 1
        y += f.size * 1.35
    d.rectangle([0, 0, W * total_t / total, 14], fill=accent)
    return im


def shot(art, scene, t, dur, total_t, total, accent, index):
    """Moving camera over the scene picture: two shots per scene, plus captions."""
    half = dur / 2
    second = t >= half
    k = min((t - half if second else t) / half, 1)
    zoom = 1.32 - .1 * k if second else 1.02 + .12 * k
    height = art.height / zoom
    width = height * W / H
    drift = (k - .5) * (art.width - width) * .5 * (1 if (index + second) % 2 else -1)
    cx = art.width / 2 + drift
    cy = art.height * (.45 if second else .5)
    cy = min(max(cy, height / 2), art.height - height / 2)
    im = art.resize((W, H), Image.BILINEAR, box=(cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2))
    if t < .12:  # flash on each cut
        im = Image.blend(im, Image.new("RGB", (W, H), (255, 255, 255)), (.12 - t) * 4)
    d = ImageDraw.Draw(im)
    if index == 0:
        f, lines = fit(d, scene["big"].upper(), 150, 940, 2)
        for n, line in enumerate(lines):
            d.text((W / 2, 260 + n * f.size * 1.1), line, font=f, fill=accent, anchor="ma",
                   stroke_width=10, stroke_fill=(0, 0, 0))
    words = scene["say"].upper().split()
    weights = [len(w) + 2 for w in words]
    goal, acc, current = t / dur * sum(weights), 0, len(words) - 1
    for n, wt in enumerate(weights):
        acc += wt
        if acc >= goal:
            current = n
            break
    start = current // 3 * 3  # show three words at a time
    f, lines = fit(d, " ".join(words[start:start + 3]), 96, 920, 2)
    y, n = 1300, start
    for line in lines:
        x = (W - d.textlength(line, font=f)) / 2
        for word in line.split():
            d.text((x, y), word, font=f, fill=accent if n == current else (255, 255, 255),
                   stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textlength(word + " ", font=f)
            n += 1
        y += f.size * 1.25
    d.rectangle([0, 0, W * total_t / total, 14], fill=accent)
    return im


def render(scenes, audio, out, tmp, art=None):
    lengths = [duration(a) for a in audio]
    total, done, pal = sum(lengths), 0.0, random.choice(PALETTES)
    # join narration
    inputs = [x for a in audio for x in ("-i", str(a))]
    joined = tmp / "voice.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
                    f"concat=n={len(audio)}:v=0:a=1", str(joined)], check=True)
    mixed = tmp / "mix.wav"
    media.soundtrack(joined, lengths, mixed)
    art = [a.resize((2048, 2048), Image.LANCZOS) if a else None for a in (art or [None] * len(scenes))]
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(mixed), "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)],
        stdin=subprocess.PIPE)
    frames = 0
    for i, (sc, dur) in enumerate(zip(scenes, lengths)):
        end = round((done + dur) * FPS)
        while frames < end:
            now = frames / FPS
            t = max(now - done, 0)
            if art[i]:
                im = shot(art[i], sc, t, dur, now, total, pal[1], i)
            else:
                im = frame(sc, i, len(scenes), t, dur, now, total, pal)
            enc.stdin.write(im.tobytes())
            frames += 1
        done += dur
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")


def upload(path, s):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token")
    body = {"snippet": {"title": s["title"][:100], "description": s["description"][:4900],
                        "tags": s.get("tags", [])[:10], "categoryId": "27"},
            "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    res = build("youtube", "v3", credentials=creds).videos().insert(
        part="snippet,status", body=body,
        media_body=MediaFileUpload(str(path), resumable=True)).execute()
    print("Uploaded: https://youtu.be/" + res["id"], res["status"]["privacyStatus"])


def main():
    missing = [k for k in ("GEMINI_API_KEY", "YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
               if not os.getenv(k)]
    if missing:
        sys.exit("Missing GitHub secrets: " + ", ".join(missing))
    done = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    s = make_script(done)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        audio = media.dramatic_voice(s["scenes"], tmp) or asyncio.run(speak(s["scenes"], tmp))
        out = tmp / "short.mp4"
        render(s["scenes"], audio, out, tmp, media.images(s["scenes"]))
        upload(out, s)
    HISTORY.write_text(json.dumps(done + [s["topic"]], indent=1))


if __name__ == "__main__":
    main()

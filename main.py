"""Daily YouTube Short: topic -> script -> voice -> video -> upload."""
import asyncio, json, math, os, random, re, subprocess, sys, tempfile, time
from pathlib import Path

import requests
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import anim
import media
import trends

W, H, FPS = 1080, 1920, 30
VOICE = os.getenv("VOICE", "hi-IN-MadhurNeural")
MODELS = [os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), "gemini-3.5-flash-lite"]
PRIVACY = os.getenv("PRIVACY") or "private"
NICHE = os.getenv("NICHE", "mixed surprising facts Indian viewers love: India, space, science, animals, technology, cricket, films, history, mysteries, money")
HISTORY = Path("history.json")
DAILY = Path("daily.json")
MODE = os.getenv("MODE") or "daily"
MAX_PER_DAY = int(os.getenv("MAX_PER_DAY") or 3)
SAFE = ("Family-friendly only. Never politics, elections, war, disasters, accidents, crime, deaths, health "
        "scares, gambling, adult themes, or stories centred on a real living person.")
UA = {"User-Agent": "shorts-bot/1.0 (https://github.com/0satyam7kumar7-cpu/shorts-bot)"}
FONTS = ["/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"]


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
    feed = trends.trending(UA)
    topics = []
    if feed:
        topics = ask(f"TRENDING IN INDIA TODAY (youtube lines show which styles are popular; never copy them):\n{chr(10).join(feed)}\n\nPick up to 5 that would make a fun, surprising fact "
                     f"video for Indian viewers. {SAFE} For each give the exact English Wikipedia article "
                     f"title about the subject. Skip these already used: {done[-200:]}. "
                     "Return a JSON list of strings, best first; [] if none are suitable.")
    print("Trending picks:", topics, flush=True)
    if MODE != "trend":  # the 7 PM video always goes out, so add evergreen ideas as backup
        extra = ask(f"Niche: {NICHE}. Suggest 6 specific English Wikipedia article titles with a surprising "
                    f"story. {SAFE} Avoid: {done[-200:]}. Return a JSON list of strings.")
        random.shuffle(extra)
        topics += extra
    for title in topics:
        source = wiki(title)
        if title in done or len(source) < 2000:
            continue
        s = ask(
            "Write a 30-40 second Hindi YouTube Short for Indian viewers as a lively chat between two cartoon characters, using ONLY facts in SOURCE. "
            "'host' tells the story; 'bolt' is a curious little robot who reacts and asks short questions ('Wait, what?!'). "
            "bolt never states facts. host has the first line; bolt has 2-3 short lines. "
            "Every 'say', 'big' and the title must be in simple spoken Hindi in Devanagari script (common English words are fine, written in Devanagari). "
            "Build suspense: (1) host opens with a shocking but true claim or mystery, no date or year; "
            "(2) host raises the stakes but holds back the answer; (3) bolt reacts in shock; "
            "(4) one bolt line with \"countdown\": true asks the viewer to guess and counts तीन, दो, एक; "
            "(5) the next host line has \"reveal\": true and gives the surprising answer; (6) bolt gives a big reaction. "
            "Never exaggerate beyond SOURCE. The last sentence should lead naturally back into sentence 1 so the video loops. "
            "8-10 lines, at most 85 words in total. No 'did you know'. " + SAFE + " "
            'Return JSON: {"title": str (max 80 chars), "for_kids": bool (true if the subject or style is mainly aimed at children under 13), "description": str, "tags": [str], '
            '"scenes": [{"who": "host" or "bolt", "countdown": bool, "reveal": bool, "say": str, "big": str (a number or 1-3 word label from that sentence), "image": str (a vivid description of the exact action in that sentence: who, what they are doing, place (use Indian settings and people where it fits), era, lighting; written in English; never name or depict a real identifiable person; no text in the picture)}]}\n'
            f"SOURCE ({title}):\n{source}")
        check = ask('Fact-check. Ignore questions and exclamations. Is every claim in SCRIPT supported by SOURCE? Return JSON {"ok": bool, "problems": [str]}.\n'
                    f"SCRIPT: {json.dumps([s.get('title')] + [x.get('say') for x in s.get('scenes', [])])}\nSOURCE: {source}")
        if check.get("ok") is True and s.get("scenes"):
            s["topic"] = title
            s["description"] += (f"\n\nSource: https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                                 " (CC BY-SA 4.0)\nAI voice; pictures are AI-generated illustrations, not real footage. #Shorts #Hindi #Facts")
            return s
        print("Rejected", title, check.get("problems"))
    if MODE == "trend":
        return None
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
                voice = "hi-IN-SwaraNeural" if sc.get("who") == "bolt" else VOICE
                await edge_tts.Communicate(sc["say"], voice, rate="+8%").save(str(f))
                files.append(f)
            return files
        except Exception as e:  # unofficial service: any failure is retried
            print("edge-tts failed:", e, flush=True)
            await asyncio.sleep(15 * (attempt + 1))
    return speak_offline(scenes, tmp)


def speak_offline(scenes, tmp):
    """Backup voice (Piper) that runs on the GitHub machine itself."""
    voice = "hi_IN-pratham-medium"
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


def shot(art, scene, t, dur, total_t, total, accent, index, level, last):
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
    who = scene.get("who", "host")
    if index == 0 and t < .5:  # shake on the hook
        im = im.rotate(math.sin(t * 60) * 2 * (.5 - t), resample=Image.BILINEAR, center=(W / 2, H / 2))
    shocked = bool(scene.get("reveal")) and t < 1.3
    if shocked:  # punch-in, shake and flash on the answer
        punch = max(0, 1 - t / .5)
        cw, ch = W / (1 + .25 * punch), H / (1 + .25 * punch)
        dx = math.sin(t * 70) * 25 * punch
        left, top = (W - cw) / 2 + dx * .3, (H - ch) / 2
        im = im.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))
    d = ImageDraw.Draw(im)
    if scene.get("countdown") and t > dur * .4:
        number = str(max(1, 3 - int((t - dur * .4) / (dur * .6) * 3)))
        d.text((W / 2, 620), number, font=font(420), fill=(255, 255, 255), anchor="mm",
               stroke_width=18, stroke_fill=(220, 30, 60))
    if shocked:
        f, lines = fit(d, scene["big"], 170, 940, 2)
        for n, line in enumerate(lines):
            d.text((W / 2, 420 + n * f.size * 1.2), line, font=f, fill=(255, 255, 255), anchor="ma",
                   stroke_width=16, stroke_fill=(220, 30, 60))
    accent = anim.BOLT_COLOR if who == "bolt" else anim.HOST_COLOR
    if index == 0:
        f, lines = fit(d, scene["big"].upper(), 150, 940, 2)
        for n, line in enumerate(lines):
            d.text((W / 2, 260 + n * f.size * 1.1 - 80 * max(0, 1 - t * 4)), line, font=f, fill=accent, anchor="ma",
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
    y, n = 1080, start
    for line in lines:
        x = (W - d.textlength(line, font=f)) / 2
        for word in line.split():
            d.text((x, y), word, font=f, fill=accent if n == current else (255, 255, 255),
                   stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textlength(word + " ", font=f)
            n += 1
        y += f.size * 1.25
    if last:
        anim.confetti(d, t, W)
    anim.cast(d, total_t, level, who, who == "bolt" or shocked)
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
    media.soundtrack(joined, lengths, mixed, scenes)
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(joined), "-f", "f32le",
                                   "-ac", "1", "-ar", str(FPS * 200), "-"])
    wave_data = np.frombuffer(raw, np.float32)
    chunks = wave_data[:len(wave_data) // 200 * 200].reshape(-1, 200)
    levels = np.sqrt((chunks ** 2).mean(axis=1))
    levels = np.clip(levels / max(np.percentile(levels, 95), 1e-6), 0, 1)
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
                level = float(levels[min(frames, len(levels) - 1)])
                im = shot(art[i], sc, t, dur, now, total, pal[1], i, level, i == len(scenes) - 1)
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
            "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": bool(s.get("for_kids")),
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
    today = time.strftime("%Y-%m-%d", time.gmtime())
    count = json.loads(DAILY.read_text()) if DAILY.exists() else {}
    made = count.get(today, 0)
    if MODE == "trend" and made >= MAX_PER_DAY - 1:  # keep one slot for 7 PM
        print("Enough videos for today")
        return
    s = make_script(done)
    if not s:
        print("No suitable trend right now")
        return
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        audio = media.dramatic_voice(s["scenes"], tmp) or asyncio.run(speak(s["scenes"], tmp))
        out = tmp / "short.mp4"
        render(s["scenes"], audio, out, tmp, media.images(s["scenes"]))
        upload(out, s)
    HISTORY.write_text(json.dumps(done + [s["topic"]], indent=1))
    DAILY.write_text(json.dumps({today: made + 1}))


if __name__ == "__main__":
    main()

"""Daily YouTube Short: topic -> script -> voice -> video -> upload."""
import asyncio, json, math, os, random, re, subprocess, sys, tempfile, time
from pathlib import Path

import requests
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import anim
import media
import motion
import trends

W, H, FPS = 1080, 1920, 30
MODELS = [os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), "gemini-3.5-flash-lite"]
PRIVACY = os.getenv("PRIVACY") or "private"
NICHE = os.getenv("NICHE", "popular fun topics: animals, food, games, cricket, football, films, cartoons, gadgets, space, everyday objects")
HISTORY = Path("history.json")
DAILY = Path("daily.json")
MODE = os.getenv("MODE") or "daily"
MAX_PER_DAY = int(os.getenv("MAX_PER_DAY") or 3)
SAFE = ("Light, cheerful and funny; never scary, dark or intimidating. Family-friendly only. Never religion, mythology, politics, elections, war, disasters, accidents, crime, deaths, health "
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


FORMATS = {
    "banter": "A funny banter: bolt has a silly wrong idea and host surprises him with the real answer.",
    "top3": "A fun TOP 3 countdown (number 3, then 2, then number 1 is the best surprise). bolt reacts to each.",
    "rather": "A WOULD YOU RATHER game for the viewer: two funny harmless choices, bolt picks, then a fun true twist.",
    "guess": "A GUESS IT game: three quick clues that get easier, then the answer. bolt makes funny wrong guesses.",
}
GAMES = ("rather", "guess")  # these need no source article


def write(lang, kind, topic, source):
    spoken = ("simple everyday Hindi in Devanagari script (Hinglish words welcome)" if lang == "hi"
              else "simple, casual English")
    facts = (f"Use ONLY facts in SOURCE.\nSOURCE ({topic}):\n{source}" if source else
             f"Theme: {topic}. Every factual statement must be well established and true.")
    return ask(
        f"Write a 25-35 second YouTube Short with two cartoon characters: 'host' and 'bolt', a cheeky little robot. "
        f"Format: {FORMATS[kind]} {SAFE} It must feel like entertainment, not a lesson. "
        "Line 1 hooks in under 8 words. Short punchy lines, 9-11 lines, at most 80 words. "
        "The end asks viewers to comment their answer or choice. "
        f"'say' is spoken in {spoken}. 'caption', 'big', title and description are ALWAYS in English. "
        "Exactly one line has \"countdown\": true (viewer guesses, counts 3, 2, 1) and the next has \"reveal\": true. "
        'Return JSON: {"title": str (max 80 chars), "for_kids": bool (true if mainly aimed at children under 13), '
        '"description": str, "tags": [str], "scenes": [{"who": "host" or "bolt", "countdown": bool, "reveal": bool, '
        '"say": str, "caption": str (short English version of say), "big": str (1-3 English words), '
        '"image": str (host lines: vivid funny action shot, in English), "image2": str (host lines: a different '
        'close-up of the same moment)}]}. Never name or draw a real person or a copyrighted character in images.\n'
        + facts)


def make_script(done, lang):
    kind = list(FORMATS)[(len(done) // 2) % len(FORMATS)]
    feed = trends.trending(UA, lang)
    topics = []
    if feed:
        topics = ask(f"TRENDING NOW (youtube lines show popular styles; never copy them):\n{chr(10).join(feed)}\n\n"
                     f"Pick up to 5 that would make a FUN entertaining video. {SAFE} For each give the exact English "
                     f"Wikipedia article title of the subject. Skip: {done[-200:]}. "
                     "Return a JSON list of strings, best first; [] if none are suitable.")
    print("Language:", lang, "Format:", kind, "Trending picks:", topics, flush=True)
    if MODE != "trend":
        extra = ask(f"Niche: {NICHE}. Suggest 6 specific English Wikipedia article titles that would be fun. "
                    f"{SAFE} Avoid: {done[-200:]}. Return a JSON list of strings.")
        random.shuffle(extra)
        topics += extra
    for topic in topics:
        source = ""
        if kind not in GAMES:
            source = wiki(topic)
            if len(source) < 2000:
                continue
        if topic in done:
            continue
        s = write(lang, kind, topic, source)
        lines = [s.get("title")] + [(x.get("say"), x.get("caption")) for x in s.get("scenes", [])]
        check = ask("Check this script. Ignore questions, jokes and choices. Is every factual claim true"
                    + (" and supported by SOURCE" if source else " and any riddle answer correct")
                    + f', and is it all cheerful and family-friendly? Return JSON {{"ok": bool, "problems": [str]}}.\n'
                    f"SCRIPT: {json.dumps(lines, ensure_ascii=False)}\nSOURCE: {source}")
        if check.get("ok") is True and s.get("scenes"):
            s["topic"] = topic
            if source:
                s["description"] += f"\n\nSource: https://en.wikipedia.org/wiki/{topic.replace(' ', '_')} (CC BY-SA 4.0)"
            s["description"] += "\nAI voice; pictures are AI-generated illustrations. #Shorts"
            return s
        print("Rejected", topic, check.get("problems"))
    if MODE == "trend":
        return None
    raise RuntimeError("No script passed the check; nothing uploaded.")


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out)


async def speak(scenes, tmp, lang):
    import edge_tts
    host, bolt = (("hi-IN-MadhurNeural", "hi-IN-SwaraNeural") if lang == "hi"
                  else ("en-US-AndrewNeural", "en-US-AnaNeural"))
    for attempt in range(3):
        try:
            files = []
            for i, sc in enumerate(scenes):
                f = tmp / f"{i}.mp3"
                voice = bolt if sc.get("who") == "bolt" else host
                await edge_tts.Communicate(sc["say"], voice, rate="+10%").save(str(f))
                files.append(f)
            return files
        except Exception as e:  # unofficial service: any failure is retried
            print("edge-tts failed:", e, flush=True)
            await asyncio.sleep(15 * (attempt + 1))
    return speak_offline(scenes, tmp, lang)


def speak_offline(scenes, tmp, lang):
    """Backup voice (Piper) that runs on the GitHub machine itself."""
    voice = "hi_IN-pratham-medium" if lang == "hi" else "en_US-ljspeech-medium"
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


def overlay(im, scene, t, dur, total_t, total, level, index, last):
    """Captions, countdown, answer card and characters on top of the moving picture."""
    d = ImageDraw.Draw(im)
    who = scene.get("who", "host")
    accent = anim.BOLT_COLOR if who == "bolt" else anim.HOST_COLOR
    revealed = bool(scene.get("reveal"))
    if index == 0 or revealed:
        pop = 1 + .35 * max(0, 1 - t * 6)
        f, lines = fit(d, scene["big"].upper(), int(130 * pop), 960, 2)
        for n, line in enumerate(lines):
            d.text((W / 2, 330 + n * f.size * 1.15), line, font=f, fill=accent, anchor="mm",
                   stroke_width=12, stroke_fill=(20, 20, 40))
    if scene.get("countdown") and t > dur * .4:
        step = (t - dur * .4) / (dur * .6) * 3
        number = str(max(1, 3 - int(step)))
        d.text((W / 2, 640), number, font=font(int(300 + 120 * (1 - step % 1))), fill=(255, 255, 255),
               anchor="mm", stroke_width=16, stroke_fill=(120, 60, 230))
    words = scene.get("caption", scene["say"]).upper().split()
    weights = [len(w) + 2 for w in words]
    goal, acc, current = t / dur * sum(weights), 0, len(words) - 1
    for n, wt in enumerate(weights):
        acc += wt
        if acc >= goal:
            current = n
            break
    start = current // 3 * 3  # three words at a time, popping in
    age = t - dur * sum(weights[:start]) / sum(weights)
    f, lines = fit(d, " ".join(words[start:start + 3]), int(90 * (1 + .22 * max(0, 1 - age * 8))), 940, 2)
    y, n = 1150, start
    for line in lines:
        x = (W - d.textlength(line, font=f)) / 2
        for word in line.split():
            if n == current:
                box = d.textbbox((x, y), word, font=f)
                d.rounded_rectangle([box[0] - 16, box[1] - 14, box[2] + 16, box[3] + 16], 24, fill=accent)
                d.text((x, y), word, font=f, fill=(20, 20, 40))
            else:
                d.text((x, y), word, font=f, fill=(255, 255, 255), stroke_width=9, stroke_fill=(20, 20, 40))
            x += d.textlength(word + " ", font=f)
            n += 1
        y += f.size * 1.35
    if last or revealed:
        anim.confetti(d, t, W)
    anim.cast(d, total_t, level, who, who == "bolt" and t < 1.2)
    d.rectangle([0, 0, W * total_t / total, 14], fill=accent)
    return im


def render(scenes, audio, out, tmp, art=None):
    """art: one (picture A, picture B) pair per scene."""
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
    art = art or [(None, None)] * len(scenes)
    flat = motion.prepare([x for pair in art for x in pair])
    layers = [flat[i:i + 2] for i in range(0, len(flat), 2)]
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(mixed), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)],
        stdin=subprocess.PIPE)
    frames, previous, outgoing, shot_id = 0, None, None, None
    for i, (sc, dur) in enumerate(zip(scenes, lengths)):
        end = round((done + dur) * FPS)
        while frames < end:
            now = frames / FPS
            t = max(now - done, 0)
            half = dur / 2
            b = int(t >= half and layers[i][1] is not layers[i][0])
            layer = layers[i][b]
            if layer:
                if id(layer) != shot_id:  # new picture: swipe from the last one
                    outgoing, shot_id, changed = previous, id(layer), now
                k = min((t - b * half) / half, 1) if layers[i][1] is not layers[i][0] else min(t / dur, 1)
                punch = .12 * max(0, 1 - t * 3) if sc.get("reveal") else 0
                previous = motion.view(layer, k, i * 2 + b, punch)
                swipe = (now - changed) / .22
                im = motion.whip(outgoing, previous, swipe) if outgoing and swipe < 1 else previous.copy()
                level = float(levels[min(frames, len(levels) - 1)])
                im = overlay(im, sc, t, dur, now, total, level, i, i == len(scenes) - 1)
            else:
                im = frame(sc, i, len(scenes), t, dur, now, total, pal)
            enc.stdin.write(im.tobytes())
            frames += 1
        done += dur
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")


def upload(path, s, token):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=token,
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


def to_hindi(script):
    """Same video for the Hindi channel: new voice lines, same pictures and English captions."""
    lines = [x["say"] for x in script["scenes"]]
    t = ask("Adapt this comedy script for Indian viewers. Keep every fact and the same number of lines. "
            "Lines must be casual spoken Hindi in Devanagari (Hinglish words welcome). Also give a title and "
            "description in Hinglish using English letters. Return JSON "
            '{"lines": [str], "title": str, "description": str}.\n'
            f"TITLE: {script['title']}\nLINES: {json.dumps(lines)}")
    if len(t["lines"]) != len(lines):
        raise ValueError("translation changed the number of lines")
    scenes = [dict(x, say=say) for x, say in zip(script["scenes"], t["lines"])]
    credits = script["description"][script["description"].find("\n\nSource:"):] \
        if "\n\nSource:" in script["description"] else "\nAI voice; pictures are AI-generated illustrations. #Shorts"
    return dict(script, scenes=scenes, title=t["title"], description=t["description"] + credits)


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
    # Main channel is Hindi; adding YT_REFRESH_TOKEN_EN switches on the English channel too.
    channels = [(os.getenv("MAIN_LANGUAGE") or "hi", os.environ["YT_REFRESH_TOKEN"])]
    if os.getenv("YT_REFRESH_TOKEN_EN"):
        channels = [("hi", os.environ["YT_REFRESH_TOKEN"]), ("en", os.environ["YT_REFRESH_TOKEN_EN"])]
    print("Channels:", [lang for lang, _ in channels], flush=True)
    base_lang = "en" if any(lang == "en" for lang, _ in channels) else "hi"
    s = make_script(done, base_lang)
    if not s:
        print("No suitable trend right now")
        return
    art, uploaded, failed = media.images(s["scenes"]), 0, []
    for lang, token in channels:
        try:
            version = to_hindi(s) if lang == "hi" and base_lang == "en" else s
            with tempfile.TemporaryDirectory() as t:
                tmp = Path(t)
                audio = (media.dramatic_voice(version["scenes"], tmp, lang)
                         or asyncio.run(speak(version["scenes"], tmp, lang)))
                out = tmp / "short.mp4"
                render(version["scenes"], audio, out, tmp, art)
                print("Uploading the", lang, "video", flush=True)
                upload(out, version, token)
            uploaded += 1
        except Exception as e:  # one channel failing must not block the other
            print(lang, "channel failed:", type(e).__name__, e, flush=True)
            failed.append(lang)
    if uploaded:
        HISTORY.write_text(json.dumps(done + [s["topic"]], indent=1))
        DAILY.write_text(json.dumps({today: made + 1}))
    if failed:
        sys.exit("Failed for: " + ", ".join(failed))


if __name__ == "__main__":
    main()

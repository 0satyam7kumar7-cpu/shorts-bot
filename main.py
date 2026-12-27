"""Daily YouTube Short: topic -> script -> voice -> video -> upload."""
import asyncio, json, math, os, random, re, subprocess, sys, tempfile, time
from pathlib import Path

import requests
import media
import trends
from studio import render as studio

MODELS = [os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), "gemini-3.5-flash-lite"]
PRIVACY = os.getenv("PRIVACY") or "private"
NICHE = os.getenv("NICHE", "how everyday things work: technology, gadgets, internet, space, the body, money, food, sport, vehicles")
HISTORY = Path("history.json")
DAILY = Path("daily.json")
MODE = os.getenv("MODE") or "daily"
MAX_PER_DAY = int(os.getenv("MAX_PER_DAY") or 3)
SAFE = ("Light, cheerful and funny; never scary, dark or intimidating. Family-friendly only. Never religion, mythology, politics, elections, war, disasters, accidents, crime, deaths, health "
        "scares, gambling or adult themes. Famous people are fine only for their public achievements: no rumours, "
        "private life, controversies or insults.")
UA = {"User-Agent": "shorts-bot/1.0 (https://github.com/0satyam7kumar7-cpu/shorts-bot)"}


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


PROPS = ("gpu chip phone coins rocket brain train burger robot army screen bulb globe clock chart mystery trophy "
         "books tree car football bat heart server battery magnifier lock").split()
ACTIONS = "drop spin bounce grow shake fly".split()


def write(lang, topic, source):
    spoken = ("simple everyday Hindi in Devanagari script (Hinglish words welcome)" if lang == "hi"
              else "simple, casual English")
    s = ask(
        f"Write a 30-40 second YouTube Short that tells one surprising fact or explains how something works, about {topic}, shown as a 3D cartoon "
        f"on a workshop table. Use ONLY facts in SOURCE. {SAFE} "
        "8-10 short lines, at most 85 words. Line 1 is a curious hook. Explain with everyday comparisons "
        "(a CPU is one smart worker, a GPU is an army of small ones). The last line leads back to line 1. "
        f"Each line is one shot. 'say' is spoken in {spoken}. 'caption', labels, title and description are English. "
        f"For each shot choose the object that best SHOWS the line. prop and prop2 must come from: {', '.join(PROPS)}. "
        "prop2 is optional, only to compare two things. 'army' means many workers, 'mystery' a question box. "
        f"action is one of: {', '.join(ACTIONS)}. Use many different props. "
        'Return JSON: {"title": str (max 80 chars), "for_kids": bool, "description": str, "tags": [str], "scenes": '
        '[{"say": str, "caption": str, "key": str (one important word from caption), "prop": str, "prop2": str, '
        '"action": str, "label": str (max 10 chars, may be empty), "label2": str}]}\n'
        f"SOURCE ({topic}):\n{source}")
    for x in s.get("scenes", []):
        x["who"] = "host"
    return s


def make_script(done, lang):
    feed = trends.trending(UA, lang)
    topics = []
    if feed:
        topics = ask(f"TRENDING NOW (youtube lines show popular styles; never copy them):\n{chr(10).join(feed)}\n\n"
                     f"Pick up to 5. Prefer, in this order: technology being talked about now (like GPUs, AI, phones, space); famous people in the news for an achievement; other things clearly in the news. Each pick must come from an item above; never pick a generic subject just to fill the list. {SAFE} For each give the exact English "
                     f"Wikipedia article title of the subject. Skip: {done[-200:]}. "
                     "Return a JSON list of strings, best first; [] if none are suitable.")
    print("Language:", lang, "Trending picks:", topics, flush=True)
    if MODE != "trend":
        extra = ask(f"Niche: {NICHE}. Suggest 6 specific English Wikipedia article titles that would make a great how-it-works video. "
                    f"{SAFE} Avoid: {done[-200:]}. Return a JSON list of strings.")
        random.shuffle(extra)
        topics += extra
    for topic in topics:
        source = wiki(topic)
        if len(source) < 2000 or topic in done:
            continue
        s = write(lang, topic, source)
        lines = [s.get("title")] + [(x.get("say"), x.get("caption")) for x in s.get("scenes", [])]
        check = ask("Check this script. Ignore questions, jokes and choices. Is every factual claim true"
                    + (" and supported by SOURCE (simple comparisons are fine)")
                    + f', and is it all cheerful and family-friendly? Return JSON {{"ok": bool, "problems": [str]}}.\n'
                    f"SCRIPT: {json.dumps(lines, ensure_ascii=False)}\nSOURCE: {source}")
        if check.get("ok") is True and s.get("scenes"):
            s["topic"] = topic
            s["description"] += f"\n\nSource: https://en.wikipedia.org/wiki/{topic.replace(' ', '_')} (CC BY-SA 4.0)"
            s["description"] += "\nAI voice; 3D animation made with code. #Shorts"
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


def render(scenes, audio, out, tmp, theme):
    lengths = [duration(a) for a in audio]
    inputs = [x for a in audio for x in ("-i", str(a))]
    joined, mixed = tmp / "voice.wav", tmp / "mix.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
                    f"concat=n={len(audio)}:v=0:a=1", str(joined)], check=True)
    media.soundtrack(joined, lengths, mixed, scenes)
    shots = []
    for sc, length in zip(scenes, lengths):
        shot = {k: str(sc.get(k) or "") for k in ("caption", "key", "prop", "prop2", "action", "label", "label2")}
        shot["label"], shot["label2"] = shot["label"][:12].upper(), shot["label2"][:12].upper()
        shot["prop"] = shot["prop"] if shot["prop"] in PROPS else "mystery"
        shot["prop2"] = shot["prop2"] if shot["prop2"] in PROPS else ""
        shot["d"] = length
        shots.append(shot)
    studio.render({"theme": theme, "shots": shots}, mixed, out)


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
    t = ask("Adapt this explainer script for Indian viewers. Keep every fact and the same number of lines. "
            "Lines must be casual spoken Hindi in Devanagari (Hinglish words welcome). Also give a title and "
            "description in Hinglish using English letters. Return JSON "
            '{"lines": [str], "title": str, "description": str}.\n'
            f"TITLE: {script['title']}\nLINES: {json.dumps(lines)}")
    if len(t["lines"]) != len(lines):
        raise ValueError("translation changed the number of lines")
    scenes = [dict(x, say=say) for x, say in zip(script["scenes"], t["lines"])]
    credits = script["description"][script["description"].find("\n\nSource:"):] \
        if "\n\nSource:" in script["description"] else "\nAI voice; 3D animation made with code. #Shorts"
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
    uploaded, failed = 0, []
    for lang, token in channels:
        try:
            version = to_hindi(s) if lang == "hi" and base_lang == "en" else s
            with tempfile.TemporaryDirectory() as t:
                tmp = Path(t)
                audio = (media.dramatic_voice(version["scenes"], tmp, lang)
                         or asyncio.run(speak(version["scenes"], tmp, lang)))
                out = tmp / "short.mp4"
                render(version["scenes"], audio, out, tmp, len(done))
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

"""Daily YouTube Short: topic -> script -> voice -> video -> upload."""
import asyncio, json, math, os, random, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import requests
import numpy as np

import broll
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
        "private life, controversies or insults. Video games are fine for their records, technology, maps and "
        "making-of; never describe the crime or violence in them.")
UA = {"User-Agent": "shorts-bot/1.0 (https://github.com/0satyam7kumar7-cpu/shorts-bot)"}


def ask(prompt):
    """Call Gemini and return parsed JSON."""
    err = None
    for attempt, model in enumerate(MODELS * 5):
        if attempt >= len(MODELS):  # busy or rate-limited: wait longer each round, about 12 minutes in all
            time.sleep((0, 20, 45, 90, 180)[attempt // len(MODELS)])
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
         "books tree car football bat heart server battery magnifier lock laptop tv camera mic moneybag crown medal "
         "cricket dog cat horse satellite planet drone bus airplane house pizza icecream apple headphones gamepad "
         "windmill volcano pyramid bicycle fire water helicopter ship ufo dinosaur elephant lion fish penguin guitar drum "
         "watch radio ticket megaphone gift key umbrella diamond hourglass calendar console sportscar mountain tennis "
         "auto scooter earth mars jupiter saturn uranus sun octopus stopwatch telescope microscope magnet vr treasure solar balloon").split()
ENVS = "city park stadium space lab classroom beach snow night desert stage underwater bedroom arena quizshow podium market rooftop".split()
CAMERAS = "drone push orbit track low top pull crane closeup dolly spin".split()
MOVES = "talk wave point think cheer jump walk run".split()
ACTIONS = "drop spin bounce grow shake fly crash roll assemble launch slam heartbeat".split()
MECHANISMS = "cpu gpu ram internet wifi battery engine rocket camera touchscreen ai speaker phone".split()
PHONE_PARTS = "p_open p_screen p_chip p_camera p_battery p_sound p_close".split()  # for hand-written scripts
FIELDS = ("side", "point", "mechanism", "caption", "env", "camera", "who", "move", "prop", "prop2", "action", "label", "label2")


NOTES = json.loads(Path("notes.json").read_text()) if Path("notes.json").exists() else {}
HOT = os.getenv("HOT") == "true"
HOT_STYLE = ("OVERRIDE the length: 9-10 lines, 65-80 words in total, about 30 seconds. Line 1 is at most 9 words and "
             "opens straight on the biggest number or most famous name in SOURCE, with no setup. Every line adds "
             "something new; cut filler praise. The second-last line asks viewers a simple question to answer in "
             "comments. The title begins with the name people search for. ")


# topics that must always show their "how it works" diagram
NEEDS = {
    "cpu": r"central processing unit|\bcpu\b|microprocessor|snapdragon|ryzen|intel core",
    "gpu": r"graphics processing|graphics card|\bgpu\b|nvidia|geforce|radeon",
    "ram": r"random.access memory|(?-i:\bRAM\b)",
    "internet": r"\binternet\b|packet switching|submarine.*cable|\b5g\b",
    "wifi": r"wi-?fi|wireless lan|router",
    "battery": r"battery|lithium|power bank",
    "engine": r"internal combustion|petrol engine|four.stroke|motorcycle engine",
    "rocket": r"\brocket|spacex|starship|\bisro\b|falcon 9|launch vehicle|chandrayaan|gaganyaan",
    "camera": r"\bcameras?\b|image sensor|photography",
    "touchscreen": r"touch ?screen",
    "ai": r"artificial intelligence|neural network|machine learning|chatgpt|deep learning|language model|google gemini",
    "speaker": r"loudspeaker|headphones|earbuds|smart speaker",
    "phone": r"smartphone|\biphone\b|galaxy s\d|motorola signature|oneplus \d|iqoo \d|xiaomi \d",
}


# The formats take turns, so two videos in a row never look or play the same.
FORMATS = ["story", "countdown"]  # informative only: the owner dropped guessing and contest videos
FORMAT_RULES = {
    "story": "",
    "guess": ("FORMAT 'GUESS IT': viewers guess what SOURCE is about before it is revealed. Return also 'answer' (the name, "
              "max 18 chars). Never say, caption, title or headline the answer or an obvious part of it before the reveal. "
              "Line 1 dares the viewer to guess. Then 3 clue lines from hardest to easiest, each with clue: true and a label "
              "of at most 14 chars summing up the clue. Then one line asking for the final guess with countdown: true. Then "
              "one line naming the answer with reveal: true and a prop showing it, then 3-4 lines of surprising facts, and a "
              "last line asking who got it right. "),
    "versus": ("FORMAT 'VERSUS': a fair contest between the two subjects in SOURCE. Return also 'sides': [name A, name B] "
               "(max 10 chars each) and 'pair': [prop for A, prop for B] from the prop list. Line 1 sets up the fight. Then "
               "exactly 3 rounds of 2 lines: a question, then the answer with both real numbers or facts, with point: 'a' or "
               "'b' for that round's winner. Mark lines about one side with side: 'a' or 'b'. The last line names the winner "
               "and asks which side the viewer picks. Compare only what SOURCE states for BOTH. Use env arena. "),
    "countdown": ("FORMAT 'COUNTDOWN': a top 3 from #3 to #1, ranked only by something SOURCE states. Line 1 promises the "
                  "best is at the end. The 3 items get 3 lines each, with rank: 3, then rank: 2, then rank: 1; the first line "
                  "of each has a label of at most 10 chars naming the item and a prop showing it. A last line asks what the "
                  "viewer would have put first. Use env podium for most lines. "),
}


def pick_format(done, topic):
    if needed(topic):  # the how-it-works diagrams belong to the story format
        return "story"
    return os.getenv("FORMAT") or FORMATS[len(done) % len(FORMATS)]


def needed(topic):
    return next((k for k, pattern in NEEDS.items() if re.search(pattern, topic, re.I)), "")


def write(lang, topic, source, fmt="story"):
    spoken = ("simple everyday Hindi in Devanagari script (Hinglish words welcome)" if lang == "hi"
              else "simple, casual English")
    s = ask(
        f"Write and direct a 35-45 second 3D cartoon YouTube Short about {topic}. Use ONLY facts in SOURCE. {SAFE} "
        "Make it a gripping mini story. Line 1 is a surprising true statement or a vivid question about one "
        "specific detail, never starting with 'Do you know'. Then build curiosity, give 2-3 surprising facts "
        "and a payoff. The last line is a new, short thought that links back to the hook without repeating it. "
        "Talk about the subject only: never mention the video, the characters, the place, or lines like "
        "'let us go to the lab'. Never imply a link between two facts that SOURCE does not state (for example, "
        "who did something first). 10-12 short lines, 85-105 words in total. Line 1 is at most 10 words and opens on the biggest "
        "number or most famous name. "
        "The boy and the girl talk to each other like two excited friends: one asks or reacts, the other answers; "
        "give each at least 4 lines, in natural spoken language. "
        ""
        f"Each line is one shot. 'say' is spoken in {spoken}. 'caption' is natural, correct English with "
        "punctuation, matching the line, at most 12 words. Headline, labels, title and description are English. "
        f"Direct every shot like a film: env from {ENVS} (keep the same place for 3-4 shots, use at least 3 places); "
        f"camera from {CAMERAS} (shot 1 is 'drone', flying down from the sky; never the same twice in a row); "
        "who is 'boy', 'girl' or '' (a character stands there explaining or reacting, in most shots); "
        f"move from {MOVES}; prop from {PROPS} shows what the line is about; prop2 optional, only to compare; "
        "'army' means many workers, 'mystery' a question box; vary the props. "
        f"mechanism is normally ''. Only when the video explains how one of these works, set it to that name from "
        f"{MECHANISMS} on 2-5 neighbouring lines (never line 1) whose words match the animated diagram. "
        f"action from {ACTIONS}. Use env, camera, move, prop and action names exactly as listed, never others. "
        + ("Every 'say' must be written in Devanagari script, not in English letters. " if lang == "hi" else "") +
        'Return JSON: {"title": str (max 80 chars), "headline": str (max 6 words), "for_kids": bool, '
        '"description": str, "tags": [str], "scenes": [{"say": str, "caption": str, "env": str, "camera": str, '
        '"who": str, "move": str, "prop": str, "prop2": str, "action": str, "label": str (max 10 chars or empty), '
        '"label2": str, "mechanism": str}]}\n'
        + FORMAT_RULES[fmt]
        + ("A scene may also carry: clue, countdown, reveal (bool), rank (int), point, side ('a', 'b' or ''). " if fmt != "story" else "")
        + ("Real footage is what viewers want: add clip, an English stock-video search of 2-3 plain words, to EVERY line "
           "that real life can show (like 'tiger walking forest', 'hands using smartphone', 'rocket launch'). Ask for things "
           "that move. The first word names the main subject. Never a person's name, brand, team or match. " if os.getenv("BROLL") == "true" else "")
        + ("Use actions crash, roll, assemble, launch, slam and heartbeat where they suit the object. ")
        + (HOT_STYLE if HOT and fmt == "story" else "")
        + (f"REQUIRED: set mechanism to '{needed(topic)}' on 3 neighbouring lines (from line 3) that explain how it "
           "works, in words SOURCE supports. " if needed(topic) else "") +
        f"SOURCE ({topic}):\n{source}")
    must, scenes = needed(topic), s.get("scenes", [])
    if must and not any(x.get("mechanism") == must for x in scenes):  # the writer forgot it
        for x in scenes[2:5]:
            x["mechanism"] = must
    for x in s.get("scenes", []):
        x["who_says"] = x.get("who")  # character shown on screen
        x["who"] = "bolt" if x.get("who") == "girl" else "host"  # two voices
    return s


def devanagari(script):
    text = "".join(str(x.get("say")) for x in script.get("scenes", []))
    hindi = sum("\u0900" <= c <= "\u097f" for c in text)
    return hindi > sum(c.isascii() and c.isalpha() for c in text)


def make_script(done, lang, subject="", forced=""):
    ready = json.loads(Path("scripts.json").read_text()) if Path("scripts.json").exists() else {}
    if forced in ready and lang == "hi":  # a script written and fact-checked beforehand
        s = dict(ready[forced], topic=forced)
        for x in s["scenes"]:
            x["who_says"], x["who"] = x["who"], "bolt" if x["who"] == "girl" else "host"
        return s
    feed = [] if subject or forced else trends.trending(UA, lang)
    topics = []
    if feed:
        topics = ask(f"TRENDING NOW (youtube lines show popular styles; never copy them):\n{chr(10).join(feed)}\n\n"
                     f"Pick up to 5. Indian viewers love: video games, technology (GPUs, AI, phones), cricket and sport, movies and shows, space, famous people in the news for an achievement. Mix these and favour what is hottest right now. Every pick must matter to young viewers in India; skip foreign names they are unlikely to know. Each pick must come from an item above; never pick a generic subject just to fill the list. {SAFE} For each give the exact English "
                     f"Wikipedia article title of the subject, written in English letters even if the item is in Hindi. Skip: {done[-200:]}. "
                     "Return a JSON list of strings, best first; [] if none are suitable.")
    print("Language:", lang, "Trending picks:", topics, flush=True)
    if forced:
        topics = [forced]
    elif MODE != "trend":
        extra = ask(f"Niche: {subject or random.choice(SUBJECTS)}. Suggest 6 specific English Wikipedia article titles that that Indian viewers would enjoy in a facts video. "
                    f"{SAFE} Avoid: {done[-200:]}. Return a JSON list of strings.")
        random.shuffle(extra)
        topics += extra
    for topic in topics:
        note = NOTES.get(topic, "")
        source = (note + "\n\n" if note else "") + wiki(topic)
        if (len(source) < 2000 and not note) or (topic in done and not forced):
            continue
        fmt, pages = pick_format(done, topic), [topic]
        if fmt == "versus":
            rival = ask(f"Name the one most natural, friendly rival to compare with '{topic}' (same kind of thing). {SAFE} "
                        'Return JSON {"title": exact English Wikipedia article title, or "" if nothing fits}').get("title")
            other = wiki(rival) if rival else ""
            if len(other) < 2000:
                fmt = "story"
            else:
                pages.append(rival)
                source = f"SUBJECT A: {topic}\n{source[:9000]}\n\nSUBJECT B: {rival}\n{other[:9000]}"
        for fmt in dict.fromkeys([fmt, "story"]):  # if a game format fails the check, tell it as a story
            for attempt in range(3):  # Hindi in English letters is pronounced badly
                s = write(lang, topic, source, fmt)
                if isinstance(s, list):  # the reply is sometimes wrapped in a list
                    s = s[0] if s else {}
                if lang != "hi" or devanagari(s):
                    break
                print("Script was not in Devanagari, writing again", flush=True)
            lines = [s.get("title")] + [(x.get("say"), x.get("caption")) for x in s.get("scenes", [])]
            check = ask("Check this script. Ignore questions, jokes and choices. Is every factual claim true"
                        + (" and supported by SOURCE (simple comparisons are fine)")
                        + f'? Every number, count and date must match SOURCE exactly, in both the spoken line and the caption. Also'
                        f' is it all cheerful and family-friendly? Return JSON {{"ok": bool, "problems": [str]}}.\n'
                        f"SCRIPT: {json.dumps(lines, ensure_ascii=False)}\nSOURCE: {source}")
            if isinstance(check, list):
                check = check[0] if check else {}
            if check.get("ok") is True and s.get("scenes"):
                break
        if check.get("ok") is True and s.get("scenes"):
            s["topic"], s["format"] = topic, fmt
            if "Grand Theft Auto" in topic or note:  # general-audience news, not made for children
                s["for_kids"] = False
            links = " and ".join(f"https://en.wikipedia.org/wiki/{x.replace(' ', '_')}" for x in pages)
            s["description"] += f"\n\nSource: {links} (CC BY-SA 4.0)"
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


def mouth(path):
    """Loudness 12 times a second, to move the character's mouth."""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
                                   "-ar", "12000", "-"])
    x = np.frombuffer(raw, np.float32)
    rms = [float(np.sqrt((x[i:i + 1000] ** 2).mean())) for i in range(0, len(x), 1000)]
    top = max(rms + [1e-6])
    return [round(v / top, 2) for v in rms] or [0]


def render(script, audio, out, tmp, variant):
    scenes = script["scenes"]
    lengths = [duration(a) for a in audio]
    inputs = [x for a in audio for x in ("-i", str(a))]
    joined, mixed = tmp / "voice.wav", tmp / "mix.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
                    f"concat=n={len(audio)}:v=0:a=1", str(joined)], check=True)
    names = broll.attach(scenes, lengths, tmp)  # real stock clips for the shots that ask for one
    if names:
        script["description"] += "\nStock footage from Pixabay: " + ", ".join(names)
    media.soundtrack(joined, lengths, mixed, scenes, script.get("format") or "story")
    shots, rank = [], 0
    for i, (sc, clip, length) in enumerate(zip(scenes, audio, lengths)):
        shot = {k: str(sc.get(k) or "") for k in FIELDS}
        shot["who"] = str(sc.get("who_says") or "")
        shot["who"] = shot["who"] if shot["who"] in ("boy", "girl") else ""
        shot["env"] = shot["env"] if shot["env"] in ENVS else "city"
        opening = {"guess": "dolly", "versus": "push", "countdown": "orbit"}.get(script.get("format"), "drone")
        shot["camera"] = opening if i == 0 else shot["camera"] if shot["camera"] in CAMERAS else "push"
        if script.get("format") not in (None, "story") and shot["camera"] not in ("push", "orbit", "pull", "track", "dolly"):
            shot["camera"] = "push"  # close angles would cut off the game pieces
        shot["prop"] = shot["prop"] if shot["prop"] in PROPS else "mystery"
        shot["prop2"] = shot["prop2"] if shot["prop2"] in PROPS else ""
        shot["mechanism"] = shot["mechanism"] if shot["mechanism"] in MECHANISMS + PHONE_PARTS and i else ""
        if shot["mechanism"] in MECHANISMS:
            shot["label"] = shot["label2"] = ""  # the diagram has its own labels
        shot["label"], shot["label2"] = shot["label"][:12].upper(), shot["label2"][:12].upper()
        shot["point"] = shot["point"] if shot["point"] in ("a", "b") else ""
        shot["side"] = shot["side"] if shot["side"] in ("a", "b") else ""
        for k in ("clue", "countdown", "reveal"):
            shot[k] = sc.get(k) is True
        first = rank
        rank = int(sc["rank"]) if str(sc.get("rank")) in ("1", "2", "3") else rank
        shot["rank"], shot["name"] = rank, shot["label"] if rank != first else ""
        shot["d"], shot["levels"] = length, mouth(clip)
        shot["clip_dir"] = sc.get("clip_dir", "")
        shots.append(shot)
    pair = [x for x in script.get("pair") or [] if x in PROPS]
    studio.render({"format": script.get("format") or "story", "variant": variant, "answer": str(script.get("answer") or "")[:18],
                   "sides": [str(x)[:10] for x in script.get("sides") or ["A", "B"]][:2],
                   "pair": pair if len(pair) == 2 else ["mystery", "mystery"], "headline": str(script.get("headline") or ""), "shots": shots}, mixed, out)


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
    if os.getenv("PUBLISH_AT"):  # YouTube makes it public at this time
        body["status"].update(privacyStatus="private", publishAt=os.environ["PUBLISH_AT"])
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


SUBJECTS = ["technology people are discussing now, like GPUs, AI chips, phones and the internet",
            "famous achievers and their public achievements", "space exploration", "amazing animals",
            "cricket and sport records", "inventions that changed daily life"]
OUT = Path("out")


def channel_list():
    # Main channel is Hindi; adding YT_REFRESH_TOKEN_EN switches on the English channel too.
    channels = [(os.getenv("MAIN_LANGUAGE") or "hi", os.environ["YT_REFRESH_TOKEN"])]
    if os.getenv("YT_REFRESH_TOKEN_EN"):
        channels = [("hi", os.environ["YT_REFRESH_TOKEN"]), ("en", os.environ["YT_REFRESH_TOKEN_EN"])]
    return channels


def publish_saved(channels):
    """Upload videos that an earlier preview run made and saved."""
    tokens, failed = dict(channels), 0
    only = [x.strip() for x in (os.getenv("ONLY") or "").split(",") if x.strip()]
    for meta in sorted(OUT.glob("*.json")):
        if only and meta.stem not in only:
            continue
        s = json.loads(meta.read_text())
        try:
            upload(meta.with_suffix(".mp4"), s, tokens[s["lang"]])
        except Exception as e:
            print(meta.stem, "upload failed:", e, flush=True)
            failed += 1
    if failed:
        sys.exit(f"{failed} uploads failed")


def make_one(done, channels, subject, preview, number, forced=""):
    base_lang = "en" if any(lang == "en" for lang, _ in channels) else "hi"
    s = make_script(done, base_lang, subject, forced)
    if not s:
        return None
    ok = []
    mine = [("opinion", "मेरा तो मानना है, ये कमाल की चीज़ है।", "I think this is just amazing."),
            ("comment", "आपको क्या लगता है? Comment में बताओ।", "What do you think? Tell me in the comments.")]
    if base_lang == "hi" and s.get("scenes") and not any(x.get("voice") for x in s["scenes"]):
        for name, say, caption in mine:  # the video ends in the owner's own voice
            if (Path("voice") / f"{name}.wav").exists():
                s["scenes"].append(dict(s["scenes"][-1], say=say, caption=caption, voice=name, label="", mechanism="",
                                        clip=next((x["clip"] for x in reversed(s["scenes"]) if x.get("clip")), ""),
                                        who="host", who_says="boy", clue=False, countdown=False, reveal=False, point=""))
    for lang, token in channels:
        try:
            version = to_hindi(s) if lang == "hi" and base_lang == "en" else s
            for sc in version["scenes"]:
                print("LINE", sc.get("caption"), "|", sc.get("env"), sc.get("prop"), flush=True)
            with tempfile.TemporaryDirectory() as t:
                tmp = Path(t)
                audio = (media.dramatic_voice(version["scenes"], tmp, lang)
                         or asyncio.run(speak(version["scenes"], tmp, lang)))
                for i, sc in enumerate(version["scenes"]):  # the owner's own recording replaces the AI line
                    mine = Path("voice") / f"{sc.get('voice')}.wav"
                    if sc.get("voice") and lang == "hi" and mine.exists():
                        audio[i] = mine.resolve()
                        if "own voice" not in version["description"]:
                            version["description"] += "\nSome lines are in my own voice."
                if preview:
                    OUT.mkdir(exist_ok=True)
                    name = f"{number}-{lang}"
                    render(version, audio, OUT / f"{name}.mp4", tmp, len(done))
                    (OUT / f"{name}.json").write_text(json.dumps(dict(version, lang=lang), ensure_ascii=False))
                    print("Saved preview", name, "-", version["title"], flush=True)
                else:
                    out = tmp / "short.mp4"
                    render(version, audio, out, tmp, len(done))
                    try:
                        upload(out, version, token)
                    except Exception:  # keep the video, so it can be uploaded later with publish_run
                        OUT.mkdir(exist_ok=True)
                        shutil.copy(out, OUT / f"{number}-{lang}.mp4")
                        (OUT / f"{number}-{lang}.json").write_text(json.dumps(dict(version, lang=lang), ensure_ascii=False))
                        print("Upload refused; video saved as", f"{number}-{lang}", flush=True)
                        raise
            ok.append(lang)
        except Exception as e:  # one failure must not block the rest
            print(lang, "channel failed:", type(e).__name__, e, flush=True)
    return s["topic"] if ok else False


def main():
    missing = [k for k in ("GEMINI_API_KEY", "YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
               if not os.getenv(k)]
    if missing:
        sys.exit("Missing GitHub secrets: " + ", ".join(missing))
    channels = channel_list()
    if os.getenv("PUBLISH_RUN"):
        return publish_saved(channels)
    preview = os.getenv("PREVIEW") == "true"
    picked = [x for x in (os.getenv("TOPICS") or "").split("|") if x]
    wanted = len(picked) or int(os.getenv("COUNT") or 1)
    done = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    today = time.strftime("%Y-%m-%d", time.gmtime())
    count = json.loads(DAILY.read_text()) if DAILY.exists() else {}
    made = count.get(today, 0)
    if MODE == "trend" and made >= MAX_PER_DAY - 1:  # keep one slot for 7 PM
        print("Enough videos for today")
        return
    finished = 0
    for number in range(1, wanted + 1):
        subject = SUBJECTS[(number - 1) % len(SUBJECTS)] if wanted > 1 and not picked else ""
        try:
            topic = make_one(done, channels, subject, preview, number,
                             picked[number - 1] if picked else "")
        except Exception as e:
            print("video", number, "failed:", type(e).__name__, e, flush=True)
            topic = False
        if topic is None:
            print("No suitable trend right now")
        elif topic:
            finished += 1
            done.append(topic)
            HISTORY.write_text(json.dumps(done, indent=1))
            DAILY.write_text(json.dumps({today: made + finished}))
    if not finished and MODE != "trend":
        sys.exit("No video was made")


if __name__ == "__main__":
    main()

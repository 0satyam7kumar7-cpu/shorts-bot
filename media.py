"""Narration, music and sound effects."""
import base64, os, re, subprocess, time, wave

import numpy as np
import requests

SR = 44100
def dramatic_voice(scenes, tmp, lang):
    """Both characters in one Gemini TTS call, then cut at the pauses."""
    styles = {"host": ("Hindi" if lang == "hi" else "English") + " science storyteller: curious, warm, energetic, brisk",
              "bolt": ("Hindi" if lang == "hi" else "English") + " young woman chatting with a friend: curious, surprised, lively"}
    voices = {"host": os.getenv("TTS_VOICE") or "Puck", "bolt": os.getenv("BOLT_VOICE") or "Leda"}
    parts = [{"text": s["say"] + " <long pause>",
              "speech_metadata": {"speaker": s.get("who", "host"), "style": styles.get(s.get("who"), styles["host"])}}
             for s in scenes]
    speakers = [{"speaker": k, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for k, v in voices.items()]
    if len({s.get("who", "host") for s in scenes}) == 1:  # one narrator
        config = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voices["host"]}}}
        for part in parts:
            part["speech_metadata"].pop("speaker")
    else:
        config = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": speakers}}
    for model in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
                json={"contents": [{"role": "user", "parts": parts}],
                      "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": config}})
            if not r.ok:
                raise RuntimeError(f"{r.status_code} {r.text[:200]}")
            full = tmp / "full.wav"
            full.write_bytes(base64.b64decode(
                r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]))
            files = split(full, scenes, tmp)
            print("Voice made with", model, flush=True)
            return files
        except Exception as e:
            print(model, "failed:", e, flush=True)
    return None


def split(full, scenes, tmp):
    log = subprocess.run(["ffmpeg", "-i", str(full), "-af", "silencedetect=n=-35dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    pauses = [((a + b) / 2, b - a) for a, b in zip(starts, ends)]
    with wave.open(str(full)) as w:
        total = w.getnframes() / w.getframerate()
    weights = [len(s["say"]) for s in scenes]
    cuts, acc = [0.0], 0
    for wt in weights[:-1]:
        acc += wt
        expected = total * acc / sum(weights)
        near = [p for p in pauses if abs(p[0] - expected) < 3 and p[0] > cuts[-1] + .6]
        if not near:
            raise ValueError("could not find the pauses between sentences")
        cuts.append(max(near, key=lambda p: p[1] - abs(p[0] - expected) * .15)[0])
    cuts.append(total)
    files = []
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        f = tmp / f"s{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(full), "-ss", str(a), "-to", str(b), str(f)],
                       check=True)
        files.append(f)
    return files


def _rumble(rng, seconds):
    t = t_axis(seconds)
    return np.convolve(rng.standard_normal(len(t)), np.ones(90) / 90, "same") * np.sin(np.pi * t / seconds) * .9


def _clicks(rng):
    out = np.zeros(int(1.5 * SR))
    for k in range(14):  # parts snapping into place
        c = t_axis(.03)
        i = int((.15 + k * .08) * SR)
        out[i:i + len(c)] += (np.sin(2 * np.pi * (2200 + 90 * k) * c) + rng.standard_normal(len(c)) * .4) * np.exp(-c * 160) * .16
    return out


def _heart():
    out, t = np.zeros(int(2.2 * SR)), t_axis(.14)
    thump = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 28) * .5
    for at in (.07, .24, .78, .95, 1.5, 1.67):
        i = int(at * SR)
        out[i:i + len(thump)] += thump
    return out


def effects(scenes, lengths, add, rng):
    """Background sound of each place, a sound for each movement, and the big cinematic hits."""
    def smooth(x, k):
        return np.convolve(x, np.ones(k) / k, "same")

    def tone(f0, f1, seconds):
        t = t_axis(seconds)
        return np.sin(2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * seconds))) * np.sin(np.pi * t / seconds) ** .5

    def ambience(env, seconds):
        t = t_axis(seconds)
        noise = rng.standard_normal(len(t))
        out = np.zeros(len(t))
        if env in ("city", "night", "market", "rooftop"):
            out = smooth(noise, 120) * .12
        elif env in ("beach", "underwater"):
            out = smooth(noise, 30 if env == "beach" else 200) * (.55 + .45 * np.sin(2 * np.pi * .4 * t)) * .1
        elif env in ("snow", "desert", "space"):
            out = smooth(noise, 60) * (.6 + .4 * np.sin(2 * np.pi * .25 * t)) * .07
        elif env in ("stadium", "stage", "arena", "podium"):
            out = smooth(noise, 14) * (.7 + .3 * np.sin(2 * np.pi * 1.3 * t)) * .06
        if env in ("park", "beach"):  # birds
            for at in np.arange(.3, seconds - .3, .9):
                chirp = tone(2600, 3900, .11) * .05
                i = int((at + rng.random() * .4) * SR)
                out[i:i + len(chirp)] += chirp[:max(len(out) - i, 0)]
        fade = np.minimum(1, np.minimum(t, seconds - t) / .15)
        return out * fade

    action = {"fly": lambda: tone(220, 900, .8) * .08, "grow": lambda: tone(330, 990, .6) * .09,
              "spin": lambda: tone(500, 1400, .35) * .07, "bounce": lambda: tone(180, 520, .25) * .2,
              "shake": lambda: tone(90, 70, .5) * .2, "launch": lambda: _rumble(rng, 1.4), "roll": lambda: _rumble(rng, .9) * .7,
              "assemble": lambda: _clicks(rng), "slam": lambda: _rumble(rng, .5) * 1.6,
              "crash": lambda: _rumble(rng, .7) * 1.4, "heartbeat": lambda: _heart()}
    b = t_axis(1.2)
    impact = (np.sin(2 * np.pi * (60 - 18 * b) * b) * np.exp(-b * 3.5) * .5
              + smooth(rng.standard_normal(len(b)), 8) * np.exp(-b * 14) * .35)
    add(.02, impact)  # opening hit
    start = 0.0
    for i, (scene, length) in enumerate(zip(scenes, lengths)):
        real = str(scene.get("clip") or "") if scene.get("clip_dir") else ""
        add(start, ambience(str(scene.get("env")), length) * (.3 if real else 1))
        if any(w in real for w in ("crowd", "stadium", "cheer", "cricket", "match", "fans")):  # a swelling crowd roar
            c = t_axis(length)
            roar = smooth(rng.standard_normal(len(c)), 7) * (.55 + .45 * np.sin(2 * np.pi * 2.1 * c) ** 2)
            add(start, roar * np.minimum(1, np.minimum(c / .5, (length - c) / .3)) * .13)
        if "bat" in real or "batsman" in real:  # bat meets ball
            k = t_axis(.09)
            add(start + .45, (np.sin(2 * np.pi * 1100 * k) + rng.standard_normal(len(k))) * np.exp(-k * 70) * .4)
        kind = str(scene.get("action"))
        if kind == "crash":
            add(start + .5, impact * .9)
        elif kind == "slam":
            add(start + .35, impact)
        if kind == "drop":
            add(start + .55, impact * .7)
        elif kind in action:
            add(start + .2, action[kind]())
        if i and scene.get("label"):  # sparkle as the word sticker lands
            for k, f in enumerate((1568, 2093, 2637)):
                add(start + .5 + k * .06, tone(f, f, .18) * .05)
        if i == len(lengths) - 1:
            rise = t_axis(min(1.0, start))
            add(start - len(rise) / SR, smooth(rng.standard_normal(len(rise)), 4) * (rise / max(len(rise) / SR, .1)) ** 3 * .12)
            for k in range(4):
                add(start + .3 + k * .45, impact * .35)
        start += length


def t_axis(seconds):
    return np.arange(int(seconds * SR)) / SR


def soundtrack(voice, lengths, out, scenes, fmt="story"):
    who = [s.get("who", "host") for s in scenes]
    """Mix narration with music and effects generated here (no downloaded audio)."""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(voice), "-f", "f32le",
                                   "-ac", "1", "-ar", str(SR), "-"])
    speech = np.frombuffer(raw, np.float32).copy()
    speech *= .85 / max(np.abs(speech).max(), 1e-6)
    total = sum(lengths)
    n = int(total * SR)
    mix = np.zeros(n + SR)
    mix[:len(speech)] += speech[:n + SR]

    def add(at, sound):
        i = max(int(at * SR), 0)
        sound = sound[:max(len(mix) - i, 0)]
        mix[i:i + len(sound)] += sound

    rng = np.random.default_rng()
    music = np.zeros_like(mix)

    def note(freq, seconds, decay):
        t = t_axis(seconds)
        return (np.sin(2 * np.pi * freq * t) + .3 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * decay) \
            * np.minimum(t / .005, 1)

    def put(track, at, sound):
        i = max(int(at * SR), 0)
        sound = sound[:max(len(track) - i, 0)]
        track[i:i + len(sound)] += sound

    # a different loop for each format: tempo, chords and how hard the drums hit
    beat_len, drums, chords = {
        "story": (.5, 1.0, [(261.6, 329.6, 392), (196, 246.9, 293.7), (220, 261.6, 329.6), (174.6, 220, 261.6)]),
        "guess": (.6, .4, [(220, 261.6, 329.6), (220, 277.2, 329.6), (207.7, 261.6, 311.1), (207.7, 246.9, 329.6)]),
        "versus": (.4, 1.7, [(146.8, 174.6, 220), (146.8, 174.6, 233.1), (130.8, 164.8, 196), (164.8, 207.7, 246.9)]),
        "countdown": (.46, 1.2, [(196, 246.9, 293.7), (220, 277.2, 329.6), (246.9, 311.1, 370), (261.6, 329.6, 392)]),
    }.get(fmt, (.5, 1.0, [(261.6, 329.6, 392)]))
    kt = t_axis(.2)
    kick = np.sin(2 * np.pi * (110 - 250 * kt) * kt) * np.exp(-kt * 20)
    hat = np.diff(rng.standard_normal(int(.05 * SR) + 1)) * np.exp(-t_axis(.05) * 90)
    for beat in range(int(total / beat_len) + 1):
        at, chord = beat * beat_len, chords[(beat // 4) % len(chords)]
        put(music, at, kick * .2 * drums)
        put(music, at + beat_len / 2, hat * .035 * drums)
        if fmt == "versus" and beat % 2:  # snare
            put(music, at, hat * .11)
        put(music, at, note(chord[0] / 2, .45, 6) * .09)
        for half in (0, 1):
            put(music, at + half * beat_len / 2, note(chord[(beat + half) % 3] * 2, .25, 14) * .045)
    # keep the music low while someone is talking
    loud = np.convolve(np.abs(mix), np.ones(2205) / 2205, "same")
    loud = np.convolve((loud > .03).astype(float), np.ones(8820) / 8820, "same")
    mix += music * (1 - .55 * np.clip(loud, 0, 1))

    w = t_axis(.4)
    whoosh = np.convolve(rng.standard_normal(len(w)), np.ones(12) / 12, "same") * np.sin(np.pi * w / .4) ** 2 * .3
    pt = t_axis(.12)
    pop = np.sin(2 * np.pi * (300 + 4000 * pt) * pt) * np.exp(-pt * 30) * .3
    b = t_axis(1.0)
    boom = np.sin(2 * np.pi * (70 - 25 * b) * b) * np.exp(-b * 4) * .45
    ding = (note(1318, .8, 5) + note(1976, .8, 6)) * .14
    add(0, ding)
    at = 0.0
    for i, length in enumerate(lengths[:-1]):
        at += length
        add(at - .2, whoosh)
        if who[i + 1] == "bolt":
            add(at, pop)
    add(at, ding)
    start = 0.0
    tick = np.sin(2 * np.pi * 1600 * t_axis(.06)) * np.exp(-t_axis(.06) * 60) * .35
    rank = ""
    for scene, length in zip(scenes, lengths):
        if scene.get("countdown"):
            for k in range(3):
                add(start + length * (.4 + .2 * k), tick)
            rise = t_axis(length)
            add(start, rng.standard_normal(len(rise)) * (rise / length) ** 3 * .04)
        if scene.get("reveal"):
            add(start, boom * .6)
            add(start + .05, ding)
        if scene.get("clue"):  # a rising two-note "clue" ping
            add(start + .1, note(880, .3, 9) * .12)
            add(start + .24, note(1320, .4, 8) * .12)
        if scene.get("point"):  # boxing bell and a cheer
            bell = (note(932, 1.0, 3.5) + note(1397, 1.0, 4) * .6) * .13
            add(start + .45, bell)
            add(start + .65, bell * .8)
            c = t_axis(1.1)
            add(start + .5, np.convolve(rng.standard_normal(len(c)), np.ones(9) / 9, "same") * np.sin(np.pi * c / 1.1) ** 2 * .16)
        if scene.get("rank") and str(scene.get("rank")) != rank:  # drum roll, then the number lands
            rank = str(scene.get("rank"))
            roll = t_axis(.5)
            add(start - .5, rng.standard_normal(len(roll)) * np.abs(np.sin(np.pi * 22 * roll)) ** 4 * (roll / .5) * .14)
            add(start + .2, boom * .8)
            add(start + .22, ding)
        start += length
    for _ in range(260):  # applause at the end
        start = total - 1.6 + rng.random() * 1.5
        clap = rng.standard_normal(int(.012 * SR)) * np.exp(-t_axis(.012) * 350)
        add(start, clap * .09)

    effects(scenes, lengths, add, rng)
    mix = np.clip(mix[:n], -1, 1)
    with wave.open(str(out), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((mix * 32767).astype(np.int16).tobytes())

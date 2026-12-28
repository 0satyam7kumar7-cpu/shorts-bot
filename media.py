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
        if env in ("city", "night"):
            out = smooth(noise, 120) * .12
        elif env in ("beach", "underwater"):
            out = smooth(noise, 30 if env == "beach" else 200) * (.55 + .45 * np.sin(2 * np.pi * .4 * t)) * .1
        elif env in ("snow", "desert", "space"):
            out = smooth(noise, 60) * (.6 + .4 * np.sin(2 * np.pi * .25 * t)) * .07
        elif env in ("stadium", "stage"):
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
              "shake": lambda: tone(90, 70, .5) * .2}
    b = t_axis(1.2)
    impact = (np.sin(2 * np.pi * (60 - 18 * b) * b) * np.exp(-b * 3.5) * .5
              + smooth(rng.standard_normal(len(b)), 8) * np.exp(-b * 14) * .35)
    add(.02, impact)  # opening hit
    start = 0.0
    for i, (scene, length) in enumerate(zip(scenes, lengths)):
        add(start, ambience(str(scene.get("env")), length))
        kind = str(scene.get("action"))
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


def soundtrack(voice, lengths, out, scenes):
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

    # upbeat 120 bpm loop: kick, hi-hat, bass and a plucked melody
    chords = [(261.6, 329.6, 392), (196, 246.9, 293.7), (220, 261.6, 329.6), (174.6, 220, 261.6)]
    kt = t_axis(.2)
    kick = np.sin(2 * np.pi * (110 - 250 * kt) * kt) * np.exp(-kt * 20)
    hat = np.diff(rng.standard_normal(int(.05 * SR) + 1)) * np.exp(-t_axis(.05) * 90)
    for beat in range(int(total * 2) + 1):
        at, chord = beat * .5, chords[(beat // 4) % 4]
        put(music, at, kick * .2)
        put(music, at + .25, hat * .035)
        put(music, at, note(chord[0] / 2, .45, 6) * .09)
        for half in (0, 1):
            put(music, at + half * .25, note(chord[(beat + half) % 3] * 2, .25, 14) * .045)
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
    for scene, length in zip(scenes, lengths):
        if scene.get("countdown"):
            for k in range(3):
                add(start + length * (.4 + .2 * k), tick)
            rise = t_axis(length)
            add(start, rng.standard_normal(len(rise)) * (rise / length) ** 3 * .04)
        if scene.get("reveal"):
            add(start, boom * .6)
            add(start + .05, ding)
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

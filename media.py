"""Scene art, dramatic narration, music and sound effects."""
import base64, io, os, re, subprocess, time, wave

import numpy as np
import requests
from PIL import Image

SR = 44100
STYLE = ("vibrant high quality 3D animated movie still, expressive funny characters, rich colors, soft cinematic "
         "light, depth of field, clear foreground and background, cheerful mood, no text, no letters, no logos. ")


def one_image(prompt):
    """Cloudflare Workers AI: sharp vertical picture from FLUX.2 klein, FLUX schnell as backup."""
    account, token = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_API_TOKEN")
    base = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/"
    auth = {"Authorization": f"Bearer {token}"}
    text = (STYLE + prompt)[:2000]
    for attempt in range(3):
        try:
            if attempt < 2:
                r = requests.post(base + "flux-2-klein-4b", headers=auth, timeout=120,
                                  files={"prompt": (None, text), "width": (None, "768"), "height": (None, "1344")})
            else:
                r = requests.post(base + "flux-1-schnell", headers=auth, timeout=90,
                                  json={"prompt": text, "steps": 8})
            r.raise_for_status()
            data = base64.b64decode(r.json()["result"]["image"])
            return Image.open(io.BytesIO(data)).convert("RGB")
        except Exception as e:
            print("image failed:", e, flush=True)
            time.sleep(8)
    return None


def images(scenes):
    """Two pictures per host line; bolt's reactions reuse the last pair."""
    if not (os.getenv("CF_ACCOUNT_ID") and os.getenv("CF_API_TOKEN")):
        print("No Cloudflare secrets: using plain backgrounds", flush=True)
        return [(None, None)] * len(scenes)
    out = []
    for sc in scenes:
        if sc.get("who") == "bolt" and out:
            out.append((out[-1][1], out[-1][0]))
            continue
        first = one_image(sc.get("image") or sc["say"])
        second = one_image(sc.get("image2") or sc.get("image") or sc["say"]) or first
        out.append((first or second, second))
    return out


def dramatic_voice(scenes, tmp, lang):
    """Both characters in one Gemini TTS call, then cut at the pauses."""
    styles = {"host": ("Hindi" if lang == "hi" else "English") + " comedy show host: cheerful, funny, energetic, fast",
              "bolt": ("Hindi" if lang == "hi" else "English") + " cheeky little robot: giggly, surprised, playful"}
    voices = {"host": os.getenv("TTS_VOICE") or "Puck", "bolt": os.getenv("BOLT_VOICE") or "Leda"}
    parts = [{"text": s["say"] + " <long pause>",
              "speech_metadata": {"speaker": s.get("who", "host"), "style": styles.get(s.get("who"), styles["host"])}}
             for s in scenes]
    speakers = [{"speaker": k, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for k, v in voices.items()]
    for model in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
                json={"contents": [{"role": "user", "parts": parts}],
                      "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                          "multiSpeakerVoiceConfig": {"speakerVoiceConfigs": speakers}}}})
            if not r.ok:
                raise RuntimeError(f"{r.status_code} {r.text[:200]}")
            full = tmp / "full.wav"
            full.write_bytes(base64.b64decode(
                r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]))
            files = split(full, scenes, tmp)
            print("Two-character voice made with", model, flush=True)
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

    mix = np.clip(mix[:n], -1, 1)
    with wave.open(str(out), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((mix * 32767).astype(np.int16).tobytes())

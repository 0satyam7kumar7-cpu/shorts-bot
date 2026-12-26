"""Scene art, dramatic narration, music and sound effects."""
import base64, io, os, re, subprocess, time, wave

import numpy as np
import requests
from PIL import Image

SR = 44100
STYLE = ("cinematic photorealistic digital painting, dramatic volumetric lighting, rich detail, "
         "main subject centered, vertical composition, anonymous fictional people only, "
         "no text, no letters, no logos. ")


def images(scenes):
    """One picture per scene from Cloudflare Workers AI (FLUX). None where it fails."""
    account, token = os.getenv("CF_ACCOUNT_ID"), os.getenv("CF_API_TOKEN")
    if not (account and token):
        print("No Cloudflare secrets: using plain backgrounds", flush=True)
        return [None] * len(scenes)
    url = (f"https://api.cloudflare.com/client/v4/accounts/{account}"
           "/ai/run/@cf/black-forest-labs/flux-1-schnell")
    out = []
    for sc in scenes:
        picture = None
        for attempt in range(3):
            try:
                r = requests.post(url, headers={"Authorization": f"Bearer {token}"}, timeout=90,
                                  json={"prompt": (STYLE + sc.get("image", sc["say"]))[:2000], "steps": 6})
                r.raise_for_status()
                data = base64.b64decode(r.json()["result"]["image"])
                picture = Image.open(io.BytesIO(data)).convert("RGB")
                break
            except Exception as e:
                print("image failed:", e, flush=True)
                time.sleep(10)
        out.append(picture)
    return out


def dramatic_voice(scenes, tmp):
    """Narrate the whole script in one Gemini TTS call, then cut it at the pauses."""
    text = " <long pause> ".join(s["say"] for s in scenes)
    voice = os.getenv("TTS_VOICE") or "Charon"
    for model in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
                json={"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {
                          "style": "gripping documentary storyteller: suspenseful, emotional, brisk pace"}}]}],
                      "generationConfig": {"responseModalities": ["AUDIO"],
                                           "speechConfig": {"voiceConfig": {"voice": voice}}}})
            r.raise_for_status()
            full = tmp / "full.wav"
            full.write_bytes(base64.b64decode(
                r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]))
            return split(full, scenes, tmp)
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
        near = [p for p in pauses if abs(p[0] - expected) < 3 and p[0] > cuts[-1] + 1]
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


def soundtrack(voice, lengths, out):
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

    # music: dark minor chords with a slow heartbeat pulse
    chords = [(110, 130.8, 164.8), (87.3, 110, 130.8), (98, 123.5, 146.8), (82.4, 98, 123.5)]
    for k in range(int(total // 4) + 1):
        t = t_axis(4)
        env = np.minimum(t / .8, 1) * np.minimum((4 - t) / .8, 1)
        pad = sum(np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.003 * t) for f in chords[k % 4])
        add(k * 4, pad * env * .022)
    beat = t_axis(.25)
    thump = np.sin(2 * np.pi * 55 * beat) * np.exp(-beat * 18)
    for at in np.arange(0, total, 1.0):
        add(at, thump * .12)

    rng = np.random.default_rng()
    w = t_axis(.45)
    noise = np.convolve(rng.standard_normal(len(w)), np.ones(12) / 12, "same")
    whoosh = noise * np.sin(np.pi * w / .45) ** 2 * .35
    b = t_axis(1.2)
    boom = np.sin(2 * np.pi * (70 - 25 * b) * b) * np.exp(-b * 3.5) * .5
    add(0, boom)
    at = 0.0
    for length in lengths[:-1]:
        at += length
        add(at - .22, whoosh)
    r = t_axis(1.5)
    add(at - 1.5, rng.standard_normal(len(r)) * (r / 1.5) ** 3 * .07)  # riser into the ending
    add(at, boom)

    mix = np.clip(mix[:n], -1, 1)
    with wave.open(str(out), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((mix * 32767).astype(np.int16).tobytes())

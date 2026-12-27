"""Turns still pictures into moving 3D-style shots (depth parallax) with whip transitions."""
import math
import tempfile
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageFilter

W, H = 1080, 1920
AW, AH = 1188, 2112  # picture kept a bit larger than the screen so the camera can move
MODEL = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"


def depth_model():
    try:
        import onnxruntime as ort
        path = Path(tempfile.gettempdir()) / "depth.onnx"
        if not path.exists():
            r = requests.get(MODEL, timeout=300)
            r.raise_for_status()
            path.write_bytes(r.content)
        session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        print("Depth model ready", flush=True)
        return session
    except Exception as e:
        print("depth model failed:", e, flush=True)
        return None


def depth_of(session, picture):
    """0 = far, 1 = near."""
    if session:
        try:
            x = np.asarray(picture.resize((392, 700)), np.float32) / 255
            x = (x - [.485, .456, .406]) / [.229, .224, .225]
            x = x.transpose(2, 0, 1)[None].astype(np.float32)
            d = session.run(None, {session.get_inputs()[0].name: x})[0].squeeze()
            d = (d - d.min()) / max(d.max() - d.min(), 1e-6)
            im = Image.fromarray((d * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
            return np.asarray(im.resize((AW, AH), Image.BILINEAR), np.float32) / 255
        except Exception as e:
            print("depth failed:", e, flush=True)
    return np.zeros((AH, AW), np.float32) + .4


def prepare(pictures):
    """[PIL or None] -> [(pixels, depth) or None]; the same picture is processed once."""
    session = depth_model() if any(pictures) else None
    cache, out = {}, []
    for p in pictures:
        if p is None:
            out.append(None)
            continue
        if id(p) not in cache:
            scale = max(AW / p.width, AH / p.height)
            big = p.resize((round(p.width * scale), round(p.height * scale)), Image.LANCZOS)
            left, top = (big.width - AW) // 2, (big.height - AH) // 2
            big = big.crop((left, top, left + AW, top + AH)).filter(ImageFilter.UnsharpMask(2, 60, 2))
            cache[id(p)] = (np.asarray(big).reshape(-1, 3), depth_of(session, big))
        out.append(cache[id(p)])
    return out


GX, GY = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)


def view(layer, k, move, punch=0.0):
    """Camera at progress k (0..1) of a shot. move picks one of four camera paths."""
    pixels, depth = layer
    ease = k * k * (3 - 2 * k)
    zoom = 1.0 + (.09 * ease if move % 2 == 0 else .09 * (1 - ease)) + punch
    side = (ease - .5) * (1 if move % 4 < 2 else -1)
    xb, yb = GX / zoom + AW / 2, GY / zoom + AH / 2
    d = depth[np.clip(yb, 0, AH - 1).astype(np.int32), np.clip(xb, 0, AW - 1).astype(np.int32)] - .4
    xs = np.clip(xb + d * side * 90, 0, AW - 1).astype(np.int32)
    ys = np.clip(yb + d * math.sin(k * math.pi) * 28, 0, AH - 1).astype(np.int32)
    return Image.fromarray(pixels.take(ys * AW + xs, axis=0))


def whip(old, new, p):
    """Fast sideways swipe between two shots, with motion blur."""
    e = 1 - (1 - p) ** 3
    canvas = Image.new("RGB", (W, H))
    offset = int(W * e)
    canvas.paste(old, (-offset, 0))
    canvas.paste(new, (W - offset, 0))
    blur = max(1, int(14 * math.sin(math.pi * p)))
    return canvas.resize((W // blur, H), Image.BILINEAR).resize((W, H), Image.BILINEAR) if blur > 1 else canvas

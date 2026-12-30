"""Turn a video plan into picture frames with headless Chromium, encoded by ffmpeg."""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS = 24
FILES = ("engine.js", "props.js", "library.js", "world.js", "extra.js", "more.js", "mechanisms.js", "formats.js", "player.js")


def render(spec, audio, out, stills=None):
    wide = bool(spec.get("wide"))
    size = (1920, 1080) if wide else (1080, 1920)
    files = FILES[:-2] + ("formats.js", "long.js") if wide else FILES
    if spec.get("build"):
        files = FILES[:-2] + ("formats.js", "build.js")
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(f'<canvas id="out" width="{size[0]}" height="{size[1]}"></canvas>')
        page.add_script_tag(content="const SPEC = " + json.dumps(spec))
        for name in files:
            page.add_script_tag(content=(HERE / name).read_text())
        if errors:
            raise RuntimeError(errors)

        def clip_frame(t):  # the picture from a real clip for this moment, if the shot has one
            for shot in spec["shots"]:
                if t < shot["d"] or shot is spec["shots"][-1]:
                    pictures = sorted(Path(shot["clip_dir"]).glob("*.jpg")) if shot.get("clip_dir") else []
                    if not pictures:
                        return ""
                    data = pictures[min(int(t * FPS), len(pictures) - 1)].read_bytes()
                    return "data:image/jpeg;base64," + base64.b64encode(data).decode()
                t -= shot["d"]
            return ""

        def grab(t):
            url = page.evaluate("async ([t, src]) => { CLIP = null; if (src) { const i = new Image(); i.src = src; "
                                "await i.decode(); CLIP = i } frameAt(t); return out.toDataURL('image/jpeg', .92) }",
                                [t, clip_frame(t)])
            return base64.b64decode(url.split(",")[1])

        if stills:
            for i, t in enumerate(stills):
                Path(f"{out}_{i}.jpg").write_bytes(grab(t))
        else:
            total = sum(s["d"] for s in spec["shots"])
            enc = subprocess.Popen(
                ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                 "-i", str(audio), "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)], stdin=subprocess.PIPE)
            start = time.time()
            for i in range(int(total * FPS)):
                enc.stdin.write(grab(i / FPS))
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("ffmpeg failed")
            print("rendered", round(total), "s of video in", round(time.time() - start), "s", file=sys.stderr, flush=True)
        browser.close()

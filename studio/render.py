"""Render a scene file to video with headless Chromium:  python render.py gpu_sample.js out.mp4 [stills]"""
import base64
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS = 30


def render(scene, out, stills=None):
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content('<canvas id="out" width="1080" height="1920"></canvas>')
        for name in ("engine.js", "props.js", scene):
            page.add_script_tag(content=(HERE / name).read_text())
        if errors:
            raise RuntimeError(errors)
        total = page.evaluate("TOTAL")

        def grab(t, quality=.92):
            url = page.evaluate("([t,q]) => { frameAt(t); return out.toDataURL('image/jpeg', q) }", [t, quality])
            return base64.b64decode(url.split(",")[1])

        if stills:
            for i, t in enumerate(stills):
                Path(f"{out}_{i}.jpg").write_bytes(grab(t))
        else:
            enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(FPS),
                                    "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
                                    "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
            start = time.time()
            for i in range(int(total * FPS)):
                enc.stdin.write(grab(i / FPS))
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("ffmpeg failed")
            print("seconds", total, "render time", round(time.time() - start))
        browser.close()


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], [3.0, 6.0, 10.0, 14.5] if len(sys.argv) > 3 else None)

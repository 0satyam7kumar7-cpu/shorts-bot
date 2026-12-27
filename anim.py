"""Our own blocky characters and on-screen effects, drawn in code."""
import math
import random

from PIL import ImageDraw, ImageFont

DARK = (20, 20, 30)
HOST_COLOR, BOLT_COLOR = (255, 196, 0), (90, 200, 255)


def character(d, x, y, color, t, level, speaking, surprised=False, robot=False):
    """x, y is the middle of the feet. level (0..1) is the loudness of the voice: it moves the mouth."""
    jump = abs(math.sin(t * 9)) * 34 if speaking else math.sin(t * 3) * 6
    y -= jump
    s = 1.12 if speaking else .92

    def box(a, b, c, e, fill, r=16):
        d.rounded_rectangle([x + a * s, y + b * s, x + c * s, y + e * s], r, fill=fill, outline=DARK, width=8)

    body = tuple(int(c * .75) for c in color)
    step = math.sin(t * 9) * 10 if speaking else 0
    box(-62, -80 + step, -12, 0, DARK)
    box(12, -80 - step, 62, 0, DARK)
    for side in (-1, 1):  # arms swing while talking and go up when surprised
        lift = -105 if surprised else (math.sin(t * 8 + side) * 55 if speaking else 30)
        d.line([x + side * 70 * s, y - 165 * s, x + side * 135 * s, y - (165 - lift) * s], fill=color, width=34)
    box(-75, -200, 75, -75, body)
    box(-100, -375, 100, -200, color, 34)
    if robot:
        d.line([x, y - 375 * s, x, y - 415 * s], fill=DARK, width=10)
        d.ellipse([x - 17, y - 445 * s, x + 17, y - 445 * s + 34], fill=color, outline=DARK, width=6)
    else:
        box(-106, -405, 106, -340, DARK, 24)  # cap
        box(30, -366, 150, -338, DARK, 10)
    eye = 4 if (t + (1 if robot else 0)) % 3.2 < .14 else (30 if surprised else 20)
    for ex in (-45, 45):
        d.ellipse([x + (ex - 20) * s, y + (-310 - eye) * s, x + (ex + 20) * s, y + (-310 + eye) * s], fill=DARK)
    mouth = 6 + (level * 52 if speaking else 0)
    if surprised and not speaking:
        mouth = 40
    box(-38, -262, 38, -262 + mouth, DARK, 14)


def cast(d, t, level, who, reacting):
    character(d, 180, 1810, BOLT_COLOR, t, level, who == "bolt", reacting, robot=True)
    character(d, 900, 1810, HOST_COLOR, t, level, who == "host", reacting and who == "host")
    if reacting:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
        d.text((330, 1400 + math.sin(t * 20) * 12), "?!", font=f, fill=(255, 255, 255),
               stroke_width=10, stroke_fill=DARK)


def confetti(d, age, width):
    rng = random.Random(7)
    for _ in range(140):
        x = rng.uniform(0, width) + math.sin(age * 4 + rng.random() * 6) * 30
        y = rng.uniform(-900, 0) + age * rng.uniform(700, 1300)
        color = rng.choice([HOST_COLOR, BOLT_COLOR, (255, 90, 130), (90, 240, 150)])
        d.rectangle([x, y, x + 16, y + 26], fill=color)

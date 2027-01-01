"""Episode parts in 16:9: the owner's series, made a part at a time and joined at the end. Modes:
  voice <part>                    acted lines and the timeline   -> out/voice/
  stills <part>                   two test pictures per shot     -> out/still_*.jpg
  render <part> <job> <jobs>      this job's share of frames     -> out/frames/
  assemble <part>                 video, captions, music, sound  -> out/part<part>.mp4"""
import json, math, os, random, shutil, subprocess, sys, tempfile, wave
from array import array
from pathlib import Path

import premiere
from premiere import FPS, OUT, ROOT, VOICES, World, clock, length, levels

BANK = (27.2, .3)


def S(key, where, light, cam, music, lines=(), actors=None, fx=(), secs=2.5, sfx=()):
    return dict(key=key, where=where, light=light, cam=cam, music=music, lines=list(lines), actors=actors or {},
                fx=fx, secs=secs, sfx=list(sfx))


def A(at, to=None, left="rest", right="rest", turn=None, move=(0, 1), run=False, **extra):
    """An actor: where it starts and ends, its arm poses (a pair of names may switch half way), and acting."""
    return dict(at=at, to=to or at, left=left, right=right, turn=turn, move=move, run=run, extra=extra)


# camera: (eye at start, look at start, eye at end, look at end, lens)
PARTS = {1: [
    S("rip", "bridge", "night", ((26.9, -2.3, 1.15), (28.5, 1.4, .95), (27.15, -1.55, 1.05), (28.2, 1.2, .95), 32), "tense",
      [("chintu", "पुल! पुल उड़ रहा है!", "THE BRIDGE! The bridge is FLYING!")],
      {"chintu": A((27.5, -.35), left="up", right="up", turn=-.35, brow=1, shake=1)},
      fx=("fly",), secs=2.8, sfx=[("clang", 0), ("clang", .35), ("clang", .9), ("boom", 0)]),
    S("gone", "bridge", "night", ((30.4, -6.0, 2.1), (30, 3, 1.5), (30.2, -4.6, 1.7), (30, 3, 1.9), 35), "tense",
      [("narrator", "उस रात... रामपुर का पुल कोई उठाकर ले गया।", "That night... someone carried off Rampur's bridge.")],
      fx=("fly_late", "shadow"), secs=4.5, sfx=[("clang", .2), ("whoosh", 1.2)]),
    S("title", "bridge", "day", ((30, -7.5, 3.2), (30, 5, .5), (30, -5.6, 2.4), (30, 5, .5), 35), "mystery",
      fx=("gone", "title"), secs=3.2, sfx=[("chime", .2)]),
    S("run", "village", "day", ((3.6, -4.2, 1.1), (3.4, 0, .75), (-.6, -4.2, 1.1), (-.8, 0, .75), 40), "action",
      [("chintu", "बिट्टू भैया! बिट्टू भैया! भागो, जल्दी भागो!", "Bittu bhaiya! Bittu bhaiya! Come, quick!")],
      {"chintu": A((4.4, -.1), (-1.4, -.1), run=True, brow=1), "goat": A((5.5, .25), (-.3, .25), run=True)},
      secs=4.0, sfx=[("steps", 0), ("bleat", 1.4)]),
    S("maker", "yard", "day", ((-4.2, -2.6, 1.45), (-5.15, 0, 1.1), (-4.75, -2.1, 1.4), (-5.2, 0, 1.2), 45), "comedy",
      [("bittu", "पाँच मिनट! मेरी ऑटोमैटिक चाय मशीन बस बनने वाली है।", "Five minutes! My automatic chai machine is almost ready.")],
      {"bittu": A((-5.25, -.05), left="hold", right=("hold", "up"), turn=.12, nod=.14)},
      fx=("steam",), secs=3.5, sfx=[("pop", 2.6), ("pop", 2.9)]),
    S("sister", "yard", "day", ((-3.9, -3.5, 1.35), (-4.5, 0, 1.05), (-4.2, -3.0, 1.35), (-4.6, 0, 1.1), 45), "comedy",
      [("gudiya", "भैया, चाय छोड़ो। पूरा पुल गायब है!", "Forget the chai. The whole bridge is missing!")],
      {"bittu": A((-5.25, -.05), left="hold", right="hold", turn=.6, brow=.2),
       "gudiya": A((-2.5, -.15), (-4.25, -.15), left=("rest", "hip"), right=("rest", "show"), turn=-.65, move=(0, .42), brow=.6)},
      secs=3.8, sfx=[("steps", 0)]),
    S("shock", "yard", "day", ((-5.0, -2.5, 1.45), (-5.25, 0, 1.47), (-5.2, -2.0, 1.47), (-5.25, 0, 1.5), 55), "tense",
      [("bittu", "क्या?! पूरा पुल?!", "WHAT?! The WHOLE bridge?!")],
      {"bittu": A((-5.25, -.05), left="up", right="up", turn=0, brow=1.4, jump=1)}, secs=2.2, sfx=[("boom", 0)]),
    S("dash", "village", "day", ((-3.4, -5.0, 1.3), (-3.6, 0, .9), (2.2, -5.0, 1.3), (1.9, 0, .9), 36), "action",
      actors={"bittu": A((-2.4, -.25), (3.8, -.25), run=True, brow=.8),
              "gudiya": A((-3.5, .3), (2.6, .3), run=True), "chintu": A((-4.6, -.55), (1.5, -.55), run=True),
              "goat": A((-5.8, .05), (.4, .05), run=True)},
      secs=3.6, sfx=[("steps", 0), ("steps", .17), ("bleat", 2.2)]),
    S("arrive", "bank", "day", ((25.0, -4.4, 2.1), (28.6, 1.6, .7), (25.6, -3.5, 1.7), (28.8, 1.7, .7), 35), "suspense",
      actors={"bittu": A((25.4, .5), (27.5, .5), left="rest", right="rest", turn=2.35, move=(0, .55), run=True),
              "gudiya": A((24.6, -.2), (27.0, -.3), turn=2.3, move=(0, .68), run=True),
              "chintu": A((24.0, .9), (26.7, 1.0), left="up", right="up", turn=2.2, move=(0, .75), run=True)},
      fx=("gone",), secs=4.2, sfx=[("steps", 0), ("whoosh", 2.4)]),
    S("stumps", "bank", "day", ((29.4, -2.1, 1.35), (27.25, .3, 1.1), (29.0, -1.55, 1.35), (27.3, .35, 1.2), 45), "suspense",
      [("bittu", "ये हो ही नहीं सकता... सिर्फ़ खंभे बचे हैं!", "This can't be... only the posts are left!")],
      {"bittu": A((27.55, .35), left="rest", right=("think", "point"), turn=.95, brow=1),
       "gudiya": A((26.9, -.15), left="hip", right="rest", turn=1.1, brow=.3),
       "chintu": A((27.35, 1.15), turn=.9, brow=1)}, fx=("gone",), secs=4.0),
    S("tracks", "bank", "day", ((29.7, -3.4, 2.3), (26.9, -.1, .85), (29.2, -2.9, 1.9), (26.9, -.1, .8), 40), "mystery",
      [("gudiya", "और ज़मीन पर देखो। पहियों के निशान... कोई भारी चीज़ खींचकर ले गया है।",
        "Look at the ground. Wheel tracks... something heavy was dragged away.")],
      {"gudiya": A((26.75, .0), left="hip", right="point", turn=.75, nod=.22),
       "bittu": A((27.5, .45), left="rest", right="think", turn=.9, nod=.16)}, fx=("gone", "tracks"), secs=4.5),
    S("seth", "bank", "day", ((28.9, -3.1, 1.35), (26.2, .2, 1.0), (28.5, -2.5, 1.35), (26.5, .25, 1.1), 42), "comedy",
      [("seth", "अरे वाह! पुल गया... तो अब सबको मेरी नाव चाहिए होगी। धंधा चमक गया!",
        "Wonderful! No bridge... so everyone needs MY boat. Business is booming!")],
      {"seth": A((24.2, -.3), (26.35, -.1), left="phone", right=("rest", "up"), turn=.95, move=(0, .38), brow=.8),
       "gudiya": A((27.25, .7), left="hip", right="hip", turn=-.8, brow=-.5)}, fx=("gone",), secs=5.0, sfx=[("steps", 0)]),
    S("accuse", "bank", "day", ((28.3, -2.2, 1.45), (26.4, -.1, 1.28), (28.0, -1.75, 1.45), (26.4, -.1, 1.35), 55), "suspense",
      [("seth", "वैसे... कल रात बिट्टू के आँगन से बहुत खटर-पटर सुनी थी मैंने।",
        "By the way... last night I heard a LOT of clanking from Bittu's yard.")],
      {"seth": A((26.35, -.1), left="hip", right="point", turn=.95, brow=-.6, tilt=.1)}, fx=("gone",), secs=4.0),
    S("blame", "bank", "day", ((29.4, -2.4, 1.45), (27.5, .35, 1.4), (28.8, -1.6, 1.5), (27.55, .35, 1.45), 60), "tense",
      [("bittu", "क्या?! आप कहना क्या चाहते हैं... कि पुल मैंने चुराया है?",
        "What?! Are you saying... that I stole the bridge?")],
      {"bittu": A((27.55, .35), left="rest", right="rest", turn=.75, brow=1.2)}, fx=("gone",), secs=4.6, sfx=[("boom", 3.4)]),
]}


def bpy_meshes(world):
    return [o for o in world.bpy.data.objects if o.type == "MESH"]


class Episode(World):
    def __init__(self, samples, size):
        super().__init__(samples, size)
        c = self.c
        self.stumps = [o for o in self.bridge_only if o.name.startswith("Cone")]
        self.deck = [o for o in self.bridge_only if o not in self.stumps]
        self.home = {o: (o.location.copy(), o.rotation_euler.copy()) for o in self.deck}
        self.tracks = self.group(self.make_tracks)
        self.shadow = self.group(self.make_shadow)
        self.group(self.make_yard)
        self.steam = self.group(self.make_steam)
        self.group(self.make_far_bank)
        self.moon = [o for o in bpy_meshes(self) if abs(o.location.x - 31.6) < .01 and abs(o.location.y - 22) < .01]

    def make_far_bank(self):  # something to look at behind people on the river bank
        c = self.c
        random.seed(9)
        for x, y in ((23.5, -1.0), (22.0, 2.5), (23.8, 5.5), (21.0, 7.5), (25.0, 9.0), (20.0, -3.0), (22.5, 11.0)):
            c.tree(x, y, random.choice(["#3f7d3a", "#4f8f3f"]))
        c.house(20.5, 4.5, 2.6, 2.4, "#f6c453", "#7a4b12")
        c.house(17.6, 8.0, 2.8, 2.9, "#4ec5c1", "#14504e")

    def make_tracks(self):
        c = self.c
        for lane in (-.22, .22):
            for i in range(26):
                x = 27.6 - i * .14
                c.box((x, -.5 + lane + math.sin(i * .25) * .12, .012), (.1, .075, .012), c.mat("#5a4630", .95), None, .004)

    def make_shadow(self):
        c = self.c
        dark = c.mat("#05070c", .9)
        c.blob([("l", (33.4, 5.0, .2), (33.4, 5.0, 1.15), .34, .2), ("b", (33.4, 5.0, 1.42), .19)], dark)
        c.ball((32.95, 4.75, .85), .09, c.mat("#ffc34d", .3, glow=12))

    def make_yard(self):
        c = self.c
        wood, iron = c.mat("#8a5a30", .8), c.mat("#6d747e", .35, metal=.9)
        c.box((-5.25, -.45, .78), (1.25, .42, .07), wood, None, .015)
        for x in (-5.8, -4.7):
            c.box((x, -.45, .38), (.08, .34, .76), wood, None, .01)
        c.cone((-5.62, -.45, .82), (-5.62, -.45, 1.1), .13, .11, c.mat("#d94f30", .4, metal=.4))  # the chai pot
        c.line([(-5.5, -.47, .95), (-5.34, -.47, 1.12), (-5.16, -.47, 1.0)], .025, iron)
        c.cone((-5.12, -.47, .82), (-5.12, -.47, .96), .06, .075, c.mat("#f4f2ee", .2))
        for x, r in ((-4.88, .1), (-4.72, .06)):
            c.ring((x, -.5, .93), r, r, .018, c.mat("#b98d2a", .45, metal=1))
        for x, y, h in ((-6.6, .7, .85), (-6.95, .2, .6)):
            c.cone((x, y, 0), (x, y, h), .27, .27, c.mat("#2c6fb7", .4, metal=.5))
        for x in (-6.2, -3.6):
            c.ring((x, 1.0, .45), .42, .42, .035, iron)
            for i in range(8):
                a = i * math.pi / 4
                c.line([(x, 1.0, .45), (x + math.cos(a) * .42, 1.0, .45 + math.sin(a) * .42)], .012, iron)
        random.seed(5)
        for _ in range(22):
            c.box((random.uniform(-6.8, -3.4), random.uniform(.5, 1.15), random.uniform(.03, .12)),
                  (random.uniform(.12, .4), .07, .05), iron, None, .01, (0, random.uniform(-.6, .6), random.uniform(0, 3)))

    def make_steam(self):
        c = self.c
        for _ in range(14):
            c.ball((-5.62, -.45, 1.15), .022, c.mat("#ffffff", .9, glow=.35))

    def frame(self, shot, k, total, mouths, t, name):
        """Set and render drawn frame k of a shot. mouths maps a speaker to how open its mouth is now."""
        f = k / max(total - 1, 1)
        secs = k / FPS
        for rig in self.people.values():
            self.show([rig["root"]] + list(rig["root"].children_recursive), False)
        goat = [self.goat["root"]] + list(self.goat["root"].children_recursive)
        self.show(goat, False)
        fx = shot["fx"]
        self.show(self.sparks, False)
        self.show(self.deck, shot["where"] in ("bridge", "bank") and "gone" not in fx)
        self.show(self.stumps, True)
        self.show(self.tracks, "tracks" in fx)
        self.show(self.shadow, "shadow" in fx)
        for i, o in enumerate(self.deck):
            loc, rot = self.home[o]
            start = .02 * (i % 9) if "fly" in fx else 1.2 + .05 * (i % 17)
            up = max(0, secs - start) if "fly" in fx or "fly_late" in fx else 0
            o.location = (loc.x, loc.y + up * up * .5, loc.z + up * .7 + up * up * 1.6)
            o.rotation_euler = (rot.x + up * (1 + i % 3), rot.y + up * (i % 5 - 2), rot.z)
        self.show(self.steam, "steam" in fx)
        for i, o in enumerate(self.steam):
            age = (secs * .8 + i / len(self.steam)) % 1
            o.location = (-5.62 + math.sin(i * 2 + age * 5) * .07, -.45, 1.12 + age * .7)
            o.scale = (.4 + age * 1.6 * (1 - age) * 2,) * 3
        self.light(shot["light"])
        self.show(self.moon, shot["light"] == "night")
        for who, a in shot["actors"].items():
            lo, hi = a["move"]
            g = min(max((f - lo) / (hi - lo), 0), 1)
            x = a["at"][0] + (a["to"][0] - a["at"][0]) * g
            y = a["at"][1] + (a["to"][1] - a["at"][1]) * g
            dx, dy = a["to"][0] - a["at"][0], a["to"][1] - a["at"][1]
            far = math.hypot(dx, dy)
            moving = far > 0 and 0 < g < 1
            turn = math.atan2(dx, -dy) if moving or (far and a["turn"] is None) else (a["turn"] or 0)
            if who == "goat":
                self.show(goat, True)
                root = self.goat["root"]
                hop = abs(math.sin(far * g * 9)) * .07 if moving else 0
                root.location = (x, y, hop); root.rotation_euler = (0, 0, turn - 1.57)  # the goat faces its +x
                self.goat["head"].rotation_euler = (math.sin(t * 9) * .08, 0, math.sin(t * 5) * .1)
                continue
            rig = self.place(who, x, y, turn)
            extra = dict(a["extra"])
            shake, jump = extra.pop("shake", 0), extra.pop("jump", 0)
            pick = lambda p: p[0] if isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], str) and f < .5 else \
                (p[1] if isinstance(p, tuple) and len(p) == 2 else p)
            self.c.pose(rig, t, pick(a["left"]), pick(a["right"]), mouth=max(mouths.get(who, 0), .55 if shake else 0), seed=len(who) + x * .1, **extra)
            if moving:
                self.c.gait(rig, far * g, a["run"])
            if shake:
                rig["root"].location.x += math.sin(t * 40) * .012
            if jump:
                rig["root"].location.z += max(0, math.sin(min(secs / .55, 1) * math.pi)) * .18
        a0, l0, a1, l1, lens = shot["cam"]
        s = f * f * (3 - 2 * f)
        V = self.c.Vector
        eye, look = V(a0).lerp(V(a1), s), V(l0).lerp(V(l1), s)
        if "fly" in fx:
            eye.x += math.sin(t * 31) * .025 * max(0, 1 - secs); eye.z += math.sin(t * 43) * .025 * max(0, 1 - secs)
        d = look - eye
        cm = self.camera
        cm.location = eye; cm.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cm.data.lens = lens; cm.data.dof.use_dof = True; cm.data.dof.focus_distance = d.length
        cm.data.dof.aperture_fstop = 2.2 if lens >= 45 else 5
        self.scene.render.filepath = str(name.resolve())
        self.bpy.ops.render.render(write_still=True)


def voice(part):
    import media
    shots = PARTS[part]
    folder = OUT / "voice"; folder.mkdir(parents=True, exist_ok=True)
    every = [(s, n, who, say) for s, shot in enumerate(shots) for n, (who, say, _) in enumerate(shot["lines"])]
    files = {}
    for pair in (("narrator", "chintu"), ("bittu", "gudiya"), ("seth", "dadi")):  # two voices to a call
        mine = [x for x in every if x[2] in pair]
        if not mine:
            continue
        with tempfile.TemporaryDirectory() as t:
            got = media.dramatic_voice([{"who": who, "say": say} for _, _, who, say in mine], Path(t), "hi", VOICES)
            if not got:
                raise SystemExit("the acted voice is not available right now")
            for (s, n, _, _), f in zip(mine, got):
                files[s, n] = folder / f"{s}_{n}.wav"; shutil.copy(f, files[s, n])
    timeline, at = [], 0.0
    for s, shot in enumerate(shots):
        lines, clockin = [], .15 if s == 0 else .35
        for n, (who, _, _) in enumerate(shot["lines"]):
            dur = length(files[s, n])
            lines.append({"who": who, "file": f"{s}_{n}.wav", "start": clockin, "secs": dur, "mouth": levels(files[s, n])})
            clockin += dur + .25
        frames = math.ceil(max(shot["secs"], clockin + .25) * FPS)
        timeline.append({"start": round(at, 4), "frames": frames, "lines": lines})
        at += frames / FPS
    (folder / "timeline.json").write_text(json.dumps(timeline))
    print("Voice ready,", round(at, 1), "seconds", flush=True)


def mouths_at(entry, k):
    out = {}
    for line in entry["lines"]:
        i = k - round(line["start"] * FPS)
        if 0 <= i < len(line["mouth"]):
            out[line["who"]] = line["mouth"][i]
    return out


def frames(part, job, jobs):
    timeline = json.loads((OUT / "voice" / "timeline.json").read_text())
    todo = [(s, k) for s, e in enumerate(timeline) for k in range(e["frames"])]
    world = Episode(24, (1920, 1080))
    (OUT / "frames").mkdir(exist_ok=True)
    for n in range(job, len(todo), jobs):
        s, k = todo[n]
        world.frame(PARTS[part][s], k, timeline[s]["frames"], mouths_at(timeline[s], k), timeline[s]["start"] + k / FPS,
                    OUT / "frames" / f"{n:05d}.jpg")
        print("frame", n, flush=True)


def stills(part):
    world = Episode(12, (640, 360))
    for s, shot in enumerate(PARTS[part]):
        total = round(max(shot["secs"], 3) * FPS)
        for j, f in enumerate((.18, .8)):
            who = shot["lines"][0][0] if shot["lines"] else None
            world.frame(shot, int(f * (total - 1)), total, {who: .8} if who and j else {}, s * 3 + f * 3,
                        OUT / f"still_{s:02d}_{j}.jpg")


def effect(kind, rate=24000):
    """Small sound effects made from plain tones, so there is no hiss and nothing to license."""
    def tone(freqs, secs, decay, level, sweep=0.0, at=0.0):
        out = [0.0] * (int(at * rate) + int(secs * rate))
        for i in range(int(secs * rate)):
            x = i / rate
            v = sum(math.sin(2 * math.pi * (fr + sweep * x / 2) * x) for fr in freqs) / len(freqs)
            out[int(at * rate) + i] = v * math.exp(-decay * x) * level * min(1, x * 200)
        return out

    def merge(*parts):
        out = [0.0] * max(len(p) for p in parts)
        for p in parts:
            for i, v in enumerate(p):
                out[i] += v
        return out

    return {"clang": lambda: tone((523, 1244, 2093, 2790), 1.1, 4.5, .5),
            "boom": lambda: tone((48, 61), 1.4, 2.6, .9),
            "whoosh": lambda: tone((180, 270), .9, 2.0, .3, sweep=900),
            "chime": lambda: merge(tone((784,), 1, 3, .22), tone((988,), 1, 3, .22, at=.12), tone((1319,), 1, 3, .22, at=.24)),
            "pop": lambda: tone((420,), .18, 22, .5, sweep=2600),
            "steps": lambda: merge(*[tone((95, 150), .12, 30, .45, at=i * .33) for i in range(7)]),
            "bleat": lambda: merge(*[tone((430, 860, 1290), .09, 9, .3, at=i * .085) for i in range(6)])}[kind]()


def effects_track(shots, timeline, total, path, rate=24000):
    out = [0.0] * int(total * rate + rate)
    for shot, entry in zip(shots, timeline):
        for kind, later in shot["sfx"]:
            base = int((entry["start"] + later) * rate)
            for i, v in enumerate(effect(kind, rate)):
                if base + i < len(out):
                    out[base + i] += v
    data = array("h", (int(max(-1, min(1, v)) * 30000) for v in out))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data.tobytes())


def captions(shots, timeline):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,DejaVu Sans,48,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,4,2,2,160,160,60,1
Style: Title,DejaVu Sans,110,&H0000D7FF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,7,4,8,60,60,120,1
Style: Small,DejaVu Sans,60,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,5,3,8,60,60,265,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    add = lambda a, b, style, text: rows.append(f"Dialogue: 0,{clock(a)},{clock(b)},{style},,0,0,0,,{text}")
    for shot, entry in zip(shots, timeline):
        a, b = entry["start"], entry["start"] + entry["frames"] / FPS
        for (_, _, english), line in zip(shot["lines"], entry["lines"]):
            add(a + line["start"], min(a + line["start"] + line["secs"] + .2, b), "Sub", english)
        if "title" in shot["fx"]:
            add(a, b, "Title", r"{\fad(300,200)}GAON KA JUGAADU")
            add(a + .5, b, "Small", r"{\fad(300,200)}Episode 1 · Where did the bridge go?")
    return head + "\n".join(rows) + "\n"


def assemble(part):
    shots = PARTS[part]
    timeline = json.loads((OUT / "voice" / "timeline.json").read_text())
    total = sum(e["frames"] for e in timeline) / FPS
    have = len(list((OUT / "frames").glob("*.jpg")))
    if have != round(total * FPS):
        raise SystemExit(f"only {have} of {round(total * FPS)} frames were drawn")
    (OUT / "subs.ass").write_text(captions(shots, timeline))
    effects_track(shots, timeline, total, OUT / "sfx.wav")
    inputs, chains, mix = [], [], []

    def sound(source, chain):
        n = len(inputs)
        inputs.append(["-i", str(source)])
        chains.append(f"[{n + 1}:a]{chain},aformat=sample_rates=48000:channel_layouts=stereo[a{n}]")
        mix.append(f"[a{n}]")

    for e in timeline:
        for line in e["lines"]:
            sound(OUT / "voice" / line["file"], f"loudnorm=I=-15:TP=-1.5,adelay={int((e['start'] + line['start']) * 1000)}:all=1")
    spans = []
    for shot, e in zip(shots, timeline):
        if spans and spans[-1][0] == shot["music"]:
            spans[-1][2] += e["frames"] / FPS
        else:
            spans.append([shot["music"], e["start"], e["frames"] / FPS])
    for mood, start, secs in spans:
        sound(ROOT / "music" / f"{mood}.mp3", f"atrim=0:{secs:.2f},loudnorm=I=-29:TP=-3,afade=t=in:d=0.25,"
              f"afade=t=out:st={max(secs - .35, 0):.2f}:d=0.35,adelay={int(start * 1000)}:all=1")
    sound(OUT / "sfx.wav", "volume=0.8")
    graph = ";".join(chains) + f";{''.join(mix)}amix=inputs={len(mix)}:normalize=0,alimiter=limit=0.95,atrim=0:{total:.3f}[a];" \
        f"[0:v]fps=24,ass={OUT / 'subs.ass'},format=yuv420p[v]"
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(OUT / "frames" / "%05d.jpg")]
    for x in inputs:
        cmd += x
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18",
                          "-preset", "slow", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}",
                          str(OUT / f"part{part}.mp4")], check=True)
    print("Built part", part, round(total, 1), "seconds", flush=True)


if __name__ == "__main__":
    mode, part = sys.argv[1], int(sys.argv[2])
    if mode == "render":
        frames(part, int(sys.argv[3]), int(sys.argv[4]))
    else:
        {"voice": voice, "stills": stills, "assemble": assemble}[mode](part)

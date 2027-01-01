"""The first marketing Short for the series: meet the cast. Modes:
  voice                  acted lines and the timeline      -> out/voice/
  stills                 one test picture per beat         -> out/still_*.jpg
  render <part> <parts>  this job's share of the frames    -> out/frames/
  assemble               video, captions, music, upload    -> out/premiere.mp4"""
import json, math, os, random, shutil, subprocess, sys, tempfile, wave
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent)]
OUT = Path("out"); OUT.mkdir(exist_ok=True)
FPS = 12  # drawn twelve times a second, like hand animation

VOICES = {  # name: (Gemini voice, how to act)
    "narrator": ("Charon", "Hindi film trailer narrator: deep, suspenseful, clear"),
    "bittu": ("Puck", "Hindi, a 19 year old inventor: confident, playful, fast"),
    "gudiya": ("Leda", "Hindi, a sharp teenage girl: teasing, sarcastic, lively"),
    "seth": ("Algenib", "Hindi, a greedy middle aged shopkeeper: sly, slow, amused"),
    "dadi": ("Gacrux", "Hindi, a very old grandmother of 75: slow, tired, frail and slightly shaky voice, breathy, with pauses, never energetic"),
    "chintu": ("Zephyr", "Hindi, a small excited child: high, panicked, funny"),
}
BEATS = [  # key, speaker, spoken line, English caption, name card, music
    ("bridge", "narrator", "रामपुर में एक रात... पूरा का पूरा पुल गायब हो गया!", "One night in Rampur... the whole bridge VANISHED!", "", "tense"),
    ("bittu", "bittu", "टेंशन मत लो! मैं हूँ बिट्टू... जुगाड़ है ना!", "Relax! I'm Bittu... I've got a jugaad!", "BITTU · the inventor", "action"),
    ("gudiya", "gudiya", "भैया का जुगाड़? पिछली बार वाई-फ़ाई के चक्कर में छत उड़ गई थी।", "His jugaad? Last time he blew off our roof for Wi-Fi.", "GUDIYA · misses nothing", "comedy"),
    ("seth", "seth", "नदी पार करनी है? मेरी नाव है ना... पाँच सौ रुपये! ऑनलाइन भी चलेगा।", "Need to cross? My boat... 500 rupees. Online is fine.", "SETH · everything has a price", "mystery"),
    ("dadi", "dadi", "ये पहली बार नहीं हुआ बच्चों... पचास साल पहले भी हुआ था।", "This is not the first time... it happened 50 years ago.", "DADI · remembers everything", "suspense"),
    ("chintu", "chintu", "अरे मोती! वो नक्शा है, उसे मत खा!", "MOTI! That's the map! Don't eat it!", "CHINTU & MOTI · trouble", "happy"),
    ("mill", "narrator", "और बंद पड़ी चक्की का पहिया... अपने आप घूमने लगा। आख़िर चोर है कौन?", "Then the locked mill's wheel began to turn... Who is behind it?", "", "suspense"),
    ("all", "bittu", "गाँव का जुगाड़ू! पहला एपिसोड, दस जनवरी, रविवार को। सब्सक्राइब कर लो!", "Episode 1 drops Sunday, 10 January. Subscribe!", "", "happy"),
]


def length(f):
    with wave.open(str(f)) as w:
        return w.getnframes() / w.getframerate()


def levels(f):
    """How loud the line is in every drawn frame, 0 to 1: this opens the mouth."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "12000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array("h", raw); step = 12000 // FPS
    rms = [math.sqrt(sum(v * v for v in a[i:i + step]) / max(len(a[i:i + step]), 1)) for i in range(0, len(a), step)]
    top = sorted(rms)[int(len(rms) * .9)] or 1
    return [round(min(r / top, 1), 2) if r > top * .12 else 0 for r in rms]


def voice():
    import media
    folder = OUT / "voice"; folder.mkdir(exist_ok=True)
    files = {}
    for pair in (("narrator", "bittu"), ("gudiya", "seth"), ("dadi", "chintu")):  # two voices to a call
        mine = [(i, b) for i, b in enumerate(BEATS) if b[1] in pair]
        with tempfile.TemporaryDirectory() as t:
            got = media.dramatic_voice([{"who": b[1], "say": b[2]} for _, b in mine], Path(t), "hi", VOICES)
            if not got:
                raise SystemExit("the acted voice is not available right now")
            for (i, _), f in zip(mine, got):
                shutil.copy(f, folder / f"{i}.wav"); files[i] = folder / f"{i}.wav"
    beats, at = [], 0.0
    for i in range(len(BEATS)):
        lead = 1.1 if i == 0 else .25
        secs = lead + length(files[i]) + (1.9 if i == len(BEATS) - 1 else .45)
        frames = math.ceil(secs * FPS)
        mouth = [0] * round(lead * FPS) + levels(files[i])
        beats.append({"start": round(at, 3), "frames": frames, "lead": lead, "mouth": (mouth + [0] * frames)[:frames]})
        at += frames / FPS
    (folder / "timeline.json").write_text(json.dumps(beats))
    print("Voice ready,", round(at, 1), "seconds", flush=True)


class World:
    """The town, the river with its bridge, and the old mill, each far enough apart to stay out of shot."""

    def __init__(self, samples, size):
        import bpy, cast
        self.bpy, self.c = bpy, cast
        self.scene, self.camera = cast.stage()
        self.scene.cycles.samples = samples
        self.scene.render.use_persistent_data = True
        self.scene.render.resolution_x, self.scene.render.resolution_y = size
        self.people = {who: cast.character(k, (0, 0, 0)) for who, k in cast.CAST.items()}
        self.goat = cast.goat((0, 0, 0))
        self.bridge = self.group(self.make_bridge)
        self.group(self.make_mill)
        cast.ball((31.6, 22, 7.5), 1.0, cast.mat("#fff4d0", .5, glow=3))
        self.sparks = self.group(self.make_sparks)
        self.sun = [o for o in self.scene.collection.objects if o.type == "LIGHT"]

    def group(self, make):
        before = set(self.bpy.data.objects)
        make()
        return [o for o in self.bpy.data.objects if o not in before]

    def river(self, x):
        c = self.c
        c.box((x, 5, .03), (3.4, 40, .02), c.mat("#1d6fa5", .04, metal=.35), None, .002)
        for s in (-1, 1):
            c.box((x + s * 1.85, 5, .07), (.3, 40, .14), c.mat("#8a6f4d", .95), None, .04)
            for i, y in enumerate((5, 9, 14)):
                c.tree(x + s * (3.4 + i * .6), y, "#3f7d3a")
        random.seed(3)
        for _ in range(40):
            c.box((x + random.uniform(-1.5, 1.5), random.uniform(-6, 14), .045), (random.uniform(.15, .5), .015, .003),
                  c.mat("#bfe6ff", .2, glow=.5), None, .001)

    def make_bridge(self):  # only the bridge itself is returned; the river stays
        self.river(30)
        self.river_parts = set(self.bpy.data.objects)
        c = self.c
        wood, dark = c.mat("#a2672f", .8), c.mat("#5a3618", .8)
        for i in range(17):
            x = 27.9 + i * .263
            z = .42 + math.sin(i / 16 * math.pi) * .18
            c.box((x, 2, z), (.22, 1.1, .07), wood, None, .012)
        for y in (1.45, 2.55):
            for x in (27.9, 29.3, 30.7, 32.1):
                c.cone((x, y, .1), (x, y, 1.25), .065, .05, dark)
            c.line([(27.9, y, 1.15), (28.6, y, .98), (29.3, y, 1.2), (30, y, 1.02), (30.7, y, 1.2), (31.4, y, .98), (32.1, y, 1.15)], .028, dark)

    def make_mill(self):
        c = self.c
        self.river(-30)
        stone = c.mat("#8d8478", .95)
        c.box((-31.6, 4.2, 1.5), (3.0, 2.2, 3.0), stone, None, .08)
        c.cone((-31.6, 4.2, 3.0), (-31.6, 4.2, 4.3), 2.4, .05, c.mat("#5a2f24", .9))
        c.box((-32.3, 3.08, .8), (.7, .06, 1.5), c.mat("#4a2e1f", .8), None, .03)
        c.ball((-32.12, 3.02, .8), .07, c.mat("#d4a017", .25, metal=1))
        c.box((-31.4, 3.08, 2.3), (.6, .05, .5), c.mat("#ffb347", .3, glow=2.2), None, .03)
        self.wheel = c.empty((-29.4, 3.4, 1.35))
        wood = c.mat("#7a4a24", .85)
        for y in (3.25, 3.55):
            c.ring((-29.4, y, 1.35), 1.25, 1.25, .06, wood, self.wheel)
        for i in range(10):
            a = i * math.pi / 5
            end = (-29.4 + math.cos(a) * 1.25, 3.4, 1.35 + math.sin(a) * 1.25)
            c.line([(-29.4, 3.4, 1.35), end], .045, wood, self.wheel)
            c.box(end, (.42, .42, .07), wood, self.wheel, .01, (0, -a, 0))
        c.ball((-29.4, 3.3, 1.35), .16, c.mat("#3a3f46", .4, metal=.8), self.wheel)

    def make_sparks(self):
        c = self.c
        random.seed(11)
        for _ in range(70):
            c.ball((30 + random.uniform(-2.3, 2.3), 2 + random.uniform(-.7, .7), .6 + random.uniform(-.3, .9)),
                   random.uniform(.015, .05), c.mat("#8ff3ff", .3, glow=9))

    def show(self, objects, visible):
        for o in objects:
            o.hide_render = not visible

    def light(self, kind):
        sky, strength, e1, c1, e2, c2 = {
            "day": ("#9fd0f5", .75, 3.1, "#ffe6bd", 1.3, "#bcd6ff"),
            "dusk": ("#e7a58c", .6, 2.2, "#ffbe85", 1.3, "#a79bff"),
            "night": ("#2a4488", .8, 2.0, "#b4c8ff", 1.5, "#3fd0ff")}[kind]
        bg = self.scene.world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (*self.c.lin(sky), 1); bg.inputs["Strength"].default_value = strength
        for lamp, energy, color in zip(self.sun, (e1, e2), (c1, c2)):
            lamp.data.energy = energy; lamp.data.color = self.c.lin(color)

    def place(self, who, x, y, turn=0.0):
        rig = self.people[who]
        self.show([rig["root"]] + list(rig["root"].children_recursive), True)
        rig["base"] = self.c.Vector((x, y, 0)); rig["turn"] = turn
        rig["root"].rotation_euler = (0, 0, turn)
        return rig

    def frame(self, beat, k, total, mouth, t, name):
        """Set and render drawn frame k of a beat."""
        key = BEATS[beat][0]
        f = k / max(total - 1, 1)
        for rig in self.people.values():
            self.show([rig["root"]] + list(rig["root"].children_recursive), False)
        goat = [self.goat["root"]] + list(self.goat["root"].children_recursive)
        self.show(goat, False)
        self.show(self.bridge_only, key == "bridge" and f < .56)
        self.show(self.sparks, key == "bridge" and .5 < f < .74)
        for i, o in enumerate(self.sparks):
            o.scale = (max(0, 1 - abs(f - .6) / .15),) * 3
        self.light({"bridge": "night", "mill": "night", "dadi": "dusk"}.get(key, "day"))
        pose = self.c.pose
        act = lambda who, x, y, turn, left, right, **kw: pose(self.place(who, x, y, turn), t, left, right, **kw)
        m = mouth
        if key == "bridge":
            cam = ((30.5, -5.2, 2.0), (30, 2, 1.0), (30, -3.9, 1.35), (30, 2, .9), 45)
        elif key == "bittu":
            act("bittu", 0, 0, 0, "hip" if f > .45 else "rest", "point" if .45 < f else "wave", mouth=m, brow=.5, tilt=.05, seed=1)
            cam = ((.45, -2.9, 1.25), (0, 0, 1.14), (0, -2.15, 1.38), (0, 0, 1.28), 55)
        elif key == "gudiya":
            act("gudiya", 0, 0, -.12, "hip", "phone" if f < .4 else "show", mouth=m, nod=.18 if f < .18 else 0, tilt=-.09, brow=.7 if f > .4 else 0, seed=2)
            cam = ((-.5, -2.4, 1.25), (0, 0, 1.12), (-.15, -2.0, 1.3), (0, 0, 1.18), 55)
        elif key == "seth":
            act("seth", 0, 0, .1, "phone", "show" if f > .45 else "hip", mouth=m, brow=.8 if f > .5 else -.2, tilt=.07, seed=3)
            cam = ((.2, -2.1, 1.38), (0, 0, 1.3), (.35, -2.6, 1.2), (0, 0, 1.12), 55)
        elif key == "dadi":
            act("dadi", 0, 0, -.08, "think" if f > .5 else "rest", "show", mouth=m, nod=.06, brow=.4, seed=4)
            cam = ((0, -2.7, 1.15), (0, 0, 1.0), (0, -1.7, 1.25), (0, 0, 1.15), 58)
        elif key == "chintu":
            self.show(goat, True)
            self.goat["root"].location = (.27, .05, 0); self.goat["root"].rotation_euler = (0, 0, -2.5)
            self.goat["head"].rotation_euler = (math.sin(t * 13) * .08, math.sin(t * 7) * .12, 0)
            act("chintu", -.27, -.05, .25, "up" if f < .55 else "hip", "up" if f < .55 else "point", mouth=m, brow=1, nod=.08, look=.15, seed=5)
            cam = ((0, -3.9, 1.2), (.04, 0, .78), (.04, -3.25, .98), (.04, 0, .72), 55)
        elif key == "mill":
            self.wheel.rotation_euler = (0, max(0, f - .18) * 4.2, 0)
            cam = ((-31.4, -9.2, 1.7), (-30.6, 3, 1.75), (-30.4, -6.8, 1.6), (-30.4, 3, 1.65), 45)
        else:
            act("seth", -.82, .75, .12, "phone", "hip", seed=3)
            act("dadi", .8, .7, -.12, "rest", "show", seed=4)
            act("gudiya", -.52, 0, .08, "hip", "wave", seed=2)
            act("bittu", .06, .12, 0, "up" if f > .6 else "hip", "wave" if f <= .6 else "up", mouth=m, brow=.5, seed=1)
            act("chintu", .62, -.1, -.1, "up", "up", seed=5)
            self.show(goat, True)
            self.goat["root"].location = (-.05, -.62, 0); self.goat["root"].rotation_euler = (0, 0, -.5)
            cam = ((0, -6.6, 1.55), (0, 0, 1.08), (0, -5.5, 1.35), (0, 0, 1.02), 52)
        a0, l0, a1, l1, lens = cam
        s = f * f * (3 - 2 * f)
        V = self.c.Vector
        eye, look = V(a0).lerp(V(a1), s), V(l0).lerp(V(l1), s)
        d = look - eye
        cm = self.camera
        cm.location = eye; cm.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cm.data.lens = lens; cm.data.dof.use_dof = True; cm.data.dof.focus_distance = d.length
        cm.data.dof.aperture_fstop = 1.6 if key not in ("bridge", "mill", "all") else 4
        self.scene.render.filepath = str(name.resolve())
        self.bpy.ops.render.render(write_still=True)

    @property
    def bridge_only(self):
        return [o for o in self.bridge if o not in self.river_parts]


def frames(part, parts):
    beats = json.loads((OUT / "voice" / "timeline.json").read_text())
    todo = [(b, k) for b, beat in enumerate(beats) for k in range(beat["frames"])]
    world = World(24, (1080, 1920))
    (OUT / "frames").mkdir(exist_ok=True)
    first = [0]
    for beat in beats:
        first.append(first[-1] + beat["frames"])
    for n in range(part, len(todo), parts):  # every job takes every n-th frame, so all jobs take alike
        b, k = todo[n]
        world.frame(b, k, beats[b]["frames"], beats[b]["mouth"][k], (first[b] + k) / FPS, OUT / "frames" / f"{n:05d}.jpg")
        print("frame", n, flush=True)


def stills():
    world = World(16, (720, 1280))
    for b, f in ((0, .3), (0, .6), (1, .7), (2, .7), (3, .7), (4, .7), (5, .4), (6, .8), (7, .8)):
        world.frame(b, int(f * 40), 41, .8 if b not in (0, 6) else 0, 1.0 + b, OUT / f"still_{b}_{int(f * 10)}.jpg")


def clock(s):
    return f"{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}"


def captions(beats, total):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,DejaVu Sans,60,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,6,3,2,90,90,360,1
Style: Name,DejaVu Sans,50,&H00141414,&H00141414,&H0000D7FF,&H0000D7FF,1,0,0,0,100,100,0,0,3,14,0,8,60,60,210,1
Style: Title,DejaVu Sans,92,&H0000D7FF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,9,4,8,50,50,230,1
Style: Date,DejaVu Sans,58,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,7,3,8,50,50,370,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    add = lambda a, b, style, text: rows.append(f"Dialogue: 0,{clock(a)},{clock(b)},{style},,0,0,0,,{text}")
    for (key, _, _, english, name, _), beat in zip(BEATS, beats):
        a, b = beat["start"], beat["start"] + beat["frames"] / FPS
        add(a + beat["lead"] - .15, b, "Sub", english)
        if name:
            add(a, b, "Name", r"{\fad(150,100)}" + name)
        if key == "all":
            add(a, total, "Title", r"{\fad(300,0)}GAON KA JUGAADU")
            add(a + .6, total, "Date", r"{\fad(300,0)}EPISODE 1 · SUN 10 JAN")
    return head + "\n".join(rows) + "\n"


def assemble():
    beats = json.loads((OUT / "voice" / "timeline.json").read_text())
    total = sum(b["frames"] for b in beats) / FPS
    have = len(list((OUT / "frames").glob("*.jpg")))
    if have != round(total * FPS):
        raise SystemExit(f"only {have} of {round(total * FPS)} frames were drawn")
    (OUT / "subs.ass").write_text(captions(beats, total))
    inputs, chains, mix = [], [], []

    def sound(source, chain, lavfi=False):
        n = len(inputs)
        inputs.append((["-f", "lavfi"] if lavfi else []) + ["-i", source])
        chains.append(f"[{n + 1}:a]{chain},aformat=sample_rates=48000:channel_layouts=stereo[a{n}]")
        mix.append(f"[a{n}]")

    for i, b in enumerate(beats):
        sound(str(OUT / "voice" / f"{i}.wav"), f"loudnorm=I=-15:TP=-1.5,adelay={int((b['start'] + b['lead']) * 1000)}:all=1")
    spans = []  # neighbouring beats with the same music play it once
    for beat, b in zip(BEATS, beats):
        if spans and spans[-1][0] == beat[5]:
            spans[-1][2] += b["frames"] / FPS
        else:
            spans.append([beat[5], b["start"], b["frames"] / FPS])
    for mood, start, secs in spans:
        sound(str(ROOT / "music" / f"{mood}.mp3"), f"atrim=0:{secs:.2f},loudnorm=I=-29:TP=-3,afade=t=in:d=0.25,"
              f"afade=t=out:st={max(secs - .35, 0):.2f}:d=0.35,adelay={int(start * 1000)}:all=1")
    boom = beats[0]["start"] + beats[0]["frames"] / FPS * .54
    sound("sine=frequency=52:duration=1.4", f"volume=2.2,afade=t=out:d=1.35,adelay={int(boom * 1000)}:all=1", True)
    for note, later in ((784, 0), (988, .12), (1319, .24)):  # a little chime under the title
        sound(f"sine=frequency={note}:duration=1", f"volume=.18,afade=t=out:d=0.9,adelay={int((beats[-1]['start'] + later) * 1000)}:all=1", True)
    graph = ";".join(chains) + f";{''.join(mix)}amix=inputs={len(mix)}:normalize=0,alimiter=limit=.95,atrim=0:{total:.2f}[a];" \
        f"[0:v]fps=24,ass={OUT / 'subs.ass'},format=yuv420p[v]"
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(OUT / "frames" / "%05d.jpg")]
    for x in inputs:
        cmd += x
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18",
                          "-preset", "slow", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", str(OUT / "premiere.mp4")], check=True)
    print("Built", round(total, 1), "second Short", flush=True)
    if os.getenv("PREVIEW") != "true":
        upload([beat[5] for beat in BEATS])


def upload(moods):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    credits = dict(line.split(": ", 1) for line in (ROOT / "music" / "CREDITS.txt").read_text().splitlines() if ": " in line)
    text = ("रामपुर का पुल रातों-रात गायब! Meet Bittu, Gudiya, Seth, Dadi, Chintu and Moti.\n"
            "Gaon Ka Jugaadu, a new animated series. Episode 1: Sunday, 10 January.\nआपको किस पर शक है? Comment करो!\n\n"
            "AI voices; 3D animation made with code.\n\nMusic:\n" + "\n".join(credits[f"{m}.mp3"] for m in dict.fromkeys(moods))
            + "\n\n#Shorts #cartoon #GaonKaJugaadu #animation")
    body = {"snippet": {"title": "पुल गायब! 😱 चोर कौन? | Gaon Ka Jugaadu #Shorts", "description": text, "categoryId": "1",
                        "tags": ["cartoon", "hindi cartoon", "Gaon Ka Jugaadu", "animated series", "mystery", "jugaad"],
                        "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    res = build("youtube", "v3", credentials=creds).videos().insert(
        part="snippet,status", body=body, media_body=MediaFileUpload(str(OUT / "premiere.mp4"), resumable=True)).execute()
    print(f"Uploaded: https://youtu.be/{res['id']} private", flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "render":
        frames(int(sys.argv[2]), int(sys.argv[3]))
    else:
        {"publish": lambda: upload([beat[5] for beat in BEATS]), "voice": voice, "stills": stills, "assemble": assemble}[mode]()

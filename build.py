"""Step-by-step build Shorts ("can a bed fly?"): code plans the 3D steps, the AI writes the two-voice Hindi lines."""
import json, os, subprocess, tempfile
from pathlib import Path

import long
import main as bot
import media
from studio import render as studio

OUT = Path("out")
DONE = Path("builds.json")
BASES = {"cycle": "cycle", "bed": "bed", "bathtub": "bathtub", "sofa": "sofa", "chair": "kursi (chair)", "cart": "thela (wooden cart)"}

# one step = the problem seen on screen, the part that fixes it, and the true idea behind the fix
# (problem act, problem label, part, part label, result act, result label, info card, the science)
FLOAT = ("sink", "IT SINKS!", "floats", "+ 2 DRUMS", "rise", "IT FLOATS!", "BUOYANCY", "A thing floats when the water it pushes away weighs as much as it does. Big sealed air drums push away a lot of water and weigh little.")
PADDLE = ("stuck", "NOT MOVING", "paddles", "+ PADDLES", "go", "IT MOVES!", "ACTION = REACTION", "Blades push water backward and the water pushes the craft forward (Newton's third law).")
SAIL = ("stuck", "NOT MOVING", "sail", "+ SAIL", "go", "WIND POWER!", "WIND = FREE POWER", "A sail catches moving air and the wind pushes the craft.")
RUDDER = ("wobble", "CAN'T TURN", "rudder", "+ RUDDER", "steer", "IT STEERS!", "TAIL SWINGS, NOSE TURNS", "A turned rudder sends water to one side, the back moves the other way and the craft turns.")
WIDE = ("wobble", "WOBBLY!", "wide", "WIDER DRUMS", "cruise", "STEADY!", "WIDER = STEADIER", "Floats placed farther apart resist tipping much better.")
WHEELS = ("stuck", "WON'T MOVE", "wheels", "+ WHEELS", "go", "IT ROLLS!", "LESS FRICTION", "Rolling wheels have far less friction than dragging on the ground.")
ENGINE = ("stuck", "TOO SLOW", "engine", "+ ENGINE", "go", "FAST!", "FUEL TO MOTION", "An engine turns the energy in fuel into turning force.")
LIGHTS = ("wobble", "CAN'T SEE!", "headlights", "+ HEADLIGHTS", "cruise", "BRIGHT!", "SEE AND BE SEEN", "Headlights light the road ahead and help others see you.")
WINGS = ("stuck", "CAN'T FLY", "wings", "+ WINGS", "go", "WINGS ON!", "LIFT", "Moving wings push air downward and the air pushes the wing up: this is lift. It needs speed.")
PROP = ("stuck", "NO SPEED", "propeller", "+ PROPELLER", "fly", "TAKE OFF!", "THRUST", "A propeller throws air backward, which pushes the craft forward until the wings make enough lift.")
TAIL = ("wobble", "UNSTABLE!", "tail", "+ TAIL", "fly", "SMOOTH!", "BALANCE", "The tail keeps the nose pointing steadily, like the feathers on an arrow.")
BALLOONS = ("stuck", "TOO HEAVY", "balloons", "+ BALLOONS", "rise", "IT LIFTS!", "LIGHTER THAN AIR", "Helium is lighter than air, so it pushes up; in real life this needs thousands of party balloons for one person.")
SKIS = ("stuck", "STUCK IN SNOW", "skis", "+ SKIS", "go", "IT SLIDES!", "SPREAD THE WEIGHT", "Long skis spread the weight over more snow, so you sink less and slide.")
ROCKET = ("stuck", "TOO SLOW", "rocket", "+ ROCKETS", "go", "ZOOM!", "PUSH FROM GAS", "A rocket throws hot gas backward and is pushed forward; it is dangerous and only for trained engineers.")

GOALS = {  # name: place, what it becomes, night?, steps
    "boat": ("river", "pedal boat", False, [FLOAT, PADDLE, RUDDER, WIDE]),
    "car": ("road", "road car", True, [WHEELS, ENGINE, LIGHTS]),
    "plane": ("field", "aeroplane", False, [WINGS, PROP, TAIL]),
    "sled": ("snow", "snow vehicle", False, [SKIS, ("stuck", "NOT MOVING", *PROP[2:4], "go", "IT MOVES!", "THRUST", PROP[7]), ("wobble", "CAN'T TURN", "rudder", "+ TAIL FIN", "steer", "IT STEERS!", "STEER WITH AIR", "A fin in the fast air behind a propeller can turn a snow vehicle.")]),
    "ship": ("river", "sail boat", False, [FLOAT, SAIL, RUDDER, WIDE]),
}
MOODS = {"hook": "teasing, big disbelief", "goal": "bold, building suspense", "try": "excited countdown, then shock",
         "fail": "dramatic and shocked", "why": "clear, like revealing a secret", "fix": "confident, having a clever idea",
         "win": "amazed and delighted", "roof": "playful", "end": "proud grand finale"}


def ideas():
    """Every base with every goal, ordered so neighbours differ in both."""
    bases, goals = list(BASES), list(GOALS)
    return [(bases[i % len(bases)], goals[i % len(goals)]) for i in range(len(bases) * len(goals))]


def plan(base, goal):
    """The silent storyboard: what happens in each shot."""
    place, into, night, steps = GOALS[goal]
    water, fly = place == "river", goal == "plane"

    def shot(role, who, label, tone, act, cam, brief, **extra):
        return dict(role=role, who=who, label=label, tone=tone, act=act, cam=cam, brief=brief, mood=MOODS[role], **extra)

    shots = [shot("hook", "girl", "WAIT... WHAT?", "white", "bank" if water else "idle", "far", f"friend is surprised to see him with a {base} here"),
             shot("goal", "boy", f"{base.upper()} TO {into.upper()}?", "gold", "bank" if water else "idle", "close", f"he says this {base} will become a {into} today"),
             shot("try", "boy", "TEST 1", "white", "rollin" if water else "stuck", "side", "he counts down and tries it as it is")]
    cams = ["front", "high", "side", "back", "low", "high"]
    for i, (p_act, p_label, part, add_label, r_act, r_label, info, why) in enumerate(steps):
        if goal == "car" and base == "cycle" and part == "wheels":
            p_act, p_label, info = "wobble", "IT FALLS!", "4 WHEELS = STEADY"
            why = "Two wheels need balance; extra wheels at the sides stop it tipping over."
        if not (i == 0 and water):  # the first water failure needs no extra line: the test shot shows it
            shots.append(shot("fail", "girl", p_label, "red", p_act, cams[i % 6], f"problem: {p_label}"))
        else:
            shots.append(shot("fail", "girl", p_label, "red", "sink", "front", "it is sinking into the river"))
        shots.append(shot("fix", "boy", add_label, "white", "rise" if r_act == "rise" else ("go" if part in ("paddles", "sail") else "idle" if not water else "cruise"),
                          "back" if part in ("rudder", "engine", "tail", "rocket") else cams[(i + 1) % 6],
                          f"he adds: {add_label[2:] if add_label.startswith('+ ') else add_label}; one short reason. Science: {why}", add=part))
        shots.append(shot("win", "girl" if i % 2 == 0 else "boy", r_label, "green", r_act, cams[(i + 2) % 6],
                          f"it works ({r_label}); say in simple words why. Science: {why}", info=info, arrows=part == "floats"))
    air = "fly" if fly else "cruise"
    shots += [shot("roof", "girl", "+ ROOF", "gold", air, "low", "she wants a roof too", add="canopy"),
              shot("end", "boy", f"{into.upper()}!", "green", air, "far", f"there it is: the {base} is now a {into}", add="flag")]
    return dict(base=base, goal=goal, place=place, into=into, night=night, shots=shots)


def write(p):
    """Ask the AI for the spoken lines of a storyboard."""
    for s in p["shots"]:  # one narrator explains the engineering; the friend only reacts at the start and at problems
        s["who"] = "girl" if s["role"] in ("hook", "fail") else "boy"
    board = [{"n": i, "speaker": "Riya (short reaction)" if s["who"] == "girl" else "Arjun (explains)", "tone": s["mood"],
              "what_happens": s["brief"]} for i, s in enumerate(p["shots"])]
    prompt = f"""You write a lively Hindi YouTube Short: a cartoon where Arjun turns a {BASES[p['base']]} into a {p['into']}, step by step. It is about solving engineering problems, not chit-chat.
Storyboard: {json.dumps(board, ensure_ascii=False)}
Return JSON: {{"title": "catchy Hinglish title in Latin letters, under 70 characters, ending with #Shorts",
"lines": [{{"say": "...", "caption": "..."}} exactly {len(board)} items, one per storyboard shot, in order]}}
Rules:
- "say": spoken Hindi in Devanagari, natural and punchy. Riya's lines are reactions of at most 6 words. Arjun's lines (8 to 18 words) state what is wrong, why it happens, what he fits and how that solves it. No teasing or small talk in his lines.
- "caption": the same line in simple English, no Devanagari, under 90 characters.
- Every science statement must be true and match the given science. Add no numbers, names or records of your own.
- It is an imaginary cartoon: never tell viewers to try or build it. No danger jokes, religion, politics or brands."""
    for _ in range(3):
        r = bot.ask(prompt)
        lines = r.get("lines", [])
        if (len(lines) == len(p["shots"]) and all(x.get("say") and x.get("caption") for x in lines)
                and not any("ऀ" <= c <= "ॿ" for x in lines for c in x["caption"])):
            return r["title"], lines
        print("The script did not fit the storyboard; asking again", flush=True)
    raise RuntimeError("no usable script")


def build(p, title, lines, tmp):
    scenes = [dict(s, **line) for s, line in zip(p["shots"], lines)]
    scenes += [dict(who="boy", say="मेरा तो मानना है, ये कमाल की चीज़ है।", caption="I think this is just amazing.", label="SIMPLE SCIENCE",
                    tone="white", act=scenes[-1]["act"], cam="close", voice="opinion"),
               dict(who="boy", say="आपको क्या लगता है? Comment में बताओ।", caption="What do you think? Tell me in the comments.",
                    label="YOUR IDEA NEXT?", tone="gold", act=scenes[-1]["act"], cam="side", voice="comment")]
    audio = long.voices(scenes, tmp / "v")
    lengths = [max(bot.duration(a), 1.9) for a in audio]  # short lines still need time for the action to be seen
    padded = []
    for i, (clip, length) in enumerate(zip(audio, lengths)):
        out = tmp / f"p{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-af", f"aresample=24000,apad,atrim=0:{length}",
                        "-ac", "1", str(out)], check=True)
        padded.append(out)
    joined, mixed = tmp / "voice.wav", tmp / "mix.wav"
    inputs = [y for a in padded for y in ("-i", str(a))]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", f"concat=n={len(padded)}:v=0:a=1",
                    str(joined)], check=True)
    sounds = [dict(x, env="none", action="slam" if x.get("add") else "bounce" if x.get("tone") == "red" else "")
              for x in scenes]
    media.soundtrack(joined, lengths, mixed, sounds, "story")
    shots = [dict({k: x.get(k, "") for k in ("caption", "label", "tone", "add", "act", "cam", "arrows", "info", "who")},
                  d=length, levels=bot.mouth(a)) for x, a, length in zip(scenes, padded, lengths)]
    headline = f"{p['base']} to {p['into']}".upper()
    OUT.mkdir(exist_ok=True)
    spec = {"build": True, "headline": headline, "shots": shots, "base": p["base"], "place": p["place"], "night": p["night"]}
    studio.render(spec, mixed, OUT / "build.mp4")
    meta = {"title": title if "#Shorts" in title else f"{title} #Shorts",
            "description": f"{BASES[p['base']]} से {p['into']}, step by step! ये सिर्फ़ animation है, इसे घर पर try न करें।\n"
                           f"Some lines are in my own voice. AI voices; 3D animation made with code.\n\n#Science #{p['goal'].title()} #Shorts",
            "tags": [p["into"], p["base"], "science", "how it works", "animation", "hindi"]}
    (OUT / "build.json").write_text(json.dumps(meta, ensure_ascii=False))
    print("Built", round(sum(lengths)), "s:", meta["title"], flush=True)
    return meta


def main():
    done = json.loads(DONE.read_text()) if DONE.exists() else []
    if os.getenv("PUBLISH"):  # upload a video that an earlier run already built
        bot.PRIVACY = "private"
        bot.upload(OUT / "build.mp4", dict(json.loads((OUT / "build.json").read_text()), for_kids=False),
                   os.environ["YT_REFRESH_TOKEN"])
        DONE.write_text(json.dumps(done + [os.environ["PUBLISH"]], indent=1))
        return
    forced = os.getenv("IDEA")  # e.g. "bed:plane"
    left = [(b, g) for b, g in ideas() if f"{b}:{g}" not in done]
    if not forced and not left:
        raise SystemExit("All build ideas have been used; add new bases or goals in build.py")
    base, goal = forced.split(":") if forced else left[0]
    print("Idea:", base, "->", goal, "| ideas left:", len(left), flush=True)
    p = plan(base, goal)
    title, lines = write(p)
    with tempfile.TemporaryDirectory() as t:
        meta = build(p, title, lines, Path(t))
    if os.getenv("PREVIEW") != "true":
        bot.PRIVACY = "private"
        bot.upload(OUT / "build.mp4", dict(meta, for_kids=False), os.environ["YT_REFRESH_TOKEN"])
        DONE.write_text(json.dumps(done + [f"{base}:{goal}"], indent=1))


if __name__ == "__main__":
    main()

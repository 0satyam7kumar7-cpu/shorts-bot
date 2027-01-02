"""Engineering Short 1: how ISRO's LVM3 drops its stages. Vertical, 24 fps. Script and sources: 01-lvm3.md. Modes:
  voice                 narration and timeline              -> out/voice/
  stills                two test pictures per shot          -> out/still_*.jpg
  render <job> <jobs>   this job's share of frames          -> out/frames/ (picture + label anchors)
  assemble              video, labels, music, sound         -> out/lvm3.mp4
  publish               upload the built video as private"""
import json, math, os, random, shutil, subprocess, sys, tempfile, wave
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "series"), str(ROOT)]
OUT = Path("out"); OUT.mkdir(exist_ok=True)
FPS = 24
VOICE = {"narrator": ("Charon", "Standard, formal Hindi science documentary narrator: clear, confident, engaging, measured pace; "
                                "say the English technical words naturally")}
SAY = [line.split(" | ")[2] for line in (HERE / "01-lvm3.md").read_text().splitlines()
       if line.startswith("| ") and len(line.split(" | ")) == 4 and line.split(" | ")[0][2:].isdigit()]
HEADS = [("640 TONNES", "WHERE DOES IT GO?"), ("86%", "IS FUEL"), ("LIFT-OFF", "BOOSTERS ONLY"), ("CORE", "IGNITION"),
         ("EMPTY?", "DROP IT"), ("SHIELD", "OFF"), ("CORE STAGE", "GOODBYE"), ("CRYOGENIC", "STAGE"),
         ("~27,000", "km/h"), ("IN ORBIT", "UNDER 16 MINUTES")]


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


class Rocket:
    """One unit is five metres: 43.5 m of rocket is 8.7 units."""

    def __init__(self, samples, size):
        import bpy, cast
        self.bpy, self.c = bpy, cast
        self.scene, self.camera = cast.stage()
        for o in list(bpy.data.objects):  # keep the lights and camera, clear the town
            if o.type not in ("LIGHT", "CAMERA"):
                bpy.data.objects.remove(o)
        s = self.scene
        s.cycles.samples = samples; s.render.use_persistent_data = True
        s.cycles.max_bounces = 5
        s.render.resolution_x, s.render.resolution_y = size
        self.sun = [o for o in s.collection.objects if o.type == "LIGHT"]
        self.fire_noise = []
        s.cycles.transparent_max_bounces = 24
        random.seed(4)
        self.boosters = [self.booster(-1), self.booster(1)]
        self.core = self.core_stage()
        self.upper = self.upper_stage()
        self.fairing = [self.fairing_half(-1), self.fairing_half(1)]
        self.sat, self.panels = self.satellite()
        self.flames = {"b0": self.flame((-.76, 0, 0), .27, 2.6), "b1": self.flame((.76, 0, 0), .27, 2.6),
                       "core": self.flame((0, 0, .02), .3, 2.4), "c25": self.flame((0, 0, 4.12), .22, 1.7, blue=True)}
        self.sets = {"studio": self.group(self.make_studio), "pad": self.group(self.make_pad),
                     "space": self.group(self.make_space), "clouds": self.group(self.make_clouds)}
        self.smoke = self.group(self.make_smoke)
        self.spray = self.group(self.make_spray)
        self.fog = self.group(self.make_fog)
        self.sky = self.load_sky()
        self.clearcoat()
        self.air = self.group(self.make_air)

    # ---------- building ----------
    def group(self, make):
        before = set(self.bpy.data.objects)
        make()
        return [o for o in self.bpy.data.objects if o not in before]

    def text(self, body, p, size, color, vertical=True):
        curve = self.bpy.data.curves.new("t", "FONT"); curve.body = body; curve.size = size
        curve.align_x = "CENTER"; curve.align_y = "CENTER"; curve.extrude = .004
        o = self.bpy.data.objects.new("t", curve); self.scene.collection.objects.link(o)
        o.location = p; o.rotation_euler = (math.pi / 2, -math.pi / 2 if vertical else 0, 0)
        curve.materials.append(self.c.mat(color, .5))
        return o

    def shells(self, rings, color, parent, thick=.022):
        """A casing twice over: whole, and with the side facing us cut away."""
        m = self.c.mat(color, .32, metal=.15)
        whole = self.c.lathe(rings, m, parent, thick=thick)
        cut = self.c.lathe(rings, m, parent, gap=2.3, thick=thick)
        return [whole], [cut]

    def straight(self, z0, z1, r, n=4):
        return [(z0 + (z1 - z0) * i / n, r, r, 0) for i in range(n + 1)]

    def bands(self, heights, r, color, parent):
        m = self.c.mat(color, .4)
        return [self.c.lathe([(z - h / 2, r, r, 0), (z + h / 2, r, r, 0)], m, parent, thick=.012) for z, h in heights]

    def tank(self, z0, z1, r, color, parent, glow=.15):
        """A filling that can rise from empty: scale the returned joint."""
        joint = self.c.empty((0, 0, z0), parent)
        m = self.c.mat(color, .35, glow=glow)
        self.c.cone((0, 0, z0 + r * .35), (0, 0, z1 - r * .35), r, r, m, joint)
        for z in (z0 + r * .35, z1 - r * .35):
            self.c.ball((0, 0, z), r, m, joint, (1, 1, .38))
        return joint

    def nozzle(self, x, y, z0, z1, r0, r1, parent):
        m = self.c.mat("#3b3f46", .3, metal=.9)
        return self.c.lathe([(z0, r0, r0, 0), ((z0 + z1) / 2, (r0 + r1) / 2 * .92, (r0 + r1) / 2 * .92, 0), (z1, r1, r1, 0)],
                            m, self.joint_at((x, y, 0), parent), thick=.012)

    def joint_at(self, p, parent):
        """A lathe is drawn round its own zero; this moves one sideways."""
        x, y, z = p
        if not (x or y or z):
            return parent
        key = self.c.empty((0, 0, 0))
        key.parent = parent; key.location = (x, y, z); key.matrix_parent_inverse = parent.matrix_world.inverted()
        self.bpy.context.view_layer.update()
        return key

    def booster(self, side):
        c = self.c
        g = c.empty((0, 0, 0))
        side_joint = c.empty((0, 0, 0), g)
        rings = self.straight(.32, 5.0, .32) + [(5.22, .25, .25, 0), (5.45, .13, .13, 0), (5.6, .02, .02, 0)]
        whole, cut = self.shells(rings, "#f2f0ea", side_joint)
        extra = self.bands([(.42, .14), (2.0, .04), (3.5, .04), (4.9, .12)], .332, "#c8402f", side_joint)
        self.nozzle(0, 0, 0, .34, .25, .15, side_joint)
        fill = self.tank(.4, 4.9, .27, "#d9822b", side_joint)
        bore = c.cone((0, -.22, .55), (0, -.22, 4.75), .055, .055, c.mat("#3a1d0c", .9), side_joint)
        side_joint.location.x = side * .76
        self.bpy.context.view_layer.update()
        return {"root": g, "whole": whole + extra, "cut": cut, "fill": [fill], "inner": [bore], "side": side}

    def core_stage(self):
        c = self.c
        g = c.empty((0, 0, 0))
        whole, cut = self.shells(self.straight(.32, 4.35, .4), "#eeebe4", g)
        skirt = self.bands([(.4, .16), (4.45, .24)], .412, "#2b2f37", g)
        flag = [c.box((0, -.405, z), (.34, .012, .075), c.mat(col, .6), g, .002)
                for z, col in ((3.05, "#ff9933"), (2.975, "#f8f8f8"), (2.9, "#138808"))]
        name = [self.text("I S R O", (0, -.418, 1.75), .3, "#1d3f8f")]
        for o in name:
            o.parent = g; o.matrix_parent_inverse = g.matrix_world.inverted()
        for x in (-.15, .15):
            self.nozzle(x, 0, .02, .34, .14, .07, g)
        fills = [self.tank(.5, 2.15, .34, "#e0a93b", g), self.tank(2.3, 4.15, .34, "#b0452f", g)]
        return {"root": g, "whole": whole + flag + name, "cut": cut, "fill": fills, "inner": skirt, "side": 0}

    def upper_stage(self):
        c = self.c
        g = c.empty((0, 0, 5.8))
        whole, cut = self.shells(self.straight(4.6, 7.2, .4), "#f4f2ec", g)
        band = self.bands([(7.12, .14), (4.68, .1)], .412, "#c9a227", g)
        name = self.text("LVM3", (0, -.418, 5.85), .3, "#1d3f8f")
        name.parent = g; name.matrix_parent_inverse = g.matrix_world.inverted()
        self.nozzle(0, 0, 4.15, 4.68, .22, .09, g)
        lox = self.tank(4.78, 5.65, .34, "#9fd8ff", g, glow=.35)
        lh2 = self.tank(5.8, 7.08, .34, "#4fb6ff", g, glow=.35)
        frost = []
        for _ in range(140):
            a, z = random.uniform(-math.pi, 0), random.uniform(5.85, 7.05)
            if abs(a + math.pi / 2) > 1.05:
                frost.append(c.ball((math.cos(a) * .405, math.sin(a) * .405, z), random.uniform(.008, .022),
                                    c.mat("#eaf8ff", .2, glow=.5), g))
        return {"root": g, "whole": whole + [name], "cut": cut, "fill": [lox, lh2], "inner": band, "side": 0, "frost": frost}

    def fairing_half(self, side):
        c = self.c
        g = c.empty((0, 0, 7.2))
        rings = [(7.2, .41, .41, 0), (7.38, .5, .5, 0), (7.75, .51, .51, 0), (8.1, .5, .5, 0),
                 (8.42, .4, .4, 0), (8.68, .25, .25, 0), (8.86, .09, .09, 0), (8.9, .012, .012, 0)]
        half = c.lathe(rings, c.mat("#f7f5ef", .3, metal=.15), thick=.022, gap=math.pi)
        half.rotation_euler = (0, 0, side * -math.pi / 2)
        half.parent = g; half.matrix_parent_inverse = g.matrix_world.inverted()
        return {"root": g, "half": half, "side": side}

    def satellite(self):
        c = self.c
        g = c.empty((0, 0, 7.75))
        gold = c.mat("#d8a32a", .28, metal=1)
        c.box((0, 0, 7.75), (.42, .42, .6), gold, g, .03)
        c.box((0, -.215, 7.8), (.26, .03, .3), c.mat("#e9eef5", .2, metal=.4), g, .01)
        c.cone((0, 0, 8.05), (0, 0, 8.22), .03, .15, c.mat("#eef1f5", .25, metal=.6), g)
        panels = []
        for side in (-1, 1):
            hinge = c.empty((side * .215, 0, 7.75), g)
            for i in range(3):
                x = side * (.24 + .31 * i + .16)
                c.box((x, 0, 7.75), (.29, .025, .46), c.mat("#17336e", .15, metal=.7), hinge, .006)
                for dz in (-.11, .11):
                    c.box((x, -.016, 7.75 + dz), (.28, .004, .008), c.mat("#9db8ff", .3), hinge, .001)
            panels.append((hinge, side))
        return g, panels

    def flame(self, p, r, length, blue=False):
        c = self.c
        g = c.empty(p)
        x, y, z = p
        outer, mid, core = (("#3e7bff", "#8fd0ff", "#eefaff") if blue else ("#ff6a13", "#ffb423", "#fff3c4"))
        for radius, ln, color, glow, solid in ((r * 1.25, length * 1.12, outer, 2.2, .55), (r, length, outer, 4, .9),
                                               (r * .66, length * .72, mid, 7, .95), (r * .36, length * .46, core, 13, 1)):
            c.cone((x, y, z), (x, y, z - ln), radius, radius * .18, self.fire(color, glow, solid), g)
        return g

    def fire(self, color, strength, solid):
        """Glowing gas: thins out towards the tip and flickers unevenly, with no hard outline."""
        m = self.bpy.data.materials.new("fire"); m.use_nodes = True
        t = m.node_tree; t.nodes.clear()
        new, link = t.nodes.new, t.links.new

        def math_node(op, a, b=None):
            n = new("ShaderNodeMath"); n.operation = op; n.use_clamp = True
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                elif v is not None:
                    link(v, n.inputs[i])
            return n.outputs[0]

        coord = new("ShaderNodeTexCoord"); split = new("ShaderNodeSeparateXYZ")
        link(coord.outputs["Generated"], split.inputs[0])
        noise = new("ShaderNodeTexNoise"); noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 7
        link(coord.outputs["Object"], noise.inputs["Vector"])
        self.fire_noise.append(noise)
        tail = math_node("POWER", math_node("SUBTRACT", 1.0, split.outputs["Z"]), 1.25)
        edge = new("ShaderNodeLayerWeight"); edge.inputs["Blend"].default_value = .35
        body = math_node("POWER", math_node("SUBTRACT", 1.0, edge.outputs["Facing"]), .8)
        uneven = math_node("ADD", math_node("MULTIPLY", noise.outputs["Fac"], 1.1), .4)
        alpha = math_node("MULTIPLY", math_node("MULTIPLY", math_node("MULTIPLY", tail, body), uneven), solid)
        glow = new("ShaderNodeEmission"); glow.inputs["Color"].default_value = (*self.c.lin(color), 1)
        glow.inputs["Strength"].default_value = strength
        clear = new("ShaderNodeBsdfTransparent"); blend = new("ShaderNodeMixShader")
        link(alpha, blend.inputs[0]); link(clear.outputs[0], blend.inputs[1]); link(glow.outputs[0], blend.inputs[2])
        link(blend.outputs[0], new("ShaderNodeOutputMaterial").inputs["Surface"])
        return m

    def make_studio(self):
        c = self.c
        c.box((0, 0, -.62), (60, 60, .04), c.mat("#16233d", .22, metal=.3), None, .001)
        for i in range(-12, 13):
            c.box((i * 1.2, 4, -.595), (.012, 30, .004), c.mat("#2f6f9f", .5, glow=.7), None, .001)
            c.box((0, i * 1.2, -.595), (30, .012, .004), c.mat("#2f6f9f", .5, glow=.7), None, .001)

    def make_pad(self):
        c = self.c
        c.box((0, 30, -.75), (200, 100, .1), self.wet_concrete(), None, .01)
        self.rough_ground()
        c.box((0, 110, -.68), (200, 70, .05), c.mat("#2d6f99", .1, metal=.3), None, .01)
        c.box((0, 0, -.45), (4.2, 3.0, .5), c.mat("#70757c", .8), None, .08)
        steel = c.mat("#b9492f", .5, metal=.5)
        for x in (-3.4, -2.5):
            for y in (1.6, 2.5):
                c.line([(x, y, -.7), (x, y, 10.2)], .05, steel)
        for i in range(15):
            z = i * .72
            for y in (1.6, 2.5):
                c.line([(-3.4, y, z), (-2.5, y, z + .72)], .025, steel)
                c.line([(-3.4, y, z), (-2.5, y, z)], .03, steel)
        for i in range(34):
            x, y = random.uniform(-24, 24), random.uniform(9, 60)
            if abs(x) > 5:
                c.blob([("b", (x + random.uniform(-.4, .4), y, random.uniform(-.3, .5)), random.uniform(.5, .9)) for _ in range(4)],
                       c.mat("#3f7d3a", .9), voxel=.14, smooth=2)

    def make_space(self):
        bpy, c = self.bpy, self.c
        earth = bpy.data.materials.new("earth"); earth.use_nodes = True
        t = earth.node_tree; bsdf = t.nodes["Principled BSDF"]
        coord = t.nodes.new("ShaderNodeTexCoord")

        def noise(scale, stops):
            n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
            n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .62
            t.links.new(coord.outputs["Object"], n.inputs["Vector"])
            ramp = t.nodes.new("ShaderNodeValToRGB")
            els = ramp.color_ramp.elements
            while len(els) < len(stops):
                els.new(.5)
            for e, (pos, col) in zip(els, stops):
                e.position = pos; e.color = (*self.c.lin(col), 1)
            t.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
            return ramp.outputs["Color"]

        land = noise(.035, [(.48, "#0d3f7a"), (.52, "#1b5f8f"), (.535, "#4a7a3a"), (.64, "#8b7a4a")])
        cloud = noise(.06, [(.5, "#000000"), (.68, "#ffffff")])
        blend = t.nodes.new("ShaderNodeMix"); blend.data_type = "RGBA"; blend.blend_type = "SCREEN"
        blend.inputs[0].default_value = .9
        t.links.new(land, blend.inputs[6]); t.links.new(cloud, blend.inputs[7])
        t.links.new(blend.outputs[2], bsdf.inputs["Base Color"])
        t.links.new(blend.outputs[2], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = .18; bsdf.inputs["Roughness"].default_value = .75
        bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=120, location=(0, 60, -134))
        self.earth = c.add(bpy.context.object, earth)
        air = bpy.data.materials.new("air"); air.use_nodes = True
        t = air.node_tree; t.nodes.clear()
        out = t.nodes.new("ShaderNodeOutputMaterial"); weight = t.nodes.new("ShaderNodeLayerWeight")
        weight.inputs["Blend"].default_value = .15
        power = t.nodes.new("ShaderNodeMath"); power.operation = "POWER"; power.inputs[1].default_value = 2.2
        glow = t.nodes.new("ShaderNodeEmission"); glow.inputs["Color"].default_value = (*c.lin("#6fc4ff"), 1)
        glow.inputs["Strength"].default_value = 1.4
        clear = t.nodes.new("ShaderNodeBsdfTransparent"); blend = t.nodes.new("ShaderNodeMixShader")
        t.links.new(weight.outputs["Facing"], power.inputs[0]); t.links.new(power.outputs[0], blend.inputs[0])
        t.links.new(clear.outputs[0], blend.inputs[1]); t.links.new(glow.outputs[0], blend.inputs[2])
        t.links.new(blend.outputs[0], out.inputs["Surface"])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=121.8, location=(0, 60, -134))
        c.add(bpy.context.object, air)
        star = c.mat("#ffffff", .5, glow=3)
        first = c.ball((0, 60, 0), .05, star)
        for _ in range(450):
            o = first.copy(); self.scene.collection.objects.link(o)
            o.location = (random.uniform(-55, 55), random.uniform(45, 80), random.uniform(-12, 60))
            o.scale = (random.uniform(.3, 1.3),) * 3

    def make_clouds(self):
        c = self.c
        self.cloud_home = []
        for i in range(12):
            x = random.choice((-1, 1)) * random.uniform(3.2, 9); y = random.uniform(3, 16); z = i * 2.6
            o = c.blob([("b", (x + random.uniform(-1.4, 1.4), y, z + random.uniform(-.3, .3)), random.uniform(.5, 1.0)) for _ in range(6)],
                       c.mat("#ffffff", .9, glow=.12), voxel=.16, smooth=3)
            self.cloud_home.append(o)

    def make_smoke(self):
        c = self.c
        m = c.mat("#ded8cf", .95, glow=.06)
        first = c.blob([("b", (0, 0, 0), .3)] + [("b", (random.uniform(-.24, .24), random.uniform(-.24, .24), random.uniform(-.2, .24)),
                                                  random.uniform(.12, .2)) for _ in range(11)], m, voxel=.035, smooth=1)
        self.puffs = [first]
        for _ in range(259):
            o = first.copy(); self.scene.collection.objects.link(o); self.puffs.append(o)
        self.puff_seed = [(random.uniform(0, 2 * math.pi), random.random(), random.uniform(.6, 1.35)) for _ in self.puffs]

    def clearcoat(self):
        """A glossy lacquer over every painted part of the rocket."""
        for color in ("#f2f0ea", "#eeebe4", "#f4f2ec", "#f7f5ef", "#c8402f", "#2b2f37", "#c9a227"):
            for m in self.bpy.data.materials:
                if m.name.startswith(color):
                    b = m.node_tree.nodes["Principled BSDF"]
                    b.inputs["Coat Weight"].default_value = 1.0
                    b.inputs["Coat Roughness"].default_value = .04

    def load_sky(self):
        """The evening sky photograph (HDRI, CC0) that lights the lift-off; None keeps the plain sky."""
        f = ROOT / "hdri" / "evening.hdr"
        if not f.exists():
            print("no HDRI sky file; using the plain sky", flush=True)
            return None
        t = self.scene.world.node_tree
        env = t.nodes.new("ShaderNodeTexEnvironment"); env.image = self.bpy.data.images.load(str(f))
        turn = t.nodes.new("ShaderNodeMapping"); coord = t.nodes.new("ShaderNodeTexCoord")
        import numpy as np  # find the sun in the picture and stand it low behind the rocket
        w, h = env.image.size
        px = np.empty(w * h * 4, np.float32); env.image.pixels.foreach_get(px)
        bright = px.reshape(h, w, 4)[..., :3].sum(2)
        column = np.unravel_index(bright.argmax(), bright.shape)[1]
        turn.inputs["Rotation"].default_value = (0, 0, (.5 - column / w) * 2 * math.pi - math.radians(99))
        t.links.new(coord.outputs["Generated"], turn.inputs["Vector"])
        t.links.new(turn.outputs["Vector"], env.inputs["Vector"])
        print("HDRI sky loaded", flush=True)
        return env.outputs["Color"]

    def wet_concrete(self):
        """Rough dry concrete broken by smooth dark puddles, which mirror the rocket and its flames."""
        m = self.bpy.data.materials.new("wet"); m.use_nodes = True
        t = m.node_tree; b = t.nodes["Principled BSDF"]
        coord = t.nodes.new("ShaderNodeTexCoord")

        def noise(scale, detail):
            n = t.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
            t.links.new(coord.outputs["Object"], n.inputs["Vector"])
            return n.outputs["Fac"]

        def ramp(source, stops):
            r = t.nodes.new("ShaderNodeValToRGB")
            for e, (pos, col) in zip(r.color_ramp.elements, stops):
                e.position = pos; e.color = col
            t.links.new(source, r.inputs["Fac"])
            return r.outputs["Color"]

        patches = noise(.22, 5)
        t.links.new(ramp(patches, [(.46, (.03, .03, .03, 1)), (.56, (.85, .85, .85, 1))]), b.inputs["Roughness"])
        t.links.new(ramp(patches, [(.46, (.045, .048, .055, 1)), (.56, (.24, .22, .19, 1))]), b.inputs["Base Color"])
        bump = t.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .25
        t.links.new(noise(6, 8), bump.inputs["Height"]); t.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        return m

    def rough_ground(self):
        """Stony ground around the pad, pushed into real bumps with a displacement map."""
        bpy, c = self.bpy, self.c
        stones = bpy.data.textures.new("stones", "VORONOI"); stones.noise_scale = 1.1
        for x in (-19, 19):
            bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=400, size=1, location=(x, 26, -.72))
            o = bpy.context.object; o.scale = (26, 70, 1)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            push = o.modifiers.new("displace", "DISPLACE"); push.texture = stones; push.strength = .42
            push.mid_level = .6; push.texture_coords = "GLOBAL"
            c.add(o, c.mat("#6f6453", .97))

    def make_spray(self):
        """Sparks thrown out by the engines and water kicked up from the wet pad."""
        c = self.c
        spark = c.ball((0, 0, 0), .022, c.mat("#ffb347", .4, glow=22))
        drop = c.ball((0, 0, 0), .02, c.mat("#cfe6ff", .05, glow=.6))
        self.sparks, self.drops = [spark], [drop]
        for first, items, n in ((spark, self.sparks, 220), (drop, self.drops, 320)):
            for _ in range(n - 1):
                o = first.copy(); self.scene.collection.objects.link(o); items.append(o)
        self.spray_seed = [(random.uniform(0, 2 * math.pi), random.random(), random.random()) for _ in range(320)]

    def make_fog(self):
        """Evening mist round the pad, with two floodlights whose beams show in it."""
        bpy = self.bpy
        m = bpy.data.materials.new("mist"); m.use_nodes = True
        t = m.node_tree; t.nodes.clear()
        vol = t.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Density"].default_value = .005; vol.inputs["Anisotropy"].default_value = .45
        t.links.new(vol.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 4))
        box = bpy.context.object; box.scale = (30, 24, 11); box.data.materials.append(m)
        for x in (-6.5, 6.5):
            lamp = bpy.data.lights.new("flood", "SPOT"); lamp.energy = 4200; lamp.color = (1, .82, .55)
            lamp.spot_size = math.radians(24); lamp.spot_blend = .4; lamp.shadow_soft_size = .15
            o = bpy.data.objects.new("flood", lamp); self.scene.collection.objects.link(o)
            o.location = (x, -2.5, -.3)
            o.rotation_euler = (self.c.Vector((0, 0, 5.5)) - o.location).to_track_quat("-Z", "Y").to_euler()

    def make_air(self):
        c = self.c
        first = c.ball((0, 0, 0), .035, c.mat("#7fe3ff", .4, glow=2.5))
        self.dots = [first]
        for _ in range(259):
            o = first.copy(); self.scene.collection.objects.link(o); self.dots.append(o)
        self.dot_home = [(random.uniform(-2.6, 2.6), random.uniform(-1.4, 1.4), random.uniform(0, 7)) for _ in self.dots]

    # ---------- one frame ----------
    def show(self, objects, visible):
        for o in objects:
            o.hide_render = not visible

    def whole_tree(self, g):
        return [g] + list(g.children_recursive)

    def environment(self, sky, strength, e1, c1, e2, c2):
        bg = self.scene.world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (*self.c.lin(sky), 1); bg.inputs["Strength"].default_value = strength
        for lamp, energy, color in zip(self.sun, (e1, e2), (c1, c2)):
            lamp.data.energy = energy; lamp.data.color = self.c.lin(color)

    def stage_state(self, part, cut=False, fill=1.0):
        g = part["root"]
        self.show(self.whole_tree(g), True)
        self.show(part["whole"], not cut)
        self.show(part["cut"], cut)
        for j in part["fill"]:
            self.show(list(j.children_recursive), cut and fill > .01)
            j.scale = (1, 1, max(fill, .01))
        self.show(part.get("frost", []), False)

    def frame(self, shot, f, secs, t, name):
        """Draw the shot at fraction f. secs is the time into the shot, t the time into the video."""
        bpy, V = self.bpy, self.c.Vector
        boost, core, upper = self.boosters, self.core, self.upper
        for o in self.flames.values():
            self.show(self.whole_tree(o), False)
        for group in self.sets.values():
            self.show(group, False)
        self.show(self.smoke, False); self.show(self.air, False)
        self.show(self.spray, False); self.show(self.fog, False)
        tree = self.scene.world.node_tree
        for link in list(tree.nodes["Background"].inputs["Color"].links):
            tree.links.remove(link)
        for b in boost:
            b["root"].location = (0, 0, 0); b["root"].rotation_euler = (0, 0, 0)
        core["root"].location = (0, 0, 0); core["root"].rotation_euler = (0, 0, 0)
        upper["root"].location = (0, 0, 5.8); upper["root"].rotation_euler = (0, 0, 0)
        for h in self.fairing:
            h["root"].location = (0, 0, 7.2); h["root"].rotation_euler = (0, 0, 0)
            self.show(self.whole_tree(h["root"]), True)
        self.sat.location = (0, 0, 7.75); self.sat.rotation_euler = (0, 0, 0)
        self.show(self.whole_tree(self.sat), True)
        for hinge, side in self.panels:
            hinge.scale = (.04, 1, 1); self.show(hinge.children_recursive, False)
        for part in boost + [core, upper]:
            self.stage_state(part)
        labels, hud, lens = [], None, 50
        lit = {}

        def drop(b, age, spread=1.0):  # a booster falling away
            if age > 0:
                b["root"].location = (b["side"] * spread * (age * .35 + age * age * .14), 0, -age * age * .42)
                b["root"].rotation_euler = (0, b["side"] * age * age * .045, 0)

        def split(age):  # the two halves of the shield swinging open
            for h in self.fairing:
                if age > 0:
                    h["root"].location = (h["side"] * (age * .22 + age * age * .09), 0, 7.2 - age * age * .2)
                    h["root"].rotation_euler = (0, h["side"] * min(age * .55, 1.6), 0)

        def space(stars_only=False):
            self.environment("#02040c", 1.0, 4.2, "#fff2dc", 1.7, "#6f9dff")
            self.show(self.sets["space"], True)

        def gone(part):
            self.show(self.whole_tree(part["root"]), False)

        s = smooth(f)
        if shot == 0:  # everything leaves, the satellite stays
            space()
            age = max(0, secs - .25)
            drop(boost[0], age * 1.2, .5); drop(boost[1], age * 1.2, .5)
            split(max(0, secs - .9))
            a = max(0, secs - 1.5)
            core["root"].location.z = -a * a * .9; core["root"].rotation_euler.y = a * .09
            a = max(0, secs - 2.3)
            upper["root"].location.z = 5.8 - a * a * .75; upper["root"].rotation_euler.y = -a * .08
            for hinge, side in self.panels:
                u = smooth((secs - 2.6) / 1.4)
                hinge.scale.x = .04 + .96 * u; self.show(hinge.children_recursive, u > 0)
            if secs < .25:
                lit = {"b0": 1, "b1": 1, "core": 1}
            k = smooth((secs - 2.6) / 2.6)
            eye, look, lens = mix((1.5, -21, 4.2), (.9, -7.4, 8.1), k), mix((0, 0, 4.2), (0, 0, 7.6), k), 46
            if secs > 4.4:
                labels = [("SATELLITE", (0, -.25, 7.9), (190, 1330))]
        elif shot == 1:  # cut open and filled
            self.environment("#0b1730", .9, 3.0, "#ffffff", 1.6, "#7fb8ff")
            self.show(self.sets["studio"], True)
            level = smooth((f - .08) / .6)
            for part in boost + [core, upper]:
                self.stage_state(part, True, level)
            eye, look, lens = mix((-5, -18, 5.6), (3, -17, 4.8), s), (0, 0, 4.25), 50
            labels = [("SOLID FUEL", (-.76, -.3, 2.6), (220, 1420)), ("LIQUID FUEL", (0, -.4, 1.4), (760, 1560)),
                      ("SUPER-COLD FUEL", (0, -.4, 6.4), (800, 560))]
        elif shot == 2:  # lift-off on the two boosters
            self.environment("#e79a63", .6, 1.7, "#ff9a4d", .6, "#6f86ff")
            bg = self.scene.world.node_tree.nodes["Background"]
            if self.sky:
                self.scene.world.node_tree.links.new(self.sky, bg.inputs["Color"])
                bg.inputs["Strength"].default_value = .28
            self.show(self.sets["pad"], True); self.show(self.smoke, True); self.show(self.fog, True)
            fire = smooth((f - .12) / .08)
            up = max(0, f - .3) ** 2 * 11
            for b in boost:
                b["root"].location.z = up
            core["root"].location.z = up; upper["root"].location.z = 5.8 + up
            for h in self.fairing:
                h["root"].location.z = 7.2 + up
            self.sat.location.z = 7.75 + up
            if fire:
                lit = {"b0": fire, "b1": fire}
            for o, (a, r, size) in zip(self.puffs, self.puff_seed):
                age = (secs * .55 + r) % 1
                far = .2 + age ** .7 * 5.2 * fire * (.35 + .65 * ((r * 7.3) % 1))
                o.location = (math.cos(a) * far, math.sin(a) * far * .55, -.35 + age * age * 1.5 * ((r * 3.1) % 1))
                o.scale = (size * (.35 + age * 1.25) * fire,) * 3
                o.rotation_euler = (a * 3, r * 9 + age, a)
            if not fire:
                self.show(self.smoke, False)
            thrust = fire * (.45 + .55 * smooth((f - .25) / .5))  # more spray as it gathers speed
            self.show(self.spray, fire > 0)
            for i, (o, (a, r, q)) in enumerate(zip(self.sparks, self.spray_seed)):
                age = (secs * (1.1 + q) + r) % 1
                far = .25 + age * (.8 + 2.6 * q)
                o.location = (math.copysign(.76, math.cos(a)) + math.cos(a) * far * .6, math.sin(a) * far * .6,
                              max(up + .1 - age * (2.2 + q), -.3) + age * age * .9)
                o.scale = ((1 - age) * 1.4,) * 3; o.hide_render = fire == 0 or i / len(self.sparks) > thrust
            for i, (o, (a, r, q)) in enumerate(zip(self.drops, self.spray_seed)):
                age = (secs * (.7 + .5 * q) + r) % 1
                far = 1.2 + age * (2 + 5 * q) * (.4 + thrust)
                o.location = (math.cos(a) * far, math.sin(a) * far * .6, -.6 + 4 * age * (1 - age) * (.6 + 1.8 * r) * thrust)
                o.scale = (1.3 - age, 1.3 - age, 1.8 - age); o.hide_render = fire == 0 or i / len(self.drops) > thrust
            eye = (4.5 - s * 1.5, -21, 1.6 + up * .35); look = (0, 0, 4.2 + up * .75); lens = 48
            hud = (f"T+{max(0, int((f - .14) * secs / max(f, .001)))} s", "ALTITUDE 0 km" if up < .1 else "LIFT-OFF")
            if f > .4:
                labels = [("S200 BOOSTER · ON", (-.76, -.3, 2.0 + up), (250, 1500)), ("CORE · OFF", (0, -.4, 3.4 + up), (830, 1000))]
        elif shot == 3:  # the core lights at 45 km
            self.environment("#1c4f9c", .75, 3.8, "#fff0d6", 1.5, "#8fb8ff")
            self.show(self.sets["space"], True); self.show(self.sets["clouds"], True)
            for i, o in enumerate(self.cloud_home):
                o.location.z = -((t * 5.5 + i * 2.6) % 31) + 18 - i * 2.6
            when = .45
            lit = {"b0": 1, "b1": 1}
            if f > when:
                lit["core"] = smooth((f - when) / .07)
            eye, look, lens = mix((-7, -16.5, -.5), (-4, -13.5, .4), s), (0, 0, 2.7), 42
            hud = (f"T+{int(106 + (f - when) * 12)} s", f"ALTITUDE {int(45 + (f - when) * 12)} km")
            if f > when:
                labels = [("CORE ENGINE · ON", (0, -.3, -.4), (760, 1600))]
        elif shot == 4:  # empty boosters leave
            space()
            when = .5
            for b in boost:
                if f < when:
                    self.stage_state(b, True, .22 * (1 - smooth(f / .36)))
            age = max(0, f - when) * secs
            drop(boost[0], age, 1.25); drop(boost[1], age, 1.25)
            lit = {"core": 1}
            if f < .36:
                lit.update({"b0": 1 - f / .36, "b1": 1 - f / .36})
            eye, look, lens = mix((0, -18.5, 3.2), (2.8, -19, 2.4), s), mix((0, 0, 3.4), (0, 0, 2.6), s), 50
            hud = (f"T+{int(132 + (f - when) * 10)} s", f"ALTITUDE {int(73 + (f - when) * 14)} km")
            if f < when:
                labels = [("EMPTY CASING", (-.76, -.3, 3.4), (260, 520))] if f > .3 else []
        elif shot == 5:  # the shield opens where the air has gone
            space()
            when = .52
            for b in boost:
                gone(b)
            split(max(0, f - when) * secs)
            lit = {"core": 1}
            self.show(self.air, True)
            left = 1 - smooth(f / when)
            for i, (o, (x, y, z)) in enumerate(zip(self.dots, self.dot_home)):
                o.location = (x, y, (z - t * 3.2) % 7 + 3.5)
                o.hide_render = i / len(self.dots) > left or (abs(x) < .7 and abs(y) < .7)
            eye, look, lens = mix((3.4, -10.5, 6.3), (1.4, -8.6, 7.6), s), (0, 0, 7.3), 46
            hud = (f"T+{int(174 + (f - when) * 9)} s", f"ALTITUDE {int(116 + (f - when) * 10)} km")
            if f < when:
                labels = [("AIR · ALMOST GONE", (1.4, -.5, 8.2), (780, 520))]
            elif f > when + .12:
                h = self.fairing[0]["root"]  # follow the half as it swings
                on_half = h.location + h.rotation_euler.to_matrix() @ V((-.42, -.25, .75))
                labels = [("PAYLOAD FAIRING", on_half, (270, 1500)),
                          ("SATELLITE", (0, -.25, 7.6), (800, 1420))]
        elif shot == 6:  # the core stage leaves
            space()
            when = .38
            for b in boost:
                gone(b)
            for h in self.fairing:
                gone(h)
            age = max(0, f - when) * secs
            core["root"].location.z = -age * .35 - age * age * .22; core["root"].rotation_euler.y = age * age * .008
            if f < when:
                lit = {"core": 1}
            elif age > .7:
                lit = {"c25": smooth((age - .7) / .35)}
            eye, look, lens = mix((-6, -14, 5.6), (-2.6, -13, 4.6), s), mix((0, 0, 4.9), (0, 0, 4.3), s), 48
            hud = (f"T+{int(302 + (f - when) * 8)} s", f"ALTITUDE {int(262 + (f - when) * 8)} km")
            if f > when + .1:
                labels = [("CORE STAGE", (core["root"].location.x, -.4, 3.5 + core["root"].location.z), (250, 1400))]
        else:
            for part in boost + [core]:
                gone(part)
            for h in self.fairing:
                gone(h)
            space()
            if shot == 7:  # inside the cryogenic stage
                self.stage_state(upper, True, 1.0)
                self.show(upper["frost"], True)
                lit = {"c25": 1}
                eye, look, lens = mix((-2.6, -9.2, 6.6), (1.6, -7.6, 6.0), s), (0, 0, 5.9), 50
                hud = ("T+304 s", "ALTITUDE 265 km")
                labels = [("LIQUID HYDROGEN\\N−253°C", (0, -.4, 6.5), (860, 760)), ("LIQUID OXYGEN", (0, -.4, 5.2), (270, 1450))]
                if f > .5:
                    labels.append(("CE-20 ENGINE", (0, -.2, 4.3), (780, 1620)))
            elif shot == 8:  # turning level and racing over the Earth
                turn = smooth(f / .3) * 1.35
                upper["root"].rotation_euler = (0, turn, 0)
                centre = V((0, 0, 5.8))
                self.sat.location = centre + V((math.sin(turn), 0, math.cos(turn))) * 1.95
                self.sat.rotation_euler = (0, turn, 0)
                nozzle = self.flames["c25"]
                nozzle.rotation_euler = (0, turn, 0)
                nozzle.location = centre + V((math.sin(turn), 0, math.cos(turn))) * -1.68
                lit = {"c25": 1}
                self.earth.rotation_euler = (0, -f * .5, 0)
                eye, look, lens = mix((-1.5, -17, 7.4), (1.2, -15.5, 6.8), s), (0, 0, 5.4), 46
                speed = int(round(27000 * smooth((f - .05) / .6), -2))
                hud = (f"{speed:,} km/h", "ORBITAL SPEED")
            else:  # the satellite is set free
                turn = 1.35
                axis = V((math.sin(turn), 0, math.cos(turn)))
                upper["root"].rotation_euler = (0, turn, 0)
                upper["root"].location = V((0, 0, 5.8)) - axis * smooth(f / .8) * 2.4
                gap = smooth((f - .12) / .6) * 1.1
                self.sat.location = V((0, 0, 5.8)) + axis * (1.95 + gap)
                level = smooth((f - .25) / .3)
                self.sat.rotation_euler = (0, turn * (1 - level), 0)
                for hinge, side in self.panels:
                    u = smooth((f - .4) / .35)
                    hinge.scale.x = .04 + .96 * u; self.show(hinge.children_recursive, u > 0)
                at = self.sat.location
                eye = mix((1.0, -11, 7.0), (at.x - .6, -7.6, at.z + .5), s)
                look = mix((1.2, 0, 6.0), (at.x, 0, at.z), s); lens = 48
                hud = ("T+943 s", "ALTITUDE 521 km")
                if f > .55:
                    labels = [("SATELLITE DEPLOYED ✓", (at.x, -.25, at.z + .2), (540, 1420))]
        if "c25" not in lit or shot != 8:
            self.flames["c25"].rotation_euler = (0, 0, 0)
            self.flames["c25"].location = (0, 0, 4.12)
        for n in self.fire_noise:
            n.inputs["W"].default_value = t * 9
        for key, power in lit.items():
            g = self.flames[key]
            self.show(self.whole_tree(g), True)
            flick = 1 + math.sin(t * 61 + len(key)) * .07 + math.sin(t * 37) * .05
            g.scale = (power * (1 + (flick - 1) * .5), power * (1 + (flick - 1) * .5), power * flick)
            if shot in (0, 2, 3, 4) and key != "c25":  # flames ride along with their stage
                owner = {"b0": boost[0], "b1": boost[1], "core": core}[key]["root"]
                base = {"b0": -.76, "b1": .76, "core": 0}[key]
                g.location = (base + owner.location.x, 0, owner.location.z)
            elif key == "core":
                g.location = (0, 0, core["root"].location.z)
        a = self.camera
        a.location = eye
        d = V(look) - V(eye)
        a.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        a.data.lens = lens
        close = shot in (5, 7, 9)
        a.data.dof.use_dof = close
        if close:  # the subject stays sharp, what is behind goes soft
            a.data.dof.focus_distance = d.length - .4
            a.data.dof.aperture_fstop = 1.7
        bpy.context.view_layer.update()
        from bpy_extras.object_utils import world_to_camera_view
        marks = []
        for text, point, place in labels:
            p = world_to_camera_view(self.scene, a, V(point))
            marks.append({"text": text, "x": round(p.x * 1080), "y": round((1 - p.y) * 1920), "to": place})
        self.scene.render.filepath = str(name.resolve())
        bpy.ops.render.render(write_still=True)
        name.with_suffix(".json").write_text(json.dumps({"shot": shot, "labels": marks, "hud": hud}))


def length(f):
    with wave.open(str(f)) as w:
        return w.getnframes() / w.getframerate()


def voice():
    import media
    folder = OUT / "voice"; folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        got = media.dramatic_voice([{"who": "narrator", "say": s} for s in SAY], Path(t), "hi", VOICE)
        if not got:
            raise SystemExit("the narration voice is not available right now")
        timeline, at = [], 0.0
        for i, f in enumerate(got):
            shutil.copy(f, folder / f"{i}.wav")
            lead = .15 if i == 0 else .25
            frames = math.ceil((lead + length(f) + (1.6 if i == len(got) - 1 else .45)) * FPS)
            timeline.append({"start": round(at, 4), "frames": frames, "lead": lead})
            at += frames / FPS
    (folder / "timeline.json").write_text(json.dumps(timeline))
    print("Voice ready,", round(at, 1), "seconds", flush=True)


def frames(job, jobs):
    timeline = json.loads((OUT / "voice" / "timeline.json").read_text())
    todo = [(s, k) for s, e in enumerate(timeline) for k in range(e["frames"])]
    rocket = Rocket(24, (1080, 1920))
    (OUT / "frames").mkdir(exist_ok=True)
    for n in range(job, len(todo), jobs):
        s, k = todo[n]
        rocket.frame(s, k / max(timeline[s]["frames"] - 1, 1), k / FPS, timeline[s]["start"] + k / FPS,
                     OUT / "frames" / f"{n:05d}.jpg")
        print("frame", n, flush=True)


def stills():
    rocket = Rocket(10, (540, 960))
    secs = 7.0
    for s in range(len(SAY)):
        for j, f in enumerate((.25, .82)):
            rocket.frame(s, f, f * secs, s * secs + f * secs, OUT / f"still_{s}_{j}.jpg")


def clock(s):
    return f"{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}"


def overlays(timeline):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Head,DejaVu Sans,92,&H00FFFFFF,&H00FFFFFF,&H00201408,&H80000000,1,0,0,0,100,100,0,0,1,7,3,5,40,40,40,1
Style: Pill,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00281A0C,&H00281A0C,1,0,0,0,100,100,0,0,3,14,0,5,20,20,20,1
Style: Hud,DejaVu Sans,46,&H00FFE14F,&H00FFFFFF,&H00201408,&H80000000,1,0,0,0,100,100,0,0,1,5,2,5,20,20,20,1
Style: Draw,DejaVu Sans,20,&H00FFE14F,&H00FFFFFF,&H00201408,&H00000000,0,0,0,0,100,100,0,0,1,2,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    add = lambda a, b, layer, style, text: rows.append(f"Dialogue: {layer},{clock(a)},{clock(b)},{style},,0,0,0,,{text}")
    for (top, bottom), e in zip(HEADS, timeline):
        a, b = e["start"], e["start"] + e["frames"] / FPS
        add(a, min(a + 2.6, b), 2, "Head", rf"{{\pos(540,168)\fad(80,150)\t(0,180,\fscx108\fscy108)}}{top}\N"
                                           rf"{{\1c&H00FFE14F&\fs{min(104, 1500 // len(bottom))}}}{bottom}")
    files = sorted((OUT / "frames").glob("*.json"))
    for n, path in enumerate(files):
        info = json.loads(path.read_text())
        a, b = n / FPS, (n + 1) / FPS
        if info["hud"]:
            big, small = info["hud"]
            add(a, b, 1, "Hud", rf"{{\pos(540,1765)\fs64}}{big}\N{{\fs34\1c&H00FFFFFF&}}{small}")
        for m in info["labels"]:
            x, y = m["x"], m["y"]
            tx, ty = m["to"]
            if not (0 <= x <= 1080 and 0 <= y <= 1920):
                continue
            nx, ny = -(y - ty), x - tx  # across the line, to give it width
            size = math.hypot(nx, ny) or 1
            nx, ny = round(nx / size * 2.5), round(ny / size * 2.5)
            add(a, b, 0, "Draw", rf"{{\pos(0,0)\p1}}m {x + nx} {y + ny} l {tx + nx} {ty + ny} {tx - nx} {ty - ny} {x - nx} {y - ny}{{\p0}}")
            add(a, b, 1, "Draw", rf"{{\pos(0,0)\p1}}m {x - 9} {y} b {x - 9} {y - 12} {x + 9} {y - 12} {x + 9} {y} "
                                 rf"b {x + 9} {y + 12} {x - 9} {y + 12} {x - 9} {y}{{\p0}}")
            add(a, b, 3, "Pill", rf"{{\pos({tx},{ty})}}{m['text']}")
    return head + "\n".join(rows) + "\n"


def sounds(timeline, total, path, rate=24000):
    """The rocket's own sounds: ignition boom, upthrust rumble, rushing air, separations and a closing chime."""
    import numpy as np
    out = np.zeros(int(total * rate) + rate)
    rng = np.random.default_rng(7)

    def add(at, sound, level):
        i = int(at * rate)
        sound = sound[:len(out) - i]
        out[i:i + len(sound)] += sound * level

    def clock(secs):
        return np.arange(int(secs * rate)) / rate

    def deep(secs, top):  # noise with everything above `top` Hz removed, so it never hisses
        n = int(secs * rate)
        spectrum = np.fft.rfft(rng.standard_normal(n))
        f = np.fft.rfftfreq(n, 1 / rate)
        spectrum *= np.clip((top - f) / (top * .5), 0, 1) * np.clip((f - 25) / 20, 0, 1)
        x = np.fft.irfft(spectrum, n)
        return x / (np.abs(x).max() or 1)

    def fade(x, up, down):
        t = np.arange(len(x)) / rate
        return x * np.clip(np.minimum(t / up, (len(x) / rate - t) / down), 0, 1)

    at = lambda s, f: timeline[s]["start"] + timeline[s]["frames"] / FPS * f
    gap = lambda s, f0, f1: at(s, f1) - at(s, f0)

    def thrust(s, f0, f1, level, swell=.4):
        secs = gap(s, f0, f1)
        t = clock(secs)
        x = deep(secs, 260)[:len(t)] * .8 + np.sin(2 * np.pi * 46 * t[:]) * .25
        add(at(s, f0), fade(x * (1 + .25 * np.sin(2 * np.pi * 13 * t)), swell, .35), level)

    def boom(s, f, level):
        t = clock(1.8)
        low = np.sin(2 * np.pi * (72 * t - 13 * t * t)) * np.exp(-t * 2.2)
        add(at(s, f), low + deep(1.8, 420) * np.exp(-t * 5) * .8, level)

    def rush(s, f0, f1, level):  # air tearing past, in swelling gusts
        secs = gap(s, f0, f1)
        t = clock(secs)
        x = deep(secs, 900)[:len(t)] * (.55 + .45 * np.sin(2 * np.pi * .8 * t) ** 2)
        add(at(s, f0), fade(x, .8, .6), level)

    def knock(s, f):
        t = clock(.9)
        add(at(s, f), (np.sin(2 * np.pi * 74 * t) + np.sin(2 * np.pi * 111 * t)) * .5 * np.exp(-t * 6), .7)
        add(at(s, f), np.sin(2 * np.pi * 930 * t) * np.exp(-t * 16), .14)
        w = clock(.7)
        add(at(s, f), deep(.7, 1400)[:len(w)] * np.sin(np.pi * w / .7) ** 2, .16)

    thrust(0, 0, .06, .5, .02)
    boom(2, .12, .85); thrust(2, .12, 1, .7, 1.0); rush(2, .4, 1, .16)
    thrust(3, 0, 1, .42); rush(3, 0, 1, .2); boom(3, .45, .7)
    thrust(4, 0, .5, .36); rush(4, 0, .5, .12)
    thrust(5, 0, .6, .2); thrust(6, .55, 1, .24); boom(6, .62, .4)
    thrust(7, 0, 1, .18); thrust(8, 0, .7, .24)
    for s, f in ((0, .04), (0, .22), (4, .5), (5, .52), (6, .38), (9, .14)):
        knock(s, f)
    for i, note in enumerate((784, 988, 1319)):
        t = clock(1.0)
        add(at(9, .62) + i * .12, np.sin(2 * np.pi * note * t) * np.exp(-t * 3) * np.minimum(t / .01, 1), .2)
    data = (np.clip(out, -1, 1) * 30000).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data.tobytes())


def assemble():
    timeline = json.loads((OUT / "voice" / "timeline.json").read_text())
    total = sum(e["frames"] for e in timeline) / FPS
    have = len(list((OUT / "frames").glob("*.jpg")))
    if have != round(total * FPS):
        raise SystemExit(f"only {have} of {round(total * FPS)} frames were drawn")
    (OUT / "labels.ass").write_text(overlays(timeline))
    sounds(timeline, total, OUT / "sfx.wav")
    # the same music and effects as the daily Shorts (media.soundtrack); the series tracks are not used here
    import media
    lengths = [e["frames"] / FPS for e in timeline]
    parts = []
    for i, (e, secs) in enumerate(zip(timeline, lengths)):
        part = OUT / f"p{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(OUT / "voice" / f"{i}.wav"), "-af",
                        f"loudnorm=I=-15:TP=-1.5,aresample=24000,adelay={int(e['lead'] * 1000)}:all=1,apad,atrim=0:{secs:.4f}",
                        "-ac", "1", str(part)], check=True)
        parts += ["-i", str(part)]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *parts, "-filter_complex", f"concat=n={len(lengths)}:v=0:a=1",
                    str(OUT / "voice.wav")], check=True)
    media.soundtrack(OUT / "voice.wav", lengths, OUT / "mix.wav", [{"env": "none"} for _ in lengths], "countdown")  # the rising loop
    span = lambda i: f"enable='between(t,{timeline[i]['start']:.3f},{timeline[i]['start'] + lengths[i] - .001:.3f})'"
    warm = f"colorbalance=rs=.07:rm=.08:bm=-.09:rh=.06:bh=-.07:{span(2)}"
    cold = ",".join(f"colorbalance=rs=-.04:bs=.09:bm=.04:rh=.02:{span(i)}" for i in (0, 1, 4, 5, 6, 7, 8, 9))
    look = f"{warm},{cold},eq=contrast=1.08:saturation=1.1,vignette=PI/6"
    graph = ("[1:a]aresample=48000[m];[2:a]aresample=48000,volume=0.9[x];"
             f"[m][x]amix=inputs=2:normalize=0,alimiter=limit=0.95,atrim=0:{total:.3f},aformat=channel_layouts=stereo[a];"
             f"[0:v]{look},ass={OUT / 'labels.ass'},format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(OUT / "frames" / "%05d.jpg")]
    cmd += ["-i", str(OUT / "mix.wav"), "-i", str(OUT / "sfx.wav")]
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17",
                          "-preset", "slow", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}",
                          str(OUT / "lvm3.mp4")], check=True)
    print("Built", round(total, 1), "seconds", flush=True)


def publish():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    text = ("640 टन के Rocket में से अंत में केवल Satellite क्यों बचता है? ISRO के LVM3 की Stage Separation, चरण दर चरण।\n"
            "Figures: ISRO LVM3-M6 flight brochure. 3D animation made with code; AI voice. Illustration, not to exact scale.\n\n"
            "#Shorts #ISRO #LVM3 #rocket #science")
    body = {"snippet": {"title": "ISRO का Rocket अपने हिस्से क्यों गिराता है? 🚀 LVM3 #Shorts", "description": text,
                        "categoryId": "28", "tags": ["ISRO", "LVM3", "rocket", "stage separation", "how it works", "hindi"],
                        "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    res = build("youtube", "v3", credentials=creds).videos().insert(
        part="snippet,status", body=body, media_body=MediaFileUpload(str(OUT / "lvm3.mp4"), resumable=True)).execute()
    print(f"Uploaded: https://youtu.be/{res['id']} private", flush=True)


if __name__ == "__main__":
    assert len(SAY) == 10
    if sys.argv[1] == "render":
        frames(int(sys.argv[2]), int(sys.argv[3]))
    else:
        {"voice": voice, "stills": stills, "assemble": assemble, "publish": publish}[sys.argv[1]]()

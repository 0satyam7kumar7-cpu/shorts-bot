"""The cartoon cast of "गाँव का जुगाड़ू": smooth 3D characters built in Blender. Run: python series/cast.py [samples]"""
import math, random, sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path("out"); OUT.mkdir(exist_ok=True)
MATS = {}


def lin(c):  # "#rrggbb" to the linear colour Blender wants
    return tuple(((int(c[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5))


def mat(color, rough=.6, sss=0.0, glow=0.0, metal=0.0):
    key = (color, rough, sss, glow, metal)
    if key not in MATS:
        m = bpy.data.materials.new(color); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        values = {"Base Color": (*lin(color), 1), "Roughness": rough, "Metallic": metal, "Subsurface Weight": sss,
                  "Subsurface Scale": .04, "Emission Color": (*lin(color), 1), "Emission Strength": glow}
        for k, v in values.items():
            if k in b.inputs:
                b.inputs[k].default_value = v
        MATS[key] = m
    return MATS[key]


def add(o, m, parent=None):
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def empty(p, parent=None):
    o = bpy.data.objects.new("joint", None); bpy.context.scene.collection.objects.link(o); o.location = p
    bpy.context.view_layer.update()
    if parent:
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
        bpy.context.view_layer.update()
    return o


def ball(p, r, m, parent=None, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=r, location=p, rotation=rot)
    o = bpy.context.object; o.scale = scale
    bpy.context.view_layer.update()
    return add(o, m, parent)


def cone(a, b, r1, r2, m, parent=None):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    bpy.context.view_layer.update()
    return add(o, m, parent)


def blob(shapes, m, parent=None, voxel=.014, smooth=6):
    """Weld balls ("b", centre, radius, scale) and limbs ("l", a, b, r1, r2) into one soft surface."""
    parts = []
    for s in shapes:
        if s[0] == "b":
            parts.append(ball(s[1], s[2], m, scale=s[3] if len(s) > 3 else (1, 1, 1)))
        else:
            _, a, b, r1, r2 = s
            parts += [cone(a, b, r1, r2, m), ball(a, r1, m), ball(b, r2, m)]
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.use_smooth_shade = True
    sm = o.modifiers.new("s", "SMOOTH"); sm.factor = .6; sm.iterations = smooth
    if parent:
        bpy.context.view_layer.update()
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def lathe(rings, m, parent=None, gap=0.0, thick=.012, seg=64):
    """A clean garment shape: rings are (height, half width, half depth, forward offset); gap opens the front."""
    verts, faces = [], []
    full = gap <= 0
    steps = seg if full else seg + 1
    for z, rx, ry, cy in rings:
        for i in range(steps):
            a = -math.pi / 2 + gap / 2 + (2 * math.pi - gap) * i / seg
            verts.append((math.cos(a) * rx, cy + math.sin(a) * ry, z))
    for r in range(len(rings) - 1):
        for i in range(steps if full else steps - 1):
            a, b = r * steps + i, r * steps + (i + 1) % steps
            faces.append((a, b, b + steps, a + steps))
    mesh = bpy.data.meshes.new("lathe"); mesh.from_pydata(verts, [], faces); mesh.update()
    o = bpy.data.objects.new("lathe", mesh); bpy.context.scene.collection.objects.link(o)
    so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = thick; so.offset = 0
    sd = o.modifiers.new("d", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    return add(o, m, parent)


def line(points, r, m, parent=None):
    c = bpy.data.curves.new("line", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.use_fill_caps = True
    sp = c.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, points)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = .55 if i in (0, len(points) - 1) else 1
    o = bpy.data.objects.new("line", c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
    if parent:
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def face(h, R, k, head):
    """Big expressive eyes, brows, nose and mouth on a head of radius R centred at h."""
    x0, y0, z0 = h
    at = lambda x, z, lift=.012: (x0 + x, y0 - math.sqrt(max(R * R - x * x - z * z, 0)) - lift, z0 + z)
    brow = mat(k.get("brow", "#1c120d"), .7)
    size = k.get("eye", 1.0)
    for s in (-1, 1):
        ex, ey, ez = x0 + s * .36 * R, y0 - .80 * R, z0 + .04 * R
        ball((ex, ey, ez), .25 * R * size, mat("#f7f4ee", .25), head, (1, .72, 1.14))
        ball((ex - s * .02 * R, y0 - .965 * R - .004, ez), .145 * R * size, mat(k.get("iris", "#4a2a12"), .15), head, (1, .35, 1.08))
        ball((ex - s * .02 * R, y0 - 1.005 * R - .005, ez), .08 * R * size, mat("#070505", .1), head, (1, .35, 1.08))
        ball((ex + .02 * R, y0 - 1.035 * R - .007, ez + .065 * R), .028 * R, mat("#ffffff", .1, glow=1.5), head)
        lift = k.get("brow_in", 0.0)
        line([at(s * .58 * R, .40 * R, .03 * R), at(s * .36 * R, .50 * R, .04 * R),
              at(s * .14 * R, (.43 + lift) * R, .03 * R)], .036 * R * k.get("thick", 1), brow, head)
        ball((x0 + s * .99 * R, y0, z0 - .05 * R), .19 * R, mat(k["skin"], .55, .3), head, (.55, .8, 1.1))
    ball((x0, y0 - .97 * R, z0 - .19 * R), .12 * R * k.get("nose", 1), mat(k["nose_skin"], .5, .3), head, (1, .85, .9))
    smile, w = k.get("smile", 1.0), .27 * R
    z = -.45 * R
    if k.get("open"):
        ball((x0, y0 - .86 * R, z0 + z - .03 * R), .15 * R, mat("#4a0e12", .5), head, (1.35, .55, .8))
        ball((x0, y0 - .93 * R, z0 + z + .035 * R), .09 * R, mat("#fbf8f0", .3), head, (1.6, .3, .38))
        ball((x0, y0 - .915 * R, z0 + z - .09 * R), .08 * R, mat("#c4484e", .4), head, (1.3, .35, .5))
    line([at(-w, z + smile * .09 * R), at(-w / 2, z + smile * .02 * R), at(0, z), at(w / 2, z + smile * .02 * R),
          at(w, z + smile * .09 * R)], .026 * R, mat(k.get("lip", "#8c3b34"), .45), head)


def character(k, pos, turn=0.0):
    """k describes one person; returns the root so a scene can place and move them."""
    H, R, W = k["height"], k["head"], k.get("width", 1.0)
    root = empty((0, 0, 0))
    skin = mat(k["skin"], .55, .3)
    shirt, legs, shoe, hairm = mat(k["shirt"], .8), mat(k["legs"], .85), mat(k["shoe"], .45), mat(k["hair"], .5)
    neck = H - 2 * R * .96
    hip = neck * k.get("hip", .52)
    h = (0, -.01, neck + R * .93)
    # legs and shoes
    for s in (-1, 1):
        x = s * .085 * W
        blob([("l", (x, 0, hip + .05), (x * 1.05, 0, hip * .52), .075 * W, .058), ("l", (x * 1.05, 0, hip * .52), (x * 1.1, 0, .1), .058, .045)], legs, root)
        blob([("b", (x * 1.15, -.035, .055), .07, (1, 1.6, .8)), ("b", (x * 1.15, -.105, .045), .055, (1.05, 1.1, .75))], shoe, root)
    # body: a fitted shirt with rounded shoulders
    belly = k.get("belly", 0)
    waist = hip + .12
    mid = (waist + neck - .09) / 2
    front = lambda b: -belly * b
    lathe([(hip - .02, .118 * W, .092, front(.02)), (waist, .11 * W + belly * .06, .088 + belly * .07, front(.07)),
           (mid, .128 * W + belly * .045, .098 + belly * .05, front(.05)), (neck - .15, .16 * W, .105, front(.01)),
           (neck - .085, .175 * W, .095, 0), (neck - .035, .13 * W, .08, 0), (neck - .005, .06, .05, 0), (neck + .004, .03, .03, 0)], shirt, root)
    if k.get("kurta"):
        lathe([(hip - .2, .158 * W, .128, 0), (hip - .02, .135 * W, .108, 0), (waist + .01, .114 * W, .093, 0)], shirt, root)
        lathe([(hip - .212, .162 * W, .131, 0), (hip - .185, .159 * W, .129, 0)], mat("#f2c14e", .6), root)
        line([(0, -.103, neck - .03), (0, -.113, neck - .19)], .007, mat("#f2c14e", .6), root)
    if k.get("skirt"):
        lathe([(.13, .24 * W, .19, 0), (hip * .5, .19 * W, .15, 0), (hip, .14 * W, .112, 0), (waist + .02, .113 * W, .092, 0)], shirt, root)
        lathe([(.118, .247 * W, .196, 0), (.175, .235 * W, .186, 0)], mat("#f2c14e" if k["shirt"] != "#f2a20c" else "#7b2d8e", .6), root)
    else:
        blob([("b", (0, 0, hip - .01), .105 * W, (1.08, .82, .75))], legs, root)
    blob([("l", (0, 0, neck - .08), (0, 0, neck + .06), .052, .05)], skin, root)
    # arms and hands
    for s in (-1, 1):
        sh = Vector((s * .148 * W, 0, neck - .085))
        pose = k.get("arms", ((.27, -.02, -.21), (.31, -.06, -.44)))[0 if s < 0 else 0]
        el = Vector((s * pose[0] * W, pose[1], neck + pose[2]))
        low = k.get("arms", ((.27, -.02, -.21), (.31, -.06, -.44)))[1]
        wr = Vector((s * low[0] * W, low[1], neck + low[2]))
        if s == 1 and k.get("wave"):
            el, wr = Vector((.33 * W, -.04, neck - .14)), Vector((.41 * W, -.1, neck + .12))
        arm = empty(sh, root)
        blob([("l", sh, el, .056 * W, .044), ("l", el, el.lerp(wr, .45), .049, .042)], shirt, arm)
        blob([("l", el.lerp(wr, .45), wr, .035, .03)], skin, arm)
        d = (wr - el).normalized()
        palm = wr + d * .045
        hand = [("b", palm, .045, (.95, .65, 1.05))]
        for f in (-.03, -.01, .01, .03):
            base = palm + Vector((f, -.004, 0))
            hand.append(("l", base, base + d * .065, .0125, .0105))
        hand.append(("l", palm + Vector((-s * .03, -.01, 0)), palm + Vector((-s * .062, -.025, 0)) + d * .03, .016, .012))
        blob(hand, skin, arm, voxel=.006, smooth=2)
    # head
    head = empty((0, 0, neck + .02), root)
    x, y, z = h
    blob([("b", h, R), ("b", (x, y - .18 * R, z - .42 * R), .68 * R, (1.05, 1, .82)),
          ("b", (x - .36 * R, y - .42 * R, z - .3 * R), .42 * R), ("b", (x + .36 * R, y - .42 * R, z - .3 * R), .42 * R)],
         skin, head, voxel=.008, smooth=5)
    face(h, R, dict(k, nose_skin=k.get("nose_skin", k["skin"])), head)
    style = k["style"]
    P = lambda dx, dy, dz, r, sc=(1, 1, 1): ("b", (x + dx * R, y + dy * R, z + dz * R), r * R, sc)
    hair = []
    if style != "bald":
        hair += [P(0, .16, .22, 1.02), P(0, .42, -.12, .84), P(0, -.12, .64, .62, (1.25, 1, .7))]
    if style == "tuft":
        hair += [P(-.2, -.6, .84, .3, (1.2, 1, .8)), P(.1, -.66, .96, .28), P(.38, -.55, .9, .22), P(.2, -.4, 1.08, .24)]
    if style == "braids":
        hair += [P(-.5, -.55, .66, .34, (1.2, .8, .7)), P(.45, -.58, .68, .3, (1.2, .8, .7))]
        for s in (-1, 1):
            for i in range(5):
                hair.append(P(s * (.98 + i * .03), .1 - i * .06, -.3 - i * .34, .25 - i * .022))
            ball((x + s * 1.1 * R, y - .19 * R, z - 1.84 * R), .17 * R, mat("#e8342f", .5), head, (1, 1, .7))
    if style == "bun":
        hair += [P(0, .85, .55, .52), P(-.55, -.5, .6, .32), P(.55, -.5, .6, .32)]
    if style == "bald":
        hair += [P(s * .82, .18, -.02 + i * .16, .24) for s in (-1, 1) for i in range(2)] + [P(0, .82, -.1, .36, (1.8, .7, .8))]
    if style == "spiky":
        hair += [P(math.cos(i) * .45, -.25 + math.sin(i * 2) * .35, .95 + (i % 3) * .05, .26) for i in range(8)]
    blob(hair, hairm, head, voxel=.012, smooth=3)
    # extras
    if k.get("goggles"):
        gold = mat("#c98a2b", .25, metal=1)
        for s in (-1, 1):
            c = (x + s * .3 * R, y - .93 * R, z + .74 * R)
            line([(c[0] + math.cos(a) * .22 * R, c[1] - .02, c[2] + math.sin(a) * .19 * R) for a in [i * math.pi / 6 for i in range(13)]], .04 * R, gold, head)
            ball(c, .19 * R, mat("#4fc3e8", .05, metal=.6), head, (1, .3, .85))
        line([(x + R * 1.02 * math.cos(a), y + R * 1.02 * math.sin(a), z + .72 * R * (.75 if math.sin(a) > 0 else 1))
              for a in [-1.2 + i * .43 for i in range(14)]], .045 * R, mat("#5a3a22", .7), head)
    if k.get("glasses"):
        frame = mat(k["glasses"], .25, metal=1)
        for s in (-1, 1):
            line([(x + s * .36 * R + math.cos(a) * .29 * R, y - 1.1 * R, z + .02 * R + math.sin(a) * .29 * R)
                  for a in [i * math.pi / 8 for i in range(17)]], .022 * R, frame, head)
        line([(x - .08 * R, y - 1.1 * R, z + .08 * R), (x + .08 * R, y - 1.1 * R, z + .08 * R)], .02 * R, frame, head)
    if k.get("moustache"):
        m = mat(k["moustache"], .6)
        for s in (-1, 1):
            line([(x, y - 1.08 * R, z - .3 * R), (x + s * .3 * R, y - 1.01 * R, z - .34 * R), (x + s * .52 * R, y - .88 * R, z - .2 * R)], .075 * R, m, head)
    if k.get("belt"):
        line([(math.cos(a) * .148 * W, math.sin(a) * .138 * W, hip + .1) for a in [i * math.pi / 8 for i in range(17)]], .022, mat("#6b4020", .6), root)
        for s in (-1, 1):
            blob([("b", (s * .09, -.14 * W, hip + .04), .045, (1, .7, 1.2))], mat("#8a5a2b", .7), root)
        cone((.11, -.16, hip + .06), (.12, -.18, hip + .2), .012, .012, mat("#c9d1dc", .2, metal=1), root)
    if k.get("vest"):
        over = lambda z, rx, ry, cy: (z, rx + .017, ry + .017, cy)
        lathe([over(waist - .02, .11 * W + belly * .06, .088 + belly * .07, front(.07)), over(mid, .128 * W + belly * .045, .098 + belly * .05, front(.05)),
               over(neck - .15, .16 * W, .105, front(.01)), over(neck - .075, .17 * W, .095, 0), (neck - .02, .11 * W, .08, 0)],
              mat(k["vest"], .7), root, gap=1.0)
        for i in range(3):
            z = waist + .02 + i * .085
            ball((0, -(.104 + belly * .128 - abs(z - waist) * .12), z), .013, mat("#e8b923", .25, metal=1), root)
    if k.get("shawl"):
        lathe([(neck - .25, .25 * W, .15, 0), (neck - .15, .235 * W, .14, 0), (neck - .055, .19 * W, .11, 0), (neck + .005, .075, .065, 0)],
              mat(k["shawl"], .85), root, gap=1.5, thick=.018)
    if k.get("stick"):
        cone((-.36, -.09, .0), (-.31, -.07, neck - .42), .018, .018, mat("#6b4020", .6), root)
    root.location = pos; root.rotation_euler = (0, 0, turn)
    return root


def goat(pos, turn=0.0):
    root = empty((0, 0, 0))
    white, dark, horn = mat("#efe9df", .85), mat("#2d231f", .8), mat("#b99b72", .5)
    blob([("l", (-.16, .02, .36), (.16, .02, .38), .15, .14), ("b", (.17, .02, .42), .12), ("l", (.19, -.02, .44), (.25, -.08, .58), .085, .065)], white, root)
    blob([("b", (-.1, -.08, .42), .09, (1.2, .8, .9))], dark, root)
    for x in (-.17, .17):
        for y in (-.07, .09):
            cone((x, y, .3), (x, y, .05), .042, .028, white, root)
            ball((x, y, .035), .037, dark, root, (1, 1.15, .8))
    head = empty((.27, -.1, .62), root)
    blob([("b", (.27, -.1, .65), .105), ("l", (.27, -.14, .64), (.27, -.25, .585), .07, .05)], white, head, voxel=.008)
    for s in (-1, 1):
        ball((.27 + s * .135, -.08, .65), .06, dark, head, (1.5, .35, .6), (0, s * .5, 0))
        line([(.27 + s * .05, -.08, .74), (.27 + s * .08, -.04, .82), (.27 + s * .12, .02, .84)], .022, horn, head)
        ball((.27 + s * .045, -.19, .675), .028, mat("#f4d35e", .2), head)
        ball((.27 + s * .045, -.217, .675), .015, mat("#0a0606", .1), head, (1.4, .6, .7))
        ball((.27 + s * .022, -.298, .59), .009, dark, head)
    cone((.27, -.22, .53), (.27, -.2, .44), .025, .004, white, head)
    cone((-.29, .02, .42), (-.35, .02, .52), .035, .008, white, root)
    line([(.25, -.25, .555), (.34, -.28, .52), (.39, -.27, .49)], .007, mat("#d9b96a", .8), head)  # the straw it is chewing
    root.location = pos; root.rotation_euler = (0, 0, turn)
    return root


CAST = {
    "bittu": dict(name="BITTU", tag="जुगाड़ू INVENTOR", height=1.55, head=.205, skin="#c98a62", nose_skin="#c07d57", hair="#1d120c",
                  style="tuft", shirt="#0f8b8d", legs="#31456b", shoe="#e4572e", kurta=True, belt=True, goggles=True, smile=1.2, open=True, wave=True),
    "gudiya": dict(name="GUDIYA", tag="तेज़ नज़र", height=1.45, head=.2, skin="#d39a70", nose_skin="#c98a62", hair="#170d09",
                   style="braids", shirt="#f2a20c", legs="#7b2d8e", shoe="#c0392b", skirt=True, eye=1.1, smile=1.1, brow_in=.07, lip="#b8434a"),
    "seth": dict(name="SETH LALCHAND", tag="हिसाब पक्का", height=1.55, head=.2, width=1.18, belly=1, skin="#b97b55", nose_skin="#b06a48",
                 hair="#3a3330", style="bald", shirt="#f1e9da", legs="#e8dfcc", shoe="#3b2418", vest="#7a1f2b", moustache="#2b211d",
                 glasses="#d4a017", eye=.82, brow_in=-.1, thick=1.6, nose=1.35, smile=-.35),
    "dadi": dict(name="DADI", tag="पुरानी कहानियाँ", height=1.3, head=.19, skin="#c08a66", hair="#d9d6d2", brow="#b9b5b0", style="bun",
                 shirt="#6a4c93", legs="#6a4c93", shoe="#4a2e1f", skirt=True, shawl="#f3d9a4", glasses="#b0b7bf", stick=True, eye=.85, smile=1.0, brow_in=.05),
    "chintu": dict(name="CHINTU", tag="MOTI का मालिक", height=1.05, head=.19, width=.78, skin="#c58660", hair="#241710", style="spiky",
                   shirt="#e5383b", legs="#2d6a4f", shoe="#1d3557", eye=1.15, smile=1.4, open=True),
}


def village():
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
    add(bpy.context.object, mat("#c9a36b", .95))
    random.seed(7)
    for x, z in ((-5.2, 6), (4.9, 7), (.6, 10)):  # mud huts with thatched roofs
        cone((x, z, 0), (x, z, 1.7), 1.35, 1.35, mat("#e0b084", .9))
        cone((x, z, 1.65), (x, z, 3.1), 1.85, .05, mat("#8a6a2c", .95))
        ball((x, z - 1.31, .7), .42, mat("#4a2e1f", .8), scale=(1, .25, 1.6))
    for x, y in ((-3.4, 8), (2.6, 8.5), (-8, 9), (8, 8), (-1.8, 13), (6, 13), (-6, 14)):
        cone((x, y, 0), (x, y, 1.9), .2, .13, mat("#6b4a2e", .9))
        blob([("b", (x + random.uniform(-.8, .8), y + random.uniform(-.5, .5), 2.4 + random.uniform(-.4, .8)), random.uniform(.55, .95)) for _ in range(7)],
             mat(random.choice(["#3f7d3a", "#4f8f3f", "#2f6b3a"]), .9), voxel=.09, smooth=2)
    for i in range(140):
        x, y = random.uniform(-8, 8), random.uniform(-2.5, 5)
        if abs(x) < 2.4 and -.8 < y < .8:
            continue
        if i % 3:
            ball((x, y, .02), random.uniform(.02, .07), mat("#a9855a", .95), scale=(1.2, 1, .6))
        else:
            for _ in range(5):
                cone((x, y, 0), (x + random.uniform(-.06, .06), y, random.uniform(.08, .18)), .012, .001, mat("#6a9a3a", .9))


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    scene = bpy.context.scene
    world = bpy.data.worlds.new("sky"); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*lin("#9fd0f5"), 1); bg.inputs["Strength"].default_value = .75
    for kind, energy, color, rot in (("SUN", 3.2, "#ffe6bd", (.85, 0, -.55)), ("SUN", 1.3, "#bcd6ff", (1.1, 0, 2.5))):
        light = bpy.data.lights.new(kind, kind); light.energy = energy; light.color = lin(color); light.angle = .25
        o = bpy.data.objects.new(kind, light); scene.collection.objects.link(o); o.rotation_euler = rot
    cam = bpy.data.cameras.new("cam"); camera = bpy.data.objects.new("cam", cam); scene.collection.objects.link(camera); scene.camera = camera
    village()
    scene.render.engine = "CYCLES"; scene.cycles.use_denoising = True
    scene.cycles.samples = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    scene.render.image_settings.file_format = "JPEG"; scene.render.image_settings.quality = 93
    scene.view_settings.view_transform = "Standard"
    return scene, camera


def shot(scene, camera, name, eye, look, lens, size, aperture=2.0):
    camera.location = eye
    d = Vector(look) - Vector(eye)
    camera.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens; camera.data.dof.use_dof = True; camera.data.dof.focus_distance = d.length
    camera.data.dof.aperture_fstop = aperture
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str((OUT / f"{name}.jpg").resolve())
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


if __name__ == "__main__":
    scene, camera = stage()
    spots = {"seth": -1.45, "dadi": -.74, "bittu": 0, "gudiya": .72, "chintu": 1.3}
    for who, x in spots.items():
        character(CAST[who], (x, abs(x) * .12, 0), -x * .09)
    goat((1.8, -.05, 0), -.9)
    shot(scene, camera, "lineup", (.12, -6.4, 1.15), (.12, 0, .82), 52, (1920, 1080), 2.4)
    for who, x in spots.items():
        k = CAST[who]
        z = k["height"] - k["head"] * 1.2
        y = abs(x) * .12
        shot(scene, camera, who, (x - x * .09 * .8, y - 1.75, z + .03), (x, y, z - .07), 70, (720, 900), 1.4)

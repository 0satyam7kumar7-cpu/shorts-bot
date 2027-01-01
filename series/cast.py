"""The cartoon cast of "गाँव का जुगाड़ू": modern, rigged 3D characters built in Blender. Run: python series/cast.py [samples]"""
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


def box(p, size, m, parent=None, bevel=.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4
    bpy.context.view_layer.update()
    return add(o, m, parent)


def ring(c, rx, ry, r, m, parent=None, flat="xz"):
    pts = [i * math.pi / 8 for i in range(17)]
    at = (lambda a: (c[0] + math.cos(a) * rx, c[1], c[2] + math.sin(a) * ry)) if flat == "xz" else \
         (lambda a: (c[0] + math.cos(a) * rx, c[1] + math.sin(a) * ry, c[2]))
    return line([at(a) for a in pts], r, m, parent)


def face(h, R, k, head):
    """Eyes with lids, brows, nose, and a mouth that can open; returns the parts that animate."""
    x0, y0, z0 = h
    at = lambda x, z, lift=.01: (x0 + x, y0 - math.sqrt(max(R * R - x * x - z * z, 0)) - lift, z0 + z)
    skin = mat(k["skin"], .55, .3)
    brow = mat(k.get("brow", "#17100c"), .7)
    size = k.get("eye", 1.0)
    rig = {"lids": [], "eyes": []}
    brows = empty((x0, y0 - R, z0 + .42 * R), head)
    for s in (-1, 1):
        ex, ey, ez = x0 + s * .34 * R, y0 - .81 * R, z0 + .02 * R
        rig["eyes"] += [
            ball((ex, ey, ez), .2 * R * size, mat("#f7f4ee", .25), head, (1.08, .72, 1.05)),
            ball((ex - s * .015 * R, y0 - .945 * R - .003, ez), .118 * R * size, mat(k.get("iris", "#4a2a12"), .12), head, (1, .35, 1.06)),
            ball((ex - s * .015 * R, y0 - .977 * R - .004, ez), .066 * R * size, mat("#050404", .08), head, (1, .35, 1.06)),
            ball((ex + .025 * R, y0 - 1.0 * R - .006, ez + .05 * R), .025 * R, mat("#ffffff", .1, glow=1.5), head)]
        top = ez + .2 * R * size
        line([(ex - .21 * R, y0 - .93 * R, top - .07 * R), (ex, y0 - .985 * R - .004, top - .01 * R),
              (ex + .21 * R, y0 - .93 * R, top - .07 * R)], .022 * R, brow, head)  # upper lash line
        lid = ball((ex, y0 - .9 * R, ez), .23 * R * size, skin, head, (1.12, .62, 1.05))
        lash = line([(ex - .2 * R, y0 - 1.06 * R, ez - .02 * R), (ex, y0 - 1.085 * R, ez - .07 * R),
                     (ex + .2 * R, y0 - 1.06 * R, ez - .02 * R)], .025 * R, brow, head)
        lid.hide_render = lash.hide_render = True
        rig["lids"] += [lid, lash]
        lift = k.get("brow_in", 0.0)
        line([at(s * .55 * R, .36 * R, .03 * R), at(s * .35 * R, .46 * R, .04 * R), at(s * .13 * R, (.39 + lift) * R, .03 * R)],
             .034 * R * k.get("thick", 1), brow, brows)
        ball((x0 + s * .97 * R, y0, z0 - .08 * R), .16 * R, skin, head, (.5, .8, 1.15))
    line([(x0, y0 - .98 * R, z0 - .02 * R), (x0, y0 - 1.06 * R, z0 - .2 * R)], .045 * R, skin, head)
    ball((x0, y0 - 1.0 * R, z0 - .21 * R), .095 * R * k.get("nose", 1), mat(k["nose_skin"], .5, .3), head, (1.1, .85, .85))
    smile, w, z = k.get("smile", 1.0), .24 * R, -.47 * R
    rig["closed"] = line([at(-w, z + smile * .09 * R), at(-w / 2, z + smile * .02 * R), at(0, z), at(w / 2, z + smile * .02 * R),
                          at(w, z + smile * .09 * R)], .026 * R, mat(k.get("lip", "#8a3a34"), .4), head)
    mouth = empty((x0, y0 - .9 * R, z0 + z), head)
    rig["open"] = [ball((x0, y0 - .87 * R, z0 + z), .15 * R, mat("#3f0a10", .5), mouth, (1.35, .55, .85)),
                   ball((x0, y0 - .93 * R, z0 + z + .065 * R), .085 * R, mat("#fbf8f0", .3), mouth, (1.65, .3, .35)),
                   ball((x0, y0 - .925 * R, z0 + z - .06 * R), .08 * R, mat("#c4484e", .4), mouth, (1.3, .35, .45))]
    for o in rig["open"]:
        o.hide_render = True
    rig["mouth"], rig["brows"] = mouth, brows
    return rig


def character(k, pos, turn=0.0):
    """One person with shoulder, elbow, head, brow, mouth and eyelid joints; returns the rig."""
    H, R, W = k["height"], k["head"], k.get("width", 1.0)
    root = empty((0, 0, 0))
    skin = mat(k["skin"], .55, .3)
    top, legs, shoe, hairm = mat(k["top"], .85), mat(k["legs"], .85), mat(k["shoe"], .4), mat(k["hair"], .42)
    white = mat("#f4f2ee", .45)
    neck = H - 2 * R * .98
    hip = neck * k.get("hip", .57)
    h = (0, -.012, neck + R * .96)
    x, y, z = h
    # legs and chunky sneakers, each with a hip and a knee joint for walking
    legs_rig = {}
    for side in (-1, 1):
        lx = side * .082 * W
        knee = (lx * 1.08, 0, hip * .52)
        top_joint = empty((lx, 0, hip), root)
        low = empty(knee, top_joint)
        if k.get("shorts"):
            blob([("l", (lx, 0, hip + .02), knee, .072 * W, .056)], legs, top_joint)
            blob([("l", knee, (lx * 1.15, 0, .1), .042, .032)], skin, low)
        else:
            blob([("l", (lx, 0, hip + .03), knee, .074 * W, .058)], legs, top_joint)
            blob([("l", knee, (lx * 1.15, 0, .11), .058, .044)], legs, low)
        sx = lx * 1.18
        blob([("b", (sx, -.03, .07), .062, (1, 1.55, .85)), ("b", (sx, -.105, .055), .052, (1.1, 1.15, .78))], shoe, low)
        box((sx, -.052, .022), (.13 * max(W, .85), .25, .042), white, low, .02)
        legs_rig[side] = (top_joint, low)
    torso = empty((0, 0, hip), root)
    belly = k.get("belly", 0)
    waist = hip + .12
    slim = .108 if k.get("jacket") else .124  # girls' tops nip in, the others fall straight
    mid = (waist + neck - .09) / 2
    front = lambda b: -belly * b
    loose = .014 if k.get("hoodie") else 0
    lathe([(hip - .045, .122 * W + loose, .095 + loose, front(.02)), (waist, slim * W + belly * .06 + loose, .086 + belly * .07 + loose, front(.07)),
           (mid, .128 * W + belly * .045 + loose, .097 + belly * .05 + loose, front(.05)), (neck - .15, .16 * W + loose / 2, .104 + loose / 2, front(.01)),
           (neck - .085, .175 * W, .095, 0), (neck - .035, .13 * W, .08, 0), (neck - .005, .062, .052, 0), (neck + .004, .03, .03, 0)], top, torso)
    blob([("b", (0, 0, hip - .01), .104 * W, (1.08, .82, .75))], legs, root)
    blob([("l", (0, 0, neck - .08), (0, 0, neck + .07), .048, .046)], skin, torso)
    if k.get("hoodie"):
        trim = mat(k.get("trim", "#f4f2ee"), .7)
        ring((0, .012, neck - .012), .09, .075, .026, top, torso, "xy")
        blob([("b", (0, .095, neck - .06), .085, (1.35, .7, 1.05))], top, torso)  # the hood on the back
        for s in (-1, 1):
            line([(s * .032, -.085, neck - .035), (s * .042, -.118, neck - .11), (s * .045, -.122, neck - .2)], .006, trim, torso)
        box((0, -(.108 + loose + belly * .1), waist - .02), (.17 * W, .016, .085), top, torso, .02)
        ring((0, 0, hip - .035), .128 * W + loose, .1 + loose, .016, top, torso, "xy")
    if k.get("jacket"):
        over = lambda zz, rx, ry, cy: (zz, rx + .02, ry + .02, cy)
        lathe([over(waist - .04, .108 * W + belly * .06, .086 + belly * .07, front(.07)), over(mid, .128 * W + belly * .045, .097 + belly * .05, front(.05)),
               over(neck - .15, .16 * W, .104, front(.01)), over(neck - .075, .172 * W, .095, 0), (neck - .015, .1 * W, .075, 0)],
              mat(k["jacket"], .6), torso, gap=.95, thick=.016)
    if k.get("chain"):
        line([(math.sin(a) * .07, -.06 - math.cos(a) * (.062 + belly * .06), neck - .02 - math.cos(a) * .13) for a in [-1.5 + i * .25 for i in range(13)]],
             .007, mat("#e8b923", .2, metal=1), torso)
    if k.get("headphones"):
        cup = mat(k["headphones"], .3)
        line([(-.085, -.03, neck + .005), (-.07, .06, neck + .015), (0, .09, neck + .02), (.07, .06, neck + .015), (.085, -.03, neck + .005)], .016, cup, torso)
        for s in (-1, 1):
            ball((s * .092, -.055, neck - .012), .045, cup, torso, (.7, 1, 1), (0, s * .5, 0))
            ball((s * .114, -.062, neck - .012), .022, mat("#22d3ee", .3, glow=2.5), torso, (.4, 1, 1))
    # arms hang straight at rest; pose() turns the joints
    arms = {}
    for s in (-1, 1):
        sh = Vector((s * (.16 * W + loose / 2), 0, neck - .09))
        el = sh + Vector((0, 0, -.215 * H / 1.6))
        wr = el + Vector((0, 0, -.2 * H / 1.6))
        a = empty(sh, torso)
        sleeve = mat(k["jacket"], .6) if k.get("jacket") else top
        blob([("l", sh, el, .056 * W + loose / 2, .042 + loose / 2)], sleeve, a)
        f = empty(el, a)
        long = not k.get("short_sleeves")
        blob([("l", el, el.lerp(wr, .8 if long else .1), .045 + loose / 2, .037 + loose / 2)], sleeve, f)
        blob([("l", el.lerp(wr, .7 if long else .05), wr, .03, .026)], skin, f)
        palm = wr + Vector((0, 0, -.038))
        hand = [("b", palm, .038, (.75, 1.0, 1.1))]
        for dy in (-.024, -.008, .008, .024):
            base = palm + Vector((0, dy, -.018))
            hand.append(("l", base, base + Vector((0, 0, -.042)), .0105, .009))
        hand.append(("l", palm + Vector((0, -.02, .012)), palm + Vector((-s * .012, -.052, -.025)), .013, .01))
        blob(hand, skin, f, voxel=.005, smooth=2)
        if k.get("watch") and s == -1:
            ball(wr + Vector((0, 0, .012)), .036, mat("#101418", .2, metal=.8), f, (1, 1, .55))
        if k.get("phone") and s == k.get("phone_hand", 1):
            box(palm + Vector((-s * .034, -.014, -.02)), (.014, .072, .14), mat("#11151c", .15, metal=.5), f, .012)
            box(palm + Vector((-s * .043, -.014, -.02)), (.003, .058, .118), mat("#5ad1ff", .2, glow=1.2), f, .001)
        arms[s] = (a, f)
    # head: a softer jaw than a plain ball
    head = empty((0, 0, neck + .02), torso)
    jaw = k.get("jaw", 1.0)
    blob([("b", h, R), ("b", (x, y - .2 * R, z - .42 * R), .64 * R * jaw, (1.02, 1, .84)),
          ("b", (x, y - .5 * R, z - .72 * R), .25 * R, (1.2, .9, .8)),
          ("b", (x - .34 * R, y - .42 * R, z - .3 * R), .4 * R * jaw), ("b", (x + .34 * R, y - .42 * R, z - .3 * R), .4 * R * jaw)],
         skin, head, voxel=.007, smooth=6)
    rig = face(h, R, dict(k, nose_skin=k.get("nose_skin", k["skin"])), head)
    style = k["style"]
    P = lambda dx, dy, dz, r, sc=(1, 1, 1): ("b", (x + dx * R, y + dy * R, z + dz * R), r * R, sc)
    hair = []
    if style != "bald":
        hair += [P(0, .2, .22, 1.01), P(0, .42, -.08, .84), P(0, -.1, .66, .6, (1.25, 1, .7))]
    if style == "quiff":  # short sides, high swept front
        hair += [P(-.3, -.52, .88, .34, (1.15, 1, .85)), P(0, -.62, 1.02, .37, (1.2, .95, .9)), P(.3, -.5, 1.1, .33),
                 P(.48, -.22, 1.08, .24), P(.05, -.15, 1.15, .38, (1.4, 1.2, .7))]
    if style == "ponytail":  # side-swept fringe, locks framing the face, a high tail swinging to one side
        hair += [P(-.48, -.54, .68, .38, (1.3, .8, .65)), P(.12, -.68, .74, .36, (1.7, .7, .52)), P(.7, -.4, .48, .28, (.8, .9, 1.4))]
        for s in (-1, 1):
            hair += [P(s * (.93 + i * .0075), -.3 + i * .03, .12 - i * .165, .24 - i * .008, (.85, .9, 1.25)) for i in range(9)]
        hair += [P(.6, .35, 1.0, .42)]
        hair += [P(.86 + min(i / 2, 3) * .17, .3, 1.04 - (i / 2) ** 2 * .055 - (i / 2) * .1, .4 - i * .018) for i in range(13)]
        ring((x + .74 * R, y + .22 * R, z + 1.04 * R), .22 * R, .22 * R, .06 * R, mat("#22d3ee", .4), head)
        for s in (-1, 1):
            ring((x + s * 1.05 * R, y - .3 * R, z - .45 * R), .13 * R, .15 * R, .028 * R, mat("#e8b923", .2, metal=1), head)
            line([(x + s * .52 * R, y - .93 * R, z + .16 * R), (x + s * .68 * R, y - .87 * R, z + .25 * R)], .022 * R, mat("#17100c", .7), head)
    if style == "bun":  # a neat silver cut
        hair += [P(-.6, -.45, .55, .36), P(.6, -.45, .55, .36), P(-.2, -.6, .82, .34, (1.4, .9, .8)), P(-.85, -.1, -.2, .3), P(.85, -.1, -.2, .3)]
    if style == "bald":
        hair += [P(s * .84, .2, -.05 + i * .15, .22) for s in (-1, 1) for i in range(2)] + [P(0, .84, -.12, .34, (1.9, .7, .8))]
    if style == "curly":
        hair += [P(-.45 + i * .22, -.72, .6 - (i % 2) * .06, .2) for i in range(5)]  # curls under the cap
    blob(hair, hairm, head, voxel=.01, smooth=3)
    if k.get("cap"):
        cm = mat(k["cap"], .6)
        blob([("b", (x, y + .02 * R, z + .62 * R), R * .93, (1.08, 1.12, .82))], cm, head)
        box((x, y + 1.05 * R, z + .52 * R), (R * .95, R * .62, R * .12), cm, head, .012, (-.16, 0, 0))  # peak worn backwards
    if k.get("glasses"):
        frame = mat(k["glasses"], .25, metal=1)
        for s in (-1, 1):
            ring((x + s * .35 * R, y - 1.1 * R, z + .01 * R), .27 * R, .25 * R, .022 * R, frame, head)
        line([(x - .09 * R, y - 1.1 * R, z + .07 * R), (x + .09 * R, y - 1.1 * R, z + .07 * R)], .02 * R, frame, head)
    if k.get("shades"):  # pushed up on the head
        dark = mat("#0d1016", .08, metal=.7)
        for s in (-1, 1):
            ball((x + s * .33 * R, y - .82 * R, z + .7 * R), .24 * R, dark, head, (1.15, .3, .7), (-.6, 0, 0))
        line([(x - .6 * R, y - .78 * R, z + .72 * R), (x, y - .9 * R, z + .74 * R), (x + .6 * R, y - .78 * R, z + .72 * R)],
             .03 * R, mat("#c98a2b", .25, metal=1), head)
    if k.get("earbuds"):
        for s in (-1, 1):
            ball((x + s * 1.04 * R, y - .03 * R, z - .1 * R), .085 * R, white, head)
            line([(x + s * 1.06 * R, y - .05 * R, z - .14 * R), (x + s * 1.02 * R, y - .16 * R, z - .42 * R)], .03 * R, white, head)
    if k.get("moustache"):
        m = mat(k["moustache"], .6)
        for s in (-1, 1):
            line([(x, y - 1.07 * R, z - .31 * R), (x + s * .3 * R, y - 1.0 * R, z - .34 * R), (x + s * .52 * R, y - .87 * R, z - .21 * R)], .07 * R, m, head)
    rig.update(legs=legs_rig, hip=hip, root=root, torso=torso, head=head, arms=arms, base=Vector(pos), turn=turn, height=H, R=R, neck=neck,
               smile=k.get("smile", 1.0))
    root.location = pos; root.rotation_euler = (0, 0, turn)
    return rig


# arm poses: (raise out, raise forward, elbow out, elbow forward) in radians
POSES = {"rest": (.14, .04, .02, .22), "wave": (2.0, .2, .85, .1), "point": (.55, 1.25, 0, .25), "hip": (.75, -.2, -1.5, .2),
         "phone": (.12, .35, -.25, 1.75), "up": (2.45, .25, .35, .1), "think": (.1, .6, -.5, 2.0), "show": (.35, .45, .1, 1.15),
         "hold": (.18, .5, -.35, 1.0)}


def pose(rig, t, left="rest", right="rest", mouth=0.0, tilt=0.0, nod=0.0, look=0.0, brow=0.0, seed=0.0, lean=0.0):
    """Set one instant of acting. left/right are the viewer's left and right; each is a name or four numbers."""
    for side in (-1, 1):  # standing still unless gait() says otherwise
        for joint in rig["legs"][side]:
            joint.rotation_euler = (0, 0, 0)
    for s, p in ((-1, left), (1, right)):
        o, f, eo, ef = POSES[p] if isinstance(p, str) else p
        sway = math.sin(t * 1.9 + seed + s) * .035
        a, b = rig["arms"][s]
        a.rotation_euler = (-(f + sway), -s * (o + sway), 0)
        wag = math.sin(t * 11) * .3 if p == "wave" else 0
        b.rotation_euler = (-ef, -s * (eo + wag), 0)
    rig["torso"].rotation_euler = (lean, math.sin(t * .9 + seed) * .012, 0)
    rig["torso"].scale = (1, 1, 1 + math.sin(t * 2.4 + seed) * .004)
    rig["head"].rotation_euler = (nod + math.sin(t * 2.1 + seed) * .025 + mouth * .05, tilt + math.sin(t * 1.3 + seed) * .035,
                                  look + math.sin(t * .7 + seed * 2) * .05)
    if "z" not in rig["brows"]:
        rig["brows"]["z"] = rig["brows"].location.z
    rig["brows"].location.z = rig["brows"]["z"] + (brow + mouth * .25) * rig["R"] * .14
    talking = mouth > .08
    rig["closed"].hide_render = talking
    for o in rig["open"]:
        o.hide_render = not talking
    rig["mouth"].scale = (1 + .15 * mouth, 1, .35 + .95 * mouth)
    blink = (t + seed * 1.37) % 3.4 < .13
    for o in rig["lids"]:
        o.hide_render = not blink
    for o in rig["eyes"]:
        o.hide_render = blink
    rig["root"].location = (rig["base"].x, rig["base"].y, rig["base"].z + abs(math.sin(t * 1.6 + seed)) * .004)


def gait(rig, travelled, running=False):
    """Swing legs and arms by the distance covered, so that the feet keep pace with the ground. Call after pose()."""
    swing, bend, arm, lean = (.8, 1.5, .9, .24) if running else (.46, .85, .45, .04)
    phase = travelled / (1.7 * rig["hip"] * math.sin(swing)) * math.pi
    for side in (-1, 1):
        ph = phase + (0 if side < 0 else math.pi)
        top, low = rig["legs"][side]
        top.rotation_euler = (-swing * math.sin(ph), 0, 0)
        low.rotation_euler = (bend * max(0, math.cos(ph)) + .08, 0, 0)
        a, b = rig["arms"][side]
        a.rotation_euler = (arm * math.sin(ph), -side * .13, 0)
        b.rotation_euler = (-(1.5 if running else .35), 0, 0)
    rig["torso"].rotation_euler = (lean, 0, math.sin(phase) * .06)
    rig["root"].location.z = rig["base"].z + abs(math.cos(phase)) * (.05 if running else .022) - (.03 if running else .012)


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
    line([(.17, -.1, .56), (.24, -.17, .5), (.31, -.08, .55)], .022, mat("#22d3ee", .6), root)
    root.location = pos; root.rotation_euler = (0, 0, turn)
    return {"root": root, "head": head}


CAST = {
    "bittu": dict(name="BITTU", height=1.66, head=.168, skin="#c98a62", nose_skin="#c07d57", hair="#160e0a", style="quiff",
                  top="#0ea5a8", hoodie=True, legs="#23262d", shoe="#f97316", headphones="#15181f", watch=True, smile=1.2),
    "gudiya": dict(name="GUDIYA", height=1.57, head=.166, width=.9, jaw=.9, skin="#d39a70", nose_skin="#c98a62", hair="#140b08",
                   style="ponytail", top="#f4f2ee", jacket="#f5a300", legs="#3b5b8c", shoe="#e11d74", phone=True, eye=1.14, smile=1.0,
                   brow_in=.07, lip="#b5424e", short_sleeves=False),
    "seth": dict(name="SETH", height=1.64, head=.17, width=1.16, belly=1, skin="#b97b55", nose_skin="#b06a48", hair="#332c29",
                 style="bald", top="#f4f2ee", jacket="#1e2a4a", legs="#1b2036", shoe="#5b341c", moustache="#231a15", shades=True,
                 chain=True, watch=True, phone=True, phone_hand=-1, eye=.88, brow_in=-.1, thick=1.6, nose=1.35, smile=-.3),
    "dadi": dict(name="DADI", height=1.45, head=.165, skin="#c08a66", hair="#e4e1dd", brow="#b9b5b0", style="bun", top="#7c3aed",
                 hoodie=True, trim="#f3d9a4", legs="#37304f", shoe="#f4f2ee", glasses="#d4a017", earbuds=True, eye=.9, smile=1.0),
    "chintu": dict(name="CHINTU", height=1.14, head=.16, width=.8, skin="#c58660", hair="#201510", style="curly", cap="#2563eb",
                   top="#ef4444", legs="#2f4858", shorts=True, short_sleeves=True, shoe="#facc15", eye=1.18, smile=1.4),
}


def house(x, y, w, h, wall, trim):
    box((x, y, h / 2), (w, 1.6, h), mat(wall, .85), None, .06)
    box((x, y, h + .08), (w + .18, 1.76, .16), mat(trim, .8), None, .04)
    box((x - w * .22, y - .81, .55), (.52, .06, 1.1), mat(trim, .6), None, .02)
    for dx, zz in ((w * .22, .85), (-w * .22, h - .55), (w * .22, h - .55)):
        if zz + .35 < h:
            box((x + dx, y - .81, zz), (.55, .05, .5), mat(trim, .6), None, .03)
            box((x + dx, y - .84, zz), (.45, .03, .4), mat("#8fd3ff", .08, glow=.25, metal=.4), None, .01)


def sign(text, p, size, color, glow=1.5):
    c = bpy.data.curves.new("sign", "FONT"); c.body = text; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"
    c.extrude = .012
    o = bpy.data.objects.new("sign", c); bpy.context.scene.collection.objects.link(o)
    o.location = p; o.rotation_euler = (math.pi / 2, 0, 0); c.materials.append(mat(color, .4, glow=glow))
    return o


def tree(x, y, leaf):
    cone((x, y, 0), (x, y, 1.9), .18, .11, mat("#6b4a2e", .9))
    blob([("b", (x + random.uniform(-.7, .7), y + random.uniform(-.4, .4), 2.35 + random.uniform(-.35, .75)), random.uniform(.5, .85)) for _ in range(7)],
         mat(leaf, .9), voxel=.09, smooth=2)


def village():
    """A present-day small town: painted houses, a chai cafe, solar panels, poles and wires."""
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
    add(bpy.context.object, mat("#cdae82", .95))
    box((0, 1.9, .006), (40, 2.2, .01), mat("#4b4f57", .9), None, .002)
    for i in range(-10, 11):
        box((i * 1.6, 1.9, .013), (.7, .07, .004), mat("#f2e9c9", .7), None, .001)
    random.seed(7)
    house(-4.6, 6.4, 2.6, 2.9, "#f08a5d", "#5b2a1e")
    house(-1.4, 7.4, 2.4, 2.2, "#4ec5c1", "#14504e")
    house(1.75, 7.0, 2.8, 2.5, "#f6c453", "#7a4b12")
    house(5.1, 6.6, 2.5, 3.2, "#b28dff", "#3d2a70")
    house(8.4, 7.4, 2.6, 2.3, "#ff8fab", "#7a2140")
    house(-8.0, 7.2, 2.6, 2.4, "#9bd77e", "#2f5d22")
    box((1.75, 6.12, 2.05), (1.9, .06, .45), mat("#1f2430", .5), None, .03)
    sign("CHAI  &  WiFi", (1.75, 6.07, 2.05), .24, "#ffd166")
    for i in range(3):
        box((-1.9 + i * .52, 7.4, 2.52), (.46, .9, .04), mat("#16233f", .15, metal=.7), None, .005, (.45, 0, 0))
    for x in (-2.9, 3.45):
        cone((x, 4.2, 0), (x, 4.2, 3.5), .06, .045, mat("#7b7f87", .6, metal=.5))
        box((x, 4.2, 3.4), (.6, .07, .07), mat("#7b7f87", .6, metal=.5))
    for dz in (3.43, 3.3):
        line([(-12, 4.2, dz), (-2.9, 4.2, dz), (.3, 4.2, dz - .28), (3.45, 4.2, dz), (12, 4.2, dz - .1)], .008, mat("#15161a", .5))
    for x, y in ((-3.0, 9), (3.4, 9.5), (-6.4, 10), (6.8, 9.5), (0, 11), (-10, 9), (11, 9)):
        tree(x, y, random.choice(["#3f7d3a", "#4f8f3f", "#2f6b3a"]))
    for i in range(110):
        x, y = random.uniform(-8, 8), random.uniform(-2.8, .55)
        if abs(x) < 2.2 and -.7 < y:
            continue
        ball((x, y, .012), random.uniform(.015, .045), mat("#a98f66", .95), scale=(1.2, 1, .55))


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
    scene.cycles.samples = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 48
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
    spots = {"seth": -1.35, "dadi": -.7, "bittu": 0, "gudiya": .68, "chintu": 1.25}
    stance = {"seth": ("phone", "hip"), "dadi": ("rest", "show"), "bittu": ("hip", "wave"), "gudiya": ("hip", "phone"), "chintu": ("up", "up")}
    for who, x in spots.items():
        rig = character(CAST[who], (x, abs(x) * .12, 0), -x * .09)
        pose(rig, .8, *stance[who], mouth=.6 if who in ("bittu", "chintu") else 0, seed=x * 3)
    goat((1.75, -.05, 0), -.9)
    shot(scene, camera, "lineup", (.12, -6.6, 1.15), (.12, 0, .86), 55, (1920, 1080), 2.4)
    for who, x in spots.items():
        k = CAST[who]
        z = k["height"] - k["head"] * 1.2
        y = abs(x) * .12
        shot(scene, camera, who, (x - x * .09 * .8, y - 1.85, z + .02), (x, y, z - .13), 70, (720, 900), 1.4)

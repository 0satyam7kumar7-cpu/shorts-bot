"""Realism test: the cycle-boat modelled in Blender and path traced, with a real sky photo (Poly Haven, CC0)."""
import math, random, time, urllib.request
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path("out"); OUT.mkdir(exist_ok=True)
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, color, rough=.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for key, value in (("Base Color", (*color, 1)), ("Roughness", rough), ("Metallic", metal), ("Coat Weight", coat)):
        if key in b.inputs:
            b.inputs[key].default_value = value
    return m


paint = mat("paint", (.55, .02, .01), .25, .6, .5)
rubber = mat("rubber", (.008, .008, .008), .75)
chrome = mat("chrome", (.6, .62, .65), .18, 1)
leather = mat("leather", (.04, .02, .012), .5)
drum = mat("drum", (.01, .07, .28), .35, 0, .3)
wood = mat("wood", (.23, .11, .04), .6)
shirt = mat("shirt", (.75, .28, .01), .85)
jeans = mat("jeans", (.02, .05, .13), .85)
skin = mat("skin", (.36, .17, .09), .55)
hair = mat("hair", (.01, .007, .005), .6)
white = mat("white", (.75, .75, .72), .45)


def put(o, m):
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def bevel(o, width=.02):
    mod = o.modifiers.new("bevel", "BEVEL"); mod.width = width; mod.segments = 3
    return o


def tube(a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return bevel(put(o, m), min(r * .3, .02))


def ball(p, r, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=p)
    o = bpy.context.object; o.scale = scale
    return put(o, m)


def torus(p, major, minor, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=p, rotation=(math.pi / 2, 0, 0),
                                     major_segments=96, minor_segments=20)
    return put(bpy.context.object, m)


def block(p, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    return bevel(o, .025)


def smooth_body(parts, m):
    """Weld simple shapes into one soft surface, so limbs do not look like separate balls and pipes."""
    objs = []
    for a, b, r in parts:
        objs += [ball(a, r, m), ball(b, r * .85, m), tube(a, b, r * .92, m)]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        for mod in list(o.modifiers):
            o.modifiers.remove(mod)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    r = o.modifiers.new("remesh", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .025; r.use_smooth_shade = True
    s = o.modifiers.new("smooth", "SMOOTH"); s.factor = .8; s.iterations = 8
    return o


# cycle (x forward, z up); the river surface is z = 0
for x in (-1.3, 1.3):
    torus((x, 0, .78), .72, .075, rubber); torus((x, 0, .78), .63, .025, chrome)
    tube((x, -.14, .78), (x, .14, .78), .07, chrome)
    for i in range(28):
        a = i / 28 * 2 * math.pi
        tube((x, .05 if i % 2 else -.05, .78), (x + math.cos(a) * .63, 0, .78 + math.sin(a) * .63), .006, chrome)
crank, seat, head, neck, rear, front = (-.15, 0, .74), (-.55, 0, 1.7), (.88, 0, 1.74), (.8, 0, 2.02), (-1.3, 0, .78), (1.3, 0, .78)
for a, b, r in ((rear, crank, .04), (crank, seat, .055), (seat, rear, .035), (seat, neck, .055), (crank, head, .06),
                (head, neck, .07), (head, front, .045), (neck, (.76, 0, 2.2), .035)):
    tube(a, b, r, paint)
tube((.76, -.5, 2.2), (.76, .5, 2.2), .032, chrome)
for s in (-1, 1):
    tube((.76, s * .34, 2.2), (.76, s * .52, 2.2), .048, rubber)
block((-.6, 0, 1.8), (.5, .2, .09), leather)
torus((-.15, 0, .74), .22, .022, chrome)

# blades on the rear wheel
for i in range(8):
    a = i / 8 * 2 * math.pi + .3
    for s in (-.2, .2):
        tube((-1.3, s, .78), (-1.3 + math.cos(a) * .95, s, .78 + math.sin(a) * .95), .018, chrome)
    block((-1.3 + math.cos(a) * .97, 0, .78 + math.sin(a) * .97), (.3, .52, .035), wood, (0, -a, 0))

# two drums, half in the water, strapped to the frame
for s in (-1, 1):
    y = s * 1.05
    tube((-1.55, y, .16), (1.55, y, .16), .36, drum)
    for x in (-1.55, 1.55):
        ball((x, y, .16), .36, drum, (.45, 1, 1))
    for x in (-1.0, -.35, .35, 1.0):
        torus((x, y, .16), .366, .022, drum).rotation_euler = (0, math.pi / 2, 0)
    for x in (-.8, .8):
        torus((x, y, .16), .375, .018, chrome).rotation_euler = (0, math.pi / 2, 0)
        tube((x * 1.0, 0, .78), (x, y, .5), .032, chrome)

# rider
smooth_body([((-.55, 0, 1.95), (-.15, 0, 2.75), .24)], shirt)
for s in (-1, 1):
    smooth_body([((-.17, s * .25, 2.7), (.28, s * .42, 2.35), .095), ((.28, s * .42, 2.35), (.72, s * .42, 2.22), .07)], shirt)
    ball((.76, s * .42, 2.21), .075, skin)
    foot = (.08, s * .3, .98) if s > 0 else (-.38, s * .3, .55)
    knee = (.22, s * .26, 1.62) if s > 0 else (-.02, s * .26, 1.3)
    smooth_body([((-.55, s * .14, 1.92), knee, .14), (knee, (foot[0], foot[1], foot[2] + .14), .095)], jeans)
    block((foot[0] + .09, foot[1], foot[2] + .05), (.34, .15, .12), white)
tube((-.12, 0, 2.8), (-.07, 0, 3.0), .09, skin)
ball((-.02, 0, 3.17), .23, skin, (1, .92, 1.08))
ball((-.07, 0, 3.24), .235, hair, (1.02, .97, .92))
for s in (-1, 1):
    ball((.19, s * .08, 3.19), .022, hair); ball((-.04, s * .215, 3.14), .05, skin, (.7, .5, 1))
ball((.215, 0, 3.12), .038, skin)

# river
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
water = bpy.context.object
wm = mat("water", (.012, .045, .04), .04)
water.data.materials.append(wm)
nt = wm.node_tree; b = nt.nodes["Principled BSDF"]
coord = nt.nodes.new("ShaderNodeTexCoord"); noise = nt.nodes.new("ShaderNodeTexNoise"); bump = nt.nodes.new("ShaderNodeBump")
noise.inputs["Scale"].default_value = 1.6; noise.inputs["Detail"].default_value = 3
bump.inputs["Strength"].default_value = .22; bump.inputs["Distance"].default_value = .4
nt.links.new(coord.outputs["Object"], noise.inputs["Vector"]); nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])

# a real photographed sky and landscape lights the scene
world = bpy.data.worlds.new("sky"); scene.world = world; world.use_nodes = True
sky = None
for name in ("lakeside", "lake_pier", "blouberg_sunrise_2", "kloofendal_48d_partly_cloudy_puresky"):
    try:
        req = urllib.request.Request(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{name}_2k.hdr",
                                     headers={"User-Agent": "shorts-bot"})
        Path("sky.hdr").write_bytes(urllib.request.urlopen(req, timeout=120).read())
        sky = name
        break
    except Exception as e:
        print("sky", name, "failed:", e)
if sky:
    wt = world.node_tree
    env = wt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(str(Path("sky.hdr").resolve()))
    wt.links.new(env.outputs["Color"], wt.nodes["Background"].inputs["Color"])
print("sky:", sky)

cam = bpy.data.cameras.new("cam"); cam.lens = 52
cam.dof.use_dof = True; cam.dof.aperture_fstop = 1.6
camera = bpy.data.objects.new("cam", cam); scene.collection.objects.link(camera); scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"; scene.cycles.samples = 64; scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.image_settings.file_format = "JPEG"; scene.render.image_settings.quality = 92
scene.view_settings.view_transform = "AgX"

# speed test: the same view rendered the cheaper ways a video would need
import sys
mode = sys.argv[-1]
target = Vector((0, 0, 1.55))
camera.location = (math.sin(.25) * 11.5, -math.cos(.25) * 11.5, 2.6)
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
cam.dof.focus_distance = (target - camera.location).length
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
if mode == "eevee":
    for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = name
            break
        except TypeError:
            pass
    scene.eevee.taa_render_samples = 16
else:
    scene.cycles.samples = 12
    scene.render.use_persistent_data = True
for n in range(3):
    camera.location.x += .05
    scene.render.filepath = str((OUT / f"{mode}{n}.jpg").resolve())
    started = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"{mode} frame {n}: {time.time() - started:.1f} s", flush=True)

"""Catalogue pictures of the self-built models, in one studio setting.

    blender -b --factory-startup -P scripts/render_catalog.py -- <outdir> <name> ...

A name is a model file without `.glb` (the fine version is rendered), or `emu` / `deck` / `tram` for a
whole train of cab, middle and cab section.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "../models")
OUT, *NAMES = sys.argv[sys.argv.index("--") + 1:]
PAINT = {"compact": (0.02, 0.16, 0.30), "coupe": (0.45, 0.015, 0.02), "estate": (0.05, 0.10, 0.075), "hatchback-sports": (0.62, 0.20, 0.01),
         "mpv": (0.20, 0.23, 0.26), "sedan": (0.03, 0.05, 0.12), "sedan-sports": (0.50, 0.50, 0.50), "suv": (0.30, 0.055, 0.03), "suv-luxury": (0.012, 0.013, 0.015),
         "van": (0.62, 0.62, 0.60), "truck": (0.03, 0.14, 0.35), "garbage-truck": (0.75, 0.22, 0.01), "tank": (0.025, 0.028, 0.032), "wagon": (0.04, 0.16, 0.34)}


def path(name):
    if os.path.exists(os.path.join(MODELS, "koeln", f"{name}.glb")):
        return os.path.join(MODELS, "koeln", f"{name}.glb")
    for d in ("buses", "vehicles", "trains", "fountains", "boats", "buildings", "playground"):
        p = os.path.join(MODELS, d, f"{name}-max.glb")
        if os.path.exists(p):
            return p
    raise SystemExit(f"no model {name}")


def load(name, M=Matrix()):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path(name))
    new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        if not o.parent:
            o.matrix_world = M @ o.matrix_world
    return [o for o in new if o.type == "MESH"]


def shot(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    if name in ("emu", "deck", "tram"):
        half = 4.86 if name == "tram" else 13.2
        step = 2 * half + 0.6
        obs = load(f"{name}-cab", Matrix.Translation((step, 0, 0))) + load(f"{name}-mid") + load(f"{name}-cab", Matrix.Translation((-step, 0, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    else:
        obs = load(name)
    bpy.context.view_layer.update()
    for m in bpy.data.materials:
        p = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
        if not p:
            continue
        kind = m.name.split(".")[0]
        if kind in ("paint", "box") and name in PAINT:
            p.inputs["Base Color"].default_value = (*PAINT[name], 1)
        if kind in ("paint", "box", "front", "lower", "upper", "stripe"):
            p.inputs["Coat Weight"].default_value = 0.6
        for o in obs:                                                # baked shading and patina of the fountains
            if o.data.materials[0] == m and o.data.color_attributes and path_is_fountain(name):
                v = m.node_tree.nodes.new("ShaderNodeVertexColor")
                v.layer_name = o.data.color_attributes[0].name
                m.node_tree.links.new(v.outputs[0], p.inputs["Base Color"])
        if kind == "jet":
            p.inputs["Alpha"].default_value = 0.55
        if kind == "water":
            p.inputs["Roughness"].default_value = 0.04
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    lo, hi = Vector(map(min, *pts)), Vector(map(max, *pts))
    mid, size = (lo + hi) / 2, hi - lo
    fountain = path_is_fountain(name)

    # floor that runs into the backdrop
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, min(0, lo.z)))
    g = bpy.data.materials.new("floor")
    g.use_nodes = True
    g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.33, 0.35, 0.38, 1)
    g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42
    bpy.context.object.data.materials.append(g)
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.50, 0.56, 0.64, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55

    d = Vector((0.52, -1, 0.42)) if fountain else Vector((1, -0.85, 0.33)) if size.x < 8 else Vector((1, -0.95, 0.26))
    if name == "tritonenbrunnen":
        d = Vector((0.40, -1, 0.34))
    # landmarks: seen from their better side (model x = east, Blender y = north)
    d = Vector({"gross-st-martin-koeln": (1, -0.75, 0.32), "hahnentorburg": (-1, 0.35, 0.35), "severinstorburg": (0.3, -1, 0.35),
                "eigelsteintorburg": (0.25, 1, 0.35), "rathausturm-koeln": (-1, 0.35, 0.3), "guerzenich": (1, -0.7, 0.45),
                "heinzelmaennchenbrunnen": (0.3, -1, 0.3), "jan-von-werth-brunnen": (0.4, -1, 0.3)}.get(name, d))
    d.normalize()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.lens = 60
    cam.data.clip_end = 5000
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    q = (-d).to_track_quat("-Z", "Y")
    inv = q.to_matrix().transposed()
    # smallest distance at which every corner stays inside the frame, then centre and repeat
    tx, ty = 18 / 60 * 0.90, 18 / 60 * 9 / 16 * 0.86
    at = mid.copy()
    for _ in range(12):
        dist = max(max(abs(v.x) / tx, abs(v.y) / ty) + v.z for v in (inv @ (p - at) for p in pts))
        pr = [(v.x / (dist - v.z), v.y / (dist - v.z)) for v in (inv @ (p - at) for p in pts)]
        cx, cy = ((min(c) + max(c)) / 2 for c in zip(*pr))
        at += q.to_matrix() @ Vector((cx * dist, cy * dist, 0))
    cam.location = at + d * dist
    cam.rotation_euler = q.to_euler()

    r = size.length / 2
    for loc, power, sz in (((0.2, -1.2, 1.5), 300, 1.3), ((1.6, 0.5, 0.9), 150, 0.8), ((-1.0, 1.0, 1.4), 200, 1.0)):   # key, front, rim
        li = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
        li.data.energy = power * r * r / 9
        li.data.size = sz * r
        li.location = mid + Vector(loc) * r * 1.3
        li.rotation_euler = (mid - li.location).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(li)
    s.render.engine = "CYCLES"
    s.cycles.samples = 48
    s.cycles.use_denoising = True
    s.view_settings.look = "AgX - Medium High Contrast"
    s.render.image_settings.file_format = "PNG"
    s.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", name, flush=True)


def path_is_fountain(name):
    return os.path.exists(os.path.join(MODELS, "fountains", f"{name}.glb"))


for n in NAMES:
    shot(n)

"""Self-built cars and service vehicles (generic silhouettes, no brands, no logos).

    blender -b --factory-startup -P scripts/build_cars.py -- [outdir] [name ...]

Writes <name>.glb (slim, lite and normal tier) and <name>-max.glb (gfx=max) per vehicle.
Every body is one control cage lofted along the length; the max model is the same cage,
subdivided. Parts are told apart by their material names.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import COL, Kit, material  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = ARGS[0] if ARGS else os.path.join(HERE, "../models/vehicles")

COL.update({
    "paint": ((0.10, 0.22, 0.42), 0.3, 0.1), "glass": ((0.030, 0.036, 0.045), 0.06, 0.4),
    "black": ((0.02, 0.02, 0.022), 0.6, 0.0), "gloss": ((0.008, 0.008, 0.009), 0.15, 0.0),
    "tyre": ((0.022, 0.022, 0.024), 0.9, 0.0), "rim": ((0.45, 0.46, 0.48), 0.3, 0.8),
    "grey": ((0.25, 0.26, 0.27), 0.6, 0.0), "white": ((0.85, 0.85, 0.85), 0.35, 0.0),
    "lamp": ((0.95, 0.95, 0.93), 0.1, 0.0), "red": ((0.60, 0.02, 0.015), 0.25, 0.0),
    "amber": ((0.85, 0.28, 0.02), 0.3, 0.0), "yellow": ((0.95, 0.60, 0.02), 0.4, 0.0),
    "blue": ((0.03, 0.12, 0.60), 0.25, 0.0), "plate": ((0.85, 0.85, 0.85), 0.4, 0.0),
})
NAMES = ["paint", "black", "gloss", "glass", "lamp", "red", "white", "amber", "blue", "yellow", "grey", "well"]
COL["well"] = COL["black"]

# Rows up the flank as shares of the height from the sill to the belt, with the inset there.
ROWS = [(0.0, 0.07), (0.13, 0.012), (0.42, 0.0), (0.68, 0.004), (0.90, 0.022), (1.0, 0.075)]
NOSE = [-0.07, -0.01, 0.0, -0.02, -0.06, -0.13]

# L, W, H   size in metres
# axle      front and rear axle, distance from the bumpers; R wheel radius
# hood      height of the nose and of the windscreen foot; belt at the rear; deck = tail height
# cabin     x of windscreen foot, roof front, roof rear, rear window foot
# bays      side windows (x from, x to)
CARS = {
    "sedan": dict(L=4.62, W=1.82, H=1.45, axle=(0.86, 0.98), R=0.325, hood=(0.70, 0.93), belt=0.97, deck=0.98,
                  cabin=(0.92, 0.20, -0.88, -1.58), bays=[(0.92, -0.17), (-0.26, -1.10)]),
    "sedan-sports": dict(L=4.70, W=1.86, H=1.38, axle=(0.84, 0.98), R=0.345, hood=(0.66, 0.88), belt=0.94, deck=0.95,
                         cabin=(0.84, 0.02, -0.92, -1.78), bays=[(0.84, -0.27), (-0.36, -1.16)], sport=True),
    "coupe": dict(L=4.46, W=1.84, H=1.34, axle=(0.84, 0.94), R=0.345, hood=(0.65, 0.86), belt=0.94, deck=0.96,
                  cabin=(0.72, -0.08, -0.78, -1.72), bays=[(0.72, -0.50), (-0.57, -1.05)], sport=True, doors=1),
    "hatchback-sports": dict(L=4.12, W=1.78, H=1.42, axle=(0.82, 0.68), R=0.325, hood=(0.70, 0.93), belt=0.99, deck=1.00,
                             cabin=(0.90, 0.22, -1.45, -1.88), bays=[(0.90, -0.17), (-0.26, -1.12)], sport=True, spoiler=True),
    "compact": dict(L=3.98, W=1.76, H=1.49, axle=(0.78, 0.62), R=0.31, hood=(0.74, 0.98), belt=1.00, deck=1.00,
                    cabin=(0.98, 0.34, -1.46, -1.84), bays=[(0.98, -0.08), (-0.17, -1.10)], spoiler=True),
    "estate": dict(L=4.78, W=1.84, H=1.49, axle=(0.88, 1.04), R=0.33, hood=(0.70, 0.93), belt=0.99, deck=1.00,
                   cabin=(0.96, 0.24, -1.80, -2.24), bays=[(0.96, -0.15), (-0.24, -1.10), (-1.19, -1.78)], rails=True),
    "suv": dict(L=4.55, W=1.88, H=1.67, axle=(0.86, 0.92), R=0.37, hood=(0.86, 1.10), belt=1.14, deck=1.13, sill=0.30,
                cabin=(0.98, 0.34, -1.66, -2.08), bays=[(0.98, -0.12), (-0.21, -1.06), (-1.15, -1.60)], rails=True, clad=True),
    "suv-luxury": dict(L=4.90, W=1.95, H=1.73, axle=(0.88, 1.00), R=0.40, hood=(0.92, 1.15), belt=1.19, deck=1.18, sill=0.30,
                       cabin=(1.04, 0.42, -1.90, -2.28), bays=[(1.04, -0.10), (-0.19, -1.12), (-1.21, -1.82)], rails=True, clad=True),
    "mpv": dict(L=4.62, W=1.86, H=1.69, axle=(0.88, 0.82), R=0.33, hood=(0.80, 1.06), belt=1.07, deck=1.06,
                cabin=(1.42, 0.50, -1.90, -2.20), bays=[(1.42, 0.78), (0.70, -0.12), (-0.21, -1.10), (-1.19, -1.85)]),
    "van": dict(L=4.95, W=1.94, H=1.94, axle=(0.92, 1.00), R=0.34, hood=(0.88, 1.14), belt=1.18, deck=1.16,
                cabin=(1.62, 0.92, -2.30, -2.42), bays=[(1.62, 0.32), (0.22, -0.92), (-1.02, -2.16)], tall=True),
    "delivery": dict(L=5.60, W=2.02, H=2.45, axle=(0.98, 1.10), R=0.35, hood=(0.95, 1.22), belt=1.28, deck=1.26,
                     cabin=(1.98, 1.22, -2.70, -2.76), bays=[(1.98, 0.86)], tall=True, panel=True),
}
CARS["taxi"] = dict(CARS["sedan"], taxi=True)
CARS["police"] = dict(CARS["estate"], bar="roof", body="white", band=[("blue", 0.60, 0.86)])
CARS["ambulance"] = dict(CARS["delivery"], bar="roof", body="white", band=[("red", 0.92, 1.12), ("yellow", 0.72, 0.90)], milk=True)


def lerp(a, b, t):
    return a + (b - a) * t


class Car(Kit):
    role = {}

    def __init__(self, hi, c):
        super().__init__(hi)
        self.c = c
        self.w = c["W"] / 2
        self.F, self.B = c["L"] / 2, -c["L"] / 2
        self.zb = c.get("sill", 0.22)
        self.body = c.get("body", "paint")
        self.ax = (self.F - c["axle"][0], self.B + c["axle"][1])

    # heights along the length
    def belt(self, x):
        c1, _, _, c0 = self.c["cabin"]
        n, k = self.c["hood"]
        if x >= c1:
            t = (self.F - x) / (self.F - c1)
            return lerp(n, k, 1 - (1 - t) ** 1.7)
        return lerp(k, self.c["belt"], min(1, (c1 - x) / (c1 - c0))) if x > c0 else lerp(self.c["belt"], self.c["deck"] - 0.05, (c0 - x) / max(c0 - self.B, 1e-6))

    def top(self, x):
        """(share of the way from bonnet to roof section, height)"""
        c1, r1, r0, c0 = self.c["cabin"]
        H = self.c["H"] - 0.012
        if x >= c1 or x <= c0:
            return 0.0, self.belt(x) + (0.05 if x >= c1 else 0.035)
        if x > r1:
            t = (c1 - x) / (c1 - r1)
            return t, lerp(self.belt(c1) + 0.05, H - 0.035, t)
        if x < r0:
            t = (x - c0) / (r0 - c0)
            return t, lerp(self.belt(c0) + 0.035, H - (0.015 if self.c.get("tall") else 0.05), t)
        t = (x - r0) / (r1 - r0)
        return 1.0, H - (0.015 if self.c.get("tall") else 0.05) * (1 - t) ** 2 - 0.035 * t ** 3

    def section(self, x):
        """Half section, outside in: rows up the flank, then columns across the top."""
        c, w = self.c, self.w
        t, top = self.top(x)
        b = self.belt(x)
        e = max(0.0, 1 - min(self.F - x, x - self.B) / 0.9)
        w -= 0.05 * e ** 2
        rhw = self.w - (0.13 if c.get("tall") else 0.235)
        side = [(w - i, lerp(self.zb + 0.05 * e, b, f)) for f, i in ROWS]
        dz = top - b
        cols = [(lerp(w - 0.17, rhw, t), b + lerp(0.45 * dz, dz - 0.075, t)), (lerp(w - 0.29, rhw - 0.09, t), b + lerp(0.7 * dz, dz - 0.016, t)),
                (0.36, b + dz), (0.0, b + dz + 0.008)]
        return side, cols

    def bend(self, x, y):
        d = min(self.F - x, x - self.B)
        k = 0.24 if x > 0 else 0.16
        if self.c.get("tall"):
            k = 0.18 if x > 0 else 0.04
        s = max(0.0, 1 - d / 0.8) ** 2
        # windscreen and rear window are curved in plan as well
        c1, r1, r0, c0 = self.c["cabin"]
        cab = 0.10 if r1 - 0.01 <= x <= c1 + 0.01 else -0.05 if c0 - 0.01 <= x <= r0 + 0.01 and not self.c.get("tall") else 0
        q = (y / self.w) ** 2
        return -math.copysign(k * s * q, x) - (cab * q if abs(y) < self.w - 0.10 else 0)

    def shell(self):
        c, F, B = self.c, self.F, self.B
        c1, r1, r0, c0 = c["cabin"]
        xs = {F, F - 0.20, F - 0.48, B, B + (0.05 if c0 - B < 0.2 else 0.10), c1, r1, r0, c0, lerp(F - 0.48, c1, 0.55)}
        if c0 - B > 0.45:
            xs.add(lerp(B + 0.10, c0, 0.55))
        for a, b in c["bays"]:
            xs |= {a, b}
        if c.get("panel"):
            xs |= {lerp(c["bays"][0][1], r0, k / 4) for k in range(1, 4)} | {r0 + 0.12}
        xs = sorted(xs, reverse=True)
        xs = [x for i, x in enumerate(xs) if i == 0 or xs[i - 1] - x > 0.035]
        bm = bmesh.new()
        L = bm.faces.layers.int.new("mat")
        crease = bm.edges.layers.float.new("crease_edge")
        idx = {m: i for i, m in enumerate(NAMES)}
        nr, nc = len(ROWS), 4
        ring = []               # per station: right side sill -> roof -> left side sill
        floor = []              # per station: the same columns on the floor
        for si, x in enumerate(xs):
            side, cols = self.section(x)
            half = side + cols
            end = 1 if si == 0 else -1 if si == len(xs) - 1 else 0
            r = []
            pts = [(-y, z, i) for i, (y, z) in enumerate(half)] + [(y, z, len(half) - 2 - i) for i, (y, z) in enumerate(reversed(half[:-1]))]
            for y, z, i in pts:
                o = end * NOSE[min(i, nr - 1)] * (1 if end > 0 else 0.45) if end else 0
                r.append(bm.verts.new((x + o + self.bend(x, y), y, z)))
            ring.append(r)
            fz = side[0][1]
            ys = [-cols[0][0], -cols[1][0], -0.36, 0, 0.36, cols[1][0], cols[0][0]]
            floor.append([r[0]] + [bm.verts.new((x + (end * NOSE[0] * (1 if end > 0 else 0.45)) + self.bend(x, y), y, fz)) for y in ys] + [r[-1]])
        groups = {}
        n = len(ring[0])
        roofc = n // 2

        def put(vs, mat, key=None):
            f = bm.faces.new(vs)
            f[L] = idx[mat]
            if key:
                groups.setdefault(key, []).append(f)
            return f

        clad = "black" if c.get("clad") else self.body
        for si in range(len(xs) - 1):
            xa, xb = xs[si], xs[si + 1]
            xm = (xa + xb) / 2
            for i in range(n - 1):
                j = i if i < roofc else n - 2 - i              # strip index from the sill up
                sd = "r" if i < roofc else "l"
                mat, key = self.body, None
                if j == 0:
                    mat = "black"
                elif j == 1:
                    mat = clad
                elif j == nr - 1 and c0 < xm < c1:               # side glass
                    for bi, (a, b) in enumerate(c["bays"]):
                        if b - 1e-6 <= xm <= a + 1e-6:
                            mat, key = "glass", ("win", sd, bi)
                    if key is None and c["bays"][-1][1] < xm < c["bays"][0][0]:
                        mat = "gloss"                             # blacked out pillar
                    elif key is None and c.get("clad") and xm < c["bays"][-1][1]:
                        mat = self.body
                elif j > nr and r1 < xm < c1:
                    mat, key = "glass", ("screen",)
                elif j > nr and c0 < xm < r0:
                    if not c.get("panel"):
                        mat, key = "glass", ("rear",)
                    elif j == nr + 1:
                        mat, key = "glass", ("rear", sd)
                if j == 3 and si == 0:
                    mat, key = "lamp", ("head", sd)
                if j == 3 and si == len(xs) - 2:
                    mat, key = "red", ("tail", sd)
                put([ring[si][i], ring[si][i + 1], ring[si + 1][i + 1], ring[si + 1][i]], mat, key)
            for i in range(len(floor[0]) - 1):
                put([floor[si][i + 1], floor[si][i], floor[si + 1][i], floor[si + 1][i + 1]], "black")
        # nose and tail: a grid between the floor columns and the bonnet columns
        for end, si in ((1, 0), (-1, len(xs) - 1)):
            side, cols = self.section(xs[si])
            rows = [floor[si]]
            m = len(floor[si])
            for k in range(1, nr):
                lo, hi_ = ring[si][k], ring[si][n - 1 - k]
                if k == nr - 1:
                    rows.append([lo] + [ring[si][nr + q] for q in range(7)] + [hi_])
                    continue
                ys = [-cols[0][0], -cols[1][0], -0.36, 0, 0.36, cols[1][0], cols[0][0]]
                rows.append([lo] + [bm.verts.new((xs[si] + end * NOSE[k] * (1 if end > 0 else 0.45) + self.bend(xs[si], y), y, side[k][1])) for y in ys] + [hi_])
            for k in range(nr - 1):
                for i in range(m - 1):
                    ym = (rows[k][i].co.y + rows[k][i + 1].co.y) / 2
                    inner = 2 <= i <= m - 4                       # between the lamps
                    sd = "r" if ym < 0 else "l"
                    mat, key = self.body, None
                    if k == 0:
                        mat = "black"
                    elif end > 0 and k == 3:
                        mat, key = ("gloss", ("grille",)) if inner else ("lamp", ("head", sd))
                    elif end > 0 and k == 1 and (inner or c.get("sport")):
                        mat, key = "black", ("intake",)
                    elif end < 0 and k == 3 and not inner:
                        mat, key = "red", ("tail", sd)
                    elif k == 1:
                        mat = clad if end > 0 else "black" if c.get("clad") or c.get("sport") else self.body
                    vs = [rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]]
                    put(vs if end > 0 else vs[::-1], mat, key)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if c.get("tall"):                                           # square roof edge at the tail
            si = min(range(len(xs)), key=lambda q: abs(xs[q] - r0))
            for q in range(nr, n - 1 - nr):
                bm.edges.get((ring[si][q], ring[si][q + 1]))[crease] = 1.0
        # firm lines: belt, sill, edges of nose and tail
        for si in range(len(xs) - 1):
            for i, cr in ((1, 0.5), (nr - 1, 0.45), (nr - 2, 0.25)):
                for q in (i, n - 1 - i):
                    e = bm.edges.get((ring[si][q], ring[si + 1][q]))
                    if e:
                        e[crease] = max(e[crease], cr)
            if c0 - 0.01 < xs[si + 1] and xs[si] < c1 + 0.01:       # belt and gutter beside the windows
                for i in (nr - 1, nr):
                    for q in (i, n - 1 - i):
                        e = bm.edges.get((ring[si][q], ring[si + 1][q]))
                        if e:
                            e[crease] = 1.0
        inset = {"win": 0.022, "screen": 0.030, "rear": 0.030, "head": 0.012, "tail": 0.010, "grille": 0.014, "intake": 0.012}
        for key, fs in groups.items():
            mat = fs[0][L]
            rim = "gloss" if key[0] in ("win", "screen", "rear", "head") else "black"
            for e in {e for f in fs for e in f.edges}:
                if sum(1 for f in e.link_faces if f in fs) == 1:
                    e[crease] = 1.0 if key[0] in ("win", "screen", "rear") else 0.75
            res = bmesh.ops.inset_region(bm, faces=fs, thickness=inset[key[0]], depth=0, use_even_offset=True, use_boundary=True)
            frame = set(res["faces"])
            for f in res["faces"]:
                f[L] = idx[rim]
            if self.hi:
                res = bmesh.ops.inset_region(bm, faces=fs, thickness=0.004, depth=-0.03 if key[0] in ("grille", "intake") else -0.006, use_even_offset=True, use_boundary=True)
                frame |= set(res["faces"])
                for f in res["faces"]:
                    f[L] = idx[rim]
            for f in fs:
                f[L] = mat
            # Corners of a pane stay corners: a third creased edge, out through the frame, pins them.
            pane = key[0] in ("win", "screen", "rear")
            for v in [v for v in {v for f in fs for v in f.verts} if sum(1 for f in v.link_faces if f in fs) == 1]:
                seen = set(fs)
                for _ in range(2 if self.hi else 1):
                    out = [e for e in v.link_edges if len(e.link_faces) == 2 and all(f in frame and f not in seen for f in e.link_faces)]
                    if len(out) != 1:
                        break
                    out[0][crease] = 1.0 if pane else 0.3
                    seen |= set(out[0].link_faces)
                    v = out[0].other_vert(v)
            for e in {e for f in fs for e in f.edges}:
                if sum(1 for f in e.link_faces if f in fs) == 1:
                    e[crease] = 1.0 if key[0] in ("win", "screen", "rear") else 0.9
        me = bpy.data.meshes.new("shell")
        for f in bm.faces:
            f.material_index = f[L]
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("shell", me)
        bpy.context.collection.objects.link(ob)
        for m in NAMES:
            me.materials.append(material(m))
        bpy.context.view_layer.objects.active = ob
        if self.hi:
            md = ob.modifiers.new("sub", "SUBSURF")
            md.levels = 2
            fine = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            md.levels = 1
            bpy.ops.object.modifier_apply(modifier="sub")
            self.fit(ob.data)
            self.fit(fine)
        self.lines(ob)
        # The max model has one subdivision step and the normals of two; the reflections of the
        # whole skin also survive the wheel arches cut below.
        src = fine if self.hi else ob.data.copy()
        for me in (ob.data, src):
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(24 if self.hi else 33))
        if not self.hi:
            src = ob.data.copy()
        self.objs.append(ob)
        for x in self.ax:
            for s in (-1, 1):
                self.cut_arch(ob, x, s * (self.w - 0.10), c["R"] + 0.02, c["R"] + 0.055, 0.52, "well", 40 if self.hi else 14)
        self.restore(ob, src)
        return ob

    def fit(self, me):
        """Subdividing pulls the skin inwards: stretch it back to the real length and height."""
        c = self.c
        xs, zs = [v.co.x for v in me.vertices], [v.co.z for v in me.vertices]
        kx = c["L"] / (max(xs) - min(xs))
        b = c["belt"]
        kz = (c["H"] - b) / (max(zs) - b)
        for v in me.vertices:
            v.co.x *= kx
            if v.co.z > b:
                v.co.z = b + (v.co.z - b) * kz

    def restore(self, ob, src):
        me = ob.data
        # look the normal up on the same material: a pane must not borrow from its frame
        co = [v.co for v in src.vertices]
        trees = {}
        kind = {m: "pane" if NAMES[m] == "glass" else "skin" for m in range(len(NAMES))}
        for kd in ("pane", "skin"):
            ps = [p for p in src.polygons if kind[p.material_index] == kd]
            trees[kd] = (BVHTree.FromPolygons(co, [p.vertices[:] for p in ps]), ps)
        nor = [Vector(n.vector) for n in src.corner_normals]
        well = NAMES.index("well")
        own = [Vector(n.vector) for n in me.corner_normals]
        out = []
        for p in me.polygons:
            cen = p.center
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                if p.material_index == well:
                    out.append(own[li])
                    continue
                bvh, ps = trees[kind[p.material_index]]
                hit = bvh.find_nearest(co.lerp(cen, 0.02))
                q = ps[hit[2]]
                ws = [1 / ((src.vertices[src.loops[k].vertex_index].co - co).length + 1e-5) ** 2 for k in q.loop_indices]
                v = sum((nor[k] * w for k, w in zip(q.loop_indices, ws)), Vector())
                out.append(v.normalized() if v.length > 1e-6 and hit[3] < 0.03 else own[li])
        me.normals_split_custom_set(out)

    def lines(self, ob):
        """Shut lines and livery: thin slices of the skin itself, recoloured."""
        c = self.c
        c1, r1, r0, c0 = c["cabin"]
        g = 0.0035 if self.hi else 0.007
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        idx = {m: i for i, m in enumerate(NAMES)}
        skin = {idx["paint"], idx["white"]}

        def strip(co, no, half, sel, mat, only=skin):
            co, no = Vector(co), Vector(no)
            for s in (-1, 1):
                fs = [f for f in bm.faces if f.material_index in only and sel(f)]
                geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co + no * half * s, plane_no=no, dist=1e-5)
            for f in bm.faces:
                if f.material_index in only and sel(f) and abs((f.calc_center_median() - co).dot(no)) < half:
                    f.material_index = idx[mat]

        flank = lambda f: abs(f.normal.y) > 0.45 and f.calc_center_median().z < self.belt(f.calc_center_median().x) + 0.01
        for mat, z0, z1 in c.get("band", []):
            strip((0, 0, (z0 + z1) / 2), (0, 0, 1), (z1 - z0) / 2, lambda f: abs(f.normal.y) > 0.45, mat)
        paints = skin | {idx[m] for m, *_ in c.get("band", [])}
        cuts = [c["bays"][0][0] - 0.10] + [(c["bays"][i][1] + c["bays"][i + 1][0]) / 2 for i in range(len(c["bays"]) - 1)][: c.get("doors", 2)]
        if c.get("doors", 2) == 2 and len(c["bays"]) == 2:
            cuts.append(max(c["bays"][1][1] - 0.02, self.ax[1] + c["R"] + 0.07))
        if c.get("panel"):
            cuts += [c["bays"][0][1] - 0.06, c["bays"][0][1] - 1.28]
        for x in cuts:
            strip((x, 0, 0), (1, 0, 0), g, flank, "black", paints)
        if c.get("panel"):                                      # rear doors
            strip((0, 0, 0), (0, 1, 0), g, lambda f: f.normal.x < -0.5 and f.calc_center_median().z > 0.5, "black", paints)
        if self.hi:
            deck = lambda f: f.normal.z > 0.5 and f.calc_center_median().x > c1 - 0.02
            for s in (-1, 1):
                strip((0, s * (self.w - 0.15), 0), (0, 1, 0), g, deck, "black")
            if c0 - self.B > 0.45:
                boot = lambda f: f.normal.z > 0.5 and f.calc_center_median().x < c0 + 0.02
                for s in (-1, 1):
                    strip((0, s * (self.w - 0.19), 0), (0, 1, 0), g, boot, "black")
            fz = self.ax[1] - 0.12
            if not c.get("tall"):                                 # fuel flap
                strip((fz, 0, 0), (1, 0, 0), 0.0, lambda f: False, "black")
        bm.to_mesh(ob.data)
        bm.free()

    def wheel(self, x, s):
        hi, R = self.hi, self.c["R"]
        loc = (x, s * (self.w - 0.115), R)
        n = 40 if hi else 14
        r = R * 0.70
        if hi:
            tyre = [(r, -0.10), (R - 0.02, -0.11), (R, -0.085)]
            for o in (-0.04, 0.0, 0.04):
                tyre += [(R, o - 0.006), (R - 0.008, o - 0.004), (R - 0.008, o + 0.004), (R, o + 0.006)]
            tyre += [(R, 0.085), (R - 0.02, 0.108), (r + 0.02, 0.112), (r, 0.098)]
        else:
            tyre = [(R - 0.01, -0.10), (R, 0.08), (r, 0.105)]
        self.lathe("tyre", tyre, loc, s, n)
        if not hi:
            self.lathe("rim", [(r, 0.105), (r * 0.86, 0.075), (0, 0.095)], loc, s, n)
            for k in range(5):
                a = 2 * math.pi * k / 5
                self.box("black", (r * 0.42, 0.012, r * 0.24), (x + r * 0.58 * math.cos(a), loc[1] + s * 0.082, R + r * 0.58 * math.sin(a)), 0, ("Y", -a))
            return
        self.lathe("rim", [(r, 0.098), (r - 0.004, 0.108), (r - 0.016, 0.104), (r - 0.022, 0.06), (r - 0.03, -0.02)], loc, s, n)
        self.lathe("tyre", [(r - 0.02, -0.02), (0, -0.02)], loc, s, n)
        self.lathe("grey", [(r * 0.62, 0.0), (r * 0.60, 0.012), (0, 0.012)], loc, s, 28)
        spokes = 5
        for k in range(spokes):
            for d in (-0.13, 0.13):
                a = 2 * math.pi * k / spokes + d
                b = 2 * math.pi * k / spokes + d * 1.5
                p0 = Vector((x + 0.045 * math.cos(a), loc[1] + s * 0.088, R + 0.045 * math.sin(a)))
                p1 = Vector((x + (r - 0.014) * math.cos(b), loc[1] + s * 0.092, R + (r - 0.014) * math.sin(b)))
                v = p1 - p0
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1)
                bmesh.ops.scale(bm, vec=(v.length, 0.022, 0.026), verts=bm.verts)
                bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.005, segments=1, affect="EDGES")
                ang = math.atan2(v.z, v.x)
                bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ Matrix.Rotation(-ang, 4, "Y"), verts=bm.verts)
                self.add(bm, "rim")
        self.lathe("rim", [(0.062, 0.07), (0.06, 0.098), (0.035, 0.104), (0.032, 0.100), (0, 0.100)], loc, s, 20)

    def details(self, ob):
        c, hi, w = self.c, self.hi, self.w
        c1, r1, r0, c0 = c["cabin"]
        me = ob.data
        bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])

        def hit(o, d):
            h = bvh.ray_cast(Vector(o), Vector(d))
            return h[0] if h[0] else Vector(o)
        # mirrors, handles
        for s in (-1, 1):
            mx = c1 - 0.22
            mz = self.belt(mx) + 0.10
            y = abs(hit((mx, s * 3, mz - 0.03), (0, -s, 0)).y)
            size = (0.11, 0.20, 0.13) if not c.get("tall") else (0.12, 0.19, 0.27)
            loc = (mx + 0.02, s * (y + 0.155), mz + (0.05 if c.get("tall") else 0.02))
            self.box(self.body if not c.get("panel") else "black", size, loc, 0.035 if hi else 0.0, ("Z", -s * 0.12))
            self.box("black", (0.05, 0.14, 0.03), (mx + 0.01, s * (y + 0.045), mz - 0.035), 0.008 if hi else 0)
            if hi:
                self.box("rim", (0.012, size[1] - 0.05, size[2] - 0.045), (loc[0] - size[0] / 2 - 0.001, loc[1], loc[2]), 0.004, ("Z", -s * 0.12))
                self.box("amber", (0.012, 0.10, 0.012), (loc[0] + size[0] / 2 - 0.001, loc[1], loc[2]), 0.003, ("Z", -s * 0.12))
                for bi in range(min(len(c["bays"]) - (1 if len(c["bays"]) > 3 else 0), c.get("doors", 2))):
                    b = c["bays"][bi + (1 if len(c["bays"]) > 3 else 0)][1]
                    hx, hz = b + 0.17, self.belt(b) - 0.105
                    if bi == 1:
                        hx = max(hx, self.ax[1] + 0.40)
                    hy = abs(hit((hx, s * 3, hz), (0, -s, 0)).y)
                    self.box(self.body, (0.19, 0.030, 0.026), (hx, s * (hy + 0.012), hz), 0.010)
        # plates; the lower grille bars
        pf = hit((5, 0, 0.42), (-1, 0, 0)).x
        self.box("plate", (0.016, 0.52, 0.11), (self.F + 0.004, 0, 0.42 + (0.10 if c.get("clad") else 0)), 0.003 if hi else 0)
        zr = lerp(self.zb, self.c["deck"], 0.55)
        self.box("plate", (0.016, 0.52, 0.11), (hit((-5, 0, zr), (1, 0, 0)).x - 0.004, 0, zr), 0.003 if hi else 0)
        side, cols = self.section(self.F)
        z3, z4 = side[3][1], side[4][1]
        if hi:
            for k in range(3):
                z = lerp(z3, z4, (k + 1) / 4)
                self.box("rim" if k == 1 else "grey", (0.02, 2 * cols[1][0] * 0.80 if k != 1 else 0.72, 0.008), (hit((5, 0, z), (-1, 0, 0)).x + 0.012, 0, z), 0.002)
            z1, z2 = side[1][1], side[2][1]
            for k in range(2):
                z = lerp(z1, z2, (k + 1) / 3)
                self.box("grey", (0.02, 0.66, 0.008), (hit((5, 0.1, z), (-1, 0, 0)).x + 0.010, 0, z), 0.002)
            for s in (-1, 1):                                       # projector and daytime light
                y = self.w - 0.25
                for q in (0, 1):
                    zz = lerp(z3, z4, 0.52)
                    p = hit((5, s * (y - q * 0.13), zz), (-1, 0, 0))
                    self.cyl("gloss", 0.036, 0.012, (p.x + 0.002, p.y, p.z), "X", 20)
                    self.cyl("lamp", 0.026, 0.012, (p.x + 0.006, p.y, p.z), "X", 20)
                # wipers
                a = hit((lerp(c1, r1, 0.08), s * 0.30 + 0.22, 4), (0, 0, -1))
                b = hit((lerp(c1, r1, 0.13), s * 0.30 - 0.32, 4), (0, 0, -1))
                self.rod("black", a + Vector((0, 0, 0.012)), b + Vector((0, 0, 0.012)), 0.007, 6)
            if c0 - self.B > 0.45 or c.get("sport"):
                for s in (-1, 1):
                    self.cyl("rim", 0.036, 0.10, (self.B + 0.06, s * 0.52, self.zb + 0.045), "X", 18)
            x = lerp(r0, r1, 0.06)                                 # antenna fin
            p = hit((x, 0, 5), (0, 0, -1))
            self.side_prism(self.body, [(x - 0.09, p.z - 0.02), (x - 0.07, p.z + 0.05), (x - 0.04, p.z + 0.05), (x + 0.09, p.z - 0.02)], 0.013)
            tz = lerp(self.belt(c0), c["H"], 0.87 if not c.get("panel") else 0.97)
            p = hit((-5, 0, tz), (1, 0, 0))
            n = bvh.find_nearest(p)[1]
            self.box("red", (0.014, 0.28, 0.018), p, 0.003, ("Y", math.atan2(n.z, -n.x)))
        if c.get("rails"):
            for s in (-1, 1):
                y = self.w - 0.36
                xa, xb = r1 - 0.22, r0 + 0.22
                za, zb = (hit((x, s * y, 5), (0, 0, -1)).z for x in (xa, xb))
                zt = max(za, zb, hit(((xa + xb) / 2, s * y, 5), (0, 0, -1)).z) + 0.035
                self.box("grey", (xa - xb + 0.064, 0.026, 0.022), ((xa + xb) / 2, s * y, zt), 0.007 if hi else 0)
                for x in (xa, (xa + xb) / 2, xb) if hi else (xa, xb):
                    zr = hit((x, s * y, 5), (0, 0, -1)).z
                    self.box("grey", (0.07, 0.024, zt - zr + 0.03), (x, s * y, (zt + zr) / 2 - 0.012), 0.006 if hi else 0)
        if c.get("spoiler"):
            self.box(self.body, (0.20, 1.10, 0.028), (r0 - 0.07, 0, c["H"] - 0.055), 0.010 if hi else 0, ("Y", -0.10))
        if c.get("taxi"):
            x = lerp(r0, r1, 0.62)
            self.box("black", (0.16, 0.42, 0.03), (x, 0, c["H"] + 0.01), 0.006 if hi else 0)
            self.box("yellow", (0.12, 0.38, 0.12), (x, 0, c["H"] + 0.08), 0.02 if hi else 0)
        if c.get("bar"):
            x = r1 - 0.28
            z = hit((x, 0, 5), (0, 0, -1)).z
            self.box("black", (0.24, 1.10, 0.04), (x, 0, z + 0.022), 0.008 if hi else 0)
            for s in (-1, 1):
                self.box("blue", (0.22, 0.42, 0.10), (x, s * 0.33, z + 0.09), 0.025 if hi else 0)
            self.box("white", (0.18, 0.22, 0.07), (x, 0, z + 0.075), 0.01 if hi else 0)
        if c.get("panel"):                                          # side door rail
            for s in (-1, 1):
                y = abs(hit((-0.9, s * 3, 1.52), (0, -s, 0)).y)
                self.box("black", (1.9, 0.014, 0.022), (-0.95, s * y, 1.40), 0)
                if c.get("milk"):
                    y2 = abs(hit((-0.2, s * 3, 1.85), (0, -s, 0)).y)
                    self.box("glass", (0.95, 0.03, 0.34), (-0.15, s * (y2 - 0.004), 1.78), 0.006 if hi else 0)

    def build(self, path):
        ob = self.shell()
        for x in self.ax:
            for s in (-1, 1):
                self.wheel(x, s)
        self.details(ob)
        self.finish(path)


class Truck(Kit):
    """Cab over engine with a box or a refuse body. The cab is a lofted skin like the buses."""
    role = {}

    def cab(self, x0, x1, w, H, z0=0.55, mat="paint"):
        levels = [(z0, 0.04, -0.06, 0), (z0 + 0.22, 0.0, 0.0, 0), (z0 + 0.62, 0.0, 0.0, 0), (1.52, 0.0, -0.02, 0),
                  (H - 0.42, 0.03, -0.14, 0), (H - 0.20, 0.05, -0.20, 0), (H - 0.06, 0.10, -0.30, 0.03), (H, 0.22, -0.48, 0.10)]
        b0, b1 = x0 + 0.62, x1 - 0.22

        def classify(m, name, k, cnt, za, zb):
            if name in ("T",):
                return mat
            if name == "U":
                return "black"
            win = za >= 1.51 and zb <= H - 0.41
            if win and name in ("F", "FR", "FL"):
                if name == "F" or (name == "FR" and k > 0) or (name == "FL" and k < cnt - 1):
                    return "glass", ("screen",)
                return "gloss"
            if win and name in "RL" and k < cnt - 1 and b0 < m.x < b1:
                return "glass", ("win", name)
            if name == "F" and abs(za - (z0 + 0.22)) < 1e-3:
                return "gloss", ("grille",)
            if za < z0 + 0.1:
                return "black"
            return mat

        ob = self.hull(w, levels, [x0 + 0.08, b0, b1], x0, x1, 0.05, 0.16, classify,
                       {"screen": (0.03, -0.01), "win": (0.022, -0.008), "grille": (0.02, -0.02)},
                       ["paint", "white", "glass", "black", "gloss"], crown1=0.06, yk=0.62, rim="gloss")
        for s in (-1, 1):
            self.box("gloss", (0.05, 0.36, 0.20), (x1 - 0.015, s * (w - 0.27), z0 + 0.12), 0.02 if self.hi else 0, ("Z", s * 0.10))
            self.box("lamp", (0.03, 0.28, 0.13), (x1 + 0.008, s * (w - 0.27), z0 + 0.12), 0.012 if self.hi else 0, ("Z", s * 0.10))
            self.box("amber", (0.03, 0.05, 0.13), (x1 - 0.05, s * (w - 0.07), z0 + 0.12), 0.006 if self.hi else 0, ("Z", s * 0.4))
            self.box("black", (0.12, 0.20, 0.46), (x1 - 0.05, s * (w + 0.17), 1.98), 0.03 if self.hi else 0)
            self.box("black", (0.05, 0.16, 0.04), (x1 - 0.10, s * (w + 0.05), 2.16), 0)
            self.box("black", (0.05, 0.16, 0.04), (x1 - 0.10, s * (w + 0.05), 1.80), 0)
            if self.hi:
                self.box("rim", (0.012, 0.15, 0.38), (x1 - 0.112, s * (w + 0.17), 1.98), 0.004)
                self.box("black", (0.20, 0.03, 0.035), (b0 + 0.14, s * (w + 0.008), 1.40), 0.008)
                self.box("black", (0.008, 0.006, 1.3), (b0 - 0.04, s * (w + 0.0005), 1.30), 0)
                self.box("black", (0.008, 0.006, 1.3), (b1 + 0.02, s * (w + 0.0005), 1.30), 0)
                self.rod("black", (x1 - 0.005, s * 0.38 + 0.36, 1.60), (x1 - 0.010, s * 0.38 - 0.24, 1.66), 0.009, 6)
                self.box("grey", (0.34, 0.10, 0.05), (b0 + 0.35, s * (w - 0.02), z0 - 0.10), 0.01)
                self.box("amber", (0.05, 0.10, 0.035), (x1 - 0.34, s * 0.62, H - 0.01), 0.01)
        if self.hi:
            for z in (z0 + 0.32, z0 + 0.42, z0 + 0.52):
                for y in (-0.38, 0, 0.38):
                    self.box("grey", (0.02, 0.40, 0.016), (x1 + 0.06 * (0.74 - (y / w) ** 2) - 0.014, y, z), 0.003, ("Z", -0.09 * y / w))
        self.box("black", (0.14, 2 * w - 0.10, 0.18), (x1 - 0.045, 0, z0 - 0.03), 0.04 if self.hi else 0)
        self.box("plate", (0.016, 0.52, 0.11), (x1 + 0.032, 0, z0 - 0.02), 0.003 if self.hi else 0)
        return ob

    def wheel(self, x, s, w, R, dual=False):
        n = 40 if self.hi else 14
        loc = (x, s * (w - 0.17), R)
        r = R * 0.60
        g = [(R, -0.045), (R - 0.012, -0.04), (R - 0.012, -0.03), (R, -0.025), (R, 0.025), (R - 0.012, 0.03), (R - 0.012, 0.04), (R, 0.045)] if self.hi else []
        back = -0.40 if dual else -0.14
        self.lathe("tyre", [(r, back), (R - 0.02, back), (R, back + 0.03)] + g + [(R, 0.11), (R - 0.02, 0.14), (r, 0.13)] if self.hi
                   else [(R, back), (R, 0.11), (r, 0.135)], loc, s, n)
        prof = [(r, 0.13), (r * 0.94, 0.10), (r * 0.86, 0.0), (r * 0.5, 0.0), (r * 0.46, 0.07), (0, 0.08)] if dual \
            else [(r, 0.13), (r * 0.92, 0.10), (r * 0.60, 0.05), (r * 0.5, 0.10), (0, 0.12)]
        self.lathe("rim", prof, loc, s, n)
        if self.hi:
            for k in range(10):
                a = 2 * math.pi * k / 10
                o = 0.0 if dual else 0.05
                self.lathe("grey", [(0.014, o - 0.01), (0.014, o + 0.035), (0, o + 0.035)], (x + r * 0.68 * math.cos(a), loc[1], R + r * 0.68 * math.sin(a)), s, 6)

    def guard(self, x, w, R):
        for s in (-1, 1):
            n = 12 if self.hi else 6
            for k in range(n):
                a0, a1 = math.pi * (0.06 + 0.88 * k / n), math.pi * (0.06 + 0.88 * (k + 1) / n)
                a = (a0 + a1) / 2
                q = R + 0.07
                self.box("black", (0.022, 0.42, q * (a1 - a0) + 0.015), (x + q * math.cos(a), s * (w - 0.21), R + q * math.sin(a)), 0, ("Y", -a))

    def chassis(self, x0, x1, w, R):
        for s in (-1, 1):
            self.box("black", (x1 - x0, 0.09, 0.24), ((x0 + x1) / 2, s * 0.42, 0.82), 0.01 if self.hi else 0)
        self.box("black", (0.10, 2 * w - 0.10, 0.12), (x0 + 0.05, 0, 0.56), 0.02 if self.hi else 0)
        for s in (-1, 1):
            self.rod("black", (x0 + 0.08, s * 0.42, 0.60), (x0 + 0.14, s * 0.42, 0.80), 0.05, 8)
            self.box("black", (0.05, 0.42, 0.15), (x0 - 0.005, s * (w - 0.30), 0.74), 0)
            self.box("red", (0.03, 0.28, 0.11), (x0 - 0.028, s * (w - 0.35), 0.74), 0.01 if self.hi else 0)
            self.box("amber", (0.03, 0.09, 0.11), (x0 - 0.028, s * (w - 0.15), 0.74), 0.01 if self.hi else 0)
        self.box("plate", (0.016, 0.52, 0.11), (x0 - 0.006, 0, 0.56), 0.003 if self.hi else 0)


def truck(hi, path):
    k = Truck(hi)
    w, R, F, B = 1.17, 0.42, 3.8, -3.8
    k.cab(F - 1.75, F, w - 0.03, 2.62)
    ax = (F - 1.12, B + 1.75)
    b0, b1, z0, z1 = B, F - 1.88, 1.02, 3.05
    k.box("white", (b1 - b0, 2 * w, z1 - z0), ((b0 + b1) / 2, 0, (z0 + z1) / 2), 0.03 if hi else 0)
    for z in (z0 + 0.03, z1 - 0.03):
        k.box("grey", (b1 - b0 + 0.02, 2 * w + 0.02, 0.07), ((b0 + b1) / 2, 0, z), 0.01 if hi else 0)
    for x in (b0 + 0.03, b1 - 0.03):
        for s in (-1, 1):
            k.box("grey", (0.07, 0.07, z1 - z0 - 0.02), (x, s * (w - 0.025), (z0 + z1) / 2), 0.01 if hi else 0)
    if hi:
        for i in range(1, 6):
            for s in (-1, 1):
                k.box("white", (0.05, 0.03, z1 - z0 - 0.16), (b0 + (b1 - b0) * i / 6, s * w, (z0 + z1) / 2), 0.008)
        for s in (-1, 1):
            k.box("red", (b1 - b0 - 0.3, 0.012, 0.05), ((b0 + b1) / 2, s * (w + 0.008), z0 + 0.11), 0)
            k.rod("rim", (b0 - 0.018, s * 0.22, z0 + 0.10), (b0 - 0.018, s * 0.22, z1 - 0.08), 0.016, 8)
            k.box("rim", (0.03, 0.05, 0.20), (b0 - 0.02, s * 0.22, z0 + 0.52), 0.006)
    k.box("black", (0.01, 0.014, z1 - z0 - 0.14), (b0 - 0.003, 0, (z0 + z1) / 2), 0)
    ob = k.side_prism("paint", [(F - 0.62, 2.60), (F - 1.05, 2.78), (F - 1.70, 2.98), (F - 1.72, 2.58)], w - 0.20)
    if hi:
        md = ob.modifiers.new("b", "BEVEL")
        md.width, md.segments = 0.06, 3
    k.chassis(B, F - 0.6, w, R)
    k.under(ax, w)
    for i, x in enumerate(ax):
        for s in (-1, 1):
            k.wheel(x, s, w, R, i == 1)
    k.guard(ax[0], w, R)
    k.guard(ax[1], w, R)
    k.finish(path)


def under(self, ax, w):
    """Fuel tank, battery box and side guard between the axles."""
    hi = self.hi
    m = (ax[0] + ax[1]) / 2
    self.box("grey", (0.95, 0.46, 0.46), (m + 0.45, -(w - 0.30), 0.70), 0.08 if hi else 0.05)
    self.box("black", (0.70, 0.42, 0.40), (m + 0.45, w - 0.30, 0.72), 0.03 if hi else 0)
    for s in (-1, 1):
        for z in (0.58, 0.82):
            self.box("rim", (1.05, 0.03, 0.09), (m - 0.62, s * (w - 0.06), z), 0.01 if hi else 0)
        self.box("black", (0.05, 0.03, 0.55), (m - 0.9, s * (w - 0.08), 0.78), 0)
        self.box("black", (0.05, 0.03, 0.55), (m - 0.3, s * (w - 0.08), 0.78), 0)


Truck.under = under


def garbage(hi, path):
    k = Truck(hi)
    w, R, F, B = 1.25, 0.48, 4.3, -4.3
    k.cab(F - 1.80, F, w - 0.03, 2.80, 0.62)
    ax = (F - 1.25, B + 3.05, B + 1.75)
    b0, b1, z0, z1 = B + 1.25, F - 1.98, 1.10, 3.22
    # body: slightly barrelled flanks with ribs
    prof = [(-w + 0.10, z0), (-w, z0 + 0.35), (-w, z1 - 0.45), (-w + 0.18, z1 - 0.10), (-w + 0.42, z1), (w - 0.42, z1), (w - 0.18, z1 - 0.10), (w, z1 - 0.45), (w, z0 + 0.35), (w - 0.10, z0)]
    k.prism("paint", prof, b0, b1)
    big = [(y * 1.018, z + (0.02 if z > 2 else -0.02 if z < 1.2 else 0)) for y, z in prof]
    for i in range(6 if hi else 3):
        x = b0 + (b1 - b0) * (i + 0.5) / (6 if hi else 3)
        k.prism("grey" if i in () else "paint", big, x - 0.045, x + 0.045)
    k.prism("grey", big, b1 - 0.05, b1 + 0.05)
    k.prism("grey", big, b0 - 0.06, b0 + 0.04)
    # tailgate with the hopper
    pts = [(b0 - 0.05, z1 - 0.02), (B + 0.62, z1 - 0.20), (B + 0.10, 2.35), (B + 0.10, 1.92), (B + 0.62, 1.86), (B + 0.62, 1.42), (B + 0.16, 1.36), (B + 0.20, 0.92), (B + 0.75, 0.72), (b0 - 0.05, 0.86)]
    k.side_prism("paint", pts, w - 0.03)
    hop = [(B + 0.13, 1.90), (B + 0.66, 1.84), (B + 0.66, 1.44), (B + 0.19, 1.38)]
    k.side_prism("black", hop, w - 0.16)
    for s in (-1, 1):
        k.side_prism("grey", [(b0 - 0.15, 2.9), (B + 0.75, 2.75), (B + 0.42, 1.98), (B + 0.42, 1.30), (B + 0.62, 1.1), (b0 - 0.15, 1.1)], 0.02, s * (w - 0.015))
        # bin lift, warning stripes, footboard with grip
        k.box("black", (0.10, 0.10, 0.62), (B + 0.10, s * 0.62, 1.10), 0.02 if hi else 0)
        k.rod("rim", (b0 - 0.40, s * (w + 0.01), 2.55), (B + 0.55, s * (w + 0.01), 2.05), 0.045 if hi else 0.05, 12 if hi else 6)
        k.box("grey", (0.42, 0.36, 0.05), (B + 0.42, s * (w - 0.16), 0.52), 0.01 if hi else 0)
        k.rod("grey", (B + 0.42, s * (w - 0.16), 0.52), (B + 0.60, s * (w - 0.10), 0.95), 0.03, 6)
        for i in range(4 if hi else 2):
            k.box("red" if i % 2 == 0 else "white", (0.012, 0.13, 0.30), (B + 0.094, s * (w - 0.10), 2.00 + 0.0 + i * 0.0), 0) if i < 1 else None
        k.box("red", (0.03, 0.10, 0.22), (B + 0.17, s * (w - 0.14), 1.14), 0.01 if hi else 0)
        k.box("amber", (0.12, 0.12, 0.13), (F - 0.75, s * 0.75, 2.86), 0.03 if hi else 0)
        k.box("amber", (0.10, 0.10, 0.11), (B + 0.72, s * 0.90, z1 - 0.13), 0.025 if hi else 0)
    k.box("grey", (0.06, 1.70, 0.10), (B + 0.09, 0, 1.30), 0.02 if hi else 0)
    k.box("white", (b1 - b0 - 0.5, 2 * w + 0.055, 0.16), ((b0 + b1) / 2, 0, 1.72), 0)
    k.chassis(B + 0.55, F - 0.6, w, R)
    k.under((ax[0], ax[1]), w)
    for i, x in enumerate(ax):
        for s in (-1, 1):
            k.wheel(x, s, w, R, i > 0)
        k.guard(x, w, R - (0.02 if i else 0))
    k.finish(path)


BIG = {"truck": truck, "garbage-truck": garbage}
os.makedirs(OUT, exist_ok=True)
for name in ARGS[1:] or [*CARS, *BIG]:
    for hi in (False, True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path = os.path.join(OUT, f"{name}{'-max' if hi else ''}.glb")
        if name in BIG:
            BIG[name](hi, path)
        else:
            Car(hi, CARS[name]).build(path)

"""Self-built landmark fountains (free interpretations, no scans, no photos).

    blender -b --factory-startup -P scripts/build_fountains.py -- [outdir] [name ...]

Writes <name>.glb (slim) and <name>-max.glb (fine). Figures are
modelled from simple volumes, fused by a voxel remesh and then reduced to the budget of the
version. Shading in the corners and the patina of the bronze are vertex colours, so no texture is
needed. Materials `jet` and `water` are meant to be drawn translucent. Front is -y, z = 0 ground.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import COL, Kit, material  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = ARGS[0] if ARGS else os.path.join(HERE, "../models/fountains")

COL.update({
    "stoneD": ((0.29, 0.29, 0.285), 0.85, 0.0), "stoneL": ((0.56, 0.53, 0.47), 0.8, 0.0), "rock": ((0.33, 0.31, 0.28), 0.9, 0.0),
    "bronze": ((0.38, 0.215, 0.095), 0.42, 0.8), "bronzeD": ((0.25, 0.165, 0.085), 0.5, 0.75),
    "gold": ((0.70, 0.42, 0.10), 0.3, 0.9),
    "jet": ((0.70, 0.82, 0.88), 0.1, 0.0), "water": ((0.09, 0.20, 0.26), 0.05, 0.0),
})
PATINA = Vector((0.20, 0.38, 0.30))
V = Vector


class Sculpt:
    """Volumes that are fused into one skin."""

    def __init__(self):
        self.bm = bmesh.new()

    def _put(self, make, M):
        # The operator names its vertices: freed slots are reused, so "the last ones" are not the new ones.
        bmesh.ops.transform(self.bm, matrix=M, verts=make()["verts"])

    def ball(self, at, r, rot=None):
        r = (r, r, r) if isinstance(r, (int, float)) else r
        M = Matrix.Translation(at) @ (Matrix.Rotation(rot[1], 4, rot[0]) if rot else Matrix()) @ Matrix.Diagonal((*r, 1))
        self._put(lambda: bmesh.ops.create_uvsphere(self.bm, u_segments=20, v_segments=14, radius=1), M)
        return self

    def limb(self, pts):
        """Chain of round cones through ((x, y, z), r) points."""
        for (a, ra), (b, rb) in zip(pts, pts[1:]):
            a, b = V(a), V(b)
            M = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
            self._put(lambda: bmesh.ops.create_cone(self.bm, cap_ends=True, segments=16, radius1=ra, radius2=rb, depth=(b - a).length), M)
        for p, r in pts:
            self.ball(p, r)
        return self

    def robe(self, at, prof, folds=9, depth=0.06, squash=0.82, twist=0.5, seed=0):
        """Turned cloth: (height, radius) with folds that deepen towards the hem."""
        n = folds * 8
        rings = []
        z0, z1 = prof[0][0], prof[-1][0]
        for z, r in prof:
            t = (z1 - z) / (z1 - z0)
            ring = []
            for i in range(n):
                a = 2 * math.pi * i / n
                f = 1 + depth * (0.25 + t) * math.sin(a * folds + twist * t * 3 + seed) + depth * 0.6 * t * math.sin(a * (folds // 2) + seed * 2)
                ring.append(self.bm.verts.new((at[0] + r * f * math.cos(a), at[1] + r * f * squash * math.sin(a), at[2] + z)))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.bm.faces.new([a[i], a[j], b[j], b[i]])
        self.bm.faces.new(rings[0][::-1])
        self.bm.faces.new(rings[-1])
        return self

    def slab(self, at, size, rot=None):
        M = Matrix.Translation(at) @ (rot or Matrix()) @ Matrix.Diagonal((*size, 1))
        self._put(lambda: bmesh.ops.create_cube(self.bm, size=1), M)
        return self


class Fountain(Kit):
    role = {"jet": "jet", "water": "water"}

    def sculpt(self, sc, mat, tris, voxel=0.02, M=None, smooth=3):
        """Fuse, relax and reduce a sculpture; the slim model gets a tenth of the triangles."""
        if M is not None:
            bmesh.ops.transform(sc.bm, matrix=M, verts=sc.bm.verts)
        ob = self.add(sc.bm, mat, smooth=180)
        ob.modifiers.new("v", "REMESH").mode = "VOXEL"
        ob.modifiers["v"].voxel_size = voxel
        s = ob.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = 0.5, smooth
        bpy.context.view_layer.objects.active = ob
        for m in ("v", "s"):
            bpy.ops.object.modifier_apply(modifier=m)
        ob.data.calc_loop_triangles()
        want = tris if self.hi else max(120, tris * 0.09)
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = min(1, want / max(1, len(ob.data.loop_triangles)))
        d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")
        ob.data.materials.clear()
        ob.data.materials.append(material(mat))
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(180 if self.hi else 60))
        return ob

    def turned(self, mat, prof, at=(0, 0, 0), n=None, flat=False, tag="", rot=0.0):
        """Profile (radius, height) turned around z; n = corners for a polygonal basin."""
        n = n or (72 if self.hi else 22)
        bm = bmesh.new()
        rings = []
        for r, z in prof:
            if r < 1e-6:
                rings.append([bm.verts.new((at[0], at[1], at[2] + z))])
            else:
                rings.append([bm.verts.new((at[0] + r * math.cos(2 * math.pi * i / n + rot), at[1] + r * math.sin(2 * math.pi * i / n + rot), at[2] + z)) for i in range(n)])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                vs = [a[i], a[j], b[0]] if len(b) == 1 else [a[0], b[j], b[i]] if len(a) == 1 else [a[i], a[j], b[j], b[i]]
                bm.faces.new(vs)
        bm.normal_update()
        return self.add(bm, mat, tag, smooth=20 if flat else 40)

    def basin(self, mat, rim, r, h, wall=0.30, n=None, water=0.14, floor=0.10):
        """Pool with a moulded wall, a rounded coping and the water inside."""
        flat = bool(n)
        rot = math.pi / n if n else 0
        wall_p = [(r + 0.16, 0.0), (r + 0.16, 0.10), (r + 0.10, 0.14), (r + 0.03, 0.18), (r + 0.02, h - 0.20), (r + 0.07, h - 0.15), (r + 0.09, h - 0.10)] if self.hi \
            else [(r + 0.16, 0.0), (r + 0.12, 0.14), (r + 0.02, 0.18), (r + 0.06, h - 0.10)]
        self.turned(mat, wall_p, n=n, flat=flat, rot=rot)
        q = wall
        cop = [(r + 0.06, h - 0.10), (r + 0.13, h - 0.09), (r + 0.15, h - 0.05), (r + 0.13, h - 0.01), (r + 0.09, h), (r - q + 0.05, h), (r - q, h - 0.03), (r - q, floor)] if self.hi \
            else [(r + 0.06, h - 0.10), (r + 0.14, h - 0.07), (r + 0.11, h), (r - q, h), (r - q, floor)]
        self.turned(rim, cop, n=n, flat=flat, rot=rot)
        if n and self.hi:                                            # pilasters on the corners, panels between
            for i in range(n):
                a = 2 * math.pi * i / n + rot
                self.box(rim, (0.20, 0.34, h - 0.26), ((r + 0.02) * math.cos(a), (r + 0.02) * math.sin(a), h / 2 + 0.02), 0.02, ("Z", a))
                b = a + math.pi / n
                ra = (r + 0.025) * math.cos(math.pi / n)
                self.box(mat, (0.05, 2 * r * math.sin(math.pi / n) - 0.75, h - 0.48), (ra * math.cos(b), ra * math.sin(b), h / 2 - 0.01), 0.018, ("Z", b))
        self.turned("water", [(r - q + 0.01, h - water), (0, h - water)], n=n or (48 if self.hi else 22), rot=rot)
        return h - water

    def spout(self, p, v, z, r=0.030, mat="jet"):
        """Water on its ballistic path from p with speed v (m/s) down to height z, and its splash."""
        p, v = V(p), V(v)
        T = (v.z + math.sqrt(max(0, v.z ** 2 + 2 * 9.81 * (p.z - z)))) / 9.81
        n, m = (20, 10) if self.hi else (8, 5)
        bm = bmesh.new()
        rings = []
        for i in range(n + 1):
            t = T * i / n
            c = p + v * t - V((0, 0, 4.905 * t * t))
            d = (v - V((0, 0, 9.81 * t))).normalized()
            q = d.to_track_quat("Z", "Y").to_matrix()
            w = r * (1 + 0.9 * i / n) * (1 + (0.12 * math.sin(i * 2.4) if self.hi else 0))
            rings.append([bm.verts.new(c + q @ V((w * math.cos(2 * math.pi * k / m), w * math.sin(2 * math.pi * k / m), 0))) for k in range(m)])
        for a, b in zip(rings, rings[1:]):
            for k in range(m):
                bm.faces.new([a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]])
        self.add(bm, mat, smooth=80)
        e = p + v * T - V((0, 0, 4.905 * T * T))
        for k in range(3 if self.hi else 1):
            r0 = 0.07 + 0.10 * k
            self.turned(mat, [(r0, 0.012), (r0 + 0.045, 0.03), (r0 + 0.09, 0.008)], (e.x, e.y, z), 24 if self.hi else 10)
        if self.hi:
            rnd = random.Random(int(p.x * 100) + int(p.y * 10))
            for _ in range(14):
                a, s, h = rnd.uniform(0, 6.28), rnd.uniform(0.03, 0.22), rnd.uniform(0.02, 0.16)
                self.cyl(mat, 0.012, 0.022, (e.x + s * math.cos(a), e.y + s * math.sin(a), z + h), "Z", 6)

    def rock(self, at, size, seed=0, tris=5000, mat="rock"):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=6 if self.hi else 3, radius=1)
        for v in bm.verts:
            d = v.co.normalized()
            f = 1 + 0.22 * noise.fractal(d * 1.7 + V((seed, 0, 0)), 0.9, 2.1, 5) + 0.10 * abs(noise.noise(d * 5 + V((0, seed, 0))))
            v.co = V((d.x * size[0], d.y * size[1], d.z * size[2])) * f + V(at)
        ob = self.add(bm, mat, smooth=40)
        d = ob.modifiers.new("d", "DECIMATE")
        ob.data.calc_loop_triangles()
        d.ratio = min(1, (tris if self.hi else tris * 0.1) / len(ob.data.loop_triangles))
        return ob

    # ---------------------------------------------------------------- light and patina
    def weather(self, made):
        """Vertex colours: open sky seen from the point (dark corners) and verdigris on bronze."""
        verts, polys = [], []
        for o in made:
            if o.data.materials[0].name in ("jet", "water"):
                continue
            k = len(verts)
            verts += [v.co.copy() for v in o.data.vertices]
            polys += [[k + i for i in p.vertices] for p in o.data.polygons]
        bvh = BVHTree.FromPolygons(verts, polys)
        rays = []
        N = 40 if self.hi else 32
        for i in range(N):                                           # directions over the sphere
            z = 1 - 2 * (i + 0.5) / N
            a = i * 2.399963
            rays.append(V((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)))
        for o in made:
            me = o.data
            name = me.materials[0].name
            base = V(COL[name][0])
            at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            for v in me.vertices:
                c = base.copy()
                if name not in ("jet", "water"):
                    n = v.normal
                    got = tot = 0.0
                    for d in rays:
                        w = d.dot(n)
                        if w > 0.05:
                            w *= 0.6 + 0.4 * max(0, d.z)
                            tot += w
                            if bvh.ray_cast(v.co + n * 0.012, d, 1.6)[0] is None:
                                got += w
                    ao = max(0.25, got / tot) if tot else 1       # buried corners must not turn black
                    if name.startswith("bronze"):
                        q = noise.noise(v.co * 2.6) * 0.5 + 0.5
                        g = min(1, max(0, (1 - ao) * 0.9 + max(0, n.z) * 0.25 + q * 0.5 - 0.45))
                        c = c.lerp(PATINA, g * 0.75)
                    elif name != "gold":
                        c *= 0.86 + 0.28 * (noise.fractal(v.co * 1.3, 0.8, 2.2, 4) * 0.5 + 0.5)
                        wet = max(0, 1 - abs(v.co.z - 0.75) * 2.2) if name == "rock" else 0
                        c *= 1 - 0.35 * wet
                    c *= 0.34 + 0.66 * ao ** 0.85
                at.data[v.index].color = (*c, 1)
            m = me.materials[0]
            if "Col" not in m.node_tree.nodes:
                nd = m.node_tree.nodes.new("ShaderNodeVertexColor")
                nd.name, nd.layer_name = "Col", "Col"
                m.node_tree.links.new(nd.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])

    def done(self, path):
        self.finish(path, self.weather)


# -------------------------------------------------------------------- figures (1.8 m, facing -y)
def head(s, at, look=(0, -1), hair="short", beard=False, r=0.115):
    x, y, z = at
    fx, fy = look
    s.ball(at, (r * 0.88, r * 0.98, r * 1.18))
    s.ball((x + fx * r * 0.35, y + fy * r * 0.35, z - r * 0.55), (r * 0.62, r * 0.68, r * 0.62))        # jaw
    s.limb([((x + fx * r * 0.92, y + fy * r * 0.92, z + r * 0.18), 0.012), ((x + fx * r * 1.22, y + fy * r * 1.22, z - r * 0.22), 0.021)])   # nose
    for q in (-1, 1):
        ex, ey = -fy * q * r * 0.42, fx * q * r * 0.42
        s.ball((x + ex + fx * r * 0.86, y + ey + fy * r * 0.86, z + r * 0.30), (0.036, 0.036, 0.016))    # brow
        s.ball((x + ex * 1.05 + fx * r * 0.80, y + ey * 1.05 + fy * r * 0.80, z - r * 0.18), 0.030)      # cheek
    if hair != "none":
        L = {"short": 0.3, "long": 1.35, "curly": 0.6}[hair]
        for k in range(9):
            a = math.radians(-125 + 250 * k / 8)
            bx, by = -fx * math.cos(a) - fy * math.sin(a), -fy * math.cos(a) + fx * math.sin(a)
            s.limb([((x + bx * r * 0.62, y + by * r * 0.62, z + r * 0.75), 0.050), ((x + bx * r * 0.98, y + by * r * 0.98, z + r * 0.05), 0.040),
                    ((x + bx * r * 1.08, y + by * r * 1.08, z - r * L), 0.034)])
    if beard:
        for q in (-0.5, 0, 0.5):
            s.limb([((x + fx * r * 0.85 - fy * q * r, y + fy * r * 0.85 + fx * q * r, z - r * 0.65), 0.042),
                    ((x + fx * r * 1.05 - fy * q * r * 0.5, y + fy * r * 1.05 + fx * q * r * 0.5, z - r * 1.75), 0.022)])


def hand(s, at, d=(0, -1, 0)):
    a, d = V(at), V(d).normalized()
    s.ball(a, 0.046)
    side = d.cross(V((0, 0, 1))) if abs(d.z) < 0.9 else V((1, 0, 0))
    for q in (-1, 0, 1):
        s.limb([(a + side * q * 0.022, 0.018), (a + side * q * 0.024 + d * 0.075, 0.012)])


def arm(s, side, elbow, wrist, z=1.42, r=0.062, x=0.20):
    s.limb([((side * x, 0, z), r * 1.2), (elbow, r * 0.95), (wrist, r * 0.62)])
    hand(s, wrist, V(wrist) - V(elbow))


def place(at, h=1.8, yaw=0.0):
    return Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(h / 1.8, 4)


def emperor(k, M, tris):
    """Crowned ruler in armour and cloak, orb in one hand, sceptre in the other."""
    s = Sculpt()
    s.robe((0, 0.02, 0), [(0.0, 0.33), (0.10, 0.31), (0.45, 0.255), (0.80, 0.215), (1.02, 0.185)], 11, 0.085)          # skirt of the armour coat
    s.ball((0, -0.01, 1.22), (0.205, 0.145, 0.27))
    s.ball((0, -0.045, 1.30), (0.165, 0.115, 0.15))
    s.limb([((-0.19, 0, 1.45), 0.085), ((0.19, 0, 1.45), 0.085)])
    s.limb([((0, 0, 1.48), 0.062), ((0, 0, 1.60), 0.056)])
    for q in (-1, 1):                                               # boots and shoulder plates
        s.limb([((q * 0.12, -0.05, 0.30), 0.075), ((q * 0.13, -0.10, 0.05), 0.065), ((q * 0.14, -0.27, 0.03), 0.045)])
        for i in range(3):
            s.ball((q * (0.225 + 0.02 * i), 0, 1.44 - 0.055 * i), (0.098 - 0.01 * i, 0.105, 0.045))
    s.limb([((-0.18, 0, 1.0), 0.03), ((0.18, 0, 1.0), 0.03)])
    for i in range(9):                                              # cloak falling down the back in folds
        a = math.radians(20 + 140 * i / 8)
        x, y = math.cos(a), math.sin(a)
        s.limb([((0.17 * x, 0.06 + 0.09 * y, 1.49), 0.062), ((0.27 * x, 0.06 + 0.17 * y, 1.05), 0.058 + 0.012 * (i % 2)), ((0.36 * x, 0.08 + 0.26 * y, 0.05), 0.075 + 0.025 * (i % 2))])
    arm(s, -1, (-0.33, -0.10, 1.16), (-0.30, -0.36, 1.18))
    arm(s, 1, (0.37, -0.06, 1.22), (0.44, -0.24, 1.42))
    head(s, (0, -0.02, 1.71), hair="long", beard=True)
    s.limb([((0.17, 0.02, 0.98), 0.022), ((0.30, 0.10, 0.30), 0.020)])   # sword
    k.sculpt(s, "bronze", tris, 0.013, M)
    c = 0.108
    n = 8
    ring = [(c * 0.95, 1.775), (c * 1.04, 1.782), (c * 1.06, 1.815), (c * 0.98, 1.815), (c * 0.95, 1.775)]
    k.moved(M, lambda: k.turned("gold", ring, (0, -0.02, 0), 32 if k.hi else 12))
    for i in range(n):
        a = 2 * math.pi * i / n
        p = V((c * math.cos(a), -0.02 + c * math.sin(a), 1.81))
        k.moved(M, lambda: k.rod("gold", p, p + V((0.02 * math.cos(a), 0.02 * math.sin(a), 0.075)), 0.020, 6, 0.006))
    k.moved(M, lambda: k.ico("gold", (-0.30, -0.42, 1.25), 0.075))
    k.moved(M, lambda: k.rod("gold", (-0.30, -0.42, 1.31), (-0.30, -0.42, 1.43), 0.011, 6))
    k.moved(M, lambda: k.rod("gold", (-0.34, -0.42, 1.39), (-0.26, -0.42, 1.39), 0.011, 6))
    k.moved(M, lambda: k.rod("gold", (0.44, -0.27, 0.95), (0.46, -0.29, 1.98), 0.017, 8))
    for z, r in ((1.98, 0.045), (2.05, 0.030), (1.90, 0.026)):
        k.moved(M, lambda: k.ico("gold", (0.46, -0.29, z), r))


def triton(k, M, tris):
    """Merman: strong torso, both arms on the lance, two fish tails instead of legs."""
    s = Sculpt()
    s.ball((0, 0, 1.22), (0.245, 0.150, 0.27)).ball((0, 0, 0.92), (0.195, 0.14, 0.24))
    for q in (-1, 1):
        s.ball((q * 0.095, -0.085, 1.30), (0.125, 0.062, 0.085))                                          # chest
        for i in range(3):
            s.ball((q * 0.045, -0.125, 1.10 - 0.075 * i), (0.042, 0.034, 0.034))
        s.ball((q * 0.24, 0, 1.40), 0.105)
        pts = [((q * 0.10, 0, 0.78), 0.15), ((q * 0.27, -0.10, 0.48), 0.135), ((q * 0.50, -0.06, 0.24), 0.112), ((q * 0.74, 0.12, 0.22), 0.086), ((q * 0.88, 0.22, 0.42), 0.060), ((q * 0.88, 0.22, 0.66), 0.040)]
        s.limb(pts)
        for a in (-0.7, -0.25, 0.25, 0.7):                                                               # tail fin
            s.limb([((q * 0.88, 0.22, 0.64), 0.040), ((q * 0.88 + 0.26 * math.sin(a), 0.22 + 0.05 * a, 0.68 + 0.24 * math.cos(a)), 0.016)])
        for i in range(6):                                                                               # scales and fins at the hip
            a = q * (0.4 + 0.42 * i)
            s.limb([((0.17 * math.sin(a), -0.13 * math.cos(a), 0.86), 0.035), ((0.25 * math.sin(a), -0.21 * math.cos(a), 0.70), 0.015)])
    s.limb([((0, 0, 1.44), 0.075), ((0, -0.03, 1.60), 0.068)])
    s.limb([((-0.24, 0, 1.41), 0.088), ((-0.50, -0.14, 1.36), 0.070), ((-0.56, -0.42, 1.30), 0.048)])
    s.limb([((0.24, 0, 1.41), 0.088), ((0.44, 0.06, 1.66), 0.070), ((0.22, -0.14, 1.86), 0.048)])
    hand(s, (-0.56, -0.44, 1.30), (0, -1, 0))
    hand(s, (0.20, -0.16, 1.87), (-1, -0.4, 0))
    head(s, (0, -0.06, 1.73), look=(-0.5, -0.866), hair="curly", beard=True, r=0.120)
    k.sculpt(s, "bronzeD", tris, 0.015, M)


def big_fish(k, M, tris, mat="bronzeD"):
    """Two metre sea monster, head towards -x, mouth open."""
    s = Sculpt()
    s.limb([((-0.80, 0, 0.10), 0.36), ((-0.35, 0, 0.12), 0.46), ((0.20, 0.03, 0.08), 0.42), ((0.75, 0.10, 0.12), 0.29), ((1.18, 0.20, 0.34), 0.17), ((1.42, 0.27, 0.62), 0.10)])
    s.limb([((-0.85, 0, 0.26), 0.25), ((-1.22, 0, 0.30), 0.17), ((-1.42, 0, 0.27), 0.11)])
    s.limb([((-0.85, 0, -0.06), 0.24), ((-1.14, 0, -0.16), 0.15), ((-1.30, 0, -0.20), 0.09)])
    for q in (-1, 1):
        s.ball((-0.95, q * 0.25, 0.30), 0.085).ball((-0.98, q * 0.25, 0.38), (0.11, 0.05, 0.035))
        s.limb([((-0.62, q * 0.33, 0.40), 0.05), ((-0.52, q * 0.42, 0.10), 0.05), ((-0.62, q * 0.36, -0.16), 0.05)])                # gill
        for i in range(5):
            s.limb([((-0.35, q * 0.40, -0.02), 0.055), ((0.02 + 0.05 * i, q * (0.66 - 0.05 * i), -0.18 + 0.14 * i), 0.018)])
    for i in range(9):
        x = -0.55 + 0.17 * i
        s.limb([((x, 0.02, 0.44 - 0.02 * i), 0.055), ((x + 0.15, 0.03, 0.74 - 0.03 * abs(i - 3)), 0.018)])
    for i in range(7):
        a = -1.1 + 2.2 * i / 6
        s.limb([((1.42, 0.27, 0.62), 0.07), ((1.52 + 0.46 * math.cos(a), 0.30, 0.74 + 0.52 * math.sin(a)), 0.022)])
    k.sculpt(s, mat, tris, 0.024, M)


def dolphin(k, M, tris):
    """Curled spouting fish on the rim, mouth towards -y."""
    s = Sculpt()
    s.limb([((0, -0.20, 0.16), 0.085), ((0, -0.06, 0.19), 0.135), ((0, 0.12, 0.17), 0.12), ((0, 0.27, 0.26), 0.082), ((0, 0.30, 0.44), 0.056), ((0, 0.20, 0.56), 0.038)])
    s.limb([((0, -0.18, 0.18), 0.075), ((0, -0.33, 0.20), 0.036)]).limb([((0, -0.18, 0.11), 0.06), ((0, -0.29, 0.09), 0.028)])
    for q in (-1, 1):
        s.ball((q * 0.085, -0.15, 0.235), 0.030)
        s.limb([((q * 0.10, 0.0, 0.13), 0.035), ((q * 0.23, 0.10, 0.07), 0.012)])
        s.limb([((0, 0.20, 0.55), 0.036), ((q * 0.15, 0.13, 0.64), 0.014)])
    for i in range(4):
        s.limb([((0, -0.05 + 0.08 * i, 0.30 - 0.01 * i), 0.030), ((0, 0.0 + 0.08 * i, 0.39 - 0.01 * i), 0.012)])
    k.sculpt(s, "bronze", tris, 0.013, M)


def putto(k, M, tris, q):
    """Child with a shell on the shoulder."""
    s = Sculpt()
    s.ball((0, 0, 0.92), (0.19, 0.17, 0.25)).ball((0, -0.02, 0.72), (0.20, 0.19, 0.17))
    for p in (-1, 1):
        s.limb([((p * 0.10, -0.02, 0.66), 0.125), ((p * 0.15, -0.14, 0.36), 0.090), ((p * 0.13, -0.02, 0.10), 0.062), ((p * 0.14, -0.13, 0.04), 0.048)])
    s.limb([((0, 0, 1.12), 0.08), ((0, -0.02, 1.24), 0.07)])
    s.ball((0, -0.03, 1.40), (0.155, 0.165, 0.175)).ball((0, -0.17, 1.36), 0.030)
    for i in range(12):
        a = i * 0.9
        s.ball((0.13 * math.cos(a), 0.02 + 0.13 * math.sin(a), 1.46 + 0.05 * math.sin(i * 2.1)), 0.055)
    s.limb([((-q * 0.17, 0, 1.08), 0.072), ((-q * 0.32, -0.12, 0.96), 0.060), ((-q * 0.16, -0.28, 1.00), 0.042)])
    s.limb([((q * 0.17, 0, 1.08), 0.072), ((q * 0.34, -0.04, 1.18), 0.060), ((q * 0.26, -0.24, 1.22), 0.042)])
    for i in range(7):
        a = -0.95 + 1.9 * i / 6
        s.limb([((0, -0.20, 1.02), 0.045), ((0.27 * math.sin(a), -0.42, 1.04 + 0.27 * math.cos(a)), 0.034)])
    k.sculpt(s, "bronzeD", tris, 0.017, M)


# helpers that need a transform or a round body
def moved(self, M, make):
    ob = make()
    ob.data.transform(M)
    return ob


def ico(self, mat, at, r):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20 if self.hi else 8, v_segments=12 if self.hi else 5, radius=r)
    bmesh.ops.translate(bm, vec=at, verts=bm.verts)
    return self.add(bm, mat, smooth=80)


Fountain.moved, Fountain.ico = moved, ico


# -------------------------------------------------------------------- the fountains
def karlsbrunnen(k):
    """Octagonal stone basin, bronze bowl on a shaft, the emperor on top, four spouting fish."""
    w = k.basin("stoneD", "stoneL", 4.05, 0.92, 0.34, n=8, water=0.13)
    k.turned("stoneD", [(1.05, 0.10), (1.05, 0.95), (0.98, 1.02), (0.86, 1.05), (0.80, 1.16), (0.62, 1.30), (0.56, 1.70), (0.60, 1.86), (0.70, 1.92), (0.70, 2.00), (0.48, 2.05)], n=8, flat=True)
    k.turned("bronzeD", [(0.48, 2.03), (0.42, 2.12), (0.27, 2.28), (0.23, 2.60), (0.30, 2.90), (0.24, 3.05), (0.36, 3.16), (0.30, 3.24)])
    k.turned("bronze", [(0.28, 3.22), (0.60, 3.30), (1.05, 3.48), (1.34, 3.72), (1.42, 3.88), (1.48, 3.90), (1.49, 3.95), (1.44, 3.98), (1.36, 3.95), (1.22, 3.78), (0.55, 3.72), (0.0, 3.72)])
    k.turned("water", [(1.33, 3.88), (0, 3.88)])
    k.turned("bronze", [(0.40, 3.72), (0.36, 4.02), (0.42, 4.06), (0.42, 4.12), (0.0, 4.13)])
    if k.hi:                                                        # gadroons and inscription band of the bowl
        for i in range(28):
            a = 2 * math.pi * i / 28
            c, s = math.cos(a), math.sin(a)
            k.rod("bronze", (0.62 * c, 0.62 * s, 3.295), (1.06 * c, 1.06 * s, 3.475), 0.030, 8, 0.052)
        for i in range(56):
            a = 2 * math.pi * i / 56
            k.ico("bronze", (1.47 * math.cos(a), 1.47 * math.sin(a), 3.93), 0.026)
    emperor(k, place((0, 0, 4.12), 2.05), 26000)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        c, s = math.cos(a), math.sin(a)
        k.turned("stoneL", [(0.30, 0.10), (0.30, 0.86), (0.36, 0.92), (0.36, 1.0), (0.0, 1.01)], (3.28 * c, 3.28 * s, 0), 24 if k.hi else 8)
        dolphin(k, place((3.24 * c, 3.24 * s, 1.0), 2.3, a - math.pi / 2), 5200)
        k.spout((3.24 * c - 0.42 * c, 3.24 * s - 0.42 * s, 1.24), (-2.0 * c, -2.0 * s, 1.4), w)
    for i in range(8):
        a = math.pi / 4 * i
        c, s = math.cos(a), math.sin(a)
        k.spout((1.46 * c, 1.46 * s, 3.93), (0.75 * c, 0.75 * s, 0.35), w, 0.024)


def tritonenbrunnen(k):
    """Bridge parapet at the head of the canal, basin in front, triton spearing a huge fish."""
    hi = k.hi
    b = 0.05 if hi else 0
    k.box("stoneL", (11.0, 5.2, 0.55), (0, 0.8, 0.85), b)
    k.box("stoneD", (11.2, 5.4, 0.16), (0, 0.8, 0.62), 0.03 if hi else 0)
    k.box("stoneD", (10.8, 5.0, 0.58), (0, 0.8, 0.29), b)
    for s in (-1, 1):
        x = s * 3.5
        k.box("stoneL", (4.0, 0.40, 0.16), (x, -1.65, 1.20), 0.02 if hi else 0)
        k.box("stoneL", (4.1, 0.46, 0.14), (x, -1.65, 2.02), 0.04 if hi else 0)
        n = 13 if hi else 7
        for i in range(n):
            bx = x - 1.78 + 3.56 * i / (n - 1)
            k.turned("stoneL", [(0.10, 0), (0.10, 0.06), (0.055, 0.10), (0.105, 0.28), (0.085, 0.42), (0.045, 0.56), (0.08, 0.62), (0.10, 0.66), (0.10, 0.69)] if hi else [(0.09, 0), (0.10, 0.28), (0.05, 0.56), (0.09, 0.69)],
                     (bx, -1.65, 1.27), 16 if hi else 6)
        for bx in (x - 2.0, x + 2.0):
            k.box("stoneL", (0.44, 0.50, 1.0), (bx, -1.65, 1.60), 0.03 if hi else 0)
        k.box("stoneL", (0.52, 0.58, 0.10), (s * 5.5, -1.65, 2.14), 0.02 if hi else 0)
        k.turned("stoneL", [(0.16, 0), (0.18, 0.06), (0.08, 0.14), (0.10, 0.20), (0.30, 0.42), (0.36, 0.62), (0.40, 0.66), (0.38, 0.70), (0.0, 0.66)], (s * 5.5, -1.65, 2.19), 28 if hi else 10)
        k.box("stoneD", (2.4, 0.55, 0.12), (s * 2.8, 0.6, 1.58), 0.03 if hi else 0)
        for bx in (-0.85, 0.85):
            k.box("stoneD", (0.22, 0.46, 0.42), (s * 2.8 + bx, 0.6, 1.32), 0.02 if hi else 0)
    # basin
    X, Y0, Y1, h = 4.45, -5.25, -1.60, 1.06
    for cx, cy, lx, ly in ((0, Y0 + 0.17, 2 * X, 0.34), (0, Y1 - 0.10, 2 * X, 0.20), (-X + 0.17, (Y0 + Y1) / 2 + 0.07, 0.34, Y1 - Y0 - 0.54), (X - 0.17, (Y0 + Y1) / 2 + 0.07, 0.34, Y1 - Y0 - 0.54)):
        k.box("stoneD", (lx, ly, h - 0.12), (cx, cy, (h - 0.12) / 2), 0.02 if hi else 0)
        k.box("stoneL", (lx + 0.14, ly + (0.14 if lx > 1 else -0.14), 0.16), (cx, cy, h - 0.06), 0.045 if hi else 0)
    if hi:
        for i in range(6):
            k.box("stoneL", (1.10, 0.05, 0.52), (-3.55 + 1.42 * i, Y0 - 0.005, 0.50), 0.02)
    w = 0.90
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, w)) for x, y in ((-X + 0.3, Y0 + 0.3), (X - 0.3, Y0 + 0.3), (X - 0.3, Y1 - 0.15), (-X + 0.3, Y1 - 0.15))]
    bm.faces.new(vs)
    k.add(bm, "water")
    k.rock((0.1, -3.15, 0.85), (2.05, 1.05, 0.72), 3, 9000)
    k.rock((-2.6, -3.0, 0.75), (0.75, 0.62, 0.45), 8, 2500)
    k.rock((2.6, -3.0, 0.75), (0.75, 0.62, 0.45), 12, 2500)
    big_fish(k, Matrix.Translation((-0.25, -3.55, 1.80)) @ Matrix.Rotation(0.12, 4, "Z") @ Matrix.Scale(1.15, 4), 22000)
    triton(k, place((0.62, -2.75, 1.42), 2.35), 26000)
    P = place((0.62, -2.75, 1.42), 2.35)
    a, c = P @ V((-0.56, -0.47, 1.30)), P @ V((0.20, -0.18, 1.88))
    d = (a - c).normalized()
    tip = a + d * 1.05
    k.rod("bronzeD", c - d * 0.75, tip, 0.030, 12 if hi else 6)
    k.rod("bronzeD", tip, tip + d * 0.30, 0.065, 8, 0.006)
    for s in (-1, 1):
        putto(k, place((s * 2.6, -3.0, 1.08), 1.25, -s * 0.25), 9000, s)
        k.spout((s * 2.6 + s * 0.07 * -1, -3.36, 1.84), (-s * 0.5, -1.6, 0.9), w, 0.026)
    m = Matrix.Translation((-0.25, -3.55, 1.80)) @ Matrix.Rotation(0.12, 4, "Z") @ Matrix.Scale(1.15, 4) @ V((-1.35, 0, 0.05))
    k.spout(m, (-1.7, -0.9, 1.2), w, 0.050)
    k.spout(m + V((0, -0.05, 0)), (-1.1, -1.5, 0.9), w, 0.035)


# -------------------------------------------------------------------- figures standing in for protected art
# Own designs, not replicas: the originals of these three places are still under copyright.
def bull(k, M, tris):
    """Standing bull, head raised and turned a little."""
    s = Sculpt()
    s.ball((0, 0.05, 1.08), (0.37, 0.72, 0.40)).ball((0, -0.45, 1.20), (0.36, 0.40, 0.45)).ball((0, 0.55, 1.13), (0.34, 0.36, 0.38))
    s.limb([((0, -0.62, 1.30), 0.29), ((0.04, -0.90, 1.55), 0.20), ((0.09, -1.05, 1.66), 0.17)])
    s.limb([((0.09, -1.05, 1.68), 0.18), ((0.17, -1.30, 1.50), 0.115), ((0.20, -1.40, 1.42), 0.11)])
    s.limb([((0, -0.62, 1.12), 0.18), ((0.07, -0.95, 1.30), 0.07)])                         # dewlap
    for q in (-1, 1):
        x = 0.09 + q * 0.14
        s.limb([((x, -1.05, 1.78), 0.052), ((x + q * 0.20, -1.07, 1.84), 0.038), ((x + q * 0.27, -1.16, 2.02), 0.010)])   # horns
        s.limb([((x, -0.98, 1.70), 0.045), ((x + q * 0.20, -0.95, 1.66), 0.020)])          # ears
        s.ball((0.11 + q * 0.11, -1.21, 1.66), 0.030)                                       # eyes
        f = 0.10 * q
        s.limb([((q * 0.22, -0.48, 0.98), 0.17), ((q * 0.23, -0.55 - f, 0.55), 0.085), ((q * 0.23, -0.54 - f, 0.14), 0.066), ((q * 0.23, -0.58 - f, 0.04), 0.095)])
        s.limb([((q * 0.22, 0.60, 1.04), 0.21), ((q * 0.24, 0.78 + f, 0.62), 0.092), ((q * 0.24, 0.64 + f, 0.34), 0.070), ((q * 0.24, 0.68 + f, 0.04), 0.092)])
    s.limb([((0, 0.86, 1.36), 0.070), ((0.03, 1.02, 1.05), 0.042), ((0.08, 1.06, 0.55), 0.032)])
    s.ball((0.09, 1.06, 0.44), (0.075, 0.075, 0.14))
    k.sculpt(s, "bronze", tris, 0.022, M)


def stier(k):
    """Life-size bull on a low slab of rough stone."""
    k.box("stoneD", (1.55, 2.75, 0.34), (0, 0.0, 0.17), 0.07 if k.hi else 0)
    k.box("stoneL", (1.30, 2.45, 0.14), (0, 0.0, 0.41), 0.05 if k.hi else 0)
    bull(k, Matrix.Translation((0, 0.05, 0.48)), 30000)


def devil(k, M, tris):
    """Bent under a sack of sand, as the legend has him: horns, hooves, tail."""
    s = Sculpt()
    for q in (-1, 1):
        s.limb([((q * 0.11, 0.10, 0.92), 0.105), ((q * 0.17, -0.14 - 0.08 * q, 0.56), 0.070), ((q * 0.17, 0.10 - 0.08 * q, 0.26), 0.048), ((q * 0.18, -0.02 - 0.08 * q, 0.07), 0.045)])
        s.ball((q * 0.18, -0.06 - 0.08 * q, 0.05), (0.065, 0.095, 0.055))
    s.limb([((0, 0.08, 0.95), 0.155), ((0, -0.08, 1.22), 0.19), ((0, -0.20, 1.38), 0.14)])
    s.limb([((-0.19, -0.20, 1.36), 0.082), ((0.19, -0.20, 1.36), 0.082)])
    s.limb([((0, -0.24, 1.40), 0.062), ((0, -0.34, 1.50), 0.055)])
    for q in (-1, 1):                                                # both hands back over the shoulders, on the sack
        s.limb([((q * 0.20, -0.20, 1.36), 0.075), ((q * 0.38, -0.26, 1.28), 0.055), ((q * 0.22, -0.16, 1.56), 0.038)])
        hand(s, (q * 0.22, -0.14, 1.58), (-q * 0.3, 1, 0.2))
    head(s, (0, -0.40, 1.58), hair="none")
    for q in (-1, 1):
        s.limb([((q * 0.07, -0.40, 1.70), 0.036), ((q * 0.13, -0.38, 1.82), 0.024), ((q * 0.12, -0.31, 1.91), 0.006)])
        s.limb([((q * 0.09, -0.39, 1.60), 0.028), ((q * 0.19, -0.33, 1.68), 0.006)])                          # pointed ears
    s.limb([((0, -0.50, 1.49), 0.035), ((0, -0.55, 1.34), 0.008)])                                              # goat beard
    s.limb([((0, 0.20, 0.92), 0.040), ((0.14, 0.46, 0.66), 0.028), ((0.30, 0.50, 0.40), 0.022), ((0.48, 0.38, 0.52), 0.018)])
    s.limb([((0.48, 0.38, 0.52), 0.055), ((0.58, 0.30, 0.66), 0.006)])
    s.ball((0, 0.14, 1.52), (0.34, 0.30, 0.38), ("X", -0.45))
    s.ball((0, 0.24, 1.36), (0.29, 0.27, 0.27))
    s.limb([((0, -0.02, 1.80), 0.11), ((0, -0.07, 1.92), 0.055), ((0.03, -0.10, 2.02), 0.085)])                 # tied neck of the sack
    k.sculpt(s, "bronze", tris, 0.015, M)


def farmer_wife(k, M, tris):
    """Headscarf, a basket of worn-out shoes on one arm, one shoe held up for him to see."""
    s = Sculpt()
    s.robe((0, 0, 0), [(0.0, 0.31), (0.12, 0.30), (0.55, 0.23), (0.92, 0.15), (1.05, 0.135)], 11, 0.08, 0.90, seed=3)
    s.ball((0, 0, 1.22), (0.17, 0.125, 0.25))
    s.limb([((-0.15, 0, 1.42), 0.068), ((0.15, 0, 1.42), 0.068)])
    s.limb([((0, 0, 1.45), 0.050), ((0, 0, 1.56), 0.046)])
    arm(s, -1, (-0.30, -0.08, 1.14), (-0.22, -0.28, 1.08), r=0.055, x=0.17)
    arm(s, 1, (0.30, -0.18, 1.28), (0.28, -0.42, 1.46), r=0.055, x=0.17)
    head(s, (0, -0.02, 1.67), hair="none", r=0.108)
    s.ball((0, 0.015, 1.74), (0.135, 0.135, 0.095))
    s.limb([((0, 0.10, 1.70), 0.075), ((0, 0.17, 1.52), 0.035)])                                                # scarf
    s.robe((-0.24, -0.30, 0.84), [(0.0, 0.11), (0.17, 0.165)], 12, 0.02, 0.8)                                     # basket
    s.limb([((0.28, -0.45, 1.50), 0.030), ((0.27, -0.52, 1.46), 0.045), ((0.25, -0.62, 1.47), 0.036)])          # the shoe in her hand
    for i, (x, y) in enumerate(((-0.29, -0.28), (-0.19, -0.33), (-0.24, -0.24))):
        s.limb([((x, y, 1.02 + 0.02 * i), 0.034), ((x + 0.04, y - 0.09, 1.07 + 0.02 * i), 0.046)])
    k.sculpt(s, "bronze", tris, 0.013, M)
    for a, b in (((-0.39, -0.30, 1.01), (-0.33, -0.30, 1.19)), ((-0.33, -0.30, 1.19), (-0.15, -0.30, 1.19)), ((-0.15, -0.30, 1.19), (-0.09, -0.30, 1.01))):
        k.moved(M, lambda: k.rod("bronzeD", a, b, 0.013, 8))


def teufel(k):
    """The legend of the Lousberg: the devil with his sack meets the woman with the shoes."""
    k.turned("stoneD", [(1.75, 0.0), (1.70, 0.20), (1.55, 0.30), (0.0, 0.31)], n=9, flat=True)
    k.rock((-0.85, 0.35, 0.30), (0.45, 0.40, 0.14), 5, 1200)
    devil(k, place((-0.72, 0.0, 0.30), 1.95, math.radians(62)), 24000)
    farmer_wife(k, place((0.68, -0.05, 0.30), 1.72, math.radians(-62)), 20000)


def seahorse(k, M, tris):
    """About 0.9 m, snout towards -y, tail rolled up under the belly."""
    s = Sculpt()
    tail = [((0, 0.02, 0.36), 0.085)]
    for i in range(1, 13):                                           # spiral
        t = i / 12
        a = math.radians(95 + 420 * t)
        r = 0.17 * (1 - 0.72 * t)
        tail.append(((0, -0.035 + r * math.cos(a), 0.17 + r * math.sin(a) * 0.95), 0.070 * (1 - 0.78 * t)))
    s.limb(tail)
    s.limb([((0, 0.02, 0.36), 0.085), ((0, 0.0, 0.52), 0.125), ((0, -0.03, 0.66), 0.115), ((0, 0.03, 0.80), 0.072), ((0, 0.01, 0.90), 0.062)])
    s.ball((0, -0.02, 0.92), (0.072, 0.095, 0.078))
    s.limb([((0, -0.08, 0.91), 0.045), ((0, -0.24, 0.84), 0.026), ((0, -0.28, 0.825), 0.034)])
    for q in (-1, 1):
        s.ball((q * 0.060, -0.07, 0.945), 0.022)
        s.limb([((q * 0.06, 0.02, 0.88), 0.022), ((q * 0.15, 0.08, 0.92), 0.006)])
    for i, (y, z) in enumerate(((0.02, 1.00), (0.09, 0.92), (0.11, 0.81), (0.115, 0.70))):          # crest
        s.limb([((0, y - 0.04, z - 0.03), 0.030), ((0, y + 0.04, z + 0.03), 0.008)])
    for i in range(4):                                               # back fin
        s.limb([((0, 0.08, 0.60 - 0.045 * i), 0.028), ((0, 0.23 - 0.02 * i, 0.64 - 0.075 * i), 0.010)])
    for i in range(5):                                               # rings of the belly
        s.ball((0, -0.09 + 0.008 * i, 0.68 - 0.07 * i), (0.075, 0.035, 0.024))
    k.sculpt(s, "bronze", tris, 0.010, M)


def seepferdchen(k):
    """Round basin of dark stone, 3.3 m across; four seahorses around a column that carries a shell bowl."""
    w = k.basin("stoneD", "stoneD", 1.50, 0.78, 0.24, water=0.10)
    k.turned("stoneD", [(0.52, 0.10), (0.46, 0.62), (0.34, 0.78), (0.20, 0.90), (0.17, 1.55), (0.22, 1.72), (0.16, 1.80)], n=8, flat=True)
    k.turned("bronzeD", [(0.15, 1.78), (0.20, 1.84), (0.52, 1.95), (0.60, 2.06), (0.57, 2.08), (0.46, 2.00), (0.10, 1.96), (0.09, 2.16), (0.13, 2.22), (0.0, 2.23)], n=16, flat=True)
    k.turned("water", [(0.50, 2.03), (0.10, 2.03)])
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        c, s = math.cos(a), math.sin(a)
        seahorse(k, Matrix.Translation((0.36 * c, 0.36 * s, 0.76)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"), 9000)
        k.spout((0.64 * c, 0.64 * s, 1.585), (1.35 * c, 1.35 * s, 0.55), w, 0.018)
    k.spout((0, 0, 2.22), (0, 0, 2.0), 2.03, 0.022)


BUILD = {f.__name__: f for f in (stier, teufel, seepferdchen, karlsbrunnen, tritonenbrunnen)}
os.makedirs(OUT, exist_ok=True)
for name in ARGS[1:] or BUILD:
    for hi in (False, True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        k = Fountain(hi)
        BUILD[name](k)
        k.done(os.path.join(OUT, f"{name}{'-max' if hi else ''}.glb"))

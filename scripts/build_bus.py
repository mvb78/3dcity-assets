"""Self-built city buses (12 m solo, 18 m articulated), each in two levels of detail.

    blender -b --factory-startup -P scripts/build_bus.py -- [outdir]

Writes solo-bus.glb, articulated-bus.glb (slim) and *-max.glb (fine).
Axes: x = length, front +x; z = up; doors on the kerb side, -y. Metres.

The body is one lofted shell. Windows, doors, lamps and the livery are faces of that shell, so
nothing is stuck on and nothing can z-fight. A viewer can read the node
name up to the first "-" as the role of the part:
    paint  main colour            band   second colour          glass  windows and doors
    lit    lamps                  matte  rubber, plastic, roof  trim   gloss parts, own colour
    wheel  one wheel per axle and side: wheel-<part>-a<axle><l|r>
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import COL, Kit  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = ARGS[0] if ARGS else os.path.join(HERE, "../models/buses")

W = 1.275                      # half width
SILL, HEAD = 1.06, 2.42        # window band
DOOR0 = 0.36
R = 0.42                       # corner radius in plan
AXLE_R, ARCH_R = 0.48, 0.57
# height, inset of the sides, offset of the front, offset of the rear
LEVELS = [
    (0.30, 0.050, -0.09, 0.07), (DOOR0, 0.010, -0.03, 0.02), (0.60, 0.0, 0.0, 0.0), (0.84, 0.0, 0.0, 0.0),
    (SILL, 0.0, -0.015, 0.0), (HEAD, 0.0, -0.17, 0.05), (2.56, 0.008, -0.20, 0.06), (2.72, 0.045, -0.25, 0.09),
    (2.84, 0.120, -0.34, 0.15), (2.92, 0.240, -0.50, 0.26), (2.96, 0.420, -0.75, 0.45),
]

COL.update({  # linear base colour, roughness, metallic
    "paint": ((0.50, 0.030, 0.038), 0.3, 0.0), "band": ((0.86, 0.86, 0.84), 0.3, 0.0),
    "glass": ((0.030, 0.042, 0.050), 0.06, 0.4), "screen": ((0.022, 0.031, 0.037), 0.06, 0.4), "roof": ((0.62, 0.63, 0.63), 0.6, 0.0),
    "black": ((0.018, 0.018, 0.021), 0.6, 0.0), "gloss": ((0.012, 0.013, 0.015), 0.2, 0.0),
    "tyre": ((0.022, 0.022, 0.024), 0.9, 0.0), "rim": ((0.42, 0.43, 0.45), 0.4, 0.6),
    "hub": ((0.16, 0.165, 0.17), 0.5, 0.6), "grey": ((0.33, 0.34, 0.35), 0.6, 0.0),
    "bellows": ((0.055, 0.057, 0.062), 0.9, 0.0), "white": ((0.80, 0.80, 0.78), 0.4, 0.0),
    "lamp": ((0.95, 0.93, 0.86), 0.2, 0.0), "red": ((0.62, 0.012, 0.010), 0.3, 0.0),
    "amber": ((0.80, 0.25, 0.01), 0.3, 0.0), "rail": ((0.80, 0.30, 0.01), 0.35, 0.0), "chrome": ((0.55, 0.56, 0.58), 0.2, 0.9),
})
ROLE = {"paint": "paint", "band": "band", "glass": "glass", "screen": "trim", "gloss": "trim", "chrome": "trim", "rail": "trim", "white": "trim",
        "lamp": "lit", "red": "lit", "amber": "lit"}


class Bus(Kit):
    role = ROLE

    # ---------------------------------------------------------------- body shell
    def shell(self, x0, x1, stations, front, rear, doors, axles, livery, no_window=()):
        """stations: x of every vertical edge on the flanks. doors: (x0, x1) on the kerb side."""
        xs = set(stations) | {d for a, b in doors for d in (a, (a + b) / 2, b)}
        levels = [(z, i, f if front else 0, r if rear else 0) for z, i, f, r in LEVELS]

        def classify(mid, name, k, cnt, za, zb):
            if name == "T":
                return "roof"
            if name == "U" or za < DOOR0 - 1e-3:
                return "black"
            win = za >= SILL - 1e-3 and zb <= HEAD + 1e-3
            flat = name in "RL" and k < cnt - 1
            door = next((d for d in doors if name == "R" and flat and d[0] < mid.x < d[1]), None)
            if door and za >= DOOR0 - 1e-3 and zb <= HEAD + 1e-3:
                return "glass", ("door", door, mid.x > sum(door) / 2)
            if win and flat and not any(a < mid.x < b for a, b in no_window):
                return "glass", ("win", name, k)
            if win and front and name in ("F", "FR", "FL") and not (name == "FL" and k == cnt - 1):
                return "screen", ("screen",)
            if front and name in ("F", "FR", "FL") and zb <= 2.73 and za >= HEAD - 1e-3 and abs(mid.y) < 0.95:
                return "gloss", ("display",)
            if win and rear and name in ("B", "BL", "BR") and abs(mid.y) < 0.88 and mid.x < x0 + 0.4:
                return "glass", ("rearwin",)
            if front and abs(za - 0.60) < 1e-3 and mid.x > x1 - 0.32 and abs(mid.y) > 0.56:
                return "gloss", ("head", mid.y > 0)
            return "gloss" if win else "roof" if za >= 2.80 else "paint"

        ob = self.hull(
            W, levels, xs, x0, x1, R if rear else 0.05, R if front else 0.05, classify,
            {"door": (0.045, -0.020), "win": (0.022, -0.008), "screen": (0.035, -0.010), "display": (0.02, -0.006),
             "rearwin": (0.04, -0.012), "head": (0.02, -0.012)},
            ["paint", "band", "glass", "roof", "black", "gloss", "screen"], crown1=0.05 if front else 0,
            cuts=[(co, no, ("paint", "band")) for co, no in livery],
            after=lambda m, c: m if m not in ("paint", "band") else "band" if self.is_band(c) else "paint")
        for ax in axles:
            for s in (-1, 1):
                self.cut_arch(ob, ax, s * (W - 0.21), AXLE_R + 0.01, ARCH_R, 0.62)
                if self.hi:
                    self.arch_lip(ax, s)

    def arch_lip(self, ax, s):
        bm = bmesh.new()
        n = 40
        a0 = math.asin((0.32 - AXLE_R) / ARCH_R)
        prev = None
        for i in range(n + 1):
            a = a0 + (math.pi - 2 * a0) * i / n
            c, sn = math.cos(a), math.sin(a)
            ring = [bm.verts.new((ax + c * r, s * (W + o), AXLE_R + 0.01 + sn * r))
                    for r, o in ((ARCH_R, -0.05), (ARCH_R - 0.002, 0.010), (ARCH_R + 0.012, 0.016), (ARCH_R + 0.035, 0.012), (ARCH_R + 0.042, -0.004))]
            if prev:
                for k in range(4):
                    bm.faces.new([prev[k], ring[k], ring[k + 1], prev[k + 1]])
            prev = ring
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        f = min(bm.faces, key=lambda q: -abs(q.calc_center_median().y))
        if f.normal.y * s < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        self.add(bm, "black", "lip")

    # ---------------------------------------------------------------- parts
    def wheel(self, ax, ai, s):
        hi, sd = self.hi, "l" if s > 0 else "r"
        loc = (ax, s * (W - 0.19), AXLE_R)
        n = 48 if hi else 20
        tag = f"@a{ai}{sd}"
        tyre = [(0.29, -0.13), (0.43, -0.15), (0.47, -0.13), (0.48, -0.10), (0.48, 0.10), (0.47, 0.13), (0.43, 0.15), (0.31, 0.135), (0.29, 0.10)]
        if hi:
            g = []
            for o in (-0.05, 0.0, 0.05):
                g += [(0.48, o - 0.008), (0.466, o - 0.005), (0.466, o + 0.005), (0.48, o + 0.008)]
            tyre = tyre[:4] + g + tyre[4:]
        self.lathe("tyre", tyre, loc, s, n, tag)
        self.lathe("rim", [(0.30, 0.10), (0.31, 0.125), (0.295, 0.13), (0.275, 0.10), (0.262, 0.04), (0.235, 0.025), (0.15, 0.05), (0.14, 0.05)]
                   if hi else [(0.31, 0.12), (0.27, 0.10), (0.24, 0.03), (0.14, 0.05)], loc, s, n, tag)
        self.lathe("hub", [(0.145, 0.045), (0.14, 0.085), (0.11, 0.10), (0.06, 0.105), (0.055, 0.135), (0.0, 0.14)] if hi
                   else [(0.145, 0.045), (0.11, 0.11), (0.0, 0.12)], loc, s, 32 if hi else 12, tag)
        self.lathe("tyre", [(0.0, -0.05), (0.30, -0.05)], loc, -s, n, tag)
        if hi:
            for k in range(10):
                a = 2 * math.pi * (k + 0.5) / 10
                self.lathe("chrome", [(0.016, 0.03), (0.016, 0.062), (0.010, 0.07), (0, 0.07)],
                           (loc[0] + 0.19 * math.cos(a), loc[1], loc[2] + 0.19 * math.sin(a)), s, 6, tag)
                # hand holes between the bolts and the rim edge
                self.lathe("tyre", [(0.020, 0.0315), (0, 0.0315)],
                           (loc[0] + 0.232 * math.cos(a + 0.314), loc[1], loc[2] + 0.232 * math.sin(a + 0.314)), s, 10, tag)

    def front(self, x1):
        hi = self.hi
        for s in (-1, 1):
            for k, (y, r) in enumerate(((0.66, 0.062), (0.80, 0.062)) if hi else ((0.70, 0.085),)):
                bm = bmesh.new()
                bmesh.ops.create_cone(bm, cap_ends=True, segments=24 if hi else 10, radius1=r, radius2=r * 0.86, depth=0.03)
                bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
                bmesh.ops.translate(bm, vec=(x1 + 0.018 - (0.014 if k else 0) - (y - 0.6) * 0.08, s * y, 0.72), verts=bm.verts)
                self.add(bm, "lamp")
            self.box("amber", (0.03, 0.11, 0.05), (x1 - 0.065, s * 0.99, 0.72), 0.008, ("Z", s * 0.35))
            if hi:
                self.box("lamp", (0.012, 0.30, 0.014), (x1 + 0.004, s * 0.71, 0.63), 0.004, ("Z", s * 0.06))
                self.box("lamp", (0.02, 0.16, 0.06), (x1 + 0.0, s * 0.72, 0.46), 0.01, ("Z", s * 0.06))
            # mirror: arm from the roof corner, housing in front of the pillar
            self.box("black", (0.42, 0.045, 0.045), (x1 - 0.12, s * 1.19, 2.60), 0.015, ("Z", s * 0.42))
            self.box("black", (0.05, 0.05, 0.14), (x1 + 0.07, s * 1.29, 2.54), 0.012)
            self.box("black", (0.11, 0.21, 0.44), (x1 + 0.07, s * 1.31, 2.27), 0.035)
            self.box("chrome", (0.012, 0.165, 0.37), (x1 + 0.012, s * 1.31, 2.27), 0.004)
        self.box("black", (0.10, 1.70, 0.13), (x1 - 0.015, 0, 0.45), 0.03)
        self.box("white", (0.02, 0.52, 0.11), (x1 + 0.045, 0, 0.46), 0.004)
        if hi:
            for k in range(3):
                self.box("black", (0.03, 1.0, 0.018), (x1 + 0.030, 0, 0.66 + 0.055 * k), 0.006)
            for y, a in ((-0.42, 0.95), (0.42, 0.95)):
                self.box("black", (0.02, 0.022, 0.78), (x1 + 0.005, y * 0.75, 1.32), 0.006, ("X", a))
                self.box("black", (0.04, 0.05, 0.05), (x1 + 0.012, y * 1.45, 1.09), 0.012)

    def rear(self, x0):
        hi = self.hi
        for s in (-1, 1):
            for z, h, m in ((1.42, 0.20, "red"), (1.20, 0.18, "red"), (1.00, 0.16, "amber"), (0.84, 0.11, "lamp")):
                self.box(m, (0.035, 0.13, h - 0.02), (x0 + 0.035, s * 1.0, z), 0.012, ("Z", -s * 0.35))
        self.box("black", (0.03, 1.42, 0.62), (x0 + 0.005, 0, 0.98), 0.012)
        for k in range(9 if hi else 4):
            step = 0.56 / (9 if hi else 4)
            self.box("grey" if hi else "gloss", (0.03, 1.34, step * 0.42), (x0 - 0.012, 0, 0.73 + step * (k + 0.5) - 0.02), 0, ("Y", 0.5))
        self.box("black", (0.13, 1.76, 0.17), (x0 + 0.02, 0, 0.48), 0.03)
        self.box("white", (0.02, 0.52, 0.11), (x0 - 0.045, 0, 0.49), 0.004)
        self.box("red", (0.02, 0.36, 0.035), (x0 + 0.064, 0, 2.62), 0.006)

    def pod(self, x, L, w=1.62, h=0.24, fans=2, mat="grey"):
        self.box(mat, (L, w, h), (x, 0, 2.95 + h / 2 - 0.02), 0.07)
        if self.hi:
            for k in range(fans):
                cx = x + (k - (fans - 1) / 2) * L / fans * 0.85
                for y in (-0.38, 0.38):
                    bm = bmesh.new()
                    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.27, radius2=0.25, depth=0.05)
                    bmesh.ops.translate(bm, vec=(cx, y, 2.95 + h), verts=bm.verts)
                    self.add(bm, "black")
                    for a in range(3):
                        self.box("grey", (0.50, 0.018, 0.014), (cx, y, 2.95 + h + 0.03), 0, ("Z", a * math.pi / 3))

    def doors(self, ds):
        for a, b in ds:
            c = (a + b) / 2
            self.box("black", (0.035, 0.03, HEAD - DOOR0 - 0.02), (c, -W, (HEAD + DOOR0) / 2), 0.008)
            if self.hi:
                for s in (-1, 1):
                    self.box("rail", (0.022, 0.022, 1.0), (c + s * 0.09, -W + 0.014, 1.35), 0.008)
                self.box("rail", (b - a - 0.1, 0.02, 0.02), (c, -W - 0.002, DOOR0 + 0.01), 0.004)

    def flanks(self, x0, x1, axles, doors, panes):
        panes = sorted(panes)
        def free(x, s, pad=0.12):
            return not any(abs(x - a) < ARCH_R + 0.1 for a in axles) and not (s < 0 and any(a - pad < x < b + pad for a, b in doors))
        n = max(2, round((x1 - x0) / 2.6))
        for s in (-1, 1):
            for k in range(n):
                x = x0 + 0.7 + (x1 - x0 - 1.4) * k / (n - 1)
                if free(x, s):
                    self.box("amber", (0.11, 0.02, 0.045), (x, s * (W + 0.004), 0.52), 0.006)
            if self.hi:
                for a, b in zip(panes, panes[1:]):       # tilting vents in the wide panes
                    c = (a + b) / 2
                    if b - a > 1.4 and not (s < 0 and any(d0 < c < d1 for d0, d1 in doors)):
                        self.box("black", (b - a - 0.07, 0.012, 0.018), (c, s * (W - 0.004), 2.10), 0.003)
                x = x0 + 0.55
                while x < x1 - 0.5:                      # skirt panels
                    if free(x, s, 0.05):
                        self.box("black", (0.007, 0.004, 0.52), (x, s * (W + 0.0005), 0.64))
                    x += 0.92



def slash(x, z, slope):
    """Plane through (x, z) that rises towards the rear with the given slope; normal points up and forward."""
    return Vector((x, 0, z)), Vector((slope, 0, 1)).normalized()


def solo(hi):
    b = Bus(hi)
    H = 6.0
    b.is_band = lambda c: (c.x + 2.2) * 1.15 + (c.z - 1.06) > 0 and c.z > 0.84 and c.x < H - 0.6 or \
        (c.z > 2.42 and (c.x + 2.2) * 1.15 + (c.z - 1.06) > 0)
    doors, axles = [(4.18, 5.33), (-0.15, 1.15)], [3.3, -2.6]
    st = [5.33, 4.18, 2.60, 1.15, -0.15, -1.75, -3.35, -4.65, -5.55]
    b.shell(-H, H, st, True, True, doors, axles, [slash(-2.2, 1.06, 1.15)])
    b.front(H)
    b.rear(-H)
    b.doors(doors)
    b.flanks(-H, H, axles, doors, st)
    b.pod(1.2, 2.9)
    b.pod(-3.7, 2.3, 1.5, 0.18, 0, "roof")
    for x in (3.9, -1.5):
        b.box("grey", (0.75, 0.6, 0.07), (x, 0, 2.985), 0.025)
    for ai, x in enumerate(axles):
        for s in (-1, 1):
            b.wheel(x, ai, s)
    return b


def artic(hi):
    b = Bus(hi)
    H = 9.05
    b.is_band = lambda c: (c.x + 5.4) * 1.15 + (c.z - 1.06) > 0 and c.z > 0.84 and c.x < H - 0.6 or \
        (c.z > 2.42 and (c.x + 5.4) * 1.15 + (c.z - 1.06) > 0)
    d1, d2 = [(7.23, 8.38), (2.55, 3.85)], [(-4.75, -3.45)]
    a1, a2 = [6.35, 0.45], [-5.85]
    cut = [slash(-5.4, 1.06, 1.15)]
    s1, s2 = [8.38, 7.23, 5.60, 3.85, 2.55, 1.10, -0.40, -1.05], [-2.45, -3.45, -4.75, -6.45, -7.70, -8.60]
    b.shell(-1.15, H, s1, True, False, d1, a1, cut)
    b.shell(-H, -2.35, s2, False, True, d2, a2, cut)
    folds = 13 if hi else 6
    for k in range(folds):
        x = -2.35 + 1.20 * (k + 0.5) / folds
        w = 1.20 / folds
        b.box("bellows", (w * 0.66, 2 * W - 0.05, 2.46), (x, 0, 1.63), 0.03 if hi else 0.0, seg=2)
    b.box("black", (1.3, 2 * W - 0.16, 2.36), (-1.75, 0, 1.63))
    b.front(H)
    b.rear(-H)
    b.doors(d1 + d2)
    b.flanks(-1.15, H, a1, d1, s1)
    b.flanks(-H, -2.35, a2, d2, s2)
    b.pod(4.3, 2.9)
    b.pod(-5.9, 2.7)
    for x in (7.0, 1.2, -3.6):
        b.box("grey", (0.75, 0.6, 0.07), (x, 0, 2.985), 0.025)
    for ai, x in enumerate(a1 + a2):
        for s in (-1, 1):
            b.wheel(x, ai, s)
    return b


for fname, make in (("solo-bus", solo), ("articulated-bus", artic)):
    for hi in (False, True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        make(hi).finish(os.path.join(OUT, f"{fname}{'-max' if hi else ''}.glb"))

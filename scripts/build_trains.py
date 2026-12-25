"""Self-built trains and trams (generic silhouettes, no brands, no logos).

    blender -b --factory-startup -P scripts/build_trains.py -- [outdir] [name ...]

Writes <name>.glb (slim, lite and normal tier) and <name>-max.glb (gfx=max): electric
multiple unit (cab car, middle car), double-deck unit (cab car, middle car), freight locomotive, container wagon, tank wagon, tram (cab section,
middle section). The materials paint/front/stripe (trains) and lower/upper (trams) take the
colours of the city; the container is its own node, so every wagon can carry another colour.
z = 0 is the top of the rail.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import COL, Kit  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = ARGS[0] if ARGS else os.path.join(HERE, "../models/trains")

COL.update({
    "paint": ((0.68, 0.69, 0.70), 0.3, 0.0), "front": ((0.57, 0.02, 0.03), 0.3, 0.0), "stripe": ((0.57, 0.02, 0.03), 0.3, 0.0),
    "lower": ((0.57, 0.02, 0.03), 0.3, 0.0), "upper": ((0.84, 0.84, 0.80), 0.3, 0.0),
    "glass": ((0.030, 0.042, 0.050), 0.06, 0.4), "screen": ((0.022, 0.031, 0.037), 0.06, 0.4), "gloss": ((0.014, 0.015, 0.018), 0.2, 0.0),
    "roof": ((0.36, 0.37, 0.38), 0.6, 0.0), "dark": ((0.030, 0.030, 0.034), 0.7, 0.0), "under": ((0.075, 0.075, 0.08), 0.75, 0.0),
    "bellows": ((0.05, 0.05, 0.055), 0.9, 0.0), "steel": ((0.40, 0.41, 0.43), 0.4, 0.7), "copper": ((0.42, 0.20, 0.10), 0.5, 0.6),
    "light": ((0.95, 0.93, 0.86), 0.2, 0.0), "tail": ((0.62, 0.012, 0.010), 0.3, 0.0), "disp": ((0.80, 0.30, 0.02), 0.3, 0.0),
    "box": ((0.80, 0.80, 0.80), 0.45, 0.0), "yellow": ((0.80, 0.50, 0.02), 0.5, 0.0),
})
NAMES = ["paint", "front", "stripe", "lower", "upper", "glass", "screen", "gloss", "roof", "dark"]
INSET = {"win": (0.022, -0.008), "door": (0.045, -0.018), "leaf": (0.016, -0.014), "screen": (0.045, -0.010), "head": (0.02, -0.012),
         "disp": (0.02, -0.006), "grille": (0.03, -0.03)}


def bays(a, b, n, gap=0.10):
    """n equal panes between a and b, `gap` apart."""
    w = (b - a - gap * (n - 1)) / n
    return [(a + i * (w + gap), a + i * (w + gap) + w) for i in range(n)]


class Rail(Kit):
    role = {"box": "container", "light": "lit", "tail": "lit", "disp": "lit", "glass": "glass"}

    def probe(self, ob):
        me = ob.data
        bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])

        def hit(o, d):
            h = bvh.ray_cast(Vector(o), Vector(d))
            return h[0] or Vector(o)
        return hit

    # ---------------------------------------------------------------- running gear
    def bogie(self, x, R=0.46, base=2.5, w=1.0, top=0.95):
        hi = self.hi
        for s in (-1, 1):
            y = s * w
            self.box("under", (base + 0.9, 0.13, 0.20), (x, y, R + 0.12), 0.03 if hi else 0)
            self.box("under", (0.95, 0.15, 0.16), (x, y, R - 0.04), 0.03 if hi else 0)
            for dx in (-base / 2, base / 2):
                n = 32 if hi else 12
                prof = [(R - 0.10, 0.0), (R, 0.0), (R, 0.10), (R - 0.05, 0.125), (R - 0.07, 0.105), (R - 0.20, 0.075), (0.13, 0.095), (0.11, 0.13), (0, 0.13)] if hi \
                    else [(R, 0.0), (R, 0.11), (R - 0.09, 0.10), (0, 0.10)]
                self.lathe("steel", prof, (x + dx, s * 0.72, R), s, n)
                self.box("dark", (0.30, 0.20, 0.27), (x + dx, y + s * 0.03, R), 0.04 if hi else 0)
                if hi:
                    self.cyl("steel", 0.075, 0.04, (x + dx, y + s * 0.14, R), "Y", 16)
                    for q in (-0.21, 0.21):                          # primary springs
                        for k in range(4):
                            self.cyl("under" if k % 2 else "steel", 0.062, 0.035, (x + dx + q, y, R + 0.22 + 0.035 * k), "Z", 12)
                    self.rod("steel", (x + dx + (0.35 if dx < 0 else -0.35), y + s * 0.09, R - 0.05), (x + dx + (0.45 if dx < 0 else -0.45), y + s * 0.09, R + 0.42), 0.032, 10)
            if hi:
                for q in (-0.2, 0.2):                                # air springs, yaw damper
                    self.cyl("dark", 0.17, top - R - 0.20, (x + q, y - s * 0.04, (top + R + 0.22) / 2), "Z", 18)
                self.rod("yellow", (x - 0.75, y + s * 0.12, R + 0.30), (x + 0.1, y + s * 0.12, R + 0.30), 0.035, 10)
            else:
                self.box("dark", (0.6, 0.2, top - R - 0.2), (x, y - s * 0.04, (top + R + 0.2) / 2))
        self.box("dark", (base * 0.8, 1.7, 0.24), (x, 0, R + 0.16))

    def panto(self, x, z0, top, d=1, up=True):
        """Single-arm pantograph; d = direction of the knee."""
        hi = self.hi
        r = 0.035
        for s in (-1, 1):
            self.box("steel", (1.5, 0.07, 0.07), (x, s * 0.48, z0 + 0.20), 0.015 if hi else 0)
            for q in (-0.62, 0.62):
                self.cyl("copper", 0.075, 0.22, (x + q, s * 0.48, z0 + 0.09), "Z", 12 if hi else 6)
        for q in (-0.6, 0.6):
            self.box("steel", (0.07, 0.96, 0.06), (x + q, 0, z0 + 0.20))
        h = top - z0 if up else 0.42
        knee = (x + d * 0.95, 0, z0 + 0.22 + (h - 0.22) * 0.46)
        head = (x - d * 0.25, 0, z0 + h - 0.07)
        self.rod("steel", (x - d * 0.55, 0, z0 + 0.24), knee, 0.055)
        self.rod("steel", knee, head, 0.04)
        if hi:
            self.rod("steel", (x - d * 0.35, 0.10, z0 + 0.20), (knee[0] + d * 0.10, 0.10, knee[2] - 0.05), 0.018, 8)
            self.rod("steel", (knee[0], -0.09, knee[2]), (head[0], -0.09, head[2] - 0.05), 0.015, 8)
            self.cyl("steel", 0.07, 0.26, knee, "Y", 14)
        for q in (-0.17, 0.17):
            zc = head[2] + 0.05
            self.box("dark", (0.05, 1.05, 0.035), (head[0] + q, 0, zc), 0.008 if hi else 0)
            for s in (-1, 1):
                self.rod("steel", (head[0] + q, s * 0.52, zc), (head[0] + q, s * 0.80, zc - 0.17), 0.018 if hi else r, 6)
        self.rod("steel", (head[0] - 0.17, 0, head[2]), (head[0] + 0.17, 0, head[2]), 0.03)

    def unit(self, x, z, lx, ly, h, fans=0, mat="roof"):
        """Box on the roof: air conditioning, converter, brake resistor."""
        hi = self.hi
        self.box(mat, (lx, ly, h), (x, 0, z + h / 2), 0.05 if hi else 0.03)
        if not hi:
            return
        for k in range(fans):
            fx = x + (k - (fans - 1) / 2) * min(0.95, lx / fans)
            self.cyl("dark", 0.31, 0.02, (fx, 0, z + h + 0.004), "Z", 28)
            self.cyl("steel", 0.09, 0.03, (fx, 0, z + h + 0.012), "Z", 16)
            for q in range(3):
                a = q * math.pi / 3
                self.rod("steel", (fx - 0.31 * math.cos(a), -0.31 * math.sin(a), z + h + 0.016), (fx + 0.31 * math.cos(a), 0.31 * math.sin(a), z + h + 0.016), 0.010, 6)
        n = max(2, int(lx / 0.16))
        for s in (-1, 1):
            for k in range(n):
                self.box("dark", (0.07, 0.012, h * 0.45), (x - lx / 2 + lx * (k + 0.5) / n, s * (ly / 2 + 0.002), z + h * 0.48))

    def gangway(self, x, d, w, z0, z1, reach):
        n = 5 if self.hi else 2
        for k in range(n):
            self.box("bellows", (reach / n * 0.62, 2 * w, z1 - z0), (x + d * reach * (k + 0.5) / n, 0, (z0 + z1) / 2), 0.025 if self.hi else 0, seg=2)
        self.box("dark", (reach, 2 * w - 0.12, z1 - z0 - 0.12), (x + d * reach / 2, 0, (z0 + z1) / 2))

    def lamps(self, hit, x, z, ys, r, d=1, mat="light"):
        for y in ys:
            for s in (-1, 1):
                p = hit((x + d * 3, s * y, z), (-d, 0, 0))
                self.cyl("gloss", r * 1.28, 0.03, (p.x + d * 0.004, p.y, z), "X", 24 if self.hi else 10)
                self.cyl(mat, r, 0.03, (p.x + d * 0.012, p.y, z), "X", 24 if self.hi else 10)

    def leaves(self, hit, doors, z0, z1, w):
        """Push buttons and grab rails beside the doors, warning strip at the step."""
        if not self.hi:
            return
        for a, b in doors:
            m = (a + b) / 2
            for s in (-1, 1):
                self.box("steel", (b - a - 0.04, 0.07, 0.03), (m, s * (w + 0.01), z0 + 0.005), 0.006)
                for q in (-0.10, 0.10):
                    p = hit((m + q, s * 4, z0 + 1.05), (0, -s, 0))
                    self.cyl("light", 0.032, 0.02, (m + q, p.y, z0 + 1.05), "Y", 14)

    # ---------------------------------------------------------------- bodies
    def coach(self, x0, x1, levels, w, doors, panes, z, cols, nose=None, tail=None, r=0.55, crown=0.25, band=None, cuts=(), after=None, extra=None, edges=()):
        """Body shell. z = (door sill, window sill, window head); cols = (lower, upper, door)."""
        zd, zs, zh = z
        lo, up, leaf = cols
        ext = [(min(p[0] for p in panes), max(p[1] for p in panes))] if panes else []
        xs = {d for a, b in doors for d in (a, (a + b) / 2, b)} | {d for p in panes for d in p} | set(edges)

        def classify(m, name, k, cnt, za, zb):
            if name == "T":
                return "roof"
            if name == "U" or zb <= zd + 1e-3:
                return "dark"
            if extra:
                got = extra(m, name, k, cnt, za, zb)
                if got:
                    return got
            flat = name in "RL" and k < cnt - 1
            win = za >= zs - 1e-3 and zb <= zh + 1e-3
            door = next((d for d in doors if flat and d[0] < m.x < d[1]), None)
            if door and zb <= zh + 1e-3:
                half = m.x > (door[0] + door[1]) / 2
                return ("glass", ("door", name, door, half)) if win else (leaf, ("leaf", name, door, half))
            if win and flat:
                for i, (a, b) in enumerate(panes):
                    if a < m.x < b:
                        return "glass", ("win", name, i)
                if ext and ext[0][0] < m.x < ext[0][1]:
                    return "gloss"
            if za >= levels[-4][0] - 1e-3:
                return "roof"
            if band and za >= band[0] - 1e-3 and zb <= band[1] + 1e-3:
                return "stripe"
            return up if za >= zs - 1e-3 else lo

        return self.hull(w, levels, xs, x0, x1, r if tail else 0.06, r if nose else 0.06, classify, INSET, NAMES,
                         crown0=crown if tail else 0, crown1=crown if nose else 0, cuts=cuts, after=after, rim="gloss")


# -------------------------------------------------------------------- multiple unit
EMU_Z = (1.00, 1.80, 2.74)


def emu(k, cab):
    hi, H, w = k.hi, 13.2, 1.44
    off = [-0.30, -0.08, 0.0, -0.04, -0.26, -1.02, -1.30, -1.72, -2.25, -2.85] if cab else [0] * 10
    lv = list(zip([0.90, 1.00, 1.25, 1.45, 1.80, 2.74, 3.04, 3.45, 3.74, 3.90], [0.10, 0, 0, 0, 0, 0.02, 0.05, 0.17, 0.42, 0.75], off, [0] * 10))
    doors = [(-7.9, -6.6), (3.3, 4.6)] if cab else [(-7.9, -6.6), (6.6, 7.9)]
    if cab:
        panes = bays(-12.7, -8.15, 3) + bays(-6.35, 3.05, 6) + bays(4.85, 9.0, 3)
    else:
        panes = bays(-12.7, -8.15, 3) + bays(-6.35, 6.35, 8) + bays(8.15, 12.7, 3)
    cabwin = (10.35, 11.05)

    def extra(m, name, i, cnt, za, zb):
        front = name in ("F", "FR", "FL") and not (name == "FL" and i == cnt - 1)
        if not cab:
            return None
        if abs(za - 1.80) < 1e-3:
            if front or (name == "R" and i == cnt - 1):
                return ("screen", ("screen",)) if front else "front"
            if cabwin[0] < m.x < cabwin[1]:
                return "glass", ("win", name, "cab")
        if name in ("F",) and abs(za - 2.74) < 1e-3:
            return "gloss", ("disp",)
        if front and za >= 1.0 - 1e-3 and zb <= 1.45 + 1e-3 and abs(m.y) > 0.62:
            return "gloss", ("head", m.y > 0)
        return None

    # the colour of the front sweeps back along the flank
    a = math.radians(24)
    sw = (Vector((9.55, 0, 1.0)), Vector((math.cos(a), 0, math.sin(a))))
    beyond = lambda c: (c - sw[0]).dot(sw[1]) > 0
    ob = k.coach(-H, H, lv, w, doors, panes, EMU_Z, ("paint", "paint", "front"), nose=cab, band=(1.25, 1.45), edges=cabwin if cab else (),
                 cuts=[(sw[0], sw[1], ("paint", "stripe"))] if cab else (),
                 after=lambda m, c: "front" if cab and m in ("paint", "stripe") and beyond(c) else m, extra=extra)
    hit = k.probe(ob)
    for x in (-9.0, 9.0):
        k.bogie(x, w=1.02)
    # underfloor containers between the bogies
    x = -6.6
    for i, lx in enumerate((2.6, 1.5, 3.1, 1.9, 2.4)):
        for s in (-1, 1) if hi else (0,):
            k.box("under" if i % 2 else "dark", (lx - 0.12, 1.25 if hi else 2.6, 0.52), (x + lx / 2, s * 0.70, 0.66), 0.04 if hi else 0)
            if hi:
                for q in range(int(lx / 0.22)):
                    k.box("dark", (0.10, 0.014, 0.30), (x + 0.22 + q * 0.22, s * 1.328, 0.66))
        x += lx + 0.28
    for x, lx, f in ((-8.6, 3.0, 2), (0.6, 3.4, 3), (5.9, 2.2, 2)) if cab else ((-8.4, 3.0, 2), (-1.5, 2.6, 2), (3.0, 3.4, 3), (8.8, 2.4, 2)):
        k.unit(x, 3.86, lx, 1.75, 0.26, f)
    if hi:
        for s in (-1, 1):                                             # cable duct, rain gutter
            k.box("roof", (19.0 if cab else 25.6, 0.07, 0.05), (-3.5 if cab else 0, s * 1.02, 3.80), 0.01)
            k.box("steel", (21.8 if cab else 26.2, 0.020, 0.022), (-2.2 if cab else 0, s * 1.388, 3.06))
    k.leaves(hit, doors, 1.0, 2.74, w)
    k.gangway(-H, -1, 1.12, 1.0, 3.5, 0.30)
    if not cab:
        k.gangway(H, 1, 1.12, 1.0, 3.5, 0.30)
        return
    k.panto(-3.6, 3.90, 5.92, 1)
    # nose: apron, coupler, lamps, wipers, display
    k.hull(1.32, [(0.24, 0.10, -0.30, 0), (0.34, 0.02, -0.12, 0), (0.62, 0.0, -0.06, 0), (0.93, 0.0, -0.10, 0)], [11.0, 11.6], 10.6, H - 0.10, 0.05, 0.55,
           lambda m, *a: "dark" if m.z < 0.36 else "front", INSET, NAMES, crown1=0.25)
    k.cyl("dark", 0.15, 0.46, (H + 0.05, 0, 0.72), "X", 20 if hi else 8)
    k.box("under", (0.12, 0.42, 0.38), (H + 0.24, 0, 0.72), 0.06 if hi else 0)
    k.lamps(hit, H, 1.27, (0.86, 1.03) if hi else (0.94,), 0.072 if hi else 0.10)
    k.lamps(hit, H, 1.10, (0.92,), 0.045 if hi else 0.055, mat="tail")
    p = hit((20, 0, 2.89), (-1, 0, 0))
    k.box("disp", (0.02, 0.74, 0.13), (p.x + 0.006, 0, 2.89), 0, ("Y", -0.75))
    p = hit((20, 0, 3.24), (-1, 0, 0))
    k.cyl("light", 0.07, 0.05, (p.x, 0, 3.24), "X", 18 if hi else 8)
    if hi:
        for s in (-1, 1):
            a = hit((20, s * 0.10, 1.90), (-1, 0, 0))
            b = hit((20, s * 0.42, 2.45), (-1, 0, 0))
            k.rod("dark", a + Vector((0.015, 0, 0)), b + Vector((0.015, 0, 0)), 0.012, 6)
            m = hit((11.35, s * 4, 2.25), (0, -s, 0))
            k.box("dark", (0.20, 0.10, 0.30), (11.45, m.y + s * 0.06, 2.45), 0.03)
            k.rod("steel", (10.15, m.y + s * 0.05, 1.10), (10.15, m.y + s * 0.05, 2.35), 0.016, 8)


# -------------------------------------------------------------------- double deck
def deck(k, cab):
    """Double-deck car: two rows of windows, low floor between the bogies, 4.6 m high."""
    hi, H, w = k.hi, 13.2, 1.40
    zs = [0.55, 0.65, 0.95, 1.15, 1.40, 2.20, 2.55, 2.85, 3.05, 3.75, 3.98, 4.28, 4.48, 4.60]
    ins = [0.10, 0, 0, 0, 0, 0, 0, 0, 0.02, 0.08, 0.14, 0.34, 0.60, 0.95]
    off = [-0.30, -0.08, 0.0, -0.04, -0.20, -0.62, -0.82, -1.00, -1.12, -1.55, -1.72, -2.05, -2.45, -2.95] if cab else [0] * 14
    lv = list(zip(zs, ins, off, [0] * 14))
    doors = [(-9.0, -7.7), (5.6, 6.9)] if cab else [(-9.0, -7.7), (7.7, 9.0)]
    low = bays(-7.3, 5.2, 8) if cab else bays(-7.3, 7.3, 9)
    top = bays(-9.6, 8.6, 12) if cab else bays(-9.6, 9.6, 13)
    ends = [(-12.4, -9.9)] + ([] if cab else [(9.9, 12.4)])
    panes = low + ends
    cabwin = (9.55, 10.35)

    def extra(m, name, i, cnt, za, zb):
        front = name in ("F", "FR", "FL") and not (name == "FL" and i == cnt - 1)
        flat = name in "RL" and i < cnt - 1
        upper = za >= 3.05 - 1e-3 and zb <= 3.75 + 1e-3
        if upper and flat:
            for q, (a, b) in enumerate(top):
                if a < m.x < b:
                    return "glass", ("win", name, 100 + q)
            if top[0][0] < m.x < top[-1][1]:
                return "gloss"
        if not cab:
            return None
        if abs(za - 2.85) < 1e-3 or (za >= 3.05 - 1e-3 and zb <= 3.75 + 1e-3):
            if front:
                return "screen", ("screen",)
        if abs(za - 1.40) < 1e-3 and cabwin[0] < m.x < cabwin[1]:
            return "glass", ("win", name, "cab")
        if front and za >= 1.15 - 1e-3 and zb <= 1.40 + 1e-3 and abs(m.y) > 0.62:
            return "gloss", ("head", m.y > 0)
        if front:
            return "front"
        return None

    edges = [v for p in top for v in p] + (list(cabwin) if cab else [])
    ob = k.coach(-H, H, lv, w, doors, panes, (0.65, 1.40, 2.20), ("paint", "paint", "front"), nose=cab,
                 band=(2.55, 2.85), edges=edges, extra=extra)
    hit = k.probe(ob)
    for x in (-10.4, 10.4):
        k.bogie(x, w=1.02)
    for x, lx in ((-2.8, 4.2), (2.4, 4.8)):
        k.box("under", (lx, 2.3, 0.22), (x, 0, 0.46), 0.04 if hi else 0)
    for x, lx, f in ((-8.0, 3.4, 2), (-1.0, 3.8, 3), (4.6, 2.4, 2)) if cab else ((-7.6, 3.4, 2), (0.0, 3.8, 3), (7.6, 3.4, 2)):
        k.unit(x, 4.56, lx, 1.5, 0.16, f)
    k.leaves(hit, doors, 0.65, 2.20, w)
    k.gangway(-H, -1, 1.10, 1.15, 3.9, 0.30)
    if not cab:
        k.gangway(H, 1, 1.10, 1.15, 3.9, 0.30)
        return
    k.panto(-4.4, 4.60, 5.92, 1)
    k.cyl("dark", 0.15, 0.46, (H + 0.02, 0, 0.80), "X", 20 if hi else 8)
    k.lamps(hit, H, 1.30, (0.86, 1.03) if hi else (0.94,), 0.072 if hi else 0.10)
    k.lamps(hit, H, 1.20, (0.66,), 0.045 if hi else 0.055, mat="tail")
    p = hit((20, 0, 3.86), (-1, 0, 0))
    k.box("disp", (0.02, 0.74, 0.13), (p.x + 0.006, 0, 3.86), 0, ("Y", -0.6))


# -------------------------------------------------------------------- locomotive
def loco(k):
    hi, H, w = k.hi, 9.45, 1.46
    zs = [0.92, 1.02, 1.45, 1.62, 2.02, 2.86, 3.12, 3.48, 3.72, 3.84]
    ins = [0.08, 0, 0, 0, 0.0, 0.04, 0.07, 0.20, 0.42, 0.70]
    off = [-0.16, -0.02, 0.0, -0.05, -0.20, -0.72, -0.86, -1.05, -1.40, -1.85]
    lv = [(z, i, f, -f) for z, i, f in zip(zs, ins, off)]
    grilles = bays(-5.2, 5.2, 6, 0.16)
    win = [(-8.15, -7.45), (7.45, 8.15)]
    door = [(-7.25, -6.55), (6.55, 7.25)]
    xs = {d for p in grilles + win + door for d in p}

    def classify(m, name, i, cnt, za, zb):
        if name == "T":
            return "roof"
        if name == "U" or zb <= 1.03:
            return "dark"
        end = name in ("F", "FR", "FL", "B", "BR", "BL") and not (name in ("FL", "BR") and i == cnt - 1)
        side = "f" if m.x > 0 else "b"
        flat = name in "RL" and i < cnt - 1
        if abs(za - 2.02) < 1e-3:
            if end:
                return "screen", ("screen", side)
            if flat:
                for q, (a, b) in enumerate(grilles):
                    if a < m.x < b:
                        return "dark", ("grille", name, q)
                for q, (a, b) in enumerate(win + door):
                    if a < m.x < b:
                        return "glass", ("win", name, q)
        if end and za >= 1.44 and zb <= 2.03 and abs(m.y) > 0.62:
            return "gloss", ("head", side, m.y > 0)
        if 1.44 < za and zb < 1.63:
            return "stripe"
        if za >= 3.4:
            return "roof"
        return "paint"

    ob = k.hull(w, lv, xs, -H, H, 0.42, 0.42, classify, INSET, NAMES, crown0=0.16, crown1=0.16, rim="gloss")
    hit = k.probe(ob)
    for x in (-5.4, 5.4):
        k.bogie(x, R=0.60, base=2.9, w=1.06, top=0.98)
    k.box("under", (4.6, 2.5, 0.62), (0, 0, 0.64), 0.06 if hi else 0)
    for d in (-1, 1):
        k.lamps(hit, d * H, 1.82, (0.90,), 0.095, d)
        k.lamps(hit, d * H, 1.62, (0.90,), 0.050, d, "tail")
        p = hit((d * 20, 0, 3.02), (-d, 0, 0))
        k.cyl("gloss", 0.12, 0.05, (p.x, 0, 3.0), "X", 20 if hi else 8)
        k.cyl("light", 0.085, 0.06, (p.x + d * 0.012, 0, 3.0), "X", 20 if hi else 8)
        # buffer beam
        k.box("dark", (0.34, 2.72, 0.46), (d * (H - 0.10), 0, 0.92), 0.04 if hi else 0)
        k.box("under", (0.30, 2.3, 0.34), (d * (H - 0.18), 0, 0.42), 0.05 if hi else 0)
        for s in (-1, 1):
            k.cyl("dark", 0.10, 0.42, (d * (H + 0.18), s * 0.875, 1.04), "X", 18 if hi else 8)
            k.cyl("steel", 0.24, 0.05, (d * (H + 0.40), s * 0.875, 1.04), "X", 28 if hi else 10)
            if hi:
                y = abs(hit((d * 6.45, s * 4, 1.8), (0, -s, 0)).y)
                for x in (6.42, 7.36):
                    k.rod("steel", (d * x, s * (y + 0.05), 1.10), (d * x, s * (y + 0.05), 2.75), 0.017, 8)
                for z in (0.35, 0.62):
                    k.box("steel", (0.50, 0.25, 0.03), (d * 6.9, s * 1.30, z), 0.006)
                a = hit((d * 20, s * 0.12, 2.12), (-d, 0, 0))
                b = hit((d * 20, s * 0.55, 2.62), (-d, 0, 0))
                k.rod("dark", a + Vector((d * 0.015, 0, 0)), b + Vector((d * 0.015, 0, 0)), 0.013, 6)
        if hi:
            k.box("steel", (0.30, 0.07, 0.12), (d * (H + 0.14), 0, 1.02), 0.02)
            for s in (-1, 1):
                k.rod("dark", (d * (H + 0.09), s * 0.35, 0.90), (d * (H + 0.17), s * 0.38, 0.45), 0.03, 8)
    if hi:
        for s in (-1, 1):
            for a, b in grilles:                                      # louvre slats
                for q in range(9):
                    z = 2.08 + 0.72 * (q + 0.5) / 9
                    y = abs(hit(((a + b) / 2, s * 4, z), (0, -s, 0)).y)
                    k.box("under", (b - a - 0.08, 0.022, 0.034), ((a + b) / 2, s * (y + 0.012), z), 0, ("X", s * 0.5))
            for x in (-6.0, -2.6, 2.6, 6.0):
                k.box("dark", (0.012, 0.008, 1.0), (x, s * (w + 0.001), 1.55))
    k.unit(0, 3.80, 5.2, 1.7, 0.24, 4)
    k.panto(-5.0, 3.84, 5.92, -1)
    k.panto(5.0, 3.84, 5.92, 1, up=False)


# -------------------------------------------------------------------- container wagon
def wagon(k):
    hi, H = k.hi, 9.55
    for s in (-1, 1):
        k.side_prism("dark", [(-H, 0.98), (-H, 1.16), (H, 1.16), (H, 0.98), (5.0, 0.98), (4.2, 0.62), (-4.2, 0.62), (-5.0, 0.98)], 0.07, s * 1.16)
        if hi:
            k.box("under", (2 * H, 0.22, 0.03), (0, s * 1.12, 1.165), 0.006)
            for x in range(-4, 5):
                k.box("under", (0.05, 0.06, 0.40), (x, s * 1.24, 0.88))
            k.cyl("yellow", 0.17, 0.03, (-5.9, s * 1.25, 0.86), "Y", 20)
            k.rod("steel", (H - 0.4, s * 1.28, 0.55), (H - 0.4, s * 1.28, 1.05), 0.018, 8)
    for x in [-H + 0.12, -6.05, -3.0, 0, 3.0, 6.05, H - 0.12]:
        k.box("dark", (0.24, 2.3, 0.20), (x, 0, 1.05), 0.02 if hi else 0)
    k.box("dark", (2 * H - 0.3, 0.42, 0.26), (0, 0, 1.0))
    for d in (-1, 1):
        k.bogie(d * 7.0, R=0.46, base=1.8, w=1.0, top=0.95)
        k.box("dark", (0.16, 2.6, 0.34), (d * H, 0, 1.03), 0.03 if hi else 0)
        k.box("steel", (0.24, 0.07, 0.10), (d * (H + 0.16), 0, 1.02))
        for s in (-1, 1):
            k.cyl("dark", 0.09, 0.30, (d * (H + 0.12), s * 0.875, 1.04), "X", 16 if hi else 8)
            k.cyl("steel", 0.21, 0.05, (d * (H + 0.28), s * 0.875, 1.04), "X", 24 if hi else 10)
            k.box("tail", (0.03, 0.12, 0.12), (d * (H + 0.085), s * 1.18, 1.05))
            k.box("steel", (0.20, 0.20, 0.10), (d * 5.98, s * 1.09, 1.19))
    # 40 ft container: trapezoidal sheets between posts and rails
    L, w, z0, z1 = 6.095, 1.219, 1.20, 3.80
    n = 40 if hi else 14
    pts = []
    for i in range(n):
        a = -L + 0.10 + (2 * L - 0.2) * i / n
        p = (2 * L - 0.2) / n
        pts += [(a, 0.0), (a + p * 0.28, 0.0), (a + p * 0.42, 0.036), (a + p * 0.86, 0.036)]
    for s in (-1, 1):
        bm = bmesh.new()
        rows = [[bm.verts.new((x, s * (w - 0.045 + o), z)) for x, o in pts] for z in (z0 + 0.10, z1 - 0.08)]
        for i in range(len(pts) - 1):
            f = [rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]]
            bm.faces.new(f if s < 0 else f[::-1])
        k.add(bm, "box", smooth=20)
        for z, h in ((z0 + 0.07, 0.14), (z1 - 0.05, 0.10)):
            k.box("box", (2 * L - 0.006, 0.06, h), (0, s * (w - 0.03), z), 0.008 if hi else 0)
        for d in (-1, 1):
            k.box("box", (0.14, 0.10, z1 - z0 - 0.006), (d * (L - 0.07), s * (w - 0.053), (z0 + z1) / 2), 0.012 if hi else 0)
            if hi:
                for z in (z0 + 0.054, z1 - 0.054):
                    k.box("steel", (0.18, 0.165, 0.12), (d * (L - 0.086), s * (w - 0.08), z), 0.015)
    k.box("box", (2 * L - 0.1, 2 * w - 0.10, 0.04), (0, 0, z1 - 0.05))
    k.box("box", (2 * L - 0.3, 2 * w - 0.14, z1 - z0 - 0.2), (0, 0, (z0 + z1) / 2))
    for d in (-1, 1):
        k.box("box", (0.04, 2 * w - 0.16, z1 - z0 - 0.16), (d * (L - 0.05), 0, (z0 + z1) / 2))
    for y in (-0.88, -0.36, 0.36, 0.88):                              # door end
        k.rod("box" if not hi else "steel", (L - 0.005, y, z0 + 0.12), (L - 0.005, y, z1 - 0.12), 0.018, 8)
        if hi:
            k.box("steel", (0.03, 0.30, 0.04), (L + 0.012, y - 0.10, z0 + 0.95), 0.008)
    k.box("dark", (0.012, 0.016, z1 - z0 - 0.2), (L - 0.028, 0, (z0 + z1) / 2))
    if hi:
        for i in range(24):
            k.box("box", (0.20, 2 * w - 0.30, 0.02), (-L + 0.4 + (2 * L - 0.8) * i / 23, 0, z1 - 0.028), 0.006)


# -------------------------------------------------------------------- tank wagon
def tank(k):
    """Four-axle tank wagon, same length over buffers as the container wagon."""
    hi, H = k.hi, 9.55
    n = 40 if hi else 16
    for s in (-1, 1):
        k.box("dark", (2 * H, 0.14, 0.24), (0, s * 1.05, 1.04), 0.02 if hi else 0)
    for x in (-H + 0.12, -7.0, 7.0, H - 0.12):
        k.box("dark", (0.24, 2.3, 0.20), (x, 0, 1.03), 0.02 if hi else 0)
    k.box("dark", (2 * H - 0.3, 0.42, 0.26), (0, 0, 1.0))
    for d in (-1, 1):
        k.bogie(d * 7.0, R=0.46, base=1.8, w=1.0, top=0.95)
        k.box("dark", (0.16, 2.6, 0.34), (d * H, 0, 1.03), 0.03 if hi else 0)
        k.box("steel", (0.24, 0.07, 0.10), (d * (H + 0.16), 0, 1.02))
        for s in (-1, 1):
            k.cyl("dark", 0.09, 0.30, (d * (H + 0.12), s * 0.875, 1.04), "X", 16 if hi else 8)
            k.cyl("steel", 0.21, 0.05, (d * (H + 0.28), s * 0.875, 1.04), "X", 24 if hi else 10)
            k.box("tail", (0.03, 0.12, 0.12), (d * (H + 0.085), s * 1.18, 1.05))
        # saddle under the barrel
        k.box("dark", (0.9, 2.0, 0.55), (d * 6.6, 0, 1.40), 0.05 if hi else 0)
    # barrel with dished ends
    R, z, L = 1.40, 2.66, 8.55
    k.cyl("paint", R, 2 * L, (0, 0, z), "X", n)
    for d in (-1, 1):
        for x, r_in, r_out in ((L + 0.11, R, R * 0.86), (L + 0.32, R * 0.86, R * 0.55)):
            a, b = (r_in, r_out) if d > 0 else (r_out, r_in)          # r at the -x end, r2 at the +x end
            k.cyl("paint", a, 0.22, (d * x, 0, z), "X", n, r2=b)
    for x in (-5.7, -2.85, 2.85, 5.7):                                   # weld seams
        k.cyl("roof", R + 0.008, 0.05, (x, 0, z), "X", n)
    k.cyl("yellow", R + 0.012, 0.30, (0, 0, z), "X", n)                  # band: dangerous goods
    k.cyl("roof", 0.42, 0.30, (0, 0, z + R + 0.08), "Z", 24 if hi else 10)   # dome
    k.box("steel", (1.6, 0.9, 0.05), (0, 0, z + R + 0.02))
    k.cyl("dark", 0.10, 0.30, (0, 0, z - R - 0.10), "Z", 12 if hi else 8)    # drain valve
    if hi:
        for x in (-0.28, 0.28):                                          # ladder on both sides
            for s in (-1, 1):
                k.rod("steel", (x, s * 1.52, 1.20), (x, s * 1.46, z + R * 0.45), 0.022, 8)
                k.rod("steel", (x, s * 1.46, z + R * 0.45), (x, s * 0.55, z + R + 0.05), 0.022, 8)
        for s in (-1, 1):
            for q in range(6):
                k.box("steel", (0.56, 0.05, 0.025), (0, s * 1.50, 1.40 + 0.30 * q))
            k.box("box", (0.5, 0.02, 0.36), (3.6, s * 1.40, 2.20))        # placard
            k.box("yellow", (0.40, 0.02, 0.28), (-3.6, s * 1.40, 2.20))


# -------------------------------------------------------------------- tram
def tram(k, cab):
    hi, w = k.hi, 1.325
    H = 5.0 if cab else 4.86
    off = [-0.30, -0.10, 0.0, -0.05, -0.62, -0.78, -1.02, -1.35, -1.75] if cab else [0] * 9
    lv = list(zip([0.20, 0.34, 0.78, 1.10, 2.52, 2.80, 3.00, 3.12, 3.18], [0.07, 0, 0, 0, 0.02, 0.05, 0.14, 0.30, 0.52], off, [0] * 9))
    x0 = -4.86
    doors = [(-3.35, -2.05), (1.15, 2.45)] if cab else [(-3.0, -1.7), (1.7, 3.0)]
    panes = bays(-4.72, -3.55, 1) + bays(-1.85, 0.95, 2) + bays(2.62, 3.30, 1) if cab else bays(-4.72, -3.18, 1) + bays(-1.52, 1.52, 2) + bays(3.18, 4.72, 1)

    def extra(m, name, i, cnt, za, zb):
        if not cab:
            return None
        front = name in ("F", "FR", "FL") and not (name == "FL" and i == cnt - 1)
        if front and abs(za - 1.10) < 1e-3:
            return "screen", ("screen",)
        if name == "F" and abs(za - 2.52) < 1e-3:
            return "gloss", ("disp",)
        if front and abs(za - 0.34) < 1e-3 and abs(m.y) > 0.60:
            return "gloss", ("head", m.y > 0)
        return None

    ob = k.coach(x0, H, lv, w, doors, panes, (0.34, 1.10, 2.52), ("lower", "upper", "lower"), nose=cab, r=0.52, crown=0.22, extra=extra)
    hit = k.probe(ob)
    # bogie behind its cover, sunk into the flank
    for x in ((-0.45,) if cab else (0.0,)):
        for s in (-1, 1):
            if hi:
                k.box("dark", (0.010, 0.006, 0.62), (x - 1.05, s * (w + 0.001), 0.66))
                k.box("dark", (0.010, 0.006, 0.62), (x + 1.05, s * (w + 0.001), 0.66))
            for dx in (-0.9, 0.9):
                k.lathe("steel", [(0.30, 0.0), (0.30, 0.10), (0.22, 0.10), (0, 0.07)], (x + dx, s * 0.72, 0.30), s, 28 if hi else 10)
            k.box("under", (2.5, 0.12, 0.14), (x, s * 0.95, 0.20), 0.02 if hi else 0)
    k.leaves(hit, doors, 0.34, 2.52, w)
    for x, lx, f in ((-2.6, 2.6, 2), (0.9, 2.4, 2)) if cab else ((-2.9, 2.2, 2), (3.2, 1.9, 2)):
        k.unit(x, 3.14, lx, 1.5, 0.28, f)
    for s in (-1, 1):                                                 # fairing along the roof edge
        k.box("upper", (H - x0 - (2.2 if cab else 0.2), 0.05, 0.24), ((x0 + H) / 2 - (1.0 if cab else 0), s * 0.98, 3.20), 0.02 if hi else 0)
    k.gangway(x0, -1, 1.16, 0.36, 3.0, 0.30)
    if not cab:
        k.gangway(H, 1, 1.16, 0.36, 3.0, 0.30)
        k.panto(0.1, 3.18, 4.70, 1)
        return
    k.lamps(hit, H, 0.60, (0.80, 0.96) if hi else (0.88,), 0.062 if hi else 0.09)
    for s in (-1, 1):
        q = hit((20, s * 1.10, 0.60), (-1, 0, 0))
        k.cyl("tail", 0.045, 0.05, (q.x, q.y, 0.60), "X", 18 if hi else 8)
    if hi:
        for s in (-1, 1):
            k.box("light", (0.03, 0.26, 0.016), (hit((20, s * 0.86, 0.71), (-1, 0, 0)).x + 0.004, s * 0.86, 0.71), 0.004, ("Z", s * 0.22))
            m = hit((3.75, s * 4, 2.2), (0, -s, 0))
            k.box("dark", (0.15, 0.14, 0.34), (4.0, m.y + s * 0.13, 2.25), 0.03)
            k.rod("dark", (3.75, m.y, 2.40), (4.0, m.y + s * 0.13, 2.40), 0.016, 6)
        a, b = hit((20, 0.0, 1.16), (-1, 0, 0)), hit((20, 0.45, 1.95), (-1, 0, 0))
        k.rod("dark", a + Vector((0.015, 0, 0)), b + Vector((0.015, 0, 0)), 0.012, 6)
        k.box("steel", (0.04, 0.9, 0.05), (hit((20, 0, 0.52), (-1, 0, 0)).x + 0.01, 0, 0.44), 0.012)
    k.box("dark", (0.35, 1.3, 0.16), (H - 0.45, 0, 0.24), 0.04 if hi else 0)


BUILD = {"emu-cab": lambda k: emu(k, True), "emu-mid": lambda k: emu(k, False),
         "deck-cab": lambda k: deck(k, True), "deck-mid": lambda k: deck(k, False), "loco": loco, "wagon": wagon, "tank": tank,
         "tram-cab": lambda k: tram(k, True), "tram-mid": lambda k: tram(k, False)}
os.makedirs(OUT, exist_ok=True)
for name in ARGS[1:] or BUILD:
    for hi in (False, True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        k = Rail(hi)
        BUILD[name](k)
        k.finish(os.path.join(OUT, f"{name}{'-max' if hi else ''}.glb"))

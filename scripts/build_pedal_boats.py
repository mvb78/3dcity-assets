"""Self-built pedal boats (swan, dragon, classic, runabout), each in two levels of detail.

    blender -b --factory-startup -P scripts/build_pedal_boats.py -- [outdir]

Writes <name>-boat.glb (slim) and <name>-boat-max.glb (fine).
Axes: x = length, bow +x; z = up; metres. Waterline near z = 0.16.

Built like the fibreglass rental boats: a moulded lower hull, a dark rub rail on the gunwale and
one upper shell that is a single height field over the plan outline, so deck, cockpit well, seats
and pedal hump are one smooth moulding. Necks and heads are fused (voxel remesh) and painted.
Node roles: hull (main colour), accent (beak, spikes, hood), trim (rail, seats, fittings).
"""
import math
import os
import sys

import bmesh
from mathutils import noise
from mathutils.bvhtree import BVHTree
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import COL, Kit, material  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = ARGS[0] if ARGS else os.path.join(HERE, "../models/boats")

COL.update({  # linear base colour, roughness, metallic: sun-faded gelcoat, not toy gloss
    "white": ((0.66, 0.66, 0.62), 0.42, 0.0), "bottom": ((0.34, 0.33, 0.29), 0.65, 0.0),
    "green": ((0.040, 0.20, 0.08), 0.45, 0.0), "lime": ((0.24, 0.36, 0.07), 0.5, 0.0),
    "red": ((0.29, 0.022, 0.022), 0.42, 0.0), "cream": ((0.62, 0.55, 0.39), 0.48, 0.0),
    "blue": ((0.040, 0.125, 0.29), 0.45, 0.0), "yellow": ((0.66, 0.43, 0.075), 0.48, 0.0),
    "orange": ((0.62, 0.13, 0.025), 0.45, 0.0), "gold": ((0.58, 0.34, 0.05), 0.5, 0.0),
    "black": ((0.012, 0.012, 0.013), 0.55, 0.0), "rail": ((0.022, 0.022, 0.025), 0.7, 0.0),
    "metal": ((0.42, 0.43, 0.44), 0.35, 0.9), "seat": ((0.20, 0.21, 0.22), 0.9, 0.0),
    "mouth": ((0.24, 0.012, 0.016), 0.55, 0.0),
    "navy": ((0.012, 0.030, 0.075), 0.4, 0.0), "teak": ((0.23, 0.11, 0.040), 0.7, 0.0), "hemp": ((0.36, 0.27, 0.14), 0.95, 0.0),
})
ROLE = {m: "hull" for m in ("white", "bottom", "green", "red", "cream", "navy")}
ROLE.update({m: "accent" for m in ("lime", "blue", "yellow", "orange", "gold", "mouth")})
ROLE.update({m: "trim" for m in ("black", "rail", "metal", "seat", "teak", "hemp")})


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def rounded_box(x, y, cx, cy, hx, hy, r):
    """Signed distance in plan to a rounded rectangle, negative inside."""
    qx, qy = abs(x - cx) - (hx - r), abs(y - cy) - (hy - r)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


def spline(pts, n):
    """Catmull-Rom through tuples of any size, n samples per span."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p[i][j] + (p[i + 1][j] - p[i - 1][j]) * t
                                    + (2 * p[i - 1][j] - 5 * p[i][j] + 4 * p[i + 1][j] - p[i + 2][j]) * t * t
                                    + (3 * p[i][j] - p[i - 1][j] - 3 * p[i + 1][j] + p[i + 2][j]) * t ** 3)
                             for j in range(len(p[i]))))
    out.append(tuple(pts[-1]))
    return out


def tube(bm, rings, closed_ends=True):
    """Skin a list of equally long point rings."""
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    faces = []
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new([a[i], a[j], b[j], b[i]]))
    if closed_ends:
        faces.append(bm.faces.new(vs[0][::-1]))
        faces.append(bm.faces.new(vs[-1]))
    return faces


def superring(c, u, v, a, b, n, p=2.0):
    """Superellipse ring around c in the plane (u, v) with half axes a, b."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        cs, sn = math.cos(t), math.sin(t)
        out.append(c + u * (a * math.copysign(abs(cs) ** (2 / p), cs)) + v * (b * math.copysign(abs(sn) ** (2 / p), sn)))
    return out


class PedalBoat(Kit):
    role = ROLE

    # ---------------------------------------------------------------- hull and moulding
    def moulding(self, x0, x1, w, gunwale, height, paint, below, pf, pr, deck_z, edge=6.0, rail="rail", rail_r=0.028):
        """Lower hull, upper shell and rub rail. `deck_z(x, y, z)` shapes the shell from its dome z.
        `paint(x, y, z)` names the colour of a shell face."""
        nx, ny = (110, 76) if self.hi else (28, 18)
        xc, a = (x0 + x1) / 2, (x1 - x0) / 2

        def plan(u, v):
            p = pf if u > 0 else pr
            r = max(abs(u), abs(v))
            n = (abs(u) ** p + abs(v) ** p) ** (1 / p)
            k = r / n if n > 1e-9 else 0.0
            return xc + a * u * k, w * v * k, r

        warp = lambda t: 0.55 * t + 0.45 * math.sin(t * math.pi / 2)   # denser towards the edge
        bm = bmesh.new()
        grid = []
        for i in range(nx + 1):
            row = []
            for j in range(ny + 1):
                x, y, r = plan(warp(2 * i / nx - 1), warp(2 * j / ny - 1))
                dome = gunwale + 0.012 + height * max(0.0, 1 - r ** edge) ** 0.55
                z = deck_z(x, y, dome)
                z = gunwale + 0.012 if r > 0.999 else max(z, 0.2)
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)
        L = bm.faces.layers.int.new("mat")
        names = []

        def mat(f, name):
            if name not in names:
                names.append(name)
            f[L] = names.index(name)

        for i in range(nx):
            for j in range(ny):
                f = bm.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
                c = f.calc_center_median()
                mat(f, paint(c.x, c.y, c.z))
        # outline loop, counterclockwise seen from above
        loop = [grid[i][0] for i in range(nx)] + [grid[nx][j] for j in range(ny)] \
            + [grid[i][ny] for i in range(nx, 0, -1)] + [grid[0][j] for j in range(ny, 0, -1)]
        outline = [v.co.copy() for v in loop]
        # lower hull: rings of the outline, drawn in towards the keel
        prev = loop
        for z, sx, sy, dx, name in ((gunwale - 0.04, 1.0, 1.0, 0.0, below), (0.22, 0.975, 0.955, -0.01, below),
                                    (0.15, 0.95, 0.92, -0.02, below), (0.06, 0.89, 0.83, -0.04, "bottom"),
                                    (0.0, 0.76, 0.62, -0.06, "bottom")):
            ring = [bm.verts.new(((p.x - xc) * sx + xc + dx, p.y * sy, z)) for p in outline]
            for i in range(len(ring)):
                j = (i + 1) % len(ring)
                mat(bm.faces.new([prev[i], ring[i], ring[j], prev[j]]), name)
            prev = ring
        mat(bm.faces.new(prev[::-1]), "bottom")
        self.skin(bm, L, names, smooth=55)

        # rub rail swept along the gunwale
        step = 2
        pts = outline[::step]
        seg = 10 if self.hi else 5
        rings = []
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
            side = t.cross(Vector((0, 0, 1))).normalized()
            rings.append(superring(Vector((p.x, p.y, gunwale)), side, Vector((0, 0, 1)), rail_r, rail_r * 1.15, seg))
        bm = bmesh.new()
        vs = [[bm.verts.new(q) for q in ring] for ring in rings]
        for i in range(len(vs)):
            a_, b_ = vs[i], vs[(i + 1) % len(vs)]
            for k in range(seg):
                bm.faces.new([a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, rail, "rail", smooth=60)

    def swept(self, mat, path, n_span=None, p=2.0, seg=None, smooth=60):
        """Loft along a path in the x-z plane: (x, z, half width across, half depth)."""
        pts = spline(path, n_span or (7 if self.hi else 3))
        seg = seg or (20 if self.hi else 9)
        rings = []
        for i, q in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            t = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
            n = Vector((t.z, 0, -t.x))
            rings.append(superring(Vector((q[0], 0, q[1])), Vector((0, 1, 0)), n, q[2], q[3], seg, p))
        bm = bmesh.new()
        tube(bm, rings)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat, smooth=smooth)

    def ball(self, mat, at, r, seg=None, tag=""):
        r = (r, r, r) if isinstance(r, (int, float)) else r
        bm = bmesh.new()
        u, v = seg or ((20, 14) if self.hi else (9, 6))
        bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1,
                                  matrix=Matrix.Translation(at) @ Matrix.Diagonal((*r, 1)))
        return self.add(bm, mat, tag, smooth=80)

    def fused(self, parts, voxel, tris, paint, cuts=()):
        """Union the parts into one skin, then colour its faces with `paint(centre)`."""
        bm = bmesh.new()
        for ob in parts:
            bm.from_mesh(ob.data)
            self.objs.remove(ob)
            bpy.data.objects.remove(ob)
        ob = self.add(bm, "white", "body", smooth=180)
        md = ob.modifiers.new("v", "REMESH")
        md.mode, md.voxel_size = "VOXEL", voxel if self.hi else voxel * 2
        sm = ob.modifiers.new("s", "SMOOTH")
        sm.factor, sm.iterations = 0.6, 8 if self.hi else 2
        bpy.context.view_layer.objects.active = ob
        for m in ("v", "s"):
            bpy.ops.object.modifier_apply(modifier=m)
        ob.data.calc_loop_triangles()
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = min(1, (tris if self.hi else tris * 0.09) / max(1, len(ob.data.loop_triangles)))
        d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")
        # clean colour borders: slice the skin along the planes (point, normal, region test) first
        if cuts:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            for co, no, near in cuts:
                fs = [f for f in bm.faces if near(f.calc_center_median())]
                geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-5)
            bm.to_mesh(ob.data)
            bm.free()
        ob.data.materials.clear()
        names = []
        for f in ob.data.polygons:
            name = paint(f.center)
            if name not in names:
                names.append(name)
                ob.data.materials.append(material(name))
            f.material_index = names.index(name)
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(180 if self.hi else 75))
        return ob

    # ---------------------------------------------------------------- fittings
    def wheel(self, at, r, tilt):
        """Steering wheel facing aft, leaning by `tilt`."""
        c = Vector(at)
        up, side = Vector((math.sin(tilt), 0, math.cos(tilt))), Vector((0, 1, 0))
        n = 20 if self.hi else 10
        pts = [c + side * (r * math.cos(2 * math.pi * i / n)) + up * (r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            self.rod("black", pts[i], pts[(i + 1) % n], 0.018, n=8 if self.hi else 4, tag="@helm")
        for i in (0, n // 2, 3 * n // 4):
            self.rod("black", c, pts[i], 0.010, n=6 if self.hi else 4, tag="@helm")
        self.rod("metal", c, c + Vector((0.2, 0, -0.14)), 0.018)

    def pedals(self, x, ys, z):
        for y in ys:
            self.rod("metal", (x + 0.10, y, z), (x, y, z + 0.11), 0.012)
            self.box("black", (0.035, 0.11, 0.09), (x, y, z + 0.14), bevel=0.01, rot=("Y", -0.3))

    def tiller(self, x, y, z):
        self.rod("metal", (x, y, z), (x - 0.04, y, z + 0.30), 0.012, tag="@tiller")
        self.ball("black", (x - 0.04, y, z + 0.32), 0.028, tag="@tiller")

    def stern_well(self, x0, z):
        """The paddle wheel tunnel in the stern, seen between the two ends of the hull."""
        self.box("black", (0.06, 0.34, 0.24), (x0 + 0.075, 0, z), bevel=0.02)
        self.box("metal", (0.05, 0.02, 0.16), (x0 + 0.03, 0, z + 0.02))

    def cleats(self, at):
        """Mooring cleats, set down onto whatever lies below each (x, y)."""
        parts = [o for o in self.objs]
        for x, y in at:
            hits = [o.ray_cast((x, y, 3.0), (0, 0, -1)) for o in parts]
            z = max((h[1].z for h in hits if h[0]), default=None)
            if z is None:
                continue
            for dx in (-0.03, 0.03):
                self.rod("metal", (x + dx, y, z - 0.01), (x + dx, y, z + 0.035), 0.009)
            self.rod("metal", (x - 0.075, y, z + 0.04), (x + 0.075, y, z + 0.04), 0.011)

    # ---------------------------------------------------------------- swan and dragon moulding
    @staticmethod
    def lounge(x, y, z):
        """Cockpit of the figure boats: sunken well, two buckets, pedal hump, high stern."""
        z += 0.10 * smoothstep(-0.70, -1.05, x) * smoothstep(0.62, 0.35, abs(y))        # stern mound
        d = rounded_box(x, y, -0.29, 0, 0.55, 0.57, 0.26)
        z += 0.05 * math.exp(-((d - 0.06) / 0.06) ** 2)                                  # coaming lip
        well = smoothstep(0.045, -0.045, d)
        floor = 0.37
        for side in (-0.285, 0.285):
            seat = smoothstep(0.04, -0.04, rounded_box(x, y, -0.55, side, 0.21, 0.23, 0.10))
            floor = max(floor, 0.37 + 0.17 * seat)
            back = smoothstep(0.09, -0.04, rounded_box(x, y, -0.80, side, 0.10, 0.23, 0.09))
            z = z + back * (0.90 - z) if z < 0.90 else z
            well *= 1 - back
        hump = smoothstep(0.11, -0.07, rounded_box(x, y, 0.20, 0, 0.22, 0.17, 0.15))     # pedal housing
        floor = max(floor, 0.37 + 0.36 * hump)
        return z + well * (floor - z)

    def figure_boat(self, paint, below, rail):
        self.moulding(-1.28, 1.20, 0.80, 0.43, 0.22, lambda x, y, z: paint, below, 2.3, 3.0, self.lounge, rail=rail)
        self.pedals(-0.06, (-0.36, -0.22, 0.22, 0.36), 0.38)
        self.tiller(-0.42, 0.0, 0.48)
        self.stern_well(-1.28, 0.16)

    # ---------------------------------------------------------------- swan
    def swan(self):
        self.figure_boat("white", "white", "rail")
        head = Vector((0.86, 0, 1.63))
        neck = self.swept("white", [(0.62, 0.50, 0.42, 0.40), (0.74, 0.68, 0.29, 0.29), (0.86, 0.85, 0.17, 0.185),
                                    (0.89, 1.03, 0.135, 0.15), (0.79, 1.23, 0.11, 0.122), (0.71, 1.43, 0.098, 0.108),
                                    (0.73, 1.59, 0.102, 0.11), (0.82, 1.655, 0.10, 0.108)])
        skull = self.ball("white", head, (0.172, 0.122, 0.124))
        brow = self.ball("white", head + Vector((0.10, 0, -0.016)), (0.125, 0.092, 0.09))

        # the black face: a band from the bill back to a point behind the eye
        slope, tail, full, wide = -0.22, -0.085, 0.085, 0.08

        def paint(c):
            dx, dz = c.x - head.x, c.z - head.z
            half = wide * min(1.0, max(0.0, (dx - tail) / (full - tail)))
            return "black" if dx > tail and abs(dz - 0.012 - slope * dx) < half else "white"

        near = lambda c: c.x - head.x > tail - 0.03 and abs(c.z - head.z) < 0.14
        cuts = []
        for q in (-1, 1):
            k = q * wide / (full - tail)
            cuts.append((head + Vector((tail, 0, 0.012 + slope * tail)), Vector((-(slope + k), 0, 1)).normalized(), near))
            cuts.append((head + Vector((full, 0, 0.012 + slope * full + q * wide)), Vector((-slope, 0, 1)).normalized(), near))
        self.fused([neck, skull, brow], 0.010, 9000, paint, cuts)
        for q in (-1, 1):
            self.ball("white", head + Vector((0.045, q * 0.116, 0.014)), (0.026, 0.008, 0.026), tag="eye")
            self.ball("black", head + Vector((0.049, q * 0.122, 0.014)), (0.015, 0.006, 0.015), tag="pupil")
        # long flat bill, angled down
        self.swept("orange", [(1.02, 1.615, 0.074, 0.064), (1.12, 1.570, 0.066, 0.054), (1.23, 1.505, 0.050, 0.036),
                              (1.31, 1.455, 0.032, 0.020), (1.335, 1.440, 0.012, 0.008)], p=2.6)
        self.swept("black", [(1.04, 1.664, 0.030, 0.026), (1.10, 1.636, 0.016, 0.014), (1.15, 1.602, 0.003, 0.003)])

    # ---------------------------------------------------------------- dragon
    def dragon(self):
        self.figure_boat("green", "green", "gold")
        head = Vector((0.86, 0, 1.62))
        neck = self.swept("green", [(0.66, 0.46, 0.34, 0.34), (0.78, 0.66, 0.24, 0.27), (0.91, 0.86, 0.15, 0.18),
                                    (0.92, 1.08, 0.115, 0.135), (0.80, 1.28, 0.105, 0.12), (0.74, 1.47, 0.10, 0.115),
                                    (0.81, 1.60, 0.11, 0.115)])
        skull = self.ball("green", head, (0.17, 0.13, 0.125))
        snout = self.swept("green", [(0.90, 1.66, 0.11, 0.085), (1.06, 1.645, 0.085, 0.065), (1.19, 1.650, 0.075, 0.060),
                                     (1.25, 1.645, 0.040, 0.035)], p=2.6)
        jaw = self.swept("green", [(0.88, 1.55, 0.09, 0.055), (1.02, 1.49, 0.065, 0.032), (1.17, 1.45, 0.045, 0.022)], p=2.6)

        line = ((0.45, 0.80), (0.66, 0.84), (0.88, 0.95), (1.08, 0.96), (1.28, 0.83), (1.47, 0.78), (1.56, 0.86))

        def paint(c):
            for (za, xa), (zb, xb) in zip(line, line[1:]):
                if za <= c.z < zb:                                                  # belly plates
                    return "lime" if c.x > xa + (xb - xa) * (c.z - za) / (zb - za) else "green"
            return "green"

        cuts = []
        for (za, xa), (zb, xb) in zip(line, line[1:]):
            near = lambda c, za=za, zb=zb: za - 0.04 < c.z < zb + 0.04 and c.x < 1.05
            cuts.append((Vector((xa, 0, za)), Vector((zb - za, 0, xa - xb)).normalized(), near))
            cuts.append((Vector((xa, 0, za)), Vector((0, 0, 1)), near))
        self.fused([neck, skull, snout, jaw], 0.010, 10000, paint, cuts)
        self.swept("mouth", [(0.92, 1.565, 0.070, 0.022), (1.05, 1.540, 0.052, 0.020), (1.14, 1.520, 0.020, 0.010)])
        for q in (-1, 1):
            for x in (1.02, 1.10, 1.17):                                           # teeth
                self.cyl("white", 0.014, 0.05, (x, q * 0.05, 1.575), r2=0.001, n=7)
            self.ball("white", head + Vector((0.09, q * 0.095, 0.065)), (0.042, 0.032, 0.040), tag="eye")
            self.ball("black", head + Vector((0.12, q * 0.110, 0.065)), (0.018, 0.015, 0.022), tag="pupil")
            self.ball("black", (1.235, q * 0.030, 1.695), 0.012, tag="nostril")
            self.rod("gold", (head.x - 0.03, q * 0.07, head.z + 0.09), (head.x - 0.20, q * 0.12, head.z + 0.25), 0.032, r2=0.002)
            self.rod("gold", (head.x - 0.08, q * 0.12, head.z + 0.02), (head.x - 0.25, q * 0.20, head.z + 0.07), 0.024, r2=0.002)
        # crest down the back of the neck
        for x, z, dx, dz, s in ((0.70, 1.67, -0.75, 0.66, 0.9), (0.63, 1.50, -1, 0.12, 1.0), (0.69, 1.30, -0.93, -0.37, 1.0),
                                (0.80, 1.12, -0.90, -0.42, 1.0), (0.78, 0.93, -0.98, 0.18, 0.9)):
            self.side_prism("gold", [(x + 0.02, z + 0.07 * s), (x + dx * 0.13 * s, z + dz * 0.13 * s),
                                     (x + 0.02, z - 0.07 * s)], 0.014)
        # small moulded bat wings on the stern flanks, and the tail fin
        for q in (-1, 1):
            root, tips = (-0.48, 0.56), ((-0.66, 1.00), (-0.92, 0.96), (-1.10, 0.84), (-1.18, 0.66))
            web = [root, tips[0], (-0.76, 0.86), tips[1], (-0.95, 0.77), tips[2], (-1.02, 0.66), tips[3], (-0.90, 0.54)]
            self.side_prism("gold", web, 0.012, y=q * 0.60)
            for tx, tz in tips:
                self.rod("lime", (root[0], q * 0.60, root[1]), (tx, q * 0.60, tz), 0.030, r2=0.022)
        self.side_prism("gold", [(-1.08, 0.66), (-1.34, 0.94), (-1.24, 0.64)], 0.016)

    # ---------------------------------------------------------------- classic
    def classic(self):
        def deck(x, y, z):
            d = rounded_box(x, y, -0.32, 0, 0.56, 0.60, 0.16)
            well = smoothstep(0.035, -0.035, d)
            floor = 0.36
            for side in (-0.31, 0.31):
                floor = max(floor, 0.36 + 0.18 * smoothstep(0.035, -0.035, rounded_box(x, y, -0.56, side, 0.20, 0.23, 0.07)))
            floor = max(floor, 0.36 + 0.16 * smoothstep(0.04, -0.04, rounded_box(x, y, -0.3, 0, 0.6, 0.07, 0.05)))
            return z + well * (floor - z)

        self.moulding(-1.30, 1.30, 0.78, 0.42, 0.14, lambda x, y, z: "yellow", "white", 2.6, 4.5, deck, edge=10, rail="white")
        for side in (-0.31, 0.31):                                                  # high moulded seat backs
            self.box("yellow", (0.13, 0.46, 0.56), (-0.82, side, 0.70), bevel=0.06, rot=("Y", -0.16))
        # the blue paddle housing on the foredeck
        bm = bmesh.new()
        seg = 28 if self.hi else 12
        rings = [superring(Vector((x, 0, 0.52 + h * 0.5)), Vector((0, 1, 0)), Vector((0, 0, 1)), wy, h * 0.55, seg, 3.4)
                 for x, wy, h in ((0.24, 0.30, 0.24), (0.27, 0.38, 0.36), (0.34, 0.41, 0.42), (0.62, 0.40, 0.40),
                                  (0.86, 0.37, 0.33), (0.94, 0.32, 0.24), (0.96, 0.24, 0.14))]
        tube(bm, rings)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.add(bm, "blue", smooth=50)
        self.pedals(0.05, (-0.40, -0.23, 0.23, 0.40), 0.37)
        self.tiller(-0.42, 0.0, 0.52)
        self.stern_well(-1.30, 0.16)

    # ---------------------------------------------------------------- runabout
    def runabout(self):
        def deck(x, y, z):
            z += 0.06 * smoothstep(0.35, 0.60, x) * smoothstep(0.55, 0.0, abs(y))        # crowned foredeck
            d = rounded_box(x, y, -0.34, 0, 0.82, 0.55, 0.20)
            well = smoothstep(0.03, -0.03, d)
            floor = 0.34
            return z + well * (floor - z)

        self.moulding(-1.50, 1.60, 0.70, 0.46, 0.10, lambda x, y, z: "cream", "red", 1.55, 7.0, deck, edge=12, rail="metal", rail_r=0.022)
        for side in (-0.27, 0.27):                                                       # two front seats
            self.box("seat", (0.36, 0.40, 0.14), (-0.20, side, 0.45), bevel=0.05)
            self.box("seat", (0.12, 0.40, 0.46), (-0.42, side, 0.70), bevel=0.05, rot=("Y", -0.16))
        self.box("seat", (0.34, 0.98, 0.16), (-0.88, 0, 0.45), bevel=0.05)               # rear bench
        self.box("seat", (0.13, 0.98, 0.40), (-1.09, 0, 0.66), bevel=0.05, rot=("Y", -0.20))
        self.box("cream", (0.22, 0.96, 0.26), (0.40, 0, 0.55), bevel=0.08)               # dashboard
        self.wheel((0.24, 0.24, 0.80), 0.15, 0.35)
        # chrome grab rail round the front of the cockpit
        pts = [(0.20, -0.58, 0.60), (0.50, -0.50, 0.76), (0.70, -0.28, 0.82), (0.76, 0.0, 0.84),
               (0.70, 0.28, 0.82), (0.50, 0.50, 0.76), (0.20, 0.58, 0.60)]
        sm = spline(pts, 5 if self.hi else 2)
        for a, b in zip(sm, sm[1:]):
            self.rod("metal", a, b, 0.016)
        for p in (pts[2], pts[4]):
            self.rod("metal", p, (p[0], p[1], 0.62), 0.012)
        self.pedals(0.10, (-0.34, -0.18, 0.18, 0.34), 0.35)
        self.box("metal", (0.10, 0.03, 0.30), (-1.53, 0, 0.20), bevel=0.008)             # rudder

    # ---------------------------------------------------------------- electric sloop
    def sloep(self):
        """An open electric sloop as rented on Dutch canals: dark hull, rope fender, side benches, tiller."""
        def deck(x, y, z):
            d = rounded_box(x, y, -0.22, 0, 1.72, 0.74, 0.55)
            well = smoothstep(0.03, -0.03, d)
            return z + well * (0.30 - z)

        self.moulding(-2.30, 2.30, 0.95, 0.52, 0.06, lambda x, y, z: "teak" if z < 0.34 else "cream", "navy", 1.8, 3.2,
                      deck, edge=14, rail="hemp", rail_r=0.055)
        for q in (-1, 1):                                                               # side benches and their backs
            self.box("teak", (2.20, 0.30, 0.07), (-0.20, q * 0.56, 0.50), bevel=0.015)
            self.box("cream", (2.20, 0.06, 0.24), (-0.20, q * 0.70, 0.62), bevel=0.02)
        self.box("teak", (0.34, 1.16, 0.07), (-1.66, 0, 0.50), bevel=0.015)                # helm bench
        self.box("teak", (0.55, 0.42, 0.05), (0.25, 0, 0.62), bevel=0.012)                 # table
        self.rod("metal", (0.25, 0, 0.30), (0.25, 0, 0.60), 0.03)
        # the tiller, with its wooden grip
        self.rod("metal", (-2.14, 0, 0.56), (-1.80, 0, 0.80), 0.020, tag="@tiller")
        self.rod("teak", (-1.80, 0, 0.80), (-1.60, 0, 0.86), 0.028, tag="@tiller")
        self.box("black", (0.22, 0.20, 0.26), (-2.20, 0, 0.60), bevel=0.05)               # electric outboard
        self.box("metal", (0.10, 0.03, 0.34), (-2.33, 0, 0.14), bevel=0.008)              # rudder



def weather(objs):
    """Vertex colours: soft shadow in wells and under mouldings (ray-cast occlusion), a grubby
    waterline and a slight unevenness of the gelcoat. Costs nothing to draw, in every gfx tier."""
    verts, polys = [], []
    for o in objs:
        base = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        polys += [[base + i for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    # an even fan over the hemisphere, cosine weighted
    fan = []
    for i in range(32):
        r, a = math.sqrt((i + 0.5) / 32), i * 2.39996
        fan.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r))))
    for o in objs:
        me = o.data
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        rot = o.matrix_world.to_3x3()
        for i, v in enumerate(me.vertices):
            p, nrm = o.matrix_world @ v.co, (rot @ me.vertex_normals[i].vector).normalized()
            q = Vector((0, 0, 1)).rotation_difference(nrm)
            hit = sum(tree.ray_cast(p + nrm * 0.006, q @ d, 0.55)[0] is not None for d in fan) / len(fan)
            k = (1 - 0.6 * hit ** 1.3) * (1 + 0.07 * noise.noise(p * 5.0))
            wet = smoothstep(0.31, 0.19, p.z)
            col.data[i].color = (k * (1 - 0.42 * wet), k * (1 - 0.43 * wet), k * (1 - 0.56 * wet), 1.0)
        for slot, m in enumerate(me.materials):
            m = m.copy()
            me.materials[slot] = m
            nt = m.node_tree
            bsdf = nt.nodes["Principled BSDF"]
            attr = nt.nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = bsdf.inputs["Base Color"].default_value
            nt.links.new(attr.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


BOATS = (("sloep-boat", PedalBoat.sloep), ("swan-boat", PedalBoat.swan), ("dragon-boat", PedalBoat.dragon),
         ("classic-boat", PedalBoat.classic), ("runabout-boat", PedalBoat.runabout))


CLEATS = {"sloep-boat": ((2.02, 0.0), (-2.08, 0.55), (-2.08, -0.55)), "swan-boat": ((-1.08, 0.48), (-1.08, -0.48)), "dragon-boat": ((-1.08, 0.48), (-1.08, -0.48)),
          "classic-boat": ((1.14, 0.0), (-1.10, 0.52), (-1.10, -0.52)),
          "runabout-boat": ((1.30, 0.0), (-1.30, 0.46), (-1.30, -0.46))}


def main():
    os.makedirs(OUT, exist_ok=True)
    for hi in (False, True):
        for name, fn in BOATS:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            k = PedalBoat(hi)
            fn(k)
            k.cleats(CLEATS[name])
            k.finish(os.path.join(OUT, name + ("-max" if hi else "") + ".glb"), before=weather)


main()

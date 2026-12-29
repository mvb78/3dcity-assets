"""Playground equipment, modelled from scratch: larch timber, steel, rope and rubber.

    blender -b --factory-startup -P scripts/build_playground.py

Writes models/playground/playground-<name>.glb (slim) and -max.glb (fine), vertex-coloured
(wood grain and ground shade baked in), without textures. Generic shapes of the usual German
kit, not copies of a maker's product.

Blender axes: z up, -y is the front (+z in glTF). Every piece stands on z 0.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "playground")

WOOD = 0xa8784a
WOOD_D = 0x6f4e31
ROOF = 0x8e4a35
STEEL = 0x9aa1a6
RED = 0xb04a38
BLUE = 0x3d6c8c
GREEN = 0x5d7f4a
YELLOW = 0xcf9a35
ROPE = 0x8c3b30
NET = 0xb59a6c
RUBBER = 0x26272a
SAND = 0xcdb184

LOD = 0
rng = random.Random(7)


def lin(c):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return Vector((f((c >> 16) & 255), f((c >> 8) & 255), f(c & 255)))


class Piece:
    def __init__(self):
        self.verts, self.faces, self.cols = [], [], []

    def add(self, verts, faces, colour, vary=0.10):
        base = lin(colour)
        k = 1 + (rng.random() - 0.5) * 2 * vary      # each board its own tone
        n = len(self.verts)
        for v in verts:
            v = Vector(v)
            grain = 1 + (rng.random() - 0.5) * vary
            shade = 0.62 + 0.38 * min(1.0, max(0.0, v.z) / 0.9)   # darker near the ground
            self.verts.append(v)
            self.cols.append(base * (k * grain * shade))
        self.faces += [[n + i for i in f] for f in faces]

    def tube(self, pts, r, colour, seg=None, vary=0.10, caps=True, r1=None):
        """A round bar along a polyline."""
        seg = seg or (10 if LOD == 0 else 5)
        if r < 0.03:
            seg = 5 if LOD == 0 else 3
        pts = [Vector(p) for p in pts]
        verts, faces = [], []
        side = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if side is None or abs(side.dot(d)) > 0.99:
                side = d.orthogonal().normalized()
            side = (side - d * side.dot(d)).normalized()
            up = d.cross(side)
            rad = r if r1 is None else r + (r1 - r) * i / (len(pts) - 1)
            for s in range(seg):
                a = s / seg * math.tau
                verts.append(p + (side * math.cos(a) + up * math.sin(a)) * rad)
        for i in range(len(pts) - 1):
            for s in range(seg):
                a, b = i * seg + s, i * seg + (s + 1) % seg
                faces.append([a, b, b + seg, a + seg])
        if caps:
            faces.append(list(range(seg))[::-1])
            faces.append([(len(pts) - 1) * seg + s for s in range(seg)])
        self.add(verts, faces, colour, vary)

    def box(self, size, at, colour, rot=(0, 0, 0), vary=0.10):
        sx, sy, sz = (s / 2 for s in size)
        m = (Matrix.Translation(at) @ Matrix.Rotation(rot[2], 4, "Z")
             @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X"))
        v = [m @ Vector((x, y, z)) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
        f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        self.add(v, f, colour, vary)

    def ring(self, centre, radius, r, colour, seg=None, squash=1.0):
        seg = seg or (24 if LOD == 0 else 12)
        c = Vector(centre)
        pts = [c + Vector((math.cos(i / seg * math.tau) * radius,
                           math.sin(i / seg * math.tau) * radius * squash, 0)) for i in range(seg + 1)]
        self.tube(pts, r, colour, seg=8 if LOD == 0 else 4, caps=False)

    def disc(self, centre, radius, h, colour, seg=None):
        seg = seg or (20 if LOD == 0 else 10)
        self.tube([Vector(centre), Vector(centre) + Vector((0, 0, h))], radius, colour, seg=seg, vary=0.05)

    def mound(self, centre, radius, h, colour):
        seg = 10 if LOD == 0 else 6
        c = Vector(centre)
        v = [c + Vector((math.cos(i / seg * math.tau) * radius * (0.85 + 0.3 * rng.random()),
                         math.sin(i / seg * math.tau) * radius * (0.85 + 0.3 * rng.random()), 0.005))
             for i in range(seg)]
        v += [c + (p - c) * 0.5 + Vector((0, 0, h * 0.75)) for p in v]
        v.append(c + Vector((0, 0, h)))
        f = []
        for i in range(seg):
            j = (i + 1) % seg
            f += [[i, j, seg + j, seg + i], [seg + i, seg + j, 2 * seg]]
        self.add(v, f, colour, 0.04)


def platform(p, hw, z):
    n = 6 if LOD == 0 else 3
    w = 2 * hw / n
    for i in range(n):
        p.box((w - 0.015, 2 * hw, 0.05), (-hw + w * (i + 0.5), 0, z), WOOD, vary=0.16)


def gable_roof(p, hw, z, rise, colour):
    """Two sides of overlapping boards and open gables."""
    over = hw + 0.18
    slope = math.atan2(rise, over)
    length = math.hypot(over, rise)
    n = 4 if LOD == 0 else 1
    for s in (-1, 1):
        for i in range(n):
            t = (i + 0.5) / n
            p.box((length / n + 0.04, 2 * over, 0.035),
                  (s * over * (1 - t), 0, z + rise * t + 0.012 * (i % 2)),
                  colour, rot=(0, s * slope, 0), vary=0.14)
    for y in (-hw, hw):
        p.tube([(-hw, y, z), (0, y, z + rise - 0.1), (hw, y, z)], 0.035, WOOD_D)


def slide(p):
    """A play tower with a gable roof, a ladder at the back and a curved chute."""
    hw, deck = 0.62, 1.35
    for x in (-hw, hw):
        for y in (-hw, hw):
            p.tube([(x, y, 0), (x, y, 2.55)], 0.07, WOOD)
    platform(p, hw, deck)
    for x in (-hw, hw):                                        # side walls of boards
        for i in range(6 if LOD == 0 else 3):
            step = 1.1 / (5 if LOD == 0 else 2)
            p.box((0.04, 0.13, 0.62), (x, -0.55 + i * step, deck + 0.42),
                  (RED, YELLOW, GREEN, BLUE)[i % 4] if x > 0 else WOOD, vary=0.06)
        p.tube([(x, -hw, deck + 0.8), (x, hw, deck + 0.8)], 0.035, WOOD_D)
    gable_roof(p, hw, 2.5, 0.62, ROOF)
    # ladder (back, +y)
    for x in (-0.28, 0.28):
        p.tube([(x, 1.35, 0), (x, hw, deck + 0.05)], 0.045, WOOD_D)
    for i in range(1, 6):
        t = i / 6
        p.tube([(-0.28, 1.35 - 0.73 * t, (deck + 0.05) * t), (0.28, 1.35 - 0.73 * t, (deck + 0.05) * t)],
               0.028, STEEL)
    # chute (front, -y): profile of the bed from the deck to the run-out
    prof = [(-0.6, 1.37), (-0.8, 1.34), (-1.1, 1.14), (-1.45, 0.86), (-1.8, 0.6), (-2.1, 0.42),
            (-2.4, 0.32), (-2.75, 0.3)]
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        a = math.atan2(z1 - z0, y1 - y0)
        length = math.hypot(y1 - y0, z1 - z0) + 0.015
        p.box((0.5, length, 0.03), (0, (y0 + y1) / 2, (z0 + z1) / 2), 0xb9c0c5, rot=(a, 0, 0), vary=0.03)
    for x in (-0.27, 0.27):
        p.tube([(x, y, z + 0.09) for y, z in prof], 0.04, RED, vary=0.03)
    p.tube([(0, -2.55, 0), (0, -2.55, 0.3)], 0.06, STEEL)


def a_frame(p, x, h, spread, r, colour):
    for y in (-spread, spread):
        p.tube([(x + math.copysign(0.12, x), y, 0), (x, y * 0.04, h)], r, colour)
    p.tube([(x + math.copysign(0.06, x), -spread * 0.52, h * 0.5),
            (x + math.copysign(0.06, x), spread * 0.52, h * 0.5)], r * 0.6, colour)


def chain(p, a, b):
    a, b = Vector(a), Vector(b)
    if LOD:
        p.tube([a, b], 0.012, STEEL)
        return
    n = int((b - a).length / 0.07)
    d = (b - a) / n
    for i in range(n):                                   # links as short alternating bars
        off = Vector((0.012, 0, 0)) if i % 2 else Vector((0, 0.012, 0))
        p.tube([a + d * i + off, a + d * (i + 1.15) - off], 0.008, STEEL, caps=False)


def swing(p):
    for x in (-1.55, 1.55):
        a_frame(p, x, 2.45, 0.85, 0.075, WOOD)
    p.tube([(-1.7, 0, 2.45), (1.7, 0, 2.45)], 0.07, STEEL)
    for x, seat in ((-0.65, RED), (0.65, BLUE)):
        for s in (-0.22, 0.22):
            chain(p, (x + s, 0, 2.42), (x + s, 0, 0.55))
            p.ring((x + s, 0, 2.45), 0.075, 0.015, RUBBER, seg=8)
        p.box((0.5, 0.2, 0.05), (x, 0, 0.52), RUBBER)
        p.box((0.52, 0.07, 0.055), (x, 0, 0.521), seat, vary=0.03)


def basketswing(p):
    for x in (-1.6, 1.6):
        a_frame(p, x, 2.5, 0.95, 0.085, WOOD)
    p.tube([(-1.75, 0, 2.5), (1.75, 0, 2.5)], 0.08, STEEL)
    z, r = 0.55, 0.65
    p.ring((0, 0, z), r, 0.065, ROPE)
    n = 7 if LOD == 0 else 3
    for i in range(1, n):                                        # woven nest
        o = -r + 2 * r * i / n
        h = math.sqrt(r * r - o * o)
        p.tube([(o, -h, z), (o, 0, z - 0.09), (o, h, z)], 0.014, NET, caps=False)
        p.tube([(-h, o, z), (0, o, z - 0.09), (h, o, z)], 0.014, NET, caps=False)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, y = math.cos(a) * r, math.sin(a) * r
        p.tube([(x, y, z), (math.copysign(0.5, x), 0, 2.48)], 0.022, ROPE)


def climb(p):
    """A rope pyramid on a steel mast."""
    top, foot = 2.7, 1.5
    p.tube([(0, 0, 0), (0, 0, top)], 0.075, STEEL)
    p.disc((0, 0, top), 0.11, 0.1, RED, seg=10)
    n = 8 if LOD == 0 else 4
    ends = [Vector((math.cos(i / n * math.tau) * foot, math.sin(i / n * math.tau) * foot, 0.08)) for i in range(n)]
    apex = Vector((0, 0, top - 0.05))
    for e in ends:
        p.tube([apex, e], 0.022, ROPE)
        p.tube([e * 1.04 - Vector((0, 0, 0.09)), e * 1.0 + Vector((0, 0, 0.04))], 0.07, WOOD_D)
    for t in (0.3, 0.52, 0.74, 0.92) if LOD == 0 else (0.4, 0.75):
        ring = [apex.lerp(e, t) for e in ends]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            p.tube([a, a.lerp(b, 0.5) - Vector((0, 0, 0.05)), b], 0.018, ROPE, caps=False)


def seesaw(p):
    for x in (-0.2, 0.2):
        p.tube([(x, 0, 0), (x, 0, 0.55)], 0.07, WOOD_D)
    p.tube([(-0.26, 0, 0.5), (0.26, 0, 0.5)], 0.045, STEEL)
    tilt = 0.15
    p.tube([(0, -1.65, 0.56 - 1.65 * tilt), (0, 1.65, 0.56 + 1.65 * tilt)], 0.1, WOOD)
    for s, colour in ((-1, RED), (1, BLUE)):
        y = s * 1.45
        z = 0.56 + y * tilt
        p.box((0.28, 0.38, 0.06), (0, y, z + 0.11), colour, rot=(math.atan(tilt), 0, 0), vary=0.03)
        h = y - s * 0.32
        hz = 0.56 + h * tilt
        p.tube([(-0.17, h, hz + 0.34), (-0.1, h, hz + 0.36), (0.1, h, hz + 0.36), (0.17, h, hz + 0.34)],
               0.022, STEEL)
        p.tube([(0, h, hz + 0.08), (0, h, hz + 0.36)], 0.025, STEEL)
        p.ring((0, s * 1.62, 0.07), 0.11, 0.06, RUBBER, seg=10)


def springy(p):
    """A rocking horse on a coil spring."""
    turns, n = 4.5, 90 if LOD == 0 else 36
    p.tube([(math.cos(i / n * turns * math.tau) * 0.11, math.sin(i / n * turns * math.tau) * 0.11,
             0.04 + 0.42 * i / n) for i in range(n + 1)], 0.022, RUBBER)
    p.disc((0, 0, 0), 0.17, 0.04, STEEL, seg=12)
    p.tube([(0, 0.32, 0.64), (0, 0.1, 0.62), (0, -0.2, 0.64), (0, -0.34, 0.68)], 0.14, YELLOW,
           vary=0.03)                                                               # body
    p.tube([(0, -0.26, 0.68), (0, -0.4, 0.94), (0, -0.44, 1.04)], 0.085, YELLOW, vary=0.03)   # neck
    p.tube([(0, -0.38, 1.08), (0, -0.6, 0.99)], 0.085, YELLOW, r1=0.055, vary=0.03)           # head
    for x in (-0.05, 0.05):
        p.tube([(x, -0.38, 1.12), (x * 1.4, -0.35, 1.24)], 0.028, WOOD_D, r1=0.006)
        p.disc((x * 1.55, -0.47, 1.05), 0.018, 0.03, RUBBER, seg=6)
    p.tube([(0, -0.3, 0.98), (0, -0.2, 0.82), (0, -0.17, 0.7)], 0.03, WOOD_D)                 # mane
    p.tube([(0, 0.34, 0.72), (0, 0.48, 0.66), (0, 0.52, 0.5)], 0.045, WOOD_D, r1=0.02)        # tail
    p.box((0.2, 0.3, 0.05), (0, 0.06, 0.77), RED, vary=0.03)                                  # saddle
    p.tube([(-0.2, -0.33, 0.9), (0.2, -0.33, 0.9)], 0.022, STEEL)
    p.tube([(-0.2, -0.05, 0.42), (0.2, -0.05, 0.42)], 0.025, STEEL)
    p.tube([(0, -0.05, 0.42), (0, -0.02, 0.55)], 0.03, STEEL)


def roundabout(p):
    p.disc((0, 0, 0.14), 1.05, 0.09, STEEL, seg=28 if LOD == 0 else 14)
    n = 8
    for i in range(n):
        a = i / n * math.tau
        p.box((0.82, 0.3, 0.025), (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.245), WOOD, rot=(0, 0, a), vary=0.18)
    p.ring((0, 0, 0.23), 1.05, 0.045, RED)
    p.tube([(0, 0, 0), (0, 0, 0.95)], 0.055, STEEL)
    p.ring((0, 0, 0.95), 0.34, 0.028, YELLOW)
    for i in range(4):
        a = i * math.pi / 2
        x, y = math.cos(a), math.sin(a)
        p.tube([(0, 0, 0.95), (x * 0.34, y * 0.34, 0.95)], 0.02, STEEL)
        p.tube([(x * 0.98, y * 0.98, 0.22), (x * 0.98, y * 0.98, 0.82), (x * 0.6, y * 0.6, 0.9),
                (x * 0.34, y * 0.34, 0.95)], 0.025, BLUE, vary=0.03)


def playhouse(p):
    hw, hd = 0.8, 0.65
    for x in (-hw, hw):
        for y in (-hd, hd):
            p.tube([(x, y, 0), (x, y, 1.3)], 0.06, WOOD_D)
    boards = 6 if LOD == 0 else 3
    bh = 1.2 / boards
    for i in range(boards):
        z = 0.08 + bh * (i + 0.5)
        p.box((2 * hw, 0.035, bh - 0.015), (0, hd, z), WOOD, vary=0.18)
        for x in (-hw, hw):
            if not 0.55 < z < 0.95:                                        # side windows
                p.box((0.035, 2 * hd, bh - 0.015), (x, 0, z), WOOD, vary=0.18)
            else:
                for y in (-0.48, 0.48):
                    p.box((0.035, 0.34, bh - 0.015), (x, y, z), WOOD, vary=0.18)
        for x in (-0.53, 0.53):                                            # the front, door open
            p.box((0.54, 0.035, bh - 0.015), (x, -hd, z), WOOD, vary=0.18)
    over = 0.85
    rise, slope = 0.6, math.atan2(0.6, hw + 0.15)
    length = math.hypot(hw + 0.15, rise)
    for s in (-1, 1):
        for i in range(4 if LOD == 0 else 1):
            n = 4 if LOD == 0 else 1
            t = (i + 0.5) / n
            p.box((length / n + 0.04, 2 * over, 0.035),
                  (s * (hw + 0.15) * (1 - t), 0, 1.3 + rise * t + 0.012 * (i % 2)),
                  GREEN, rot=(0, s * slope, 0), vary=0.14)
    for y in (-hd, hd):
        tri = [(-hw, y, 1.28), (hw, y, 1.28), (0, y, 1.82)]
        p.add(tri, [[0, 1, 2]], WOOD)
        p.add(tri, [[2, 1, 0]], WOOD)
    p.box((2 * hw - 0.1, 0.26, 0.05), (0, hd - 0.2, 0.34), WOOD_D)          # bench inside


def sandpit(p):
    """A low timber frame with seat boards and what children leave behind."""
    a = 1.5
    for y in (-a, a):
        p.tube([(-a - 0.1, y, 0.09), (a + 0.1, y, 0.09)], 0.11, WOOD, vary=0.14)
    for x in (-a, a):
        p.tube([(x, -a - 0.1, 0.11), (x, a + 0.1, 0.11)], 0.11, WOOD, vary=0.14)
    for x in (-a, a):
        for y in (-a, a):
            p.box((0.42, 0.42, 0.05), (x * 0.97, y * 0.97, 0.245), WOOD_D, rot=(0, 0, math.pi / 4))
    p.box((2.9, 2.9, 0.1), (0, 0, 0.05), SAND, vary=0.03)
    toys(p, 0.1)


def toys(p, z=0.0):
    p.mound((-0.5, 0.3, z), 0.55, 0.22, SAND)
    p.mound((0.55, -0.55, z), 0.3, 0.14, SAND)
    p.tube([(0.35, 0.35, z), (0.35, 0.35, z + 0.2)], 0.09, RED, r1=0.12, vary=0.02)
    p.ring((0.35, 0.35, z + 0.2), 0.12, 0.012, RED, seg=12)
    p.tube([(0.05, -0.2, z + 0.02), (0.3, -0.05, z + 0.03)], 0.018, BLUE)
    p.box((0.12, 0.09, 0.02), (0.36, -0.015, z + 0.035), BLUE, rot=(0, 0, 0.55), vary=0.02)


def balance(p):
    """A line of round timber on short stumps."""
    p.tube([(0.0, -1.55, 0.4), (0.04, 0, 0.38), (0.0, 1.55, 0.4)], 0.11, WOOD, vary=0.14)
    for y in (-1.3, 0, 1.3):
        p.tube([(0, y, 0), (0, y, 0.36)], 0.1, WOOD_D)
    for i, (x, y, h) in enumerate(((0.55, -1.1, 0.22), (0.75, -0.55, 0.34), (0.6, 0.05, 0.46), (0.78, 0.6, 0.3))):
        p.tube([(x, y, 0), (x, y, h)], 0.14, WOOD if i % 2 else WOOD_D)
        p.disc((x, y, h), 0.145, 0.012, NET, seg=12 if LOD == 0 else 7)


def zipwire(p):
    for y, h in ((8, 3.2), (-8, 2.6)):
        for x in (-0.7, 0.7):
            p.tube([(x, y + math.copysign(0.5, y), 0), (x * 0.08, y, h)], 0.085, WOOD)
        p.tube([(-0.42, y + math.copysign(0.3, y), h * 0.4), (0.42, y + math.copysign(0.3, y), h * 0.4)],
               0.05, WOOD_D)
    p.tube([(0, 8, 3.12), (0, 0, 2.62), (0, -8, 2.5)], 0.018, STEEL)
    p.box((0.14, 0.24, 0.1), (0, -2, 2.54), RED, vary=0.02)
    p.tube([(0, -2, 2.52), (0, -2, 0.9)], 0.018, ROPE)
    p.disc((0, -2, 0.84), 0.17, 0.07, RUBBER, seg=12)


def trampoline(p):
    p.disc((0, 0, 0), 1.2, 0.05, RUBBER, seg=28 if LOD == 0 else 14)
    p.disc((0, 0, 0.05), 0.82, 0.012, 0x45474c, seg=28 if LOD == 0 else 14)
    p.ring((0, 0, 0.055), 1.2, 0.05, BLUE)


def tree():
    """Vertex colours reach glTF through a colour attribute on a plain material."""
    mat = bpy.data.materials.new("play")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Color"
    mat.node_tree.links.new(attr.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return mat


PIECES = (slide, swing, basketswing, climb, seesaw, springy, roundabout, playhouse, sandpit, balance,
          zipwire, trampoline, toys)


def main():
    global LOD
    os.makedirs(OUT, exist_ok=True)
    for LOD in (0, 1):
        for fn in PIECES:
            if fn is toys:          # part of the sandpit, not a model of its own
                continue
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat = tree()
            rng.seed(fn.__name__)
            p = Piece()
            fn(p)
            name = f"playground-{fn.__name__}"
            me = bpy.data.meshes.new(name)
            me.from_pydata(p.verts, [], p.faces)
            attr = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
            for i, c in enumerate(p.cols):
                attr.data[i].color = (*c, 1.0)
            me.materials.append(mat)
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(40))
            bpy.context.collection.objects.link(bpy.data.objects.new(name, me))
            path = os.path.join(OUT, name + ("-max" if LOD == 0 else "") + ".glb")
            bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_cameras=False,
                                      export_lights=False, export_texcoords=False, export_animations=False)
            print(f"{name} lod{LOD}: {sum(len(f) - 2 for f in p.faces)} triangles", flush=True)


main()

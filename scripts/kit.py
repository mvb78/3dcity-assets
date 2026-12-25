"""Shared modelling kit for the self-built models (buses, cars, trains, fountains).

A Kit collects parts, each with one named material. `hull` lofts a closed skin whose panes,
lamps and doors are faces of the skin itself, `finish` joins everything by material and writes
the GLB. x = length, front +x; z = up; metres.
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

COL = {}       # name -> (linear base colour, roughness, metallic), filled by each script


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c, rough, metal = COL[name]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


class Kit:
    role = {}              # material -> role, the first part of the node name

    def __init__(self, hi):
        self.hi = hi
        self.objs = []

    # ---------------------------------------------------------------- primitives
    def add(self, bm, mat, tag="", smooth=35):
        me = bpy.data.meshes.new("m")
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(f"{mat}{tag}", me)
        bpy.context.collection.objects.link(ob)
        if isinstance(mat, str):
            me.materials.append(material(mat))
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
        self.objs.append(ob)
        return ob

    def box(self, mat, size, loc, bevel=0.0, rot=None, seg=None, tag=""):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg or (3 if self.hi else 1),
                            affect="EDGES", profile=0.5)
        M = Matrix.Translation(loc)
        if rot:
            M = M @ Matrix.Rotation(rot[1], 4, rot[0])
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
        return self.add(bm, mat, tag)

    def lathe(self, mat, profile, loc, side, n, tag=""):
        """Revolve (radius, outward offset) around y; side = +1/-1 is the outer face."""
        bm = bmesh.new()
        rings = []
        for r, o in profile:
            if r < 1e-6:
                rings.append([bm.verts.new((0, o * side, 0))])
            else:
                rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), o * side, r * math.sin(2 * math.pi * i / n)))
                              for i in range(n)])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                vs = [a[0], b[i], b[j]] if len(a) == 1 else [a[i], a[j], b[0]] if len(b) == 1 else [a[i], a[j], b[j], b[i]]
                bm.faces.new(vs)
        # An open surface has no inside for recalc_face_normals to find: turn it so that the
        # widest ring faces away from the axle (tyre) or the disc faces outwards (rim, hub, bolt).
        bm.normal_update()
        if len(profile) > 2 and profile[0][0] == profile[-1][0]:
            f = max(bm.faces, key=lambda q: math.hypot(q.calc_center_median().x, q.calc_center_median().z))
            c = f.calc_center_median()
            wrong = f.normal.x * c.x + f.normal.z * c.z < 0
        else:
            wrong = sum(f.normal.y * side * f.calc_area() for f in bm.faces) < 0
        if wrong:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
        return self.add(bm, mat, tag)

    def cyl(self, mat, r, depth, loc, axis="Z", n=None, r2=None, tag=""):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n or (24 if self.hi else 10), radius1=r, radius2=r if r2 is None else r2, depth=depth)
        if axis != "Z":
            bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2, 3, "Y" if axis == "X" else "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
        return self.add(bm, mat, tag)

    def rod(self, mat, a, b, r, n=None, r2=None, tag=""):
        """Round bar from a to b."""
        a, b = Vector(a), Vector(b)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n or (10 if self.hi else 6), radius1=r, radius2=r if r2 is None else r2, depth=(b - a).length)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=bm.verts)
        return self.add(bm, mat, tag)

    def prism(self, mat, prof, x0, x1):
        """Outline (y, z) extruded along x."""
        bm = bmesh.new()
        a = [bm.verts.new((x0, y, z)) for y, z in prof]
        b = [bm.verts.new((x1, y, z)) for y, z in prof]
        n = len(prof)
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
        bm.faces.new(a)
        bm.faces.new(b)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat)

    def side_prism(self, mat, pts, half, y=0.0):
        """Outline (x, z) extruded across to +-half around y."""
        bm = bmesh.new()
        a = [bm.verts.new((x, y - half, z)) for x, z in pts]
        b = [bm.verts.new((x, y + half, z)) for x, z in pts]
        n = len(pts)
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
        bm.faces.new(a)
        bm.faces.new(b)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.add(bm, mat)

    # ---------------------------------------------------------------- skin
    def hull(self, w, levels, xs, x0, x1, r0, r1, classify, insets, names, crown0=0.0, crown1=0.0, yk=0.56, cuts=(), after=None, rim="black", n_arc=None):
        """Loft a closed skin through `levels` = (z, inset of the sides, offset front, offset rear).

        The outline in plan is a rectangle with corner radii r0 (rear) and r1 (front), vertical
        edges at `xs` on the flanks and at 0, +-yk on the ends. `classify(mid, side, k, count,
        za, zb)` names the material of a face and, for a pane, the group it is set back with:
        "mat" or ("mat", key); insets[key[0]] = (frame width, depth). `cuts` are planes
        (point, normal, materials) sliced through the skin, `after` recolours the pieces.
        """
        n_arc = n_arc or (6 if self.hi else 3)
        xs = sorted(xs)
        bm = bmesh.new()
        rings = []
        arc = [math.pi / 2 * i / n_arc for i in range(n_arc + 1)]
        for z, inset, fx, rx in levels:
            hw = w - inset
            f, b = x1 + fx, x0 + rx
            bend = lambda y, c, r: c * (1 - (y / w) ** 2) - c * (1 - ((hw - r) / w) ** 2)
            # Towards the roof the ends lean in; the outermost edges follow instead of folding over.
            lim = [min(max(x, b + r0 + 0.012 * (i + 1)), f - r1 - 0.012 * (len(xs) - i)) for i, x in enumerate(xs)]
            k = min(yk, hw - max(r0, r1) - 0.02)
            pts = [(x, -hw) for x in lim]
            pts += [(f - r1 + r1 * math.sin(a), -hw + r1 - r1 * math.cos(a)) for a in arc]
            pts += [(f + bend(y, crown1, r1), y) for y in (-k, 0, k)]
            pts += [(f - r1 + r1 * math.cos(a), hw - r1 + r1 * math.sin(a)) for a in arc]
            pts += [(x, hw) for x in reversed(lim)]
            pts += [(b + r0 - r0 * math.sin(a), hw - r0 + r0 * math.cos(a)) for a in arc]
            pts += [(b - bend(y, crown0, r0), y) for y in (k, 0, -k)]
            pts += [(b + r0 - r0 * math.cos(a), -hw + r0 - r0 * math.sin(a)) for a in arc]
            rings.append([bm.verts.new((x, y, z)) for x, y in pts])
        part = []
        for name, cnt in [("R", len(xs)), ("FR", n_arc + 1), ("F", 3), ("FL", n_arc + 1), ("L", len(xs)), ("BL", n_arc + 1), ("B", 3), ("BR", n_arc + 1)]:
            part += [(name, i, cnt) for i in range(cnt)]
        L = bm.faces.layers.int.new("mat")
        idx = {m: i for i, m in enumerate(names)}
        groups = {}
        n = len(rings[0])
        for li in range(len(levels) - 1):
            for i in range(n):
                j = (i + 1) % n
                f = bm.faces.new([rings[li][i], rings[li][j], rings[li + 1][j], rings[li + 1][i]])
                got = classify(f.calc_center_median(), *part[i], levels[li][0], levels[li + 1][0])
                mat, key = got if isinstance(got, tuple) else (got, None)
                f[L] = idx[mat]
                if key:
                    groups.setdefault(key, (mat, []))[1].append(f)
        top, bot = bm.faces.new(rings[-1]), bm.faces.new(list(reversed(rings[0])))
        top[L] = idx[classify(top.calc_center_median(), "T", 0, 1, levels[-1][0], levels[-1][0])]
        bot[L] = idx[classify(bot.calc_center_median(), "U", 0, 1, levels[0][0], levels[0][0])]
        bm.normal_update()
        # Livery: a clean cut through the skin instead of plates on top of it.
        for co, no, mats in cuts:
            fs = [f for f in bm.faces if f[L] in [idx[m] for m in mats] and abs(f.normal.y) > 0.5]
            geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-4)
        if after:
            for f in bm.faces:
                f[L] = idx[after(names[f[L]], f.calc_center_median())]
        bm.normal_update()
        # Panes and lamps: a rubber frame, then the pane set back behind it.
        for key, (mat, fs) in groups.items():
            fs = [f for f in fs if f.is_valid]
            t, d = insets[key[0]]
            res = bmesh.ops.inset_region(bm, faces=fs, thickness=t, depth=0, use_even_offset=True, use_boundary=True)
            for f in res["faces"]:
                f[L] = idx[rim]
            if self.hi and d:
                res = bmesh.ops.inset_region(bm, faces=fs, thickness=0.004, depth=d, use_even_offset=True, use_boundary=True)
                for f in res["faces"]:
                    f[L] = idx[rim]
            for f in fs:
                f[L] = idx[mat]
        return self.skin(bm, L, names)

    def skin(self, bm, L, names, smooth=32):
        for f in bm.faces:
            f.material_index = f[L]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("shell")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("shell", me)
        bpy.context.collection.objects.link(ob)
        for m in names:
            me.materials.append(material(m))
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
        self.objs.append(ob)
        return ob

    def cut_arch(self, ob, x, y, z, r, depth, mat="black", n=None, smooth=32):
        """Cut a wheel arch out of a closed skin; the cut walls become the dark well."""
        bm = bmesh.new()
        n = n or (48 if self.hi else 20)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=depth)
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(x, y, z), verts=bm.verts)
        cm = bpy.data.meshes.new("cut")
        bm.to_mesh(cm)
        bm.free()
        cm.materials.append(material(mat))
        co = bpy.data.objects.new("cut", cm)
        bpy.context.collection.objects.link(co)
        md = ob.modifiers.new("arch", "BOOLEAN")
        md.object, md.operation, md.solver, md.material_mode = co, "DIFFERENCE", "EXACT", "TRANSFER"
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(co)
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(smooth))

    # ---------------------------------------------------------------- output
    def finish(self, path, before=None):
        """Join by material and wheel, name the nodes by role, export; `before` may touch the parts."""
        buckets = {}
        for ob in self.objs:
            bpy.context.view_layer.objects.active = ob
            for md in list(ob.modifiers):
                bpy.ops.object.modifier_apply(modifier=md.name)
            me = ob.data
            tag = ob.name.split("@")[1].split(".")[0] if "@" in ob.name else ""
            bm = bmesh.new()
            bm.from_mesh(me)
            for mi, m in enumerate(me.materials):
                if m and any(f.material_index == mi for f in bm.faces):
                    buckets.setdefault((m.name.split(".")[0], tag), []).append((ob, mi))
            bm.free()
        tris = 0
        made = []
        for (mat, tag), srcs in sorted(buckets.items()):
            copies = []
            for ob, mi in srcs:
                c = ob.copy()
                c.data = ob.data.copy()
                bpy.context.collection.objects.link(c)
                bm = bmesh.new()
                bm.from_mesh(c.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != mi], context="FACES")
                for f in bm.faces:
                    f.material_index = 0
                bm.to_mesh(c.data)
                bm.free()
                c.data.materials.clear()
                c.data.materials.append(material(mat))
                copies.append(c)
            bpy.ops.object.select_all(action="DESELECT")
            for c in copies:
                c.select_set(True)
            bpy.context.view_layer.objects.active = copies[0]
            if len(copies) > 1:
                bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active
            o.name = f"wheel-{mat}-{tag}" if tag else f"{self.role.get(mat, 'matte')}-{mat}"
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
            made.append(o)
        for ob in self.objs:
            bpy.data.objects.remove(ob)
        if before:
            before(made)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_texcoords=False)
        print(f"MODEL {os.path.basename(path)} tris={tris} nodes={len(made)} bytes={os.path.getsize(path)}")

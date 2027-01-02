"""Modelling helpers for tools/prepare.py, from the AE86 Trueno mod. raw holds the source objects by name."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
raw = {}
col = None

def mat(name, rgb, metallic=0., smooth=.4, a=1., tex="", emission=0.):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, a)
    m["metallic"], m["smoothness"], m["emission"], m["texture"] = metallic, smooth, emission, tex
    m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = 1 - smooth; b.inputs["Alpha"].default_value = a
    return m

def islands(bm):
    left = set(bm.faces); out = []
    while left:
        st = [left.pop()]; part = [st[0]]
        while st:
            for e in st.pop().edges:
                for g in e.link_faces:
                    if g in left: left.discard(g); st.append(g); part.append(g)
        out.append(part)
    return out

def cut(name, want, per_island=True):
    """Moves the faces `want` picks out of raw[name] into a new object. want(lo, hi) for islands, want(face) else."""
    src = raw[name]; bm = bmesh.new(); bm.from_mesh(src.data)
    if per_island:
        w = bm.copy(); bmesh.ops.remove_doubles(w, verts=w.verts, dist=1e-5)
        # Weld on a copy only to find what belongs together; the original keeps its split normals.
        boxes = []
        for part in islands(w):
            co = [v.co for f in part for v in f.verts]
            lo = Vector([min(c[i] for c in co) for i in range(3)]); hi = Vector([max(c[i] for c in co) for i in range(3)])
            if want(lo, hi): boxes.append({tuple(round(x, 4) for x in f.calc_center_median()) for f in part})
        picked = set().union(*boxes) if boxes else set()
        faces = [f for f in bm.faces if tuple(round(x, 4) for x in f.calc_center_median()) in picked]
        w.free()
    else:
        faces = [f for f in bm.faces if want(f)]
    assert faces, "nothing picked from " + name
    idx = {f.index for f in faces}; bm.free()
    new = src.copy(); new.data = src.data.copy(); col.objects.link(new)
    for o, drop in ((new, lambda i: i not in idx), (src, lambda i: i in idx)):
        b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[f for f in b.faces if drop(f.index)], context="FACES"); b.to_mesh(o.data); b.free()
    return new

def paint(o, name):
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials[name])
    for p in o.data.polygons: p.material_index = 0
    if name != "atlas" and o.data.uv_layers:
        uv = o.data.uv_layers.active.data
        uv.foreach_set("uv", np.zeros(len(uv) * 2, dtype=np.float32))
    return o

def join(name, objs):
    for o in objs:
        if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active.name = "UVMap"
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; return objs[0]

def dup(o, name):
    n = o.copy(); n.data = o.data.copy(); n.name = name; col.objects.link(n); return n

def pivot(o, at, parent=None):
    at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.parent = parent
    o.location = at - (parent.location if parent else Vector()); return o

def simplify(o, ratio, keep=""):
    """keep: a vertex group that stays as it is; the ratio then holds for the rest."""
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio
    if keep in o.vertex_groups:
        g = o.vertex_groups[keep].index; safe = {v.index for v in o.data.vertices if any(q.group == g for q in v.groups)}; n = sum(len(p.vertices) - 2 for p in o.data.polygons); s = sum(len(p.vertices) - 2 for p in o.data.polygons if all(i in safe for i in p.vertices))
        m.vertex_group, m.invert_vertex_group, m.vertex_group_factor, m.ratio = keep, True, 1000, (s + (n - s) * ratio) / n
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="d"); return o

def weld(o, d=1e-4, angle=35):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bm.to_mesh(o.data); bm.free()
    if o.data.has_custom_normals:
        bpy.context.view_layer.objects.active = o; bpy.ops.mesh.customdata_custom_splitnormals_clear()
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(angle)); return o

def flatten(o, angle):
    """Merges faces that lie in one plane, material by material: keeps every visible line of the body."""
    m = o.modifiers.new("d", "DECIMATE"); m.decimate_type = "DISSOLVE"; m.angle_limit = math.radians(angle); m.delimit = {"MATERIAL", "UV"}
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="d")
def solid(name, material, verts, faces, bevel=0., uv=None, smooth=40):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); o = bpy.data.objects.new(name, me); col.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", profile=.6, clamp_overlap=True)
    bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials[material]); l = me.uv_layers.new(name="UVMap")
    if uv:
        for d in l.data: d.uv = uv
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth)); return o

def block(name, material, lo, hi, bevel=0., uv=None, rot=None, shear=0.):
    (a, b, c), (d, e, f) = lo, hi
    v = [(x, y + shear * (z - c), z) for z in (c, f) for y in (b, e) for x in (a, d)]
    if rot:
        p = Vector(rot[0]); R = Matrix.Rotation(math.radians(rot[1]), 3, "X"); v = [tuple(R @ (Vector(q) - p) + p) for q in v]
    return solid(name, material, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], bevel, uv)

def sweep(name, material, path, profile, uv=None):
    """profile points (out, up) carried along path points (x, y, z, outward dir)."""
    v = [(p[0] + p[3][0] * o, p[1] + p[3][1] * o, p[2] + u) for p in path for o, u in profile]; n = len(profile)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(path) - 1) for j in range(n)]
    f += [tuple(range(n)), tuple((len(path) - 1) * n + j for j in range(n))]
    return solid(name, material, v, f, uv=uv)

def lathe(name, material, profile, n=32):
    """profile: (x, radius) pairs turned around the axle."""
    m = len(profile); v = [(x, r * math.cos(a), r * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n)) for x, r in profile]
    return solid(name, material, v, [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(n) for j in range(m)])

def cut_in(o, line, take=False):
    """Cuts a hole into the sheet o, seen from the front (along y); line is its convex outline of (x, z). Gives the hole's edge in order. take: keeps the piece instead."""
    n = len(line); mid = Vector((sum(p[0] for p in line) / n, 0, sum(p[1] for p in line) / n)); bm = bmesh.new(); bm.from_mesh(o.data)
    within = {f for f in bm.faces if f.normal.y < -.02 and min(v.co.y for v in f.verts) < .62 and max(v.co.x for v in f.verts) > min(p[0] for p in line) and min(v.co.x for v in f.verts) < max(p[0] for p in line) and max(v.co.z for v in f.verts) > min(p[1] for p in line) and min(v.co.z for v in f.verts) < max(p[1] for p in line)}
    for a, b in zip(line, line[1:] + line[:1]):
        at, way = Vector((a[0], 0, a[1])), Vector((b[1] - a[1], 0, a[0] - b[0])).normalized(); way = way if (mid - at).dot(way) > 0 else -way
        # in order, or every run cuts a slightly different mesh
        bm.faces.index_update(); bm.edges.index_update(); bm.verts.index_update(); by = lambda q: q.index; was = set(bm.faces); bmesh.ops.bisect_plane(bm, geom=sorted(within, key=by) + sorted({e for f in within for e in f.edges}, key=by) + sorted({v for f in within for v in f.verts}, key=by), plane_co=at, plane_no=way, dist=1e-6)
        within = {f for f in (within & set(bm.faces)) | (set(bm.faces) - was) if (f.calc_center_median() - at).dot(way) > 0}
    rim = {e for f in within for e in f.edges if sum(g in within for g in e.link_faces) == 1}; start = min((v for e in rim for v in e.verts), key=lambda v: (v.co.x, v.co.z)); e = next(q for q in start.link_edges if q in rim); loop = [start]; v = e.other_vert(start); rim.discard(e)
    while v is not loop[0]: loop.append(v); e = next(q for q in v.link_edges if q in rim); rim.discard(e); v = e.other_vert(v)
    assert not rim, "the hole is not one piece"
    edge = [v.co.copy() for v in loop]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f in within) != take], context="FACES"); bm.to_mesh(o.data); bm.free(); return edge

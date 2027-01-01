"""Writes the objects of a Blender scene as rx7.bin for the mod (read by src/CarFile.cs).

Scene convention: x right, y forward, z up, metres, z=0 is the road. Unity wants y up and z forward.
Object names are node names; materials carry the custom properties metallic, smoothness, emission, texture."""
import struct
import bpy

def _s(t):
    b = t.encode("utf-8")
    return struct.pack("<i", len(b)) + b

def _srgb(c):
    """Blender's colour numbers are linear, Unity's are sRGB."""
    return 12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055

def _mesh(o, dg):
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    uv = me.uv_layers.active
    nor = me.corner_normals
    verts, index, subs = [], {}, {}
    # A mirrored object would come out inside out.
    flip = o.matrix_world.determinant() < 0
    for t in me.loop_triangles:
        name = o.material_slots[t.material_index].material.name if o.material_slots else "black"
        tri = []
        for l in t.loops:
            c = me.vertices[me.loops[l].vertex_index].co
            n = nor[l].vector
            u = uv.data[l].uv if uv else (0.0, 0.0)
            k = (round(c.x, 5), round(c.y, 5), round(c.z, 5), round(n.x, 3), round(n.y, 3), round(n.z, 3), round(u[0], 5), round(u[1], 5))
            if k not in index:
                index[k] = len(verts)
                verts.append(k)
            tri.append(index[k])
        if len(set(tri)) == 3:
            subs.setdefault(name, []).extend(tri if flip else tri[::-1])
    ev.to_mesh_clear()
    return verts, subs

def write(path, objects, textures, base=None):
    """objects: parents before children. textures: {name: png path}. With base, only the parts that differ from that file are written."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = [b"RX7F", struct.pack("<i", 1), struct.pack("<i", len(textures))]
    for name, png in textures.items():
        data = open(png, "rb").read()
        out += [_s(name), struct.pack("<i", len(data)), data]
    parts = [(o,) + (_mesh(o, dg) if o.type == "MESH" else ([], {})) for o in objects]
    used = sorted({m for _, _, subs in parts for m in subs})
    out.append(struct.pack("<i", len(used)))
    for name in used:
        m = bpy.data.materials[name]
        out.append(_s(name) + _s(m.get("texture", "")) + struct.pack("<7f", *map(_srgb, m.diffuse_color[:3]), m.diffuse_color[3], m.get("metallic", 0.0), m.get("smoothness", 0.4), m.get("emission", 0.0)))
    names, head, made = [o.name for o in objects], out, []
    for o, verts, subs in parts:
        out = []
        p, q = o.location, o.rotation_quaternion if o.rotation_mode == "QUATERNION" else o.rotation_euler.to_quaternion()
        out += [_s(o.name), struct.pack("<i", names.index(o.parent.name) if o.parent else -1)]
        out.append(struct.pack("<7f", p.x, p.z, p.y, -q.x, -q.z, -q.y, q.w))
        out.append(struct.pack("<i", len(verts)))
        out.append(b"".join(struct.pack("<3f", v[0], v[2], v[1]) for v in verts))
        out.append(b"".join(struct.pack("<3f", v[3], v[5], v[4]) for v in verts))
        out.append(b"".join(struct.pack("<2f", v[6], v[7]) for v in verts))
        out.append(struct.pack("<i", len(subs)))
        for name, idx in subs.items():
            out += [_s(name), struct.pack("<i", len(idx)), struct.pack("<%di" % len(idx), *idx)]
        made.append(b"".join(out))
    if base:
        old = open(base, "rb").read()
        new = [(n, p) for n, p in textures.items() if _s(n) + struct.pack("<i", len(open(p, "rb").read())) not in old]; mats = [m for m in head[-len(used):] if m not in old]
        head = [b"RX7F", struct.pack("<2i", 1, len(new))] + [_s(n) + struct.pack("<i", len(open(p, "rb").read())) + open(p, "rb").read() for n, p in new] + [struct.pack("<i", len(mats))] + mats
        made = [m for m in made if m not in old]
    open(path, "wb").write(b"".join(head + [struct.pack("<i", len(made))] + made))
    print("wrote %s: %d of %d nodes, %d triangles" % (path, len(made), len(parts), sum(len(i) // 3 for _, _, s in parts for i in s.values())))

"""Ver. 2's body: an RE Amemiya wide kit, modelled from photos of real cars and the user's pictures. Called by tools/prepare.py --wide.
Everything here is in the game's metres; the car's own objects are in prepare.py's units, which are G times smaller."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.geometry import delaunay_2d_cdt
import kit
from kit import *
G = 1.10
FRONT, REAR, AXLE = 1.338, -1.334, .3575          # wheel centres
STEP_Z, DOOR = .545, .605                          # the fender's lower edge behind the front wheel; the door's front edge
TRACK = {"f": .030, "r": .045}                    # the wheels' way out
CUT_F = .405                                      # the front bumper is new below this height

def sm(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def spline(pts, n):
    """Catmull-Rom through the points, n steps each."""
    p = [Vector(q) for q in pts]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n; a, b, c, d = p[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]
def bulge(p):
    """How far the sheet metal moves out: front fenders wide and round as the kit's, the quarter panels only a little under the flare."""
    x = abs(p.x); f = .040 * (1 - sm(.44, .70, math.hypot(p.y - FRONT, p.z - AXLE))) * sm(.74, .92, x)
    return f + .012 * (1 - sm(.44, .72, math.hypot(p.y - REAR, p.z - AXLE))) * sm(.80, .94, x)
def widen(o):
    """Moves the body's metal out by bulge() and turns its normals with it, or the stock car's shading stays on the new shape."""
    me = o.data; push = lambda p: math.copysign(bulge(p), p.x); new = []; e = 1e-3
    for l, n in zip(me.loops, me.corner_normals):
        p = me.vertices[l.vertex_index].co * G; n = n.vector.copy(); b = push(p); g = Vector([(push(p + d) - b) / e for d in (Vector((e, 0, 0)), Vector((0, e, 0)), Vector((0, 0, e)))])
        new.append((n - g * (n.x / max(.3, 1 + g.x))).normalized())
    for v in me.vertices: v.co.x += push(v.co * G) / G
    me.normals_split_custom_set(new)
def surface(name, material, grid, wrap=False, smooth=40, out=None):
    """A sheet through rows of points. It faces away from the car's middle line, or towards `out`."""
    n = len(grid[0]); v = [tuple(q) for r in grid for q in r]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(grid) - 1) for j in range(n if wrap else n - 1)]
    o = solid(name, material, v, f, smooth=smooth); s = 0
    for q in o.data.polygons: s += q.area * (q.normal.dot(out) if out else q.normal.x * (1 if q.center.x > 0 else -1))
    if s < 0: o.data.flip_normals()
    return o
def plate(name, material, grid, thick, **k):
    """The same with a thickness, straight down the surface's normal."""
    o = surface(name, material, grid, **k); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = thick; m.offset = -1
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="s"); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
def prism(name, material, poly, holes, x0, x1, bevel=0.):
    """A flat plate standing along the car: outline and holes in (y, z), from x0 to x1."""
    loops = [poly] + holes; v2, e = [], []
    for l in loops: n = len(v2); v2 += [Vector(q) for q in l]; e += [(n + i, n + (i + 1) % len(l)) for i in range(len(l))]
    co, _, fs, *_ = delaunay_2d_cdt(v2, e, [], 0, 1e-6); mid = lambda f: sum((co[i] for i in f), Vector((0, 0))) / len(f)
    fs = [f for f in fs if inside(poly, mid(f)) and not any(inside(h, mid(f)) for h in holes)]; n = len(co)
    return solid(name, material, [(x, c.x, c.y) for x in (x0, x1) for c in co], [tuple(f) for f in fs] + [tuple(i + n for i in f) for f in fs] + [(a, b, b + n, a + n) for a, b in e], bevel)
def inside(poly, p):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0: c = not c
    return c
def rounded(pts, r, n=5):
    """The polygon with its corners rounded."""
    out = []; m = len(pts)
    for i in range(m):
        a, b, c = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % m]); d = min(r, (a - b).length * .45, (c - b).length * .45); p, q = b + (a - b).normalized() * d, b + (c - b).normalized() * d
        out += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in [k / n for k in range(n + 1)]]
    return out
def ring(c, r, n=20): return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def grown(poly, d):
    """The outline moved outwards by d."""
    m = len(poly); area = sum(poly[i][0] * poly[(i + 1) % m][1] - poly[(i + 1) % m][0] * poly[i][1] for i in range(m)); k = 1 if area > 0 else -1; out = []
    for i in range(m):
        t = (Vector(poly[(i + 1) % m]) - Vector(poly[i - 1])).normalized(); out.append((poly[i][0] + t.y * d * k, poly[i][1] - t.x * d * k))
    return out
def weave(o):
    """Lays the carbon picture over the part, seen from the side it faces; one tile is 8 cm."""
    uv = (o.data.uv_layers.active or o.data.uv_layers.new(name="UVMap")).data; names = [m.name for m in o.data.materials]
    for q in o.data.polygons:
        if names[q.material_index] != "carbon": continue
        n = [abs(c) for c in q.normal]; a = n.index(max(n)); i, j = ((1, 2), (0, 2), (0, 1))[a]
        for l in q.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = (c[i] / .08, c[j] / .08)
    return o
def both_sides(make):
    return [o for k in (-1, 1) for o in make(k)]

# ---- bumpers: a sheet over (way along the outline, height), with openings that have rounded lips and walls ------------------------------
class Outline:
    """The car's outline at one height, from the middle round to the wheel arch; the same on both sides."""
    def __init__(self, tree, z, mid_y, end_y):
        pts, way = [], 1 if end_y > 0 else -1
        for i in range(0, 241):
            a = math.pi / 2 * i / 240 * 1.15; d = Vector((math.sin(a), math.cos(a) * way, 0)); hits = []
            for k in (-1, 1):
                e = Vector((d.x * k, d.y, 0)); h = tree.ray_cast(Vector((0, mid_y, z)) + e * 3, -e)[0]
                if h: hits.append((h - Vector((0, mid_y, z))).length)
            if not hits: continue
            p = Vector((0, mid_y, 0)) + d * (sum(hits) / len(hits))
            if p.y * way < end_y * way: break
            pts.append(Vector((p.x, p.y)))
        self.raw = pts; at = [0.]
        for p, q in zip(pts, pts[1:]): at.append(at[-1] + (q - p).length)
        self.at, self.long, self.way = at, at[-1], way
        u = np.linspace(0, self.long, 200); X, Y = (np.interp(u, at, [p[i] for p in pts]) for i in (0, 1))
        self.fine = u, X, Y; k = np.exp(-.5 * (np.arange(-18, 19) / 8) ** 2); k /= k.sum()
        soft = lambda v, odd: np.convolve(np.concatenate([(-1 if odd else 1) * v[18:0:-1], v, 2 * v[-1] - v[-2:-20:-1]]), k, "valid")
        self.soft = u, soft(X, True), soft(Y, False)
    def at_(self, u, which):
        g, X, Y = which; s = 1 if u >= 0 else -1; u = abs(u); return Vector((s * np.interp(u, g, X), np.interp(u, g, Y)))
    def point(self, u, fade):
        """Exactly the cut edge at fade 0, its smoothed line at 1."""
        return self.at_(u, self.fine).lerp(self.at_(u, self.soft), fade)
    def normal(self, u):
        t = self.at_(u + .012, self.soft) - self.at_(u - .012, self.soft); n = Vector((-t.y, t.x)).normalized(); return n if n.y * self.way + abs(n.x) * .5 > 0 and n.dot(self.at_(u, self.soft) - Vector((0, 1.0 * self.way))) > 0 else -n
    def u_of(self, x): return float(np.interp(x, self.soft[1], self.soft[0]))

def net(poly, rims, step):
    """Triangles between an outline and its holes, with points about `step` apart in between."""
    v, e = [], []
    for l in [poly] + rims: n = len(v); v += [Vector(q) for q in l]; e += [(n + i, n + (i + 1) % len(l)) for i in range(len(l))]
    edge = lambda p, l: min((Vector(q) - p).length for q in l)
    lo, hi = [min(q[i] for q in poly) for i in (0, 1)], [max(q[i] for q in poly) for i in (0, 1)]
    for i in range(int((hi[0] - lo[0]) / step) + 1):
        for j in range(1, int((hi[1] - lo[1]) / step / .79) + 1):
            p = Vector((lo[0] + i * step + (j % 2) * step / 2, hi[1] - j * step * .79))
            if inside(poly, p) and edge(p, poly) > step * .34 and not any(inside(r, p) or edge(p, r) < step * .32 for r in rims): v.append(p)
    co, _, fs, *_ = delaunay_2d_cdt(v, e, [], 0, 1e-6); mid = lambda f: sum((co[i] for i in f), Vector((0, 0))) / len(f)
    fs = [tuple(f) for f in fs if inside(poly, mid(f)) and not any(inside(r, mid(f)) for r in rims)]
    return co, fs
def ahead(made, way):
    """Every piece looks away from the car, walls towards the middle of their opening."""
    for o in made:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); s = 0; m = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        for f in bm.faces:
            c = f.calc_center_median(); to = Vector((c.x * .4, way, 0))
            if o.name.startswith(("wall", "lip")): to = (m - c) + (Vector((0, way * .02, 0)) if o.name.startswith("lip") else Vector())
            s += f.normal.dot(to) * f.calc_area()
        if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free()
    return made
def opening(place, line, h, r, depth, lid):
    """A hole's rounded lip, its wall and what closes it at the back."""
    c = sum((Vector(q) for q in h), Vector((0, 0))) / len(h); n = line.normal(c.x); back = Vector((-n.x * .35, -n.y, 0)).normalized(); rim = grown(h, r)
    rows = [[place(*q) for q in rim]] + [[place(rim[i][0] + (h[i][0] - rim[i][0]) * a, rim[i][1] + (h[i][1] - rim[i][1]) * a) + back * r * b for i in range(len(h))] for a, b in ((.45, .12), (.8, .40), (1, 1))]
    wall = [[place(*q) + back * r for q in h], [place(*q) + back * depth for q in h]]
    return [surface("lip", "paint", [q + [q[0]] for q in rows], smooth=60), surface("wall", "paint", [q + [q[0]] for q in wall], smooth=60)] + ([solid("cap", lid, [tuple(q) for q in wall[1]], [tuple(range(len(h)))])] if lid else [])
def bumper(name, line, top, low, out, holes, depth, cap):
    """low: the lower edge from the wheel to the middle as (u, z); out(u, z): how far the sheet stands off the outline. holes: (outline in (u, z), radius
    of the lip)."""
    L = line.long; us = [-L + 2 * L * i / 64 for i in range(65)]; end = low[0][1]
    def place(u, z): f = sm(0, .06, top - z); p, n = line.point(u, f), line.normal(u); d = out(abs(u), z); return Vector((p.x + n.x * d, p.y + n.y * d, z))
    under = low + [(-u, z) for u, z in reversed(low) if u > 1e-6]
    poly = [(u, top) for u in us] + [(L, lerp(top, end, i / 6)) for i in range(1, 6)] + under + [(-L, lerp(end, top, i / 6)) for i in range(1, 6)]
    co, fs = net(poly, [grown(h, r) for h, r in holes], .038)
    made = [solid(name, "paint", [tuple(place(*c)) for c in co], fs, smooth=50)]
    for (h, r), lid in zip(holes, cap): made += opening(place, line, h, r, depth, lid)
    return ahead(made, line.way), place, under

def apply(o_, hinge_hood, hinge_hatch):
    """o_: prepare.py's objects by name. Changes them into ver. 2's."""
    body = o_["body"]; U = Matrix.Scale(1 / G, 4)
    # Smoother flares need more points than the source has round the arches and behind the front wheels.
    bm = bmesh.new(); bm.from_mesh(body.data); names = [m.name for m in body.data.materials]; PAINT = names.index("paint")
    for at, way in (((0, 0, STEP_Z / G), (0, 0, 1)), ((0, DOOR / G, 0), (0, 1, 0))):
        zone = [f for f in bm.faces if .40 < f.calc_center_median().y * G < 1.10 and abs(f.calc_center_median().x) * G > .68 and f.calc_center_median().z * G < .75]
        bmesh.ops.bisect_plane(bm, geom=zone + list({e for f in zone for e in f.edges} | {v for f in zone for v in f.verts}), plane_co=at, plane_no=way)
    # The front bumper's lower half goes with its openings; at the back only the twin pipes and the silencer.
    part = [f for f in bm.faces if f.calc_center_median().y * G > 1.70]
    bmesh.ops.bisect_plane(bm, geom=part + list({e for f in part for e in f.edges} | {v for f in part for v in f.verts}), plane_co=(0, 0, CUT_F / G), plane_no=(0, 0, 1))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y * G > 1.70 and f.calc_center_median().z * G < CUT_F and f.material_index == PAINT], context="FACES")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != PAINT and f.calc_center_median().y * G > 1.90 and f.calc_center_median().z * G < CUT_F - .01], context="FACES")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != PAINT and f.calc_center_median().y * G < -1.77 and f.calc_center_median().z * G < .40], context="FACES")
    # Behind the front wheel the fender ends in a step; the sheet below it goes, with the stock air outlet, for a flat panel that lies deeper.
    stock = BVHTree.FromPolygons([v.co * G for v in body.data.vertices], [q.vertices for q in body.data.polygons if q.material_index == PAINT])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == PAINT and DOOR < f.calc_center_median().y * G < 1.08 and f.calc_center_median().z * G < STEP_Z and abs(f.calc_center_median().x) * G > .70], context="FACES")
    ends = [[v.co.copy() for v in e.verts] for e in bm.edges if e.is_boundary and all(abs(v.co.z * G - STEP_Z) < 1e-4 and DOOR - .01 < v.co.y * G < 1.02 and abs(v.co.x) * G > .90 for v in e.verts)]
    bm.to_mesh(body.data); bm.free(); widen(body)
    for n in ("lamp_ind_l", "lamp_ind_r", "glass"):
        for v in o_[n].data.vertices: p = v.co * G; v.co.x += math.copysign(bulge(p), p.x) / G
    made = []
    for a, b in ends:
        q = [c * G for c in (a, b)]; out_ = [Vector((c.x + math.copysign(bulge(c), c.x), c.y, c.z)) for c in q]
        deep = [Vector((c.x - math.copysign(.06, c.x), c.y, c.z + .004)) for c in q]; o = solid("step", "paint", [tuple(c) for c in (out_[0], out_[1], deep[1], deep[0])], [(0, 1, 2, 3)]); made.append(o)
        if sum(f.normal.z for f in o.data.polygons) > 0: o.data.flip_normals()
    skin = BVHTree.FromPolygons([v.co * G for v in body.data.vertices], [q.vertices for q in body.data.polygons if q.material_index == PAINT])
    def side(k, y, z):
        h, n, *_ = skin.ray_cast(Vector((1.6 * k, y, z)), Vector((-k, 0, 0))); return abs(h.x) if h and abs(h.x) > .86 and n.x * k > .1 else None
    def sampled(k, grid):
        """The side's own surface under a grid of (y, z): gaps filled from the neighbours, then smoothed, so door gaps and vents do not print through."""
        X = np.array([[side(k, *q) or np.nan for q in r] for r in grid])
        while np.isnan(X).any():
            P = np.pad(X, 1, constant_values=np.nan); near = np.stack([P[1:-1, :-2], P[1:-1, 2:], P[:-2, 1:-1], P[2:, 1:-1]]); ok = ~np.isnan(near); c = ok.sum(0)
            X = np.where(np.isnan(X) & (c > 0), np.where(ok, near, 0).sum(0) / np.maximum(c, 1), X)
        for _ in range(4):
            P = np.pad(X, 1, mode="edge"); X = .4 * X + .15 * (P[1:-1, :-2] + P[1:-1, 2:] + P[:-2, 1:-1] + P[2:, 1:-1])
        return X

    # ---- rear flare and side step, one piece: from the door's front edge along the sill, sweeping up over the rear arch ------------------
    R = .398; arch = lambda a: (REAR + R * math.cos(math.radians(a)), AXLE + R * math.sin(math.radians(a)))
    OUT = [(DOOR, .285), (.30, .285), (0, .298), (-.32, .338), (-.56, .415), (-.72, .505), (-.83, .600), (-.94, .705), (-1.08, .795), (-1.30, .848), (-1.50, .833), (-1.66, .768), (-1.775, .665), (-1.835, .55), (-1.858, .46), (-1.862, .385), (-1.846, .32), (-1.800, .275)]
    IN = [(DOOR, .128), (.28, .128), (-.05, .128), (-.42, .128), (-.78, .130), arch(-30), arch(-4), arch(24), arch(50), arch(82), arch(108), arch(131), arch(151), arch(170), arch(178), arch(186), arch(193)]
    a_, b_ = spline(OUT, 3), spline(IN, 3); T = [0, .06, .13, .22, .32, .43, .56, .70, .85, 1]
    ends_at = {}
    def flare(k):
        g = [[tuple(p.lerp(q, t)) for t in T] for p, q in zip(a_, b_)]; X = sampled(k, g); rows = []
        for i, r in enumerate(g):
            s = i / (len(g) - 1); f = sm(.22, .46, s); wide = lerp(.029, .030, f); row = []
            for j, t in enumerate(T):
                rise = lerp(.30 * sm(0, .25, t) + .70 * sm(.42, .80, t) - .25 * sm(.86, 1, t), sm(-.05, .48, t), f)
                row.append(Vector((k * (X[i][j] + .009 + wide * rise), *r[j])))
            first, last = row[0], row[-1]
            # Its edge runs out flat into the car's side: a step showed as a broken line across the door.
            w_ = (Vector(r[0]) - Vector(r[1])).normalized() * .024; x_ = side(k, r[0][0] + w_.x, r[0][1] + w_.y); edge = [Vector((k * ((x_ or X[i][0]) - .0012), r[0][0] + w_.x, r[0][1] + w_.y))]; d = Vector(b_[i]) - Vector((REAR, AXLE)); d = d.normalized() if f > .5 else Vector((0, -1))
            tuck = [last + Vector((-.006 * k, 0, 0)) + Vector((0, -d.x, -d.y)) * .006, last + Vector((-.05 * k, 0, 0)) + Vector((0, -d.x, -d.y)) * .010] if f > .5 else [last + Vector((-.012 * k, 0, -.010)), last + Vector((-.10 * k, 0, -.012))]
            rows.append(edge + row + tuck)
        ends_at[k] = sorted((q.z, abs(q.x)) for q in rows[0][1:-2])
        caps = [solid("end", "paint", [tuple(q) for q in r], [tuple(range(len(r)))]) for r in (rows[0], rows[-1])]
        if caps[0].data.polygons[0].normal.y < 0: caps[0].data.flip_normals()
        if caps[1].data.polygons[0].normal.z > 0: caps[1].data.flip_normals()
        return [surface("flare", "paint", rows, smooth=42)] + caps
    made += both_sides(flare)
    # What the flares cover is never seen.
    under_ = [tuple(p.lerp(q, .10)) for p, q in zip(a_, b_)] + [tuple(q) for q in reversed(b_)]
    bm = bmesh.new(); bm.from_mesh(body.data); gone = [f for f in bm.faces if f.material_index == PAINT and abs(f.calc_center_median().x) * G > .86 and all(inside(under_, (v.co.y * G, v.co.z * G)) for v in f.verts)]
    print("COVERED", sum(len(f.verts) - 2 for f in gone)); bmesh.ops.delete(bm, geom=gone, context="FACES")
    # Nor may the stock car's black parts there look out through the new sheets: the old air outlet goes, the sill's edge moves in.
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != PAINT and DOOR - .02 < f.calc_center_median().y * G < 1.08 and f.calc_center_median().z * G < STEP_Z and abs(f.calc_center_median().x) * G > .90], context="FACES")
    for v in bm.verts:
        p = v.co * G
        if v.link_faces and abs(p.x) > .90 and p.z < .30 and abs(p.y) < .90 and all(f.material_index != PAINT for f in v.link_faces): v.co.x = math.copysign(.90 / G, p.x)
    bm.to_mesh(body.data); bm.free()
    # The flat panel between front wheel and door; the stock air outlet lies behind it.
    def panel(k):
        # Up against the fender: a slot there looked like a crack.
        zs = [.128 + (STEP_Z + .001 - .128) * i / 8 for i in range(9)]; g = [[(lerp(FRONT - math.sqrt(max(0, .395 ** 2 - (z - AXLE) ** 2)), DOOR, j / 8), z) for j in range(9)] for z in zs]
        rows = []
        for i, r in enumerate(g):
            h = [stock.ray_cast(Vector((1.6 * k, y, r[0][1])), Vector((-k, 0, 0)))[0] for y in (.97, DOOR - .012)]; x0, x1 = (abs(q.x) if q and abs(q.x) > .9 else .962 for q in h)
            x = [lerp(x0, x1, j / 8) + .004 + .026 * (1 - sm(0, .5, i / 8)) for j in range(9)]
            lid_ = float(np.interp(r[0][1], *zip(*ends_at[k]))) - .006   # the side step's end stands out by this much all the way down
            x = [min(a, lerp(a, lid_, sm(.4, 1, j / 8))) for j, a in enumerate(x)]
            rows.append([Vector((k * (x[0] - .05), r[0][0] - .002, r[0][1]))] + [Vector((k * x[j], *r[j])) for j in range(9)])
        rows = [[q + Vector((-.10 * k, 0, -.006)) for q in rows[0]]] + rows + [[q + Vector((-.05 * k, 0, h)) for q in rows[-1]] for h in (.006, .07)]   # up behind the fender, so nobody looks through under the step
        return [surface("panel", "paint", rows, smooth=42)]
    made += both_sides(panel)
    # The wheelhouse behind it, dark, where the stock sheet closed the view.
    made += both_sides(lambda k: [surface("house", "black", [[Vector((k * x, FRONT + .403 * math.cos(t), AXLE + .403 * math.sin(t))) for x in (.60, .915)] for t in [math.radians(92 + 15 * i) for i in range(9)]], out=Vector((0, 1, 0))),
                                surface("house", "black", [[Vector((k * .60, y, z)) for z in (.15, .745)] for y in (.935, 1.745)])])
    # Carbon under the side steps, a flat blade that looks out a little.
    def blade(k):
        ys = [.93 - i * .1542 for i in range(13)]; x = lambda y: (side(k, min(DOOR - .02, max(-.80, y)), .20) or .95) + .034 + .012 * sm(-.3, -.9, y)
        return [plate("blade", "carbon", [[Vector((k * (x(y) - .16), y, .118)), Vector((k * (x(y) + .004), y, .114)), Vector((k * (x(y) + .020), y, .118 + .012 * sm(-.5, -.92, y)))] for y in ys], .007, out=Vector((0, 0, 1)))]
    made += both_sides(blade)

    # ---- front bumper --------------------------------------------------------------------------------------------------------------------
    line = Outline(skin, CUT_F + .003, .9, 1.732); L = line.long
    def out_f(u, z):
        t = (CUT_F - z) / (CUT_F - .135); d = -.010 * sm(.02, .35, t) + .026 * sm(.45, 1, t)
        return d + .020 * sm(L - .32, L - .05, u) * sm(.1, .8, t)
    blade_z = lambda s: .214 + .150 * s ** 1.4
    # Two pods hang beside one wide mouth that is open down to the splitter; each has a deep round duct.
    low = [(L, .150)] + [(lerp(L, .50, i / 8), .150 + .012 * i / 8) for i in range(1, 9)] + rounded([(.50, .162), (.392, .170), (.362, .391), (0, .391)], .055, 6)[7:21] + [(.20, .391), (.10, .391), (0, .391)]
    duct = lambda k: rounded([(k * .468, .384), (k * .678, .376), (k * .674, .232), (k * .624, .194), (k * .482, .194)], .046)
    parts, place, under = bumper("nose_low", line, CUT_F, low, out_f, [(duct(-1), .015), (duct(1), .015)], .12, ["black", "black"])
    made += parts
    inner = lambda u: Vector((-line.normal(u).x * .2, -1, 0)).normalized()
    made.append(surface("roll", "paint", [[place(*q) + inner(q[0]) * d + Vector((0, 0, h)) for q in under] for d, h in ((0, 0), (.006, .002), (.17, .002))], out=Vector((0, 0, -1)), smooth=60))
    made += [block("dark", "black", (-.72, 1.99, .13), (.72, 2.00, .42))]
    # The intercooler deep in the mouth: black, two tanks and a finned core.
    made += [block("core", "black", (-.290, 2.035, .165), (.290, 2.050, .380))] + [block("fin", "gloss", (-.290, 2.049, .172 + i * .0205), (.290, 2.055, .180 + i * .0205)) for i in range(10)]
    made += both_sides(lambda k: [block("tank", "gloss", (min(k * .29, k * .35), 2.025, .155), (max(k * .29, k * .35), 2.060, .385), .008)])
    # Return edge at the wheel arch.
    made += both_sides(lambda k: [surface("edge", "paint", [[place(k * L, z), place(k * L, z) + Vector((-.045 * k, -.004, 0))] for z in [CUT_F - i * .03 for i in range(10)]], out=Vector((0, -1, 0)))])
    # Carbon splitter under it, and riveted skirts at its ends that lean out towards the wheels.
    def lip_at(u, d, z): p = place(u, .16); n = line.normal(u); return Vector((p.x + n.x * d, p.y + n.y * d, z))
    far = lambda u: .125 * max(0, (abs(u) - .705) / (L - .705)) ** 1.25; us = [-L + 2 * L * i / 36 for i in range(37)]; rise = lambda u: .138 + .008 * sm(.62, L, abs(u))
    lip = [plate("lip", "carbon", [[lip_at(u, 0, rise(u) - .004) + Vector((0, -.20, 0)), lip_at(u, .0, rise(u)), lip_at(u, .048 + far(u), rise(u) - .002), lip_at(u, .064 + far(u), rise(u) + .007)] for u in us], .012, out=Vector((0, 0, 1)))]
    def skirt(k):
        N = 14; rows, pins = [], []
        for i in range(N + 1):
            s = i / N; u = k * lerp(.705, L - .004, s); w, z, n = far(u), blade_z(s), line.normal(u); q = place(u, min(z, .40)); at_ = lambda d, h: Vector((q.x + n.x * d, q.y + n.y * d, h))
            rows.append([at_(.003, z + .010), at_(.006, z - .012), at_(.012 + w * .55, lerp(z, rise(u), .16)), at_(.030 + w, lerp(z, rise(u), .42)), at_(.044 + w, rise(u) + .002)])
            if i % 2 == 1: o = lathe("rivet", "steel", [(0, .0068), (.004, .0045), (.005, .0004)], 6); o.data.transform(Matrix.Translation(at_(.0055, z - .001)) @ Vector((1, 0, 0)).rotation_difference(n.to_3d()).to_matrix().to_4x4()); pins.append(o)
        end = [lip_at(k * (L - .004), 0, rise(L))] + rows[-1]; flat = [(q, q + Vector((0, .007, 0))) for q in end]
        close = solid("close", "black", [tuple(p) for a in flat for p in a], [tuple(range(0, 12, 2)), tuple(range(1, 12, 2))] + [(i * 2, i * 2 + 1, (i * 2 + 3) % 12, (i * 2 + 2) % 12) for i in range(6)])
        return [plate("skirt", "black", rows, .005, smooth=30), close] + pins
    lip += both_sides(skirt)
    indicators(o_, body, line, made)
    made += mirrors(body)

    # ---- rear: the car's own bumper, the lamps in it red, and under it a diffuser of tall blades with one big muffler on the right ------
    names = [m.name for m in o_["glass"].data.materials]; o_["glass"].data.materials.append(bpy.data.materials["smoke"])
    for q in o_["glass"].data.polygons:
        if names[q.material_index] == "clear" and q.center.y * G < -2.0 and q.center.z * G > .66: q.material_index = len(names)
    for n in ("lamp_brake", "body"):   # the band is smooth on this car: no third brake light
        bm = bmesh.new(); bm.from_mesh(o_[n].data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: abs(c.x) < .21 and -2.32 < c.y < -2.29 and .842 < c.z < .880)(f.calc_center_median() * G)], context="FACES"); bm.to_mesh(o_[n].data); bm.free()
    bm = bmesh.new(); bm.from_mesh(o_["glass"].data); near = lambda v: abs(v.co.x) * G < .22 and .835 < v.co.z * G < .890 and v.co.y * G < -2.25   # its smoked cover had a hole for it
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if near(v)], dist=2e-4); new = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary and all(near(v) for v in e.verts)], sides=0)["faces"]; print("COVER closed by", [len(f.verts) for f in new])
    for f in new: f.material_index = len(names); f.smooth = True
    bmesh.ops.triangulate(bm, faces=new); bm.to_mesh(o_["glass"].data); bm.free()
    band = BVHTree.FromPolygons([v.co * G for v in body.data.vertices], [q.vertices for q in body.data.polygons]); y_ = lambda x, z: next(q.y for h in (0, .002, .004, .006, .010, .014) for q in [band.ray_cast(Vector((x, -3, z + math.copysign(h, .86 - z))), Vector((0, 1, 0)))[0]] if q and q.y < -2.25)
    made.append(surface("band", "black", [[Vector((x, y_(x, z) - .0015, z)) for x in [-.215 + .043 * i for i in range(11)]] for z in (.838, .881)], out=Vector((0, -1, 0))))
    lamps = glass_part(o_["glass"], lambda lo, hi: hi.y < -1.80 and hi.z < .56)
    for lo, hi, o in lamps: fog = hi.y < -2.2; n = Vector((0, .0145, 0)) if fog else Vector((math.copysign(-.004, lo.x), 0, 0)); o.data.transform(Matrix.Translation(n)); made.append(o)
    belly = [(-1.78, .84, .190), (-1.90, .80, .255), (-2.05, .74, .315), (-2.24, .62, .338)]
    made.append(surface("belly", "black", [[Vector((w * x, y, z)) for x in (-1, -.5, 0, .5, 1)] for y, w, z in belly], out=Vector((0, 0, -1))))
    for k in (-1, 1):
        made.append(prism("blade", "carbon", rounded([(-1.82, .215), (-2.05, .320), (-2.285, .300), (-2.385, .098), (-1.90, .102)], .012, 3), [], k * .205 - .004, k * .205 + .004))
        made.append(plate("foot", "carbon", [[Vector((k * .209, y, .100)), Vector((k * .226, y, .098)), Vector((k * .250, y, .106))] for y in (-2.380, -2.2, -2.0, -1.90)], .006, out=Vector((0, 0, 1))))
        rows = [[Vector((k * x, y - .045 * sm(.66, .22, x) * (1 if y < -2 else 0), z)) for x in (.209, .32, .44, .56, .672)] for y, z in ((-1.86, .120), (-2.05, .124), (-2.215, .134), (-2.240, .146))]
        made.append(plate("tray", "carbon", rows, .008, out=Vector((0, 0, 1))))
        made.append(prism("side", "carbon", rounded([(-1.80, .250), (-2.00, .320), (-2.135, .315), (-2.215, .120), (-1.83, .112)], .012, 3), [], k * .672 - .004, k * .672 + .004))
        rows = []
        for i in range(9):
            s = i / 8; y = lerp(-1.775, -2.290, s); w = lerp(.145, .185, s); up = .020 * s ** 2
            rows.append([Vector((k * (.674 + w * a), y + .025 * a * s, .116 + up * a + h)) for a, h in ((0, .012), (.30, .0), (.62, .004), (.86, .020), (.97, .044), (1.0, .066))])
        made.append(plate("winglet", "carbon", rows, .008, out=Vector((-k * .3, 0, 1)), smooth=50))
    X, Z_ = .470, .236
    def turned(name, material, profile, tilt=0):
        """A round part along the car; profile: (way back from y -1.80, radius)."""
        o = lathe(name, material, profile, 28); o.data.transform(Matrix.Translation((X, -1.80, Z_)) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
    made += [turned("can", "steel", [(-.06, .030), (-.04, .078), (.33, .078), (.345, .070), (.375, .060), (.535, .0635), (.535, .050), (-.06, .029)]),
             turned("tip", "burnt", [(.534, .0640), (.625, .0672), (.633, .0655), (.630, .0620), (.50, .056), (.50, .050)]), turned("bore", "black", [(.52, .0005), (.52, .0575), (.515, .0575), (.515, .0005)])]

    for o in made + lip: weave(o); o.data.transform(U)
    o_["body"] = join("body", [body] + made)
    swap(o_["lip_1"], join("lip_new", lip))
    wing(o_, hinge_hatch); lights(o_); bonnet(o_, hinge_hood); wheels(o_)

def glass_part(glass, want):
    """Red copies of the clear covers that want(lo, hi) picks, for behind them."""
    bm = bmesh.new(); bm.from_mesh(glass.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); out = []
    for part in kit.islands(bm):
        vs = list({v for f in part for v in f.verts}); lo, hi = [Vector([fn(v.co[i] * G for v in vs) for i in range(3)]) for fn in (min, max)]
        if want(lo, hi): at = {v: i for i, v in enumerate(vs)}; out.append((lo, hi, solid("red_", "red", [tuple(v.co * G) for v in vs], [tuple(at[v] for v in f.verts) for f in part], smooth=60)))
    bm.free()
    for lo, hi, o in out:
        way = Vector((0, -1, 0)) if hi.y < -2.2 else Vector((math.copysign(1, lo.x), 0, 0))
        if sum(q.normal.dot(way) * q.area for q in o.data.polygons) < 0: o.data.flip_normals()
    return out
def mirrors(body):
    """Flat aero mirrors with an open duct in front, as on the yellow car. The glass fills the same rectangle as the stock car's (src/Mirror.cs)."""
    kit.raw["_"] = body; old = cut("_", lambda lo, hi: .71 < min(abs(lo.x), abs(hi.x)) and max(abs(lo.x), abs(hi.x)) < .93 and .07 < lo.y and hi.y < .30 and .72 < lo.z and hi.z < .95 and hi.y - lo.y > .1); del kit.raw["_"]; bpy.data.objects.remove(old)
    skin = BVHTree.FromPolygons([v.co * G for v in body.data.vertices], [q.vertices for q in body.data.polygons])
    oval = lambda a0, b0, w, h, e: [(a0 + w * math.copysign(abs(math.cos(a)) ** e, math.cos(a)), b0 + h * math.copysign(abs(math.sin(a)) ** e, math.sin(a))) for a in (2 * math.pi * i / 32 for i in range(32))]
    parts = []
    for k, x in ((-1, -.9078), (1, .9105)):
        c, n = Vector((x, .1200, .9639)), Vector((-.2805 * k, -.9597, .0177)).normalized(); wide = Vector((-n.y, n.x, 0)).normalized(); up = n.cross(wide); out = wide * k
        at = lambda a, b, d: c + out * a + up * b - n * d; ring = lambda a0, b0, w, h, d, e=.50: [at(a, b, d) for a, b in oval(a0, b0, w, h, e)]
        glass = [(0, 0, .0989, .0654, .001)]; shell = glass + [(0, 0, .1005, .0670, -.004), (0, 0, .1050, .0715, -.005), (0, 0, .1090, .0755, .002), (0, 0, .1110, .0770, .030), (-.002, 0, .1080, .0740, .066), (-.007, -.001, .0980, .0660, .092), (-.013, -.002, .0860, .0560, .104), (-.019, -.002, .0720, .0430, .107), (-.021, -.002, .0650, .0370, .101)]
        duct = [(-.021, -.002, .0650, .0370, .1008), (-.021, -.002, .0580, .0310, .035), (-.021, -.002, .0005, .0005, .035)]
        face = solid("face", "mirror", [tuple(q) for q in ring(*glass[0])], [tuple(range(32))])
        if face.data.polygons[0].normal.dot(n) < 0: face.data.flip_normals()
        housing = surface("housing", "paint", [(lambda r: r + r[:1])(ring(*q)) for q in shell], smooth=50); hole = surface("duct", "black", [(lambda r: r + r[:1])(ring(*q)) for q in duct], smooth=50)
        mid = at(0, 0, .05); [o.data.flip_normals() for o, way in ((housing, 1), (hole, -1)) if sum((q.center - mid).dot(q.normal) * q.area for q in o.data.polygons if abs((q.center - mid).dot(n)) < .03) * way < 0]
        foot, neck = Vector((k * .755, .274, .909)), at(-.098, -.022, .052); rows = []
        for t in (0, .25, .5, .75, 1):
            q = foot.lerp(neck, t) + Vector((0, 0, -.006 * math.sin(math.pi * t))); rows.append([q + Vector((0, lerp(.034, .036, t) * math.cos(a), lerp(.018, .019, t) * math.sin(a))) for a in (2 * math.pi * i / 14 for i in range(15))])
        for q in rows[0]:   # the foot ends just under the black corner of the window, not in the cabin
            h = skin.ray_cast(Vector((1.6 * k, q.y, q.z)), Vector((-k, 0, 0)))[0]; q.x = k * (abs(h.x) - .002) if h else q.x
        arm = surface("arm", "paint", rows, smooth=60); mid = foot.lerp(neck, .5)
        if sum((q.center - Vector((q.center.x, *mid.yz))).dot(q.normal) for q in arm.data.polygons) < 0: arm.data.flip_normals()
        parts += [face, housing, hole, arm]
    return parts
def indicators(o_, body, line, made):
    """The stock lamp pockets beside the nose are closed with a sheet that carries on the car's own curve, and get small oblong indicators."""
    me = body.data; PAINT = [m.name for m in me.materials].index("paint"); X0, X1, Z0, Z1 = .515, .850, .420, .597
    box = lambda c: X0 < abs(c.x) < X1 and Z0 < c.z < Z1 and c.y > 1.94
    faces = [q for q in me.polygons if q.material_index == PAINT]; stock = BVHTree.FromPolygons([v.co * G for v in me.vertices], [q.vertices for q in faces]); turned = [n.vector.copy() for n in me.corner_normals]; loops = [list(q.loop_indices) for q in faces]; corners = [[me.vertices[v].co * G for v in q.vertices] for q in faces]
    def hit(x, z):
        """The stock sheet straight behind this point of the front view, and its shading there."""
        p, n, i, _ = stock.ray_cast(Vector((x, 3, z)), Vector((0, -1, 0))); return p, sum((turned[l] * w for l, w in zip(loops[i], poly_3d_calc(corners[i], p))), Vector()).normalized()
    u_, X, Y = line.soft
    def flat(p):
        """Where a point lies on the bumper's sheet: way along the outline, height, distance from the outline."""
        i = int(np.argmin((X - abs(p.x)) ** 2 + (Y - p.y) ** 2)); u = u_[i]; q, n = line.at_(u, line.soft), line.normal(u); t = Vector((n.y, -n.x)); u += (Vector((abs(p.x), p.y)) - q).dot(t)
        return u, p.z, (Vector((abs(p.x), p.y)) - line.at_(u, line.soft)).dot(line.normal(u))
    sheets = []
    for k in (-1, 1):
        nx, nz = 16, 9; fx, fz = (lambda t: lerp(X0 - .0015, X1 + .0015, t)), (lambda t: lerp(Z0 - .0015, Z1 + .0015, t))
        ring_ = [(fx(i / nx), fz(0)) for i in range(nx)] + [(fx(1), fz(i / nz)) for i in range(nz)] + [(fx(1 - i / nx), fz(1)) for i in range(nx)] + [(fx(0), fz(1 - i / nz)) for i in range(nz)]
        rim = [hit(k * x, z) for x, z in ring_]; out_ = [hit(k * (x + (x - .6825) * .085), z + (z - .5085) * .10)[0] for x, z in ring_]
        A = np.array([flat(p) for p in [q for q, _ in rim] + out_]); P = A[:, :2]; n = len(P); phi = lambda a, b: (lambda r: r * r * np.log(np.maximum(r, 1e-9)))(np.linalg.norm(a[:, None] - b[None], axis=2))
        W = np.linalg.solve(np.block([[phi(P, P) + np.eye(n) * 1e-6, np.ones((n, 1)), P], [np.ones((1, n)), np.zeros((1, 3))], [P.T, np.zeros((2, 3))]]), np.concatenate([A[:, 2], np.zeros(3)]))
        def place(u, z, k=k, P=P, W=W, phi=phi):
            q = np.array([[abs(u), z]]); d = float((phi(q, P) @ W[:-3])[0] + W[-3] + q[0] @ W[-2:]); a, m = line.at_(abs(u), line.soft), line.normal(abs(u)); return Vector((k * (a.x + m.x * d), a.y + m.y * d, z))
        poly = [flat(q)[:2] for q, _ in rim]; mid = line.u_of(.668); lens = rounded([(mid - .084, .500), (mid + .084, .504), (mid + .080, .440), (mid - .080, .436)], .020, 4)
        print("PATCH off the stock sheet by at most %.2f mm" % (1000 * max((place(*q) - p).length for q, (p, _) in zip(poly, rim))))
        co, fs = net(poly, [grown(lens, .006)], .026); o = solid("patch", "paint", [tuple(rim[i][0] + Vector((0, -.0002, 0)) if i < len(rim) else place(*c)) for i, c in enumerate(co)], fs, smooth=70)
        if sum(q.normal.y * q.area for q in o.data.polygons) < 0: o.data.flip_normals()
        o.data.normals_split_custom_set_from_vertices([rim[i][1] if i < len(rim) else v.normal.copy() for i, v in enumerate(o.data.vertices)]); sheets.append(o)   # at its rim the sheet has the stock car's shading
        side_ = type("Side", (), {"normal": staticmethod(lambda u, k=k: (lambda m: Vector((k * m.x, m.y)))(line.normal(abs(u))))}); sheets += ahead(opening(place, side_, lens, .006, .024, "black"), 1)
        co, fs = net(lens, [], .022); n = side_.normal(mid).to_3d(); o = solid("amber_", "amber", [tuple(place(*c) - n * .005) for c in co], fs, smooth=60)
        if sum(q.normal.y * q.area for q in o.data.polygons) < 0: o.data.flip_normals()
        ind = o_["lamp_ind_" + ("l" if k < 0 else "r")]; b = bmesh.new(); b.from_mesh(ind.data); bmesh.ops.delete(b, geom=[f for f in b.faces if box(f.calc_center_median() * G)], context="FACES"); b.to_mesh(ind.data); b.free()
        o.data.transform(Matrix.Scale(1 / G, 4)); base = dup(ind, "i"); base.parent = None; new = join("ind_new", [base, o]); ind.data = new.data; bpy.data.objects.remove(new)
    b = bmesh.new(); b.from_mesh(o_["glass"].data); bmesh.ops.delete(b, geom=[f for f in b.faces if box(f.calc_center_median() * G)], context="FACES"); b.to_mesh(o_["glass"].data); b.free()
    bm = bmesh.new(); bm.from_mesh(me)
    for co, no in [((x * k / G, 0, 0), (1, 0, 0)) for x in (X0, X1) for k in (-1, 1)] + [((0, 0, z / G), (0, 0, 1)) for z in (Z0, Z1)]:
        part = [f for f in bm.faces if f.material_index == PAINT and (lambda c: .30 < abs(c.x) < 1.0 and .36 < c.z < .74 and c.y > 1.75)(f.calc_center_median() * G)]
        bmesh.ops.bisect_plane(bm, geom=part + list({e for f in part for e in f.edges} | {v for f in part for v in f.verts}), plane_co=co, plane_no=no)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if box(f.calc_center_median() * G)], context="FACES"); bm.to_mesh(me); bm.free(); made += sheets

def swap(old, new):
    """Gives a part of the car another mesh; name, place and parent stay."""
    new.data.transform(Matrix.Translation(-old.matrix_world.translation)); old.data = new.data; bpy.data.objects.remove(new)

def wing(o_, hinge):
    """GT wing on two open stays, on the hatch."""
    hatch = o_["hatch"]; skin = BVHTree.FromPolygons([(hatch.matrix_world @ v.co) * G for v in hatch.data.vertices], [q.vertices for q in hatch.data.polygons])
    chord, half, Z, Y = .255, .770, 1.215, -2.300
    foil = [(t, .55 * .12 * 5 * (.2969 * math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1015 * t ** 4)) for t in (1, .82, .62, .42, .24, .10, .03, 0)]
    loop = [(t, .050 * 4 * t * (1 - t) * -1 + h) for t, h in foil] + [(t, .050 * 4 * t * (1 - t) * -1 - h) for t, h in foil[-2:0:-1]]
    def section(x):
        a = math.radians(-9 + 5 * sm(.25, .7, abs(x))); z = Z - .022 * sm(.3, .77, abs(x))
        return [Vector((x, Y + chord * (.5 - t) * math.cos(a) - chord * h * math.sin(a), z + chord * h * math.cos(a) - chord * (.5 - t) * math.sin(-a) * 1)) for t, h in loop]
    parts = [surface("foil", "carbon", [section(-half + 2 * half * i / 22) for i in range(23)], wrap=True, out=Vector((0, 0, 1)), smooth=50)]
    bm = bmesh.new(); bm.from_mesh(parts[0].data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(parts[0].data); bm.free()
    for k in (-1, 1):
        x = k * (half + .002); parts.append(prism("endplate", "carbon", rounded([(Y + .100, Z - .105), (Y + .150, Z - .040), (Y + .140, Z + .012), (Y - .020, Z + .022), (Y - .168, Z + .030), (Y - .110, Z - .085)], .030, 4), [], min(x, x + k * .007), max(x, x + k * .007)))
        sx = .415; f = lambda y: skin.ray_cast(Vector((k * sx, y, 1.12)), Vector((0, 0, -1)))[0].z - .004
        a, b = -1.990, -2.165; quad = [(a, f(a)), (Y + .060, Z - .012), (Y - .050, Z - .020), (b, f(b))]
        m = Vector((sum(q[0] for q in quad) / 4, sum(q[1] for q in quad) / 4)); ins = lambda q, t: tuple(m.lerp(Vector(q), t))
        mid = lambda p, q, t: tuple(Vector(p).lerp(Vector(q), t)); A, B_, C, D = quad
        upper = [mid(mid(A, B_, .46), mid(D, C, .46), .17), mid(mid(A, B_, .88), mid(D, C, .88), .20), mid(mid(A, B_, .88), mid(D, C, .88), .78)]
        lower = [mid(mid(A, B_, .10), mid(D, C, .10), .15), mid(mid(A, B_, .38), mid(D, C, .38), .17), mid(mid(A, B_, .56), mid(D, C, .56), .72), mid(mid(A, B_, .10), mid(D, C, .10), .84)]
        parts.append(prism("stay", "gloss", quad, [rounded(upper, .012, 2), rounded(lower, .014, 2)], k * sx - .005, k * sx + .005))
        y0, y1 = b - .012, a + .012; n = 6
        parts.append(plate("foot", "gloss", [[Vector((k * sx - .022, y, f(y) + .007)), Vector((k * sx + .022, y, f(y) + .007))] for y in [lerp(y0, y1, i / n) for i in range(n + 1)]], .008, out=Vector((0, 0, 1))))
        parts += [lathe_at((k * sx + d, y, f(y) + .008), .006, .005) for d in (-.014, .014) for y in (a - .02, b + .02)]
    for o in parts: weave(o); o.data.transform(Matrix.Scale(1 / G, 4))
    swap(o_["spoiler_1"], join("wing_new", parts))
def lathe_at(p, r, h, n=8, material="steel"):
    o = lathe("bolt", material, [(0, 0.0005), (0, r), (h, r * .85), (h, .0005)], n); o.data.transform(Matrix.Translation(p) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

def lights(o_):
    """Fixed headlights in place of the pop-ups: a clear cover flush with the nose, a dark bowl under it, two round lamps."""
    for s, k in (("l", -1), ("r", 1)):
        lid = o_["lid_" + s]; at = lid.matrix_world.translation.copy(); names = [m.name for m in lid.data.materials]
        bm = bmesh.new(); bm.from_mesh(lid.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if names[f.material_index] != "paint"], context="FACES"); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
        big = max(kit.islands(bm), key=lambda p: sum(f.calc_area() for f in p)); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in set(big)], context="FACES")
        for v in bm.verts: v.co = (v.co + at) * G
        edges = [e for e in bm.edges if e.is_boundary]; nxt = {}
        for e in edges:
            for v in e.verts: nxt.setdefault(v, []).append(e.other_vert(v))
        start = edges[0].verts[0]; loop = [start]; prev = None
        while True:
            n = [q for q in nxt[loop[-1]] if q != prev]; prev = loop[-1]
            if not n or n[0] == start or len(loop) > 400: break
            loop.append(n[0])
        rim = [v.co.copy() for v in loop]; c = sum(rim, Vector()) / len(rim); up = sum((f.normal * f.calc_area() for f in bm.faces), Vector()).normalized()
        up = up if up.z > 0 else -up; print("LAMP", s, "rim", len(rim), "middle", tuple(round(q, 3) for q in c), "looks", tuple(round(q, 2) for q in up))
        cover = bpy.data.meshes.new("cover"); bm.to_mesh(cover); bm.free(); cov = bpy.data.objects.new("cover", cover); kit.col.objects.link(cov); weld(cov, 1e-5, 60); paint(cov, "smoke")
        shrink = lambda q, t, d: c + (q - c) * t - up * d + up * 0
        bowl = [[shrink(q, t, d) for q in rim + rim[:1]] for t, d in ((1, .001), (.95, .003), (.94, .012), (.88, .082))]
        parts = [cov, surface("bowl", "gloss", bowl, out=up, smooth=50), solid("floor", "black", [tuple(shrink(q, .89, .081)) for q in rim], [tuple(range(len(rim)))])]
        for o in parts[1:]:
            if sum(q.normal.dot(up) * q.area for q in o.data.polygons) < 0: o.data.flip_normals()
        # Two lamps that look ahead, standing in the bowl.
        ahead = Vector((0, .92, .39)).normalized(); turn = Vector((1, 0, 0)).rotation_difference(ahead).to_matrix().to_4x4(); lens = []
        for dx, dy, r in ((-.050, .004, .036), (.046, -.022, .036)):
            p = c + Vector((k * dx, dy, 0)) - up * .040; place = Matrix.Translation(p) @ turn
            if k > 0 and dx < 0:   # an air intake instead of one lamp, as on the picture
                o = lathe("intake", "black", [(-.040, .0005), (-.040, .030), (.034, .037), (.036, .041), (.030, .041), (-.030, .034)], 20); o.data.transform(place); parts.append(o); continue
            shell = lathe("shell", "steel", [(-.030, r * .8), (.002, r + .006), (.010, r + .006), (.008, r), (-.006, r - .003), (-.030, r * .5)], 20)
            glass = lathe("eye", "lens", [(.002, r)] + [(.002 + .014 * math.sin(a), r * math.cos(a)) for a in (.35, .7, 1.05, 1.3, 1.55)] + [(-.002, r * .02), (-.002, r)], 20)
            for o in (shell, glass): o.data.transform(place)
            parts.append(shell); lens.append(glass)
        for o in parts + lens: o.data.transform(Matrix.Scale(1 / G, 4))
        swap(lid, join("lid_new", parts)); swap(o_["lamp_head_" + s], join("lens_new", lens))

def bonnet(o_, hinge):
    """The hood in carbon, with two rows of outlets."""
    hood = o_["hood_paint"]; hood.data.transform(Matrix.Scale(G, 4)); at = hinge * G; skin = BVHTree.FromPolygons([v.co + at for v in hood.data.vertices], [q.vertices for q in hood.data.polygons]); parts = []
    down = lambda x, y: skin.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, -1)))[0]
    for k in (-1, 1):
        X_, Y_ = [.118, .134, .150, .158, .21, .27, .33, .382, .390, .406, .424], [1.600, 1.555, 1.510, 1.470, 1.440, 1.436, 1.395, 1.330, 1.250, 1.170, 1.100]
        def high(x, y):   # a ramp that ends in a sharp edge, with a ridge on both sides of the outlet behind it
            lean = .020 * (1.44 - y) / .34 if y < 1.44 else 0; x_ = x + lean * (1 if x < .27 else -1)
            side_ = sm(.118, .150, x) * (1 - sm(.390, .424, x)); behind = y < 1.438; hole = .154 < x < .386
            return x_, .0275 * side_ * (sm(1.600, 1.445, y) if not behind else (0 if hole else 1 - sm(1.436, 1.100, y))) + .0012
        g = [[(lambda x_, h: down(k * x_, y) + Vector((0, 0, h)))(*high(x, y)) for x in X_] for y in Y_]; o = surface("outlet", "carbon", g, out=Vector((0, 0, 1)), smooth=35); o.data.materials.append(bpy.data.materials["black"])
        for q in o.data.polygons:
            a, b = min(v // len(X_) for v in q.vertices), min(v % len(X_) for v in q.vertices); q.material_index = int(a >= 4 and 3 <= b <= 6)
        parts.append(o)
        for y in (1.79,):   # quick-release pins
            q = down(k * .46, y)
            if q: parts.append(lathe_at(tuple(q), .016, .004, 14)); parts.append(lathe_at(tuple(q + Vector((0, 0, .003))), .007, .006, 8))
    for o in parts: o.data.transform(Matrix.Translation(-at))
    paint(hood, "carbon")
    base = dup(hood, "h"); base.parent = None; base.location = (0, 0, 0); new = join("hood_new", [base] + parts); weave(new); new.data.transform(Matrix.Scale(1 / G, 4)); hood.data = new.data; bpy.data.objects.remove(new)

def wheels(o_):
    """Wider track, and light six-twin-spoke rims like the demo cars wear."""
    for n in ("fl", "fr", "rl", "rr"):
        k = -1 if n[1] == "l" else 1; tyre, rim = o_["wheel_" + n], o_["rim_" + n]; tyre.location.x += k * TRACK[n[0]] / G
        tv = tyre.data.vertices; w = max(abs(v.co.x) for v in tv) * G; ri = min(math.hypot(v.co.y, v.co.z) for v in tv) * G + .001
        parts = [lathe("barrel", "rim", [(w * .90, ri), (w * .93, ri - .006), (w * .90, ri - .014), (w * .62, ri - .026), (w * .30, ri - .034), (-w * .80, ri - .030), (-w * .86, ri), (-w * .86, ri + .002), (w * .88, ri + .002)], 40)]
        parts += [lathe("disc", "steel", [(-.002, .05), (-.002, .175), (.018, .175), (.018, .05)], 24), lathe("bell", "black", [(.018, .02), (.018, .095), (.046, .085), (.046, .02)], 16), lathe("back", "black", [(-w * .5, .02), (-w * .5, ri - .034), (-w * .52, ri - .034), (-w * .52, .02)], 24)]
        hub = [(.048, .004), (.048, .078), (.080, .078), (.088, .070), (.088, .034), (.082, .030), (.082, .004)]; parts.append(lathe("hub", "rim", hub, 24)); parts.append(lathe("cap", "gloss", [(.080, .001), (.080, .027), (.089, .025), (.091, .001)], 20))
        for i in range(6):
            for s in (-1, 1):
                r0, r1 = .060, ri - .018; a0, a1 = .019 * s, .054 * s; v = []
                for r, a, wide, x0, x1 in ((r0, a0, .0165, .052, .086), (lerp(r0, r1, .5), lerp(a0, a1, .5), .0160, .066, .098), (r1, a1, .0235, .072, w * .76)):
                    v += [(x0, a - wide, r), (x0, a + wide, r), (x1, a + wide * .72, r), (x1, a - wide * .72, r)]
                f = [(j * 4 + q, j * 4 + (q + 1) % 4, j * 4 + 4 + (q + 1) % 4, j * 4 + 4 + q) for j in range(2) for q in range(4)] + [(0, 1, 2, 3), (8, 9, 10, 11)]
                o = solid("spoke", "rim", v, f, smooth=30); m = o.modifiers.new("b", "BEVEL"); m.width = .003; m.segments = 1; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="b")
                o.data.transform(Matrix.Rotation(math.radians(60 * i + 15), 4, "X")); parts.append(o)
        for i in range(5):
            a = math.radians(72 * i); o = lathe("nut", "steel", [(.086, .0005), (.086, .0095), (.101, .008), (.101, .0005)], 6); o.data.transform(Matrix.Translation((0, .0525 * math.cos(a), .0525 * math.sin(a)))); parts.append(o)
        for o in parts:
            if k < 0: o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
            o.data.transform(Matrix.Scale(1 / G, 4))
        new = simplify(weld(join("rim_new", parts), 1e-5, 35), .75); rim.data = new.data; bpy.data.objects.remove(new)

def carbon_png(path):
    """Twill weave, 128 x 128, made here."""
    n, c = 128, 8; im = np.ones((n, n, 4), np.float32)
    for y in range(n):
        for x in range(n):
            i, j = x // c, y // c; over = (i + j) % 4 < 2; t = ((x % c) if not over else (y % c)) / (c - 1); im[y, x, :3] = (.120 if over else .075) + .030 * math.sin(math.pi * t)
    b = bpy.data.images.new("carbon", n, n); b.pixels = im.ravel().tolist(); b.filepath_raw = path; b.file_format = "PNG"; b.save(); b.pack(); return b

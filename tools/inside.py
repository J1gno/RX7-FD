"""The cabin, built here from scratch: right-hand drive, two seats. Units and axes as in tools/prepare.py, before the car grows."""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import cabin
from kit import block, solid, join, pivot, paint, cut_in, dup
from wide import net, spline
COLOURS = {"dark": (.092, .092, .097), "mid": (.118, .118, .124), "trim": (.24, .24, .25), "black": (.038, .038, .040), "metal": (.55, .55, .57), "roof": (.30, .30, .31), "orange": (1., .42, .10), "red": (.72, .035, .025), "white": (.80, .80, .78), "glassy": (.34, .38, .42)}
SW = {n: ((i * 64 + 32) / cabin.SIZE, 32 / cabin.SIZE) for i, n in enumerate(COLOURS)}
DARK, MID, TRIM, BLACK = (SW[n] for n in ("dark", "mid", "trim", "black"))
X, SEAT, WHEEL = .36, Vector((.36, -.16, .12)), Vector((.36, .185, .712))   # driver's middle, seat point, steering wheel
MIRROR, MIRROR_WAY = Vector((0, .050, 1.126)), Vector((.406, -.888, -.212)).normalized()   # the inside mirror, high up at the windscreen's top edge, turned to the driver
LEVER, LOCK = Vector((0, .06, .435)), WHEEL + Vector((.145, .100, -.055))
CLUSTER = .378   # how wide the gauges' picture is
kit = []

def atlas(png):
    a = np.zeros((cabin.SIZE, cabin.SIZE, 4), np.float32); a[..., 3] = 1; im = bpy.data.images.load(png); s = np.array(im.pixels[:], np.float32).reshape(cabin.SIZE, cabin.SIZE, 4); on = s[..., 3] > .5; a[on, :3] = s[on, :3]
    for i, c in enumerate(COLOURS.values()): a[0:64, i * 64:i * 64 + 64, :3] = [12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055 for v in c]
    return a
def place(part, u, v): x, y, w, h = cabin.PARTS[part]; return ((x + 1.5 + min(max(u, 0), 1) * (w - 3)) / cabin.SIZE, (y + 1.5 + min(max(v, 0), 1) * (h - 3)) / cabin.SIZE)
def lay(o, part, pick=lambda p: True, size=.30):
    """Lays a repeating picture on the faces, one tile per face."""
    uv = o.data.uv_layers.active.data
    for p in o.data.polygons:
        if not pick(p): continue
        n = [abs(c) for c in p.normal]; a, b = (1, 2) if n[0] == max(n) else (0, 2) if n[1] == max(n) else (0, 1); ta, tb = math.floor(p.center[a] / size + .5), math.floor(p.center[b] / size)
        for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = place(part, c[a] / size + .5 - ta, c[b] / size - tb)
    return o
def add(lo, hi, c=DARK, bevel=0., **k): kit.append(block("k", "atlas", lo, hi, bevel, c, **k)); return kit[-1]
def pair(k, x0, x1, y0, y1, z0, z1, c=DARK, bevel=0.): return add((min(k * x0, k * x1), y0, z0), (max(k * x0, k * x1), y1, z1), c, bevel)
def skin(rows, c=DARK, smooth=50, close=False, ends=False):
    """A sheet over rows of points; close joins each row to a ring."""
    n = len(rows[0]); m = n if close else n - 1; f = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(rows) - 1) for j in range(m)]
    if ends: f += [tuple(range(n)), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    kit.append(solid("s", "atlas", [tuple(p) for r in rows for p in r], f, uv=c, smooth=smooth)); return kit[-1]
def facing(o, way):
    if sum(p.normal.dot(Vector(way)) * p.area for p in o.data.polygons) < 0: o.data.flip_normals()
    return o
def turned(prof, at, axis, c=BLACK, n=20, smooth=40):
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()); return skin([[Vector(at) + q @ Vector((r * math.cos(a), r * math.sin(a), d)) for d, r in prof] for a in (2 * math.pi * i / n for i in range(n + 1))], c, smooth)
def rod(p, q, r, c=BLACK, n=10, r2=None): d = Vector(q) - Vector(p); return turned([(0, 0), (0, r), (d.length, r if r2 is None else r2), (d.length, 0)], p, d, c, n)
def oval(w, h, n=24, e=.55): return [(w * math.copysign(abs(math.cos(a)) ** e, math.cos(a)), h * math.copysign(abs(math.sin(a)) ** e, math.sin(a))) for a in (2 * math.pi * i / n for i in range(n))]
def plaque(at, right, up, w, h, rings, c=DARK, e=.55, lean=0.):
    """A rounded shape on a surface: rings of (size, height), from the edge to the middle."""
    r, u = Vector(right).normalized(), Vector(up).normalized(); n = r.cross(u); at = Vector(at)
    return facing(skin([[at + r * (x * s + y * s * lean) + u * y * s + n * d for x, y in oval(w, h, 12 if w < .03 else 16 if w < .06 else 24, e)] for s, d in rings], c, 50, True), n)
def grille(at, right, up, w, h, bars, lean=0., upright=False):
    """An air vent: rim, dark opening, and slats that end at its rounded sides."""
    r, u = Vector(right).normalized(), Vector(up).normalized(); n = r.cross(u); at = Vector(at)
    plaque(at, r, u, w, h, [(1.14, -.002), (1.12, .005), (1.02, .006), (.98, 0)], DARK, lean=lean); plaque(at, r, u, w, h, [(1, .0005), (.001, .0005)], BLACK, lean=lean)
    a, b = (h, w) if upright else (w, h)
    for i in range(bars):
        t = (i + 1) / (bars + 1) * 2 - 1; half = a * (1 - abs(t) ** 3.6) ** .28 * .98; s = b * .30 / bars
        def spot_(along, across, d): x, y = (across, along) if upright else (along, across); return at + r * (x + y * lean) + u * y + n * d
        facing(skin([[spot_(q, b * t + o * s, d) for o, d in ((-1, .001), (-.7, .0045), (.7, .0052), (1, .001))] for q in (-half, half)], TRIM, 30), n)
def picture(part, corners, material="atlas", u=(0, 1)):
    me = bpy.data.meshes.new(part); me.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o); me.materials.append(bpy.data.materials[material])
    for d, (a, v) in zip(me.uv_layers.new(name="UVMap").data, ((0, 0), (1, 0), (1, 1), (0, 1))): d.uv = place(part, u[a], v)
    kit.append(o); return o
step = lambda t: min(max(t, 0), 1) ** 2 * (3 - 2 * min(max(t, 0), 1))
bump = lambda x, c, w, s: step((w + s - abs(x - c)) / s)

def thicken(o, d, c=DARK):
    """Gives a sheet a back side, d behind it, and edges."""
    bm = bmesh.new(); bm.from_mesh(o.data); front_ = list(bm.faces); uv = bm.loops.layers.uv.active; back = {v: bm.verts.new(v.co + Vector((0, d, 0))) for v in list(bm.verts)}
    new = [bm.faces.new([back[v] for v in reversed(f.verts)]) for f in front_] + [bm.faces.new((l.link_loop_next.vert, l.vert, back[l.vert], back[l.link_loop_next.vert])) for f in front_ for l in f.loops if len(l.edge.link_faces) == 1]
    for f in new:
        for l in f.loops: l[uv].uv = c
    bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(45)); return o

def seat(x):
    """A high-backed sports seat after the real one: woven middle with cross seams, smooth side cushions behind a deep seam, head restraint in one piece."""
    half = (0, .28, .53, .555, .58, .68, .78, .88, .95, 1); US = [-a for a in half[:0:-1]] + list(half)
    def cushion(w, base, wing, rings, frame):
        rows = []
        for l, hk, wk, ws, dip in rings:
            h = lambda u: base * hk * (1 if abs(u) < .9 else .93 if abs(u) < .98 else .62) + wing * ws * step((abs(u) - .56) / .20) * (1 - .80 * step((abs(u) - .80) / .20)) - (.008 if .55 < abs(u) < .56 else .006 * dip if abs(u) < .5 else 0)
            rows.append([frame(x + u * w * wk, h(u), l) for u in US] + [frame(x + q * w * wk, d, l) for q, d in ((.97, 0), (.72, -.030), (-.72, -.030), (-.97, 0))])
        o = skin(rows, DARK, 62, True, True); n = len(US) + 4; lay(o, "cloth", lambda p: p.index < (len(rings) - 1) * n and 7 <= p.index % n <= 10)
    z = SEAT.z + .075; c, s = math.cos(math.radians(17)), math.sin(math.radians(17)); y = SEAT.y - .27; seam = lambda l, hk, wk, ws: [(l - .007, hk, wk, ws, 0), (l, hk, wk, ws, 1), (l + .007, hk, wk, ws, 0)]
    back = lambda px, h, l: (px, y + h * c - l * s, z + .03 + h * s + l * c)
    cushion(.245, .068, .052, [(-.23, .8, .95, .6, 0), (-.19, 1, 1, .9, 0), *seam(-.07, 1, 1, 1), (.02, 1.03, 1, 1, 0), *seam(.10, 1.09, 1, 1), (.175, 1.12, .99, .9, 0), (.225, 1.05, .97, .7, 0), (.250, .82, .94, .4, 0), (.262, .35, .90, .1, 0)], lambda px, h, l: (px, SEAT.y + l, z + max(h, 0)))
    cushion(.250, .080, .070, [(0, .6, .90, .5, 0), (.04, .95, .96, .9, 0), *seam(.135, 1.05, 1, 1), *seam(.255, 1.05, 1.02, 1), (.34, 1.02, 1.01, 1, 0), *seam(.42, .96, .95, .8), (.475, .90, .84, .45, 0), (.515, .86, .68, .15, 0), (.550, .84, .57, 0, 0), (.60, .98, .53, 0, 0), (.655, 1.0, .51, 0, 0), (.695, .84, .46, 0, 0), (.718, .45, .38, 0, 0)], back)
    for q in (-1, 1): add((x + q * .19 - .014, SEAT.y - .20, .186), (x + q * .19 + .014, SEAT.y + .20, z + .004), BLACK)
    turned([(0, .024), (.012, .022), (.014, 0)], (x - math.copysign(.245, -x) * 1.0, SEAT.y - .20, z + .05), (math.copysign(1, x), 0, 0), BLACK, 16)

rest_at = lambda y: .475 + .10 * step((y + .2) / .75)
def door(y, t):
    """A point of the door's inside, t being its height where the sill is level: arm rest, shallow dish above it, a front end that swells out to meet the dash, and a rolled top."""
    low_ = .07 * step((y - .26) / .30); z = t - low_ * step((t - .56) / .18); rest = rest_at(y)
    flat = .095 * bump(y, -.02, .30, .30) * step((z - rest + .085) / .060) * (1 - step((z - rest + .010) / .034)) + .046 * step((y - .22) / .17) * step((z - .42) / .14) - .008 * step((1.3 - math.hypot((y + .03) / .27, (t - .640) / .056)) / .4)
    return .774 - .078 * step((t - .698) / .072) - flat * (1 - step((t - .690) / .055)) + (.018 if t < .2 else 0), z

def lifted(p):
    """The dash stands this much higher and nearer than it is drawn below, so that the driver sees the gauges between rim and hub."""
    s = step((p.z - .44) / .12) * (1 - .55 * step((abs(p.x) - .58) / .2)); return p + Vector((0, -.06 * s, .040 * s))

def build(ceiling, wall, rim):
    """ceiling(x, y): the height of glass and sheet metal above this point; the dash stays under it. wall(k, y, z): how far out the door is."""
    global kit
    kit = []
    # floor, tunnel, sides, luggage deck
    lay(add((-.80, -.72, .186), (.80, .74, .194)), "carpet"); lay(facing(skin([[(x, y, z) for y, z in ((.44, .19), (.61, .28), (.642, .625))] for x in (-.80, 0, .80)]), (0, -1, 0)), "carpet")
    lay(add((-.55, -1.92, .555), (.55, -.66, .570)), "carpet"); lay(add((-.80, -.70, .19), (.80, -.66, .570)), "carpet")
    for k in (-1, 1): lay(facing(skin([[(k * x, y, z) for x, z in ((.54, .56), (.555, .66 + .03 * w_), (.60, .70 + .040 * w_), (.72 + .035 * w_, .715 + .035 * w_), (max(.725 + .035 * w_, wall(k, y, .74) - .008), .713 + .035 * w_))] for y, w_ in ((-1.92, 0), (-1.60, .6), (-1.2, 1), (-.9, 1), (-.66, 1))]), (-k, 0, 1)), "carpet"); pair(k, .54, .800, -.70, -.645, .30, .75)
    # Trim round the trunk's opening: the seal from below, then down to the side carpets and, sloping, to the deck's rear edge. Without it one looks through the tail.
    def trim(a, b):
        at_ = lambda *v: float(np.interp(-a.y, (.951, .996, 1.041, 1.096, 1.150, 1.207, 1.270), v))   # the front end runs out into the pillar
        foot = Vector((a.x + math.copysign(at_(.105, .130, .125, .100, .055, .016, 0), a.x), a.y, at_(.84, .79, .74, .70, .69, .67, .66))) if a.y > -1.92 else Vector((math.copysign(min(abs(a.x), .565), a.x), -1.912, .562)); low = .03 * step((-.93 - a.y) / .06)
        low = .03 * step((-.93 - a.y) / .06); return [b.lerp(a, .08) - Vector((0, 0, .002)), a - Vector((0, 0, .002)), a - Vector((0, 0, .002 + low))] + ([a.lerp(foot, .55), foot] if low else [a - Vector((0, 0, .002))] * 2)
    def lintel(a, b):   # its front edge goes up to the roof's skin, or light comes in over it
        c = b + (b - a) * .45; c.z = min((ceiling(c.x, c.y) or 9) - .0012, b.z + .05); return [c, b - Vector((0, 0, .002)), a - Vector((0, 0, .002))]
    wall_ = [i for i, (a, b) in enumerate(rim) if a.y < -.90]; ring = skin([trim(*rim[i]) for i in wall_], DARK, 45); c_ = Vector((0, -1.5, .75))
    if sum((c_ - p.center).dot(p.normal) * p.area for p in ring.data.polygons if p.center.z < .78) < 0: ring.data.flip_normals()
    facing(skin([lintel(*q) for q in rim[wall_[-1]:] + rim[:wall_[0] + 1]], DARK, 45), (0, 0, -1))
    # A smooth panel over each pillar behind the door, from the side window's edge to the trunk's opening: the source's sheets there are creased and torn.
    for k in (-1, 1):
        rows = [[(k * (min(x, wall(k, y, z) - .004) + d), y, z) for y, d in ((a, .010), (a - .004, 0), (a * .6 + b * .4, 0), (a * .25 + b * .75, 0), (b, .004))] for z, x, a, b in ((.735, .742, -.655, -1.15), (.780, .730, -.655, -1.15), (.812, .709, -.652, -1.14), (.84, .688, -.652, -1.11), (.87, .674, -.680, -1.05), (.90, .661, -.682, -1.00), (.93, .648, -.684, -.97), (.96, .634, -.686, -.94), (1.0, .613, -.710, -.90))]
        facing(skin(rows, DARK, 50), (-k, 0, 0))
    for x in (X, -X):
        lay(add((x - .23, .10, .194), (x + .23, .52, .202), bevel=.003), "carpet"); n_ = len(kit); seat(x)
        for o in kit[n_:]: o.vertex_groups.new(name="keep").add(range(len(o.data.vertices)), 1, "REPLACE")
    # doors: one soft shape from the sill up to the window, running into the dash
    for k in (-1, 1):
        ts = lambda y: (.19, .26, *(rest_at(y) + d for d in (-.110, -.085, -.070, -.050, -.030, -.012, -.002, .007, .016, .026)), *(rest_at(y) + .026 + (.69 - rest_at(y) - .026) * i / 4 for i in (1, 2, 3, 4)), .71, .73, .75, .77, .80); rows = [[(k * q[0], y, q[1]) for q in (door(y, t) for t in ts(y))] for y in (-.64, -.50, -.40, -.32, -.24, -.16, -.08, 0, .08, .15, .20, .25, .29, .33, .37, .42, .48, .56, .66)]
        for row in rows:   # the rolled top stays in front of the mirror triangle all the way to the dash
            for i, (x, y, z) in enumerate(row[-2:], len(row) - 2):
                if .20 < y < .47: row[i] = (k * min(abs(x), wall(k, min(y, .42), .79) - .010), y, z + .012 * step((y - .26) / .10))
        o = facing(skin(rows, DARK, 70), (-k, 0, 0)); o.vertex_groups.new(name="keep").add(range(len(o.data.vertices)), 1, "REPLACE")
        # The black triangle over the mirror's mount lies 4 mm in front of the window's own black corner and ends just behind it; its foot is behind the door's rolled top.
        edge_ = ((.765, .183, .440), (.790, .185, .392), (.815, .187, .366), (.845, .187, .334), (.875, .187, .295), (.905, .187, .258), (.935, .165, .215)); near = {z: min(wall(k, y0 + d, max(z, .790)) for d in (0, .02, .04 if z < .9 else .03)) - .004 for z, y0, y1 in edge_}
        facing(skin([[(k * (min(near[z], wall(k, y, max(z, .790)) - .006) + d_ + (.004 if z < .78 else 0)), y, z + (.021 - .07 * step((y - .26) / .30) + .012 * step((y - .26) / .10) if z < .78 else 0)) for y, d_ in ((y0 + .001, .004), (y0, .001), (y0 + .003, 0), *((y0 + (y1 - y0) * i / 4, 0) for i in (1, 2, 3, 4)))] for z, y0, y1 in edge_], BLACK, 60), (-k, 0, 0))
        turned([(0, .080), (.010, .078), (.012, .066), (.005, .060), (.004, 0)], (k * .768, .42, .315), (-k, 0, 0), BLACK, 24)
        h_ = door(.13, .655)[0]; plaque((k * (h_ + .001), .13, .655), (0, -k, 0), (0, 0, 1), .070, .029, [(1.10, -.003), (1.07, .004), (1.0, .006), (.93, .004), (.88, .0005), (.001, .0005)], BLACK, .62); plaque((k * (h_ - .0005), .125, .652), (0, -k, 0), (0, 0, 1), .046, .0115, [(1.02, -.002), (1.0, .003), (.86, .006), (.001, .007)], TRIM, .7)
        # window switches, lying on the slope of the arm rest
        on = lambda y, d: Vector((k * door(y, rest_at(y) + d)[0], y, door(y, rest_at(y) + d)[1])); al, ac = (on(.06, .008) - on(.01, .008)).normalized(), (on(.035, .013) - on(.035, .001)) * k; n_ = al.cross(ac).normalized(); n_ = n_ if n_.z > 0 else -n_; ac = n_.cross(al); c_ = on(.035, .006)
        plaque(c_, al, ac, .062, .026, [(1.06, -.003), (1.03, .003), (.96, .004), (.93, .002), (.001, .002)], BLACK, .4); [plaque(c_ + al * (i * .027) + n_ * .002, al, ac, .0195, .0150, [(1, -.001), (.97, .003), (.80, .0055), (.001, .004)], MID, .4) for i in (-1, 1)]
        belt = [(.59, 1.03), (.645, .92), (.698, .80), (.755, .50), (.768, .22)]; facing(skin([[(k * x, y, z) for y in (-.60, -.555)] for x, z in belt], BLACK, 60), (-k, 0, 0)); pair(k, .575, .605, -.605, -.550, 1.015, 1.045, BLACK, .005)
    first = len(kit)
    # dash: one sweep from door to door, thick over the gauges, cut back in front of the passenger, coming forward in the middle
    xs = sorted({round(x, 4) for x in [*np.linspace(-.80, .80, 41), *np.linspace(X - .28, X - .18, 7), *np.linspace(X + .18, X + .28, 7)]}); rows = []
    for x in xs:
        hood, mid = bump(x, X, .207, .050 if x < X else .08), bump(x, -.02, .13, .09); f = .442 - .042 * mid - .007 * hood + .05 * step((abs(x) - .62) / .2); edge = step((abs(x) - .56) / .22); top = .765 + .052 * hood * (1 - edge) + .012 * mid - .055 * edge; low = .505
        cut = .075 * hood
        # the front edge is rounded, thicker over the gauges
        rows.append([(x, y, z) for y, z in (*((f + .055 + .06 * i, top) for i in (6, 5, 4, 3, 2, 1)), (f + .055, top + .001), (f + .026, top - .003), (f + .008, top - .010), (f, top - .022), (f + .004, top - .034 - .004 * hood), (f + .016 + cut * .5, top - .042 - .008 * hood), (f + .012 + cut * 1.13, top - .046 - .010 * hood), (f + .013 + cut * 1.6, .665), (f + .012 + cut * .95, .601), (f + .012 + cut * .2, .588), (f + .012, .570), (f + .024, .545), (f + .085, low), (f + .22, low - .03))])
    dash = facing(skin(rows, DARK, 60), (0, -1, .3))
    # Cluster behind the hood: a leaning panel with a round well for each of the five dials, which lie at its bottom.
    a, b = Vector((X - .189, .497, .607)), Vector((X - .189, .543, .759)); w = Vector((CLUSTER, 0, 0)); up = b - a; out = w.cross(up).normalized()
    W, H = cabin.PARTS["cluster"][2:]; face = lambda p: a + w * (p[0] / W) + up * (p[1] / H); K = CLUSTER / W
    dials = [(cabin.REVS["at"], 114, 36), (cabin.SPEED["at"], 90, 32)] + [(q[0], 46, 20) for q in cabin.SMALL]; circle = lambda c, r, n: [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    co, fs = net([(-24, -22), (150, -22), (336, -24), (545, -22), (744, -22), (744, 120), (744, 196), (676, 282), (545, 282), (336, 282), (150, 282), (-24, 282), (-24, 120)], [circle(c, r * 1.07, n) for c, r, n in dials], 60)
    kit.append(facing(solid("panel", "atlas", [tuple(face(p) + out * .011) for p in co], fs, uv=MID, smooth=30), out))
    for c, r, n in dials:
        ring_ = lambda s, d: [face(p) + out * d for p in circle(c, r * s, n)]
        skin([ring_(s, d) for s, d in ((1.07, .011), (1.055, .0145), (1.03, .0150), (1.005, .0125), (.985, .0006))], BLACK, 50, True)
        facing(kit[-1], out); me = bpy.data.meshes.new("dial"); me.from_pydata([tuple(q) for q in ring_(.99, .0005)], [], [tuple(range(n))]); o = bpy.data.objects.new("dial", me); bpy.context.scene.collection.objects.link(o); me.materials.append(bpy.data.materials["gauges"])
        uv = me.uv_layers.new(name="UVMap").data
        for l in me.loops: q = circle(c, r * .99, n)[l.vertex_index]; uv[l.index].uv = place("cluster", q[0] / W, q[1] / H)
        kit.append(facing(o, out))
    # warning lamps in two dark pills beside the dials
    for (px, py), cs in (((672, 70), ("red", "orange")), ((28, 56), ("orange", "red"))):
        plaque(face((px, py)) + out * .011, w, up, .019, .0068, [(1.1, 0), (1.05, .002), (.97, .002), (.93, .0006), (.001, .0006)], BLACK, .7); [plaque(face((px + (i - .5) * 30, py)) + out * .0118, w, up, .0042, .0028, [(1, 0), (.8, .0008), (.001, .0008)], SW[c_], .8) for i, c_ in enumerate(cs)]
    # middle panel: one curved face turned towards the driver, from the vents on the crest down into the console
    turn = Matrix.Rotation(math.radians(13), 3, "Z"); spot = lambda x, y, z: Vector((0, .40, 0)) + turn @ Vector((x, y - .40, 0)) + Vector((0, 0, z))
    pts = [(.772, .480), (.788, .440), (.782, .412), (.768, .394), (.745, .383), (.640, .365), (.545, .345), (.500, .325), (.462, .285), (.440, .225)]
    panel_ = facing(skin([[spot(x * (1 - .10 * step((z - .74) / .05)), y + (.075 if abs(x) > .150 else .026 if abs(x) > .140 else .008 if abs(x) > .126 else 0) + .10 * x * x, z - .035 * step((z - .765) / .02) * step((abs(x) - .10) / .035)) for z, y in pts] for x in (-.158, -.146, -.134, -.115, -.06, 0, .06, .115, .134, .146, .158)], DARK, 60), (0, -1, .4))
    def front(x, z, out=.0015):
        for (z1, y1), (z0, y0) in zip(pts, pts[1:]):
            if z0 <= z <= z1: return spot(x, y0 + (y1 - y0) * (z - z0) / (z1 - z0) + .10 * x * x - out, z)
    side, rise = turn @ Vector((1, 0, 0)), lambda z: (front(0, z + .01) - front(0, z - .01)).normalized()
    # One wide oval round both middle vents, as in the real car; slats with a thumb tab each side of the bar.
    v_, n_ = front(-.012, .746, .002), side.cross(rise(.745)); at_ = lambda x, y, d=0.: v_ + side * (x + .10 * y) + rise(.745) * y + n_ * d
    plaque(v_, side, rise(.745), .092, .031, [(1.18, -.004), (1.15, .003), (1.09, .0065), (1.02, .0065), (.975, .002)], DARK, .62, lean=.10); plaque(v_, side, rise(.745), .092, .031, [(1, -.0005), (.001, -.0005)], BLACK, .62, lean=.10)
    for k in (-1, 1):
        for i in range(4):
            t = (i - 1.5) * .0133; end_ = .092 * (1 - (abs(t) / .031) ** 3.2) ** .31 * .97
            facing(skin([[at_(k * q, t + o * .0052, d) for o, d in ((-1, .0005), (-.5, .0042), (.6, .0052), (1, .002))] for q in (.0085, .032, .056, end_)], BLACK, 40), n_)
        facing(skin([[at_(k * .044 + x, y, d) for x, d in ((-.006, .003), (-.005, .0078), (.005, .0078), (.006, .003))] for y in (-.0120, -.0035)], MID, 30), n_)
    facing(skin([[at_(x, y, d) for x, d in ((-.0085, -.001), (-.0075, .0058), (.0075, .0058), (.0085, -.001))] for y in (-.0305, 0, .0305)], DARK, 30), n_)
    # The control panel: arched on the passenger's side, straight on the driver's, raised with a seam all round. Its marks are a picture of their own.
    arch_ = spline([(-.121, .462), (-.1225, .530), (-.1215, .600), (-.113, .646), (-.092, .678), (-.058, .698), (-.012, .7075), (.050, .7085), (.108, .706)], 4) + [Vector(q) for q in ((.1195, .698), (.1225, .660), (.1225, .560), (.1205, .462))]
    mid_ = Vector((0, .59)); grown_ = lambda q, d: q + (q - mid_).normalized() * d
    co, fs = net(arch_, [], .022); sheet = solid("controls", "controls", [tuple(front(p.x, p.y, .0052)) for p in co], fs, smooth=60); uv = sheet.data.uv_layers.active.data
    for l in sheet.data.loops: q = co[l.vertex_index]; uv[l.index].uv = ((q.x + .13) / .26, (q.y - .455) / .26)
    hatch_ = side.cross(rise(.66)); kit.append(facing(sheet, hatch_)); edge_ = skin([[front(*grown_(q, d), h) for d, h in ((0, .0052), (.0016, .0040), (.0020, .0012), (.0042, .0008), (.0052, .0022), (.0085, .0012))] for q in arch_], DARK, 50); facing(edge_, hatch_)
    # knobs: a fluted skirt, a raised grip across it and its white mark
    knob_at = lambda c, d=.0052: front(c[0], c[1], d)
    for (c, r), a_ in zip(cabin.KNOBS, (205, 60, 130)):
        c_ = knob_at(c); d_ = side * math.cos(math.radians(a_)) + rise(.66) * math.sin(math.radians(a_)); e_ = hatch_.cross(d_)
        turned([(0, r), (.004, r * .97), (.0065, r * .90), (.0065, r * .80), (.0085, r * .74), (.0085, 0)], c_, hatch_, BLACK, 26, 35)
        facing(skin([[c_ + d_ * (r * .86 * u) + e_ * (r * s * (1 - .35 * abs(u) ** 3)) + hatch_ * h for s, h in ((-.34, .008), (-.25, .0195), (-.12, .0210), (.12, .0210), (.25, .0195), (.34, .008))] for u in (-1, -.94, -.5, 0, .5, .94, 1)], BLACK, 40, ends=True), hatch_)
        facing(skin([[c_ + d_ * q + e_ * s + hatch_ * .0213 for q in (r * .30, r * .78)] for s in (-.0010, .0010)], SW["white"]), hatch_)
    turned([(0, .0125), (.003, .0125), (.004, .0112), (.001, .0104), (.0055, .0100), (.0068, .0085), (.0072, 0)], knob_at(cabin.HAZARD), hatch_, SW["red"], 20)
    turned([(0, .0092), (.003, .0088), (.0042, .0075), (.0042, 0)], knob_at(cabin.COOLER), hatch_, BLACK, 18); plaque(knob_at(cabin.AIR), side, rise(.64), .0175, .0062, [(1, 0), (.94, .003), (.82, .0035), (.001, .0035)], BLACK, .8)
    # Radio in its frame, and below it the pocket of a car ordered without a second one.
    for z in (.575, .517): plaque(front(0, z, .0052), side, rise(z), .0945, .0270, [(1.0, 0), (.985, .0035), (.955, .0035), (.945, -.0005)], BLACK, .16)
    picture("radio", [front(x, z, .0075) for x, z in ((-.0885, .5505), (.0885, .5505), (.0885, .5995), (-.0885, .5995))], "gauges"); turned([(0, .0105), (.007, .0100), (.0085, .0085), (.0085, 0)], front(-.0715, .575, .0075), side.cross(rise(.575)), TRIM, 20)
    q_ = [front(x, z, .0050) for x, z in ((-.0885, .4925), (.0885, .4925), (.0885, .5415), (-.0885, .5415))]; facing(skin([[q_[0], q_[1]], [q_[3], q_[2]]], BLACK), hatch_); plaque(front(0, .4985, .0056), side, rise(.50), .084, .0042, [(1, 0), (.96, .0035), (.001, .0035)], DARK, .3)
    # passenger side: the airbag's lid, and the vents at both ends; the driver's is tall, with the mirror switch under it
    plaque((-.432, .4530, .672), (1, 0, 0), (0, -.01, 1), .168, .038, [(1.015, -.004), (1.0, .0008), (.985, -.0012), (.97, .0030), (.90, .0042), (.00004, .0046)], DARK, .32)
    grille((-.668, .4570, .660), (1, -.26, 0), (0, 0, 1), .033, .034, 6); grille((.672, .4570, .656), (1, .28, 0), (0, 0, 1), .029, .050, 8)
    turned([(-.004, .024), (.004, .023), (.006, .018), (.002, .016), (.002, .009), (.009, .007), (.009, 0)], (.674, .4600, .566), (.27, -1, 0), BLACK, 14)
    for o in kit[first:]:
        if len(o.data.polygons) > 1: o.vertex_groups.new(name="keep").add(range(len(o.data.vertices)), 1, "REPLACE")   # thinning leaves the dash alone
        for v in o.data.vertices: v.co = lifted(v.co)
        if o is dash:   # towards the windscreen's corners a whole column comes down at once; cut off point by point it folded
            n = len(rows[0]); cols = [[v.co for v in o.data.vertices[i * n:i * n + n]] for i in range(len(rows))]; tops = [max(c.z for c in q) for q in cols]
            room = [min([ceiling(q[0].x, c.y) or 9 for c in q[6:11]]) - .007 for q in cols]; room = [min(r, t) for r, t in zip(room, tops)]; at_x = [q[0].x for q in cols]
            low_ = [min(r for r, x in zip(room, at_x) if abs(x - x0) < .03) for x0 in at_x]; room = [sum(r * max(0, .05 - abs(x - x0)) for r, x in zip(low_, at_x)) / sum(max(0, .05 - abs(x - x0)) for x in at_x) for x0 in at_x]
            for q, t, r in zip(cols, tops, room):
                for c in q: c.z = .60 + (c.z - .60) * (r - .60) / (t - .60) if t > r and c.z > .60 else c.z
                crest, back_y = q[6], max(.690 - .50 * q[0].x ** 2, q[6].y + .04); base = min(.768, crest.z)   # from the crest it falls in one curve to the foot of the windscreen
                for c, t_ in zip(q, (1.03, .86, .69, .52, .35, .17)): c.y = crest.y + (back_y - crest.y) * t_; c.z = base + (crest.z - base) * (1 - min(t_, 1) ** 1.8)
        for v in o.data.vertices:
            h = ceiling(v.co.x, v.co.y) if v.co.y > .30 else None
            if h: v.co.z = min(v.co.z, h - (.018 if abs(v.co.x) > .57 else .012))
    lip_ = BVHTree.FromObject(dash, bpy.context.evaluated_depsgraph_get())
    for v in panel_.data.vertices:   # its crest ends under the dash's front edge
        h = [q.z for d in (0, .02, .04) for q in [lip_.ray_cast(Vector((v.co.x, v.co.y + d, 1.2)), Vector((0, 0, -1)))[0]] if q and q.z > .75]
        if h: v.co.z = min(v.co.z, h[0] - (.006 if abs(v.co.x + .02) < .10 else .030))
    # The glove box under the airbag, as in the real right-hand drive car: a wide lid cut out of the dash itself, its handle and lock in the upper corner towards the middle.
    # Chassis swings the lid open about its lower edge; behind it is the box, shallow at the top: the engine bay's wall stands close behind it there.
    def outline(e):
        q = [Vector(p) for p in ((-.595, .668), (-.205, .668), (-.232, .580), (-.580, .580))]; mid = Vector((-.40, .624)); q = [mid + Vector(((p.x - mid.x) * (1 - e / .19), (p.y - mid.y) * (1 - e / .044))) for p in q]; o = []
        for a, b, c in zip(q[-1:] + q, q, q[1:] + q[:1]): i, j = b + (a - b).normalized() * .012, b + (c - b).normalized() * .012; o += [tuple(i.lerp(b, t).lerp(b.lerp(j, t), t)) for t in (0, .33, .67, 1)]
        return o
    lid = dup(dash, "lid"); cut_in(lid, outline(.0014), True); edge_ = cut_in(dash, outline(0)); thicken(lid, .012); on_lid = BVHTree.FromObject(lid, bpy.context.evaluated_depsgraph_get())
    c_ = sum(edge_, Vector()) / len(edge_); deep = lambda p, t, y: Vector((c_.x + (p.x - c_.x) * t, p.y if y is None else y, c_.z + (p.z - c_.z) * t))
    facing(skin([edge_, [p + Vector((0, .02, 0)) for p in edge_], [deep(p, .98, .460 + 1.1 * max(0, .614 - p.z)) for p in edge_], [deep(p, .0005, .462) for p in edge_]], BLACK, 40, True), (0, -1, 0)); kit[-1].vertex_groups.new(name="keep").add(range(len(kit[-1].data.vertices)), 1, "REPLACE"); dash.vertex_groups["keep"].add(range(len(dash.data.vertices)), 1, "REPLACE")
    rest_, kit = kit, [lid]; h_ = on_lid.ray_cast(Vector((-.272, 0, .645)), Vector((0, 1, 0)))[0]; E_, U_ = Vector((1, 0, 0)), Vector((0, 0, 1))
    plaque(h_, E_, U_, .046, .0170, [(1.06, -.001), (1.03, .0020), (.98, .0020), (.95, .0004), (.001, .0004)], BLACK, .45); plaque(h_ + E_ * -.013, E_, U_, .0285, .0125, [(1, -.001), (.97, .0045), (.86, .0058), (.001, .0058)], MID, .40); turned([(0, .0098), (.0040, .0094), (.0048, .0078), (.0042, .0074), (.0042, 0)], h_ + E_ * .0300, (0, -1, 0), MID, 16); add(h_ + Vector((.0292, -.0048, -.0042)), h_ + Vector((.0308, -.0040, .0042)), BLACK)
    glove, kit, c_glove = kit, rest_, c_.y
    # console with the lever's boot, handbrake, tray
    ys = [(.31, .455, .135), (.22, .438, .128), (.12, .432, .122), (-.10, .425, .118), (-.30, .420, .116), (-.46, .412, .112), (-.50, .37, .108)]
    facing(skin([[(x, y, z) for x, z in ((-w_ - .012, .19), (-w_, h - .03), (-w_ + .012, h - .006), (-w_ + .030, h), (w_ - .030, h), (w_ - .012, h - .006), (w_, h - .03), (w_ + .012, .19))] for y, h, w_ in ys] + [[(x, -.505, .19 + (z - .19) * .8) for x, z in ((-.12, .19), (-.108, .34), (-.096, .36), (-.078, .37), (.078, .37), (.096, .36), (.108, .34), (.12, .19))]], DARK, 42), (0, 0, 1))
    add((-.066, -.01, .428), (.066, .135, .437), BLACK, .004); q = .052
    # The lever's leather boot in an oval collar: folds that shrink towards the top.
    fold = [(.004, .064), (.010, .061), (.013, .054), (.020, .056), (.024, .046), (.031, .047), (.036, .036), (.043, .036), (.049, .025), (.058, .022), (.064, .012), (.066, 0)]
    facing(skin([[LEVER + Vector((r * math.cos(a), r * 1.12 * math.sin(a) + (d - .004) * -.05, d - .004)) for a in (2 * math.pi * i / 18 for i in range(18))] for d, r in fold], BLACK, 70, True), (0, 0, 1))
    turned([(-.002, .078), (.006, .076), (.008, .070), (.004, .064)], (0, LEVER.y, .431), (0, 0, 1), DARK, 30)
    # three switches behind it, two slots and the padded lid for the elbow
    for x_ in (-.062, -.034, -.006): plaque((x_, -.075, .4270 - .0009), (1, 0, 0), (0, 1, 0), .010, .020, [(1.12, -.001), (1.1, .003), (.85, .004), (.001, .005)], BLACK, .7)
    for y_ in (-.150, -.215): plaque((-.078, y_, .4235), (1, 0, 0), (0, 1, 0), .010, .024, [(1.25, -.001), (1.15, .003), (1, .003), (.95, -.0005), (.001, -.0005)], BLACK, .5)
    plaque((-.006, -.335, .4185), (1, .0, 0), (0, 1, .04), .072, .120, [(1.0, -.006), (1.0, .012), (.97, .020), (.90, .024), (.5, .026), (.001, .0265)], BLACK, .35)
    # handbrake beside the lever, on the driver's side, in leather too
    b_ = Vector((.078, -.150, .420)); facing(skin([[b_ + Vector((r * math.cos(a), r * 2.0 * math.sin(a) + d * 1.4, d)) for a in (2 * math.pi * i / 14 for i in range(14))] for d, r in ((0, .028), (.008, .026), (.012, .022), (.022, .022), (.028, .017), (.038, .0165))], BLACK, 70, True), (0, 0, 1))
    rod((.078, -.120, .438), (.078, .030, .515), .0095, BLACK); turned([(-.105, .0140), (-.095, .0165), (-.010, .0170), (.002, .0150), (.004, .006), (.014, .006), (.014, 0)], (.078, .030, .515), (0, .15, .077), BLACK, 18)
    # pedals, column, stalks, mirror, visors
    for x, z, h in ((X - .115, .285, .055), (X - .005, .285, .055), (X + .105, .255, .115)): o = add((x - .027, .565, z), (x + .027, .577, z + h), TRIM, .003, shear=.4); [add((x - .020, .561 + .4 * (.010 + i * .013), z + .008 + i * .013), (x + .020, .570 + .4 * (.010 + i * .013), z + .013 + i * .013), BLACK) for i in range(3)]; add((x - .006, .59, z + h * .7), (x + .006, .602, .53), BLACK)
    # The column's cover: two shells from close behind the wheel into the dash, where a collar closes round it.
    ax_ = Vector((0, math.sin(math.radians(68)), -math.cos(math.radians(68)))); up_ = Vector((0, -ax_.z, ax_.y)); c_ = lambda t: WHEEL + ax_ * t
    sleeve = lambda rings, c: skin([[c_(t) + Vector((x, 0, 0)) + up_ * z for x, z in oval(w_, h_, 24, .62)] for t, w_, h_ in rings], c, 45, True, True)
    sleeve([(.040, .036, .032), (.040, .050, .044), (.048, .057, .050), (.110, .063, .053), (.300, .066, .050)], DARK)
    sleeve([(.168, .070, .058), (.168, .077, .064), (.176, .080, .066), (.300, .082, .066)], MID)
    for k in (-1, 1): add((X + k * .0655 - .0045, WHEEL.y + .075, WHEEL.z - .045), (X + k * .0655 + .0045, WHEEL.y + .150, WHEEL.z - .042), BLACK, rot=((0, WHEEL.y + .075, WHEEL.z - .045), -22))
    for k in (-1, 1): p_, q_ = c_(.078) + Vector((k * .050, 0, 0)) + up_ * .012, c_(.050) + Vector((k * .140, 0, 0)) + up_ * .022; rod(p_, q_, .0055, BLACK, 8); rod(p_.lerp(q_, .62), q_, .0088, BLACK, 8)
    m_, back_ = MIRROR, Vector((MIRROR_WAY.x, MIRROR_WAY.y, MIRROR_WAY.z)); r_ = Vector((0, 0, 1)).cross(back_).normalized(); u_ = back_.cross(r_)
    plaque(m_, r_, u_, .112, .032, [(.50, -.030), (.78, -.027), (.95, -.017), (1.0, -.005), (1.0, .002), (.965, .003), (.955, .000)], BLACK, .42)
    # its stalk, from a ball behind the glass up to a foot on the roof's front edge
    foot_ = Vector((0, .012, ceiling(0, .012) - .004)); rod(m_ - back_ * .022, m_ - back_ * .046, .011, BLACK, 12, .009); rod(m_ - back_ * .042, foot_, .0065, BLACK, 10, .0085); plaque(foot_, (1, 0, 0), (0, -1, .15), .026, .020, [(1, -.004), (1, .004), (.85, .009), (.001, .010)], BLACK, .7)
    for k in (-1, 1): add((min(k * .09, k * .42), -.17, 1.158), (max(k * .09, k * .42), -.055, 1.168), SW["roof"], .004, rot=((0, -.11, 1.163), -16))
    # ignition lock on the column
    OUT = Vector((.30, -.93, .20)).normalized(); foot = LOCK - OUT * .07; rod(c_(.150), foot + OUT * .012, .019, BLACK, 8); turned([(0, .018), (.066, .0178), (.070, .015), (.070, 0)], foot, OUT, BLACK, 14); turned([(0, .0135), (.003, .0135), (.0035, 0)], LOCK - OUT * .0025, OUT, SW["metal"], 14)
    out_ = {"interior": join("interior", kit)}
    kit = []; plaque(m_, r_, u_, .107, .0306, [(1, .0005), (.001, .0005)], BLACK, .42); out_["glass_rear"] = paint(join("glass_rear", kit), "mirror")
    out_["glovebox_lid"] = pivot(join("glovebox_lid", glove), (-.40, c_glove, .624))
    # the lever and the key are parts of their own
    kit = []; top = LEVER + Vector((0, -.012, .150)); ax = Vector((0, -.12, 1)).normalized(); rod(LEVER, top, .0065, SW["metal"], 8); turned([(-.028, .010), (-.020, .018), (-.004, .0245), (.010, .0245), (.020, .018), (.022, 0)], top, ax, BLACK, 20)
    c = top + ax * .0225; v = Vector((0, 1, .12)).normalized() * .0118; picture("knob", [c + Vector((i * .0118, 0, 0)) + v * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); out_["gear_stick"] = pivot(join("gear_stick", kit), LEVER)
    kit = []; side = OUT.cross(Vector((0, 0, 1))).normalized(); tall = side.cross(OUT)
    for m, sh, h in (("metal", [(-.004, -.0042), (.016, -.0042), (.016, .0042), (-.004, .0042)], .0011), ("black", [(.013, -.006), (.017, -.013), (.028, -.0155), (.039, -.012), (.0445, 0), (.039, .012), (.028, .0155), (.017, .013), (.013, .006)], .0026)):
        skin([[LOCK + OUT * p + tall * q_ + side * s for p, q_ in sh] for s in (-h, h)], SW[m], 30, True, True)
    out_["ignition_key"] = pivot(join("ignition_key", kit), LOCK)
    # needles, each about +z on the face of its dial, at zero
    for n, g in (("needle_speed", cabin.SPEED), ("needle_rpm", cabin.REVS)):
        kit = []; L = g["r"] / W * CLUSTER * .80; t = math.radians(g["start"]); d, s = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        skin([[d * r + s * e + Vector((0, 0, z)) for r, e in ((-.010, .0017), (-.010, -.0017), (L, -.0007), (L, .0007))] for z in (.002, .0034)], SW["red"], 30, True, True); turned([(0, .0066), (.0048, .0062), (.0052, 0)], (0, 0, 0), (0, 0, 1), BLACK, 14)
        o = join(n, kit); o.data.materials.clear(); o.data.materials.append(bpy.data.materials["gauges"]); o.location = lifted(face(g["at"])) + out * .0012; o.rotation_euler = (math.atan2(up.z, up.y), 0, 0); out_[n] = o
    # steering wheel, column along +z: three spokes, no badge
    kit = []; N, M = 44, 10
    skin([[((.168 + .014 * math.cos(b_)) * math.cos(a_), (.168 + .014 * math.cos(b_)) * math.sin(a_), .0155 * math.sin(b_)) for b_ in (2 * math.pi * j / M for j in range(M))] for a_ in (2 * math.pi * i / N for i in range(N + 1))], BLACK, 80, True)
    for ang in (186, -6, 270):
        R = Matrix.Rotation(math.radians(ang), 3, "Z"); rows = [(.040, .046, -.014), (.075, .036, -.012), (.115, .025, -.008), (.160, .021, -.001)]
        skin([[R @ Vector((r, y, z)) for y, z in ((-w_, h - .006), (w_, h - .006), (w_ * .92, h + .004), (w_ * .55, h + .0075), (-w_ * .55, h + .0075), (-w_ * .92, h + .004))] for r, w_, h in rows], DARK, 60, True, True)
    # the padded middle, wider at the top, with a seam round it
    pad = lambda s, d: [Vector((x * s * (1 + .18 * y / .06), y * s - .004, d)) for x, y in oval(.070, .058, 24, .62)]
    facing(skin([pad(s, d) for s, d in ((.92, -.030), (1.0, -.018), (1.0, -.004), (.965, .004), (.95, .0025), (.93, .006), (.70, .0105), (.35, .0125), (.001, .013))], DARK, 60, True), (0, 0, 1))
    turned([(.0118, .0165), (.0142, .0160), (.0142, .0145), (.0128, .0140)], (0, .002, 0), (0, 0, 1), TRIM, 28); rod((0, 0, -.10), (0, 0, -.026), .030, BLACK, 16)
    o = join("steering", kit); o.location = WHEEL; o.rotation_euler = (math.radians(68), 0, 0); out_["steering"] = o
    return out_

SIZE = 2048   # of the baked picture
def unseen(o, walls):
    """Drops what nobody can ever see, like the backs and undersides of boxes: no ray reaches it from the seats or from round the car."""
    import random
    V, F = [], []
    for q in [o] + walls: n = len(V); V += [q.matrix_world @ v.co for v in q.data.vertices]; F += [[n + i for i in p.vertices] for p in q.data.polygons]
    tree = BVHTree.FromPolygons(V, F); r = random.Random(3); eyes = [Vector((r.uniform(-.62, .62), r.uniform(-.55, .25), r.uniform(.62, 1.08))) for _ in range(110)] + [Vector((k * X + r.uniform(-.14, .14), -.24 + r.uniform(-.12, .14), .95 + r.uniform(-.08, .08))) for k in (1, -1) for _ in range(45)]
    eyes += [Vector((3 * math.cos(a) * c, -.3 + 3.4 * math.sin(a) * c, .5 + 2.6 * math.sin(e))) for a, e in ((r.uniform(0, 6.283), r.uniform(.05, 1.4)) for _ in range(90)) for c in (math.cos(e),)]
    bm = bmesh.new(); bm.from_mesh(o.data); gone = []
    for f in bm.faces:
        c = f.calc_center_median(); spots = [c] + [c.lerp(v.co, t) for v in f.verts for t in (.5, .93)]
        if not any((e - p).dot(f.normal) > 0 and not tree.ray_cast(p + f.normal * .0006, (e - p).normalized(), (e - p).length)[0] for e in eyes for p in spots): gone.append(f)
    print("UNSEEN", sum(len(f.verts) - 2 for f in gone), "of", sum(len(f.verts) - 2 for f in bm.faces)); bmesh.ops.delete(bm, geom=gone, context="FACES"); bm.to_mesh(o.data); bm.free()

def bake(objs, controls, path):
    """One picture for the whole cabin: its colours, cloth and lettering, with soft shadow in every corner, a little wear on the edges and a leather grain."""
    from bpy_extras.mesh_utils import mesh_linked_uv_islands
    bpy.ops.object.select_all(action="DESELECT"); baked = lambda o, p: o.data.materials[p.material_index].name in ("atlas", "controls")
    for o in objs:
        o.data.uv_layers.new(name="Bake"); o.data.uv_layers.active = o.data.uv_layers["Bake"]; o.select_set(True)
        for p in o.data.polygons: p.select = baked(o, p)
    bpy.context.view_layer.objects.active = objs[0]; bpy.context.scene.tool_settings.use_uv_select_sync = False
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE"); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001, margin_method="FRACTION"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    # What the driver looks at gets more of the picture than floor, roof and luggage deck.
    for o in objs:
        me, uv = o.data, o.data.uv_layers["Bake"].data
        for part in mesh_linked_uv_islands(me):
            ps = [me.polygons[i] for i in part if baked(o, me.polygons[i])]
            if not ps: continue
            c = sum((p.center * p.area for p in ps), Vector()) / max(1e-9, sum(p.area for p in ps))
            k = 7.5 if any(me.materials[p.material_index].name == "controls" for p in ps) else 2.1 if o.name != "interior" or c.y > .27 and c.z > .45 else 1.5 if c.y > -.60 and .30 < c.z < 1.0 and abs(c.x) < .64 else .95 if c.y > -.62 and .30 < c.z < 1.0 else .42
            ls = [l for p in ps for l in p.loop_indices]; mid = sum((uv[l].uv for l in ls), Vector((0, 0))) / len(ls)
            for l in ls: uv[l].uv = mid + (uv[l].uv - mid) * k
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0011, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
    im = bpy.data.images.new("cabin", SIZE, SIZE); im.colorspace_settings.name = "sRGB"; back = []
    for name in ("atlas", "controls", "gauges"):
        m = bpy.data.materials[name]; t = m.node_tree; new = lambda n: t.nodes.new("ShaderNode" + n); link = t.links.new; pic = new("TexImage"); pic.image = im; out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); was = out.inputs["Surface"].links[0].from_socket
        src = new("TexImage"); src.image = controls if name == "controls" else bpy.data.images["atlas"]; way = new("UVMap"); way.uv_map = "UVMap"; link(way.outputs[0], src.inputs["Vector"])
        ao, edge, where, grain, big, wear, a1, a2, a3, mul1, mul2, mix, glow = [new(n) for n in ("AmbientOcclusion", "AmbientOcclusion", "TexCoord", "TexVoronoi", "TexNoise", "TexNoise", "MapRange", "MapRange", "MapRange", "Math", "Math", "MixRGB", "Emission")]
        ao.samples = 24; ao.inputs["Distance"].default_value = .07; edge.samples = 12; edge.inside = True; edge.inputs["Distance"].default_value = .005
        grain.inputs["Scale"].default_value = 300; big.inputs["Scale"].default_value = 9; big.inputs["Detail"].default_value = 4
        for n in (grain, big): link(where.outputs["Object"], n.inputs["Vector"])
        for n, v, f0, f1, t0, t1 in ((a1, grain.outputs["Distance"], 0, .75, 1.05, .94), (a2, big.outputs[0], .3, .7, .99, 1.01), (a3, edge.outputs["AO"], .35, 1, 1.35, 1)): link(v, n.inputs["Value"]); n.inputs["From Min"].default_value, n.inputs["From Max"].default_value, n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = f0, f1, t0, t1
        shade = new("MapRange"); link(ao.outputs["AO"], shade.inputs["Value"]); shade.inputs["To Min"].default_value, shade.inputs["To Max"].default_value = .38, 1.05
        t3 = new("Math")
        for n, p, q in ((mul1, a1, a2), (mul2, mul1, a3), (t3, mul2, shade)): n.operation = "MULTIPLY"; link(p.outputs[0], n.inputs[0]); link(q.outputs[0], n.inputs[1])
        mix.blend_type = "MULTIPLY"; mix.inputs["Fac"].default_value = 1; link(src.outputs[0], mix.inputs["Color1"]); link(t3.outputs[0], mix.inputs["Color2"]); link(mix.outputs[0], glow.inputs["Color"]); link(glow.outputs[0], out.inputs["Surface"]); t.nodes.active = pic; back.append((t, was, out))
    copies = []
    for o in objs: c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); copies.append(c)
    hidden = [o for o in bpy.data.objects if o not in copies and not o.hide_render]
    for o in hidden: o.hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies:
        b = bmesh.new(); b.from_mesh(c.data); bmesh.ops.delete(b, geom=[f for f in b.faces if c.data.materials[f.material_index].name == "gauges"], context="FACES"); b.to_mesh(c.data); b.free(); c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); one = bpy.context.view_layer.objects.active; one.data.uv_layers.active = one.data.uv_layers["Bake"]; one.data.uv_layers["Bake"].active_render = True
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 6; s.cycles.device = "CPU"; bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
    px = np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4); on = px[..., :3].sum(-1) > .002; print("CABIN %.0f%% of the picture" % (on.mean() * 100))
    for _ in range(10):   # colour runs on past every piece's edge, or black would show at the seams
        total, count = np.zeros_like(px), np.zeros(on.shape, np.float32)
        for d, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)): total += np.roll(px * on[..., None], d, axis); count += np.roll(on, d, axis)
        new_ = ~on & (count > 0); px[new_] = total[new_] / count[new_][:, None]; on |= new_
    px[..., 3] = 1; im.pixels = px.ravel().tolist(); im.filepath_raw = path; im.file_format = "PNG"; im.save(); im.pack(); bpy.data.objects.remove(one)
    for o in hidden: o.hide_render = False
    for t, was, out in back: t.links.new(was, out.inputs["Surface"])
    for o in objs:
        me = o.data; old, new_ = me.uv_layers["UVMap"].data, me.uv_layers["Bake"].data
        for p in me.polygons:
            if baked(o, p):
                for l in p.loop_indices: old[l].uv = new_[l].uv
        me.uv_layers.remove(me.uv_layers["Bake"]); me.uv_layers.active = me.uv_layers["UVMap"]; names = [m.name for m in me.materials]; final = ["gauges" if n == "gauges" else "cabin" for n in names]; kinds = sorted({final[p.material_index] for p in me.polygons}); to = [kinds.index(final[p.material_index]) for p in me.polygons]; me.materials.clear()
        for k in kinds: me.materials.append(bpy.data.materials[k])
        me.polygons.foreach_set("material_index", to); me.update()
    x = bpy.data.materials["cabin"]; n = x.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; x.node_tree.links.new(n.outputs[0], x.node_tree.nodes["Principled BSDF"].inputs["Base Color"])

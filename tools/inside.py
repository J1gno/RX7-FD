"""The cabin, built here from scratch: right-hand drive, two seats. Units and axes as in tools/prepare.py, before the car grows."""
import math, os
import bpy
import numpy as np
from mathutils import Matrix, Vector
import cabin
from kit import block, solid, join, pivot, paint
COLOURS = {"dark": (.060, .060, .064), "mid": (.095, .095, .10), "trim": (.20, .20, .21), "black": (.030, .030, .032), "metal": (.55, .55, .57), "roof": (.30, .30, .31), "orange": (1., .42, .10), "red": (.72, .035, .025), "white": (.80, .80, .78), "glassy": (.34, .38, .42)}
SW = {n: ((i * 64 + 32) / cabin.SIZE, 32 / cabin.SIZE) for i, n in enumerate(COLOURS)}
DARK, MID, TRIM, BLACK = (SW[n] for n in ("dark", "mid", "trim", "black"))
X, SEAT, WHEEL = .36, Vector((.36, -.16, .12)), Vector((.36, .235, .655))   # driver's middle, seat point, steering wheel
MIRROR, MIRROR_WAY = Vector((0, .112, 1.072)), Vector((.379, -.920, -.099)).normalized()   # the inside mirror, turned to the driver
LEVER, LOCK = Vector((0, .06, .435)), Vector((.505, .335, .60))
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

def seat(x):
    US = [-1, -.96, -.88, -.76, -.64, -.52, -.26, 0, .26, .52, .64, .76, .88, .96, 1]
    def cushion(w, top, rings, frame):
        rows = [[frame(x + u * w * wk, top(u) * hk, l) for u in US] + [frame(x + w * wk * .94, 0, l), frame(x - w * wk * .94, 0, l)] for l, hk, wk in rings]
        o = skin(rows, DARK, 60, True, True); n = len(US) + 2; lay(o, "cloth", lambda p: p.index < (len(rings) - 1) * n and 4 <= p.index % n <= 9)
    def bucket(base, wing): return lambda u: (base + wing * step((abs(u) - .5) / .3)) * (1 if abs(u) < .9 else .8 if abs(u) < .98 else .5)
    z = SEAT.z + .075; c, s = math.cos(math.radians(17)), math.sin(math.radians(17)); y = SEAT.y - .27
    back = lambda px, h, l: (px, y + h * c - l * s, z + .03 + h * s + l * c)
    cushion(.245, bucket(.070, .060), [(SEAT.y - .23, .8, .95), (SEAT.y - .18, 1, 1), (SEAT.y, 1, 1), (SEAT.y + .14, 1.12, 1), (SEAT.y + .22, 1.12, .98), (SEAT.y + .255, .8, .94), (SEAT.y + .262, .3, .90)], lambda px, h, l: (px, l, z + h))
    # Back and head restraint in one piece, narrowing at the shoulders like a sports seat's.
    cushion(.250, bucket(.085, .075), [(0, .6, .90), (.04, .95, .96), (.16, 1.05, 1), (.30, 1.05, 1.02), (.42, .95, .97), (.50, .82, .80), (.545, .74, .60), (.60, .80, .52), (.66, .82, .50), (.70, .62, .44), (.712, .2, .38)], back)
    for q in (-1, 1): add((x + q * .19 - .014, SEAT.y - .20, .186), (x + q * .19 + .014, SEAT.y + .20, z + .004), BLACK)
    turned([(0, .024), (.012, .022), (.014, 0)], (x - math.copysign(.245, -x) * 1.0, SEAT.y - .20, z + .05), (math.copysign(1, x), 0, 0), BLACK, 16)

def build():
    global kit
    kit = []
    # floor, tunnel, sides, luggage deck
    lay(add((-.80, -.72, .186), (.80, .74, .194)), "carpet"); lay(facing(skin([[(x, y, z) for y, z in ((.44, .19), (.61, .28), (.642, .625))] for x in (-.80, 0, .80)]), (0, -1, 0)), "carpet")
    lay(add((-.55, -1.92, .555), (.55, -.66, .570)), "carpet"); lay(add((-.80, -.70, .19), (.80, -.66, .570)), "carpet")
    for k in (-1, 1): lay(facing(skin([[(k * x, y, z) for x, z in ((.54, .56), (.555, .66 + .04 * w_), (.60, .70 + .065 * w_), (.72 + .08 * w_, .715 + .075 * w_))] for y, w_ in ((-1.92, 0), (-1.60, .6), (-1.2, 1), (-.9, 1), (-.66, 1))]), (-k, 0, 1)), "carpet"); pair(k, .54, .80, -.70, -.66, .56, .79)
    for x in (X, -X): lay(add((x - .23, .10, .194), (x + .23, .52, .202), bevel=.003), "carpet"); seat(x)
    # doors: a deep panel whose arm rest rises to meet the dash
    for k in (-1, 1):
        ys = np.linspace(-.64, .66, 15); rows = []
        for y in ys:
            low_ = .07 * step((y - .26) / .30); arm = .10 * bump(y, -.02, .30, .30); h = .475 + .10 * step((y + .2) / .75)
            rows.append([(k * x, y, z) for x, z in ((.800, .19), (.770, .23), (.765, h - .115), (.768 - arm, h - .055), (.764 - arm, h - .010), (.776 - arm * .85, h + .004), (.780, h + .022), (.775, .735 - .5 * low_), (.755, .752 - low_), (.725, .762 - low_), (.703, .785 - low_), (.698, .800 - low_))])   # its top stays inside the window
        o = facing(skin(rows, DARK, 38), (-k, 0, 0)); lay(o, "cloth", lambda p: h - .1 < p.center.z < .74 and p.index % 11 == 6)
        # the black cover over the inside of the mirror's corner
        facing(skin([[(k * (a_ + .006), y0 + .002, z), (k * a_, y0, z), (k * b_, y1, z)] for z, y0, a_, y1, b_ in ((.735, .140, .712, .430, .648), (.768, .150, .702, .430, .648), (.790, .188, .699, .405, .652), (.815, .190, .696, .370, .654), (.845, .192, .688, .335, .650), (.875, .195, .679, .295, .640), (.905, .198, .667, .255, .636), (.935, .201, .650, .225, .628))], DARK, 40), (-k, 0, 0))
        turned([(0, .080), (.010, .078), (.012, .066), (.005, .060), (.004, 0)], (k * .768, .42, .315), (-k, 0, 0), BLACK, 24)
        pair(k, .755, .778, .18, .32, .655, .700, BLACK, .006); pair(k, .748, .760, .205, .300, .668, .688, TRIM, .003)
        pair(k, .690, .755, -.03, .10, .494, .502, BLACK, .003); [pair(k, .705, .738, -.015 + i * .055, .025 + i * .055, .501, .507, MID, .002) for i in range(2)]
        belt = [(.60, 1.03), (.665, .92), (.735, .80), (.770, .50), (.768, .22)]; facing(skin([[(k * x, y, z) for y in (-.60, -.555)] for x, z in belt], BLACK, 60), (-k, 0, 0)); pair(k, .575, .605, -.605, -.550, 1.015, 1.045, BLACK, .005)
    # dash: one sweep from door to door, thick over the gauges, cut back in front of the passenger, coming forward in the middle
    xs = sorted({*np.linspace(-.80, .80, 41).round(4)}); rows = []
    for x in xs:
        hood, mid = bump(x, X, .205, .09), bump(x, -.02, .11, .15); f = .442 - .042 * mid - .007 * hood + .05 * step((abs(x) - .62) / .2); edge = step((abs(x) - .56) / .22); top = .765 + .052 * hood * (1 - edge) + .012 * mid - .055 * edge; low = .505
        cut = .075 * hood
        rows.append([(x, y, z) for y, z in ((.68 - .10 * edge, .768 - .065 * edge), (.60 - .05 * edge - .11 * hood, top + .002), (f + .05, top), (f + .012, top - .008), (f, top - .026), (f + .012 + cut * 1.13, top - .042 - .010 * hood), (f + .013 + cut * 1.6, .665), (f + .012 + cut * .5, .600), (f + .012, .565), (f + .085, low), (f + .22, low - .03))])
    facing(skin(rows, DARK, 42), (0, -1, .3))
    # cluster behind the hood: leaning plate with raised rims round the dials
    a, b = Vector((X - .195, .497, .607)), Vector((X - .195, .545, .765)); w = Vector((.39, 0, 0)); up = b - a; out = w.cross(up).normalized()
    plate = add((X - .219, .55, .590), (X + .219, .61, .785), BLACK); picture("cluster", [a, a + w, b + w, b], "gauges")
    W, H = cabin.PARTS["cluster"][2:]; face = lambda p: a + w * (p[0] / W) + up * (p[1] / H)
    for p, r in [(cabin.REVS["at"], 114), (cabin.SPEED["at"], 90)] + [(q[0], 46) for q in cabin.SMALL]: r = r / W * .39; turned([(0, r * 1.05), (.007, r * 1.03), (.007, r * .985), (.0004, r * .97)], face(p), out, TRIM, 26)
    # middle panel: one curved face turned towards the driver, from the vents on the crest down into the console
    turn = Matrix.Rotation(math.radians(13), 3, "Z"); spot = lambda x, y, z: Vector((0, .40, 0)) + turn @ Vector((x, y - .40, 0)) + Vector((0, 0, z))
    pts = [(.788, .440), (.782, .412), (.768, .394), (.745, .383), (.640, .365), (.545, .345), (.500, .325), (.462, .285), (.440, .225)]
    facing(skin([[spot(x * (1 - .10 * step((z - .74) / .05)), y + (.075 if abs(x) > .150 else .026 if abs(x) > .140 else .008 if abs(x) > .126 else 0) + .10 * x * x, z) for z, y in pts] for x in (-.158, -.146, -.134, -.115, -.06, 0, .06, .115, .134, .146, .158)], DARK, 60), (0, -1, .4))
    def front(x, z, out=.0015):
        for (z1, y1), (z0, y0) in zip(pts, pts[1:]):
            if z0 <= z <= z1: return spot(x, y0 + (y1 - y0) * (z - z0) / (z1 - z0) + .10 * x * x - out, z)
    side, rise = turn @ Vector((1, 0, 0)), lambda z: (front(0, z + .01) - front(0, z - .01)).normalized()
    for k in (-1, 1): grille(front(k * .056, .735, .003), side, rise(.735), .046, .022, 4, lean=k * -.35)
    # Heater: marks from the picture, the knobs themselves round and gripped; a red hazard button beside them.
    hw_, hh_ = cabin.PARTS["heater"][2:]; size = .216 / hw_; top = .706; knob_at = lambda px, py, out=.002: front(-.108 + px * size, top - py * size, out); hatch_ = side.cross(rise(.66))
    for i in range(6):   # in strips, as the panel is curved
        u0, u1 = i / 6, (i + 1) / 6; picture("heater", [front(-.108 + u * .216, z) for u, z in ((u0, top - hh_ * size), (u1, top - hh_ * size), (u1, top), (u0, top))], u=(u0, u1))
    for (x, y, r), a_ in zip(cabin.KNOBS, (120, 60, 90)):
        c_ = knob_at(x, y); r *= size; turned([(0, r * .74), (.005, r * .70), (.007, r * .55), (.017, r * .50), (.019, r * .42), (.0185, 0)], c_, hatch_, BLACK, 18); d_ = side * math.cos(math.radians(a_)) + rise(.66) * math.sin(math.radians(a_)); e_ = hatch_.cross(d_)
        facing(skin([[c_ + d_ * q + e_ * s + hatch_ * .0195 for q in (r * .08, r * .46)] for s in (-.0011, .0011)], SW["white"]), hatch_)
    turned([(0, .0105), (.003, .0102), (.004, .0085), (.008, .0082), (.009, .006), (.009, 0)], front(-.120, .676, .002), hatch_, SW["red"], 12)
    for i in range(4): x_ = -.066 + i * .044; plaque(front(x_, .611, .002), side, rise(.611), .018, .0075, [(1, 0), (.95, .004), (.8, .005), (.001, .005)], BLACK, .4)
    # radio in its frame, and an open tray under it
    plaque(front(0, .570, .001), side, rise(.570), .112, .0335, [(1, 0), (.985, .005), (.95, .005)], BLACK, .25); picture("radio", [front(x, z, .006) for x, z in ((-.100, .541), (.100, .541), (.100, .599), (-.100, .599))])
    # passenger side: the airbag's lid, and the vents at both ends; the driver's is tall, with the mirror switch under it
    plaque((-.405, .4530, .672), (1, 0, 0), (0, -.01, 1), .180, .038, [(1.015, -.004), (1.0, .0008), (.985, -.0012), (.97, .0030), (.90, .0042), (.001, .0046)], DARK, .32)
    grille((-.668, .4570, .672), (1, -.26, 0), (0, 0, 1), .034, .034, 5); grille((.674, .4580, .664), (1, .28, 0), (0, 0, 1), .025, .046, 7)
    turned([(-.004, .024), (.004, .023), (.006, .018), (.002, .016), (.002, .009), (.009, .007), (.009, 0)], (.674, .4600, .572), (.27, -1, 0), BLACK, 14)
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
    rod((X, .315, .627), (X, .52, .545), .042, DARK, 14, .055)
    for k in (-1, 1): rod((X + k * .035, .325, .628), (X + k * .135, .305, .650), .0055, BLACK, 8); rod((X + k * .105, .311, .643), (X + k * .145, .303, .652), .0088, BLACK, 8)
    m_, back_ = MIRROR, Vector((MIRROR_WAY.x, MIRROR_WAY.y, MIRROR_WAY.z)); r_ = Vector((0, 0, 1)).cross(back_).normalized(); u_ = back_.cross(r_)
    plaque(m_, r_, u_, .118, .034, [(.55, -.034), (.80, -.030), (.97, -.016), (1.0, -.004), (1.0, .002), (.965, .003), (.955, .000)], BLACK, .42); rod(m_ - back_ * .030, (0, .150, 1.120), .007)
    for k in (-1, 1): add((min(k * .09, k * .42), -.17, 1.158), (max(k * .09, k * .42), -.055, 1.168), SW["roof"], .004, rot=((0, -.11, 1.163), -16))
    # ignition lock on the column
    OUT = Vector((.30, -.93, .20)).normalized(); foot = LOCK - OUT * .07; rod(Vector((X + .02, .39, .60)), foot + OUT * .012, .019, BLACK, 8); turned([(0, .018), (.066, .0178), (.070, .015), (.070, 0)], foot, OUT, BLACK, 14); turned([(0, .0135), (.003, .0135), (.0035, 0)], LOCK - OUT * .0025, OUT, SW["metal"], 14)
    out_ = {"interior": join("interior", kit)}
    kit = []; plaque(m_, r_, u_, .113, .0325, [(1, .0005), (.001, .0005)], BLACK, .42); out_["glass_rear"] = paint(join("glass_rear", kit), "mirror")
    # the lever and the key are parts of their own
    kit = []; top = LEVER + Vector((0, -.012, .150)); ax = Vector((0, -.12, 1)).normalized(); rod(LEVER, top, .0065, SW["metal"], 8); turned([(-.028, .010), (-.020, .018), (-.004, .0245), (.010, .0245), (.020, .018), (.022, 0)], top, ax, BLACK, 20)
    c = top + ax * .0225; v = Vector((0, 1, .12)).normalized() * .0118; picture("knob", [c + Vector((i * .0118, 0, 0)) + v * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); out_["gear_stick"] = pivot(join("gear_stick", kit), LEVER)
    kit = []; side = OUT.cross(Vector((0, 0, 1))).normalized(); tall = side.cross(OUT)
    for m, sh, h in (("metal", [(-.004, -.0042), (.016, -.0042), (.016, .0042), (-.004, .0042)], .0011), ("black", [(.013, -.006), (.017, -.013), (.028, -.0155), (.039, -.012), (.0445, 0), (.039, .012), (.028, .0155), (.017, .013), (.013, .006)], .0026)):
        skin([[LOCK + OUT * p + tall * q_ + side * s for p, q_ in sh] for s in (-h, h)], SW[m], 30, True, True)
    out_["ignition_key"] = pivot(join("ignition_key", kit), LOCK)
    # needles, each about +z on the face of its dial, at zero
    for n, g in (("needle_speed", cabin.SPEED), ("needle_rpm", cabin.REVS)):
        kit = []; L = g["r"] / W * .39 * .80; t = math.radians(g["start"]); d, s = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
        skin([[d * r + s * e + Vector((0, 0, z)) for r, e in ((-.010, .0017), (-.010, -.0017), (L, -.0007), (L, .0007))] for z in (.002, .0034)], SW["red"], 30, True, True); turned([(0, .0066), (.0048, .0062), (.0052, 0)], (0, 0, 0), (0, 0, 1), BLACK, 14)
        o = join(n, kit); o.data.materials.clear(); o.data.materials.append(bpy.data.materials["gauges"]); o.location = face(g["at"]) + out * .0012; o.rotation_euler = (math.atan2(up.z, up.y), 0, 0); out_[n] = o
    # steering wheel, column along +z: three spokes, no badge
    kit = []; N, M = 44, 10
    skin([[((.168 + .014 * math.cos(b_)) * math.cos(a_), (.168 + .014 * math.cos(b_)) * math.sin(a_), .0155 * math.sin(b_)) for b_ in (2 * math.pi * j / M for j in range(M))] for a_ in (2 * math.pi * i / N for i in range(N + 1))], BLACK, 80, True)
    for ang in (186, -6, 270):
        R = Matrix.Rotation(math.radians(ang), 3, "Z"); rows = [(.040, .046, -.014), (.075, .036, -.012), (.115, .025, -.008), (.160, .021, -.001)]
        skin([[R @ Vector((r, y, z)) for y, z in ((-w_, h - .006), (w_, h - .006), (w_ * .92, h + .004), (w_ * .55, h + .0075), (-w_ * .55, h + .0075), (-w_ * .92, h + .004))] for r, w_, h in rows], DARK, 60, True, True)
    # the padded middle, wider at the top, with a seam round it
    pad = lambda s, d: [Vector((x * s * (1 + .18 * y / .06), y * s - .004, d)) for x, y in oval(.070, .058, 24, .62)]
    facing(skin([pad(s, d) for s, d in ((.92, -.030), (1.0, -.018), (1.0, -.004), (.965, .004), (.95, .0025), (.93, .006), (.70, .0105), (.35, .0125), (.001, .013))], DARK, 60, True), (0, 0, 1))
    turned([(.0118, .0165), (.0142, .0160), (.0142, .0145), (.0128, .0140)], (0, .002, 0), (0, 0, 1), TRIM, 28); rod((0, 0, -.17), (0, 0, -.03), .024, DARK)
    o = join("steering", kit); o.location = WHEEL; o.rotation_euler = (math.radians(68), 0, 0); out_["steering"] = o
    return out_

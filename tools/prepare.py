"""Turns Jiaxing's Mazda RX-7 (assets/source/mazda_rx-7.glb, CC BY 4.0) into the game car.
Run from the project folder: blender -b --factory-startup -P tools/prepare.py -- assets/rx7.bin [check.blend]
Then ver. 2, which holds only the parts that differ: ... -- assets/rx7_wide.bin [check.blend] --wide"""
import math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "..", "assets", "source", "mazda_rx-7.glb"))
import bay, export, kit, inside
from mathutils.bvhtree import BVHTree
from kit import *
WIDE = "--wide" in args; args = [a for a in args if a != "--wide"]
kit.col = col = bpy.context.scene.collection
raw = kit.raw
# The game's people are large, so the car grows and its cabin gets taller above the belt line, as on the AE86.
GROW, BELT, TALL = 1.10, .80, 1.12
SCALE, MID = .957, Vector((-3.435, .3325, -.0872))
NORM = Matrix.Scale(SCALE, 4) @ Matrix.Translation(-MID)
def at(x, y, z=0.): return NORM @ Vector((x, y, z))   # a point of the source in this script's units
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    mw = o.matrix_world.copy(); o.parent = None; o.data.transform(NORM @ mw); o.matrix_world = Matrix.Identity(4)
    for v in o.data.vertices: v.co.z += max(0, v.co.z - BELT) * (TALL - 1)
    raw[o.name.replace("RX7_GROUP:", "").replace("polySurface", "p").removesuffix("_0")] = o

for m in list(bpy.data.materials): m.name = "src_" + m.name
mat("paint", (.93, .93, .91), .0, .72); mat("black", (.014, .014, .015), .9, .25); mat("gloss", (.02, .02, .022), .0, .75)
mat("tyre", (.03, .03, .032), .0, .15); mat("rim", (.52, .53, .55), .75, .6); mat("glass", (.03, .035, .04), .0, .95, .5)
mat("amber", (.85, .30, .02), .0, .8); mat("red", (.20, .006, .005), .0, .8); mat("lens", (.75, .76, .78), .1, .85); mat("atlas", (1, 1, 1), .0, .30, tex="atlas"); mat("gauges", (1, 1, 1), .0, .5, tex="atlas", emission=.7); mat("cabin", (1, 1, 1), .0, .28, tex="cabin"); mat("controls", (1, 1, 1)); mat("engine", (1, 1, 1), .0, .42, tex="engine"); mat("engine_metal", (1, 1, 1), .55, .48, tex="engine"); mat("belt", (1, 1, 1), .0, .25, tex="belt"); mat("clear", (.10, .10, .11), .0, .95, .22); mat("mirror", (.6, .63, .66), .9, .9)

# ---- what does not belong on this car: badges, lettering, stray faces, the source's rough cabin and flat floor -------------
def drop(name, want):
    bpy.data.objects.remove(cut(name, want))
def src(lo, hi, x0, x1, y0, y1, d=.02):
    """Whether an island lies in this box of the source's own coordinates."""
    a, b = at(x0, y0), at(x1, y1); return a.x - d <= lo.x and hi.x <= b.x + d and a.y - d <= lo.y and hi.y <= b.y + d
drop("p11_Black", lambda lo, hi: hi.y < at(0, -1.8).y or lo.y > at(0, 2.2).y)
drop("p11_Car_paint", lambda lo, hi: hi.y < at(0, -1.8).y and hi.z - lo.z < .03)
drop("p10_Black", lambda lo, hi: .67 < lo.x and hi.x < .71 and -.32 < lo.y and hi.y < -.04 and lo.z > .81 and hi.z < .88)   # floats in the right window
# Scraps under the bumper that only the front lip used to hide.
for n in ("p10_Car_paint", "p11_Car_paint"): drop(n, lambda lo, hi: lo.y > at(0, 1.95).y and hi.z < .25)
for n in ("Plane.004_Black", "p10_lambert1", "p10_Pure_black"): bpy.data.objects.remove(raw.pop(n))

# ---- moving parts ----------------------------------------------------------------------------------------------------------
def within(poly, p):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p.y) != (y1 > p.y) and p.x < (x1 - x0) * (p.y - y0) / (y1 - y0) + x0: c = not c
    return c
both = lambda half: [(-x, y) for x, y in half] + [(x, y) for x, y in reversed(half)]
half = lambda pts: [((x - MID.x) * SCALE, (y - MID.y) * SCALE) for x, y in pts]
# Along the source's own panel gaps, the right half from the front to the back.
HOOD = both(half([(-3.435, 2.283), (-3.2, 2.262), (-2.937, 2.206), (-2.937, 1.975), (-2.905, 1.935), (-2.83, 1.905), (-2.7185, 1.905), (-2.7185, .76), (-2.8, .87), (-2.95, 1.0), (-3.2, 1.09), (-3.435, 1.118)]))
HATCH = both(half([(-3.435, -.482), (-3.1, -.497), (-2.95, -.525), (-2.86, -.57), (-2.79, -.65), (-2.745, -.75), (-2.728, -.87), (-2.735, -1.05), (-2.765, -1.35), (-2.805, -1.71), (-2.95, -1.765), (-3.1, -1.79), (-3.435, -1.805)]))
hood = cut("p10_Car_paint", lambda f: within(HOOD, f.calc_center_median()) and f.calc_center_median().z > .52 and f.normal.z > .3, False)
hatch = cut("p10_Car_paint", lambda f: within(HATCH, f.calc_center_median()) and f.calc_center_median().z > .76 and f.normal.z > .05, False)
hatch_glass = cut("p10_Glass", lambda lo, hi: src(lo, hi, -4.10, -2.77, -1.50, -.57) and hi.x - lo.x > 1)
roof = cut("p10_Black", lambda lo, hi: hi.x - lo.x > 1 and hi.z > 1.15)
lip = cut("p10_Black", lambda lo, hi: src(lo, hi, -4.37, -2.50, 1.2, 2.49) and hi.x - lo.x > 1.5)

# ---- outside -----------------------------------------------------------------------------------------------------------------
RAISE = 42  # degrees the pop-ups lift; Core.RaiseAngle in the mod
def empty(name, where, parent=None):
    e = bpy.data.objects.new(name, None); col.objects.link(e); e.parent = parent; e.location = Vector(where) - (parent.location if parent else Vector()); return e
def take(*names): return [raw[n] for n in names if n in raw]
def split(o, want):
    """Moves the faces want(face) picks into an object of their own."""
    raw["_"] = o; new = cut("_", want, False); del raw["_"]; return new
def slice_(o, co, no):
    """Cuts the faces along a plane, so that a colour can end on a straight line."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no); bm.to_mesh(o.data); bm.free()
EDGE = at(0, .27).y
slice_(roof, (0, EDGE, 0), (0, 1, 0)); top = split(roof, lambda f: f.calc_center_median().y < EDGE)
paint(top, "paint"); paint(roof, "gloss")
for o in take("p10_Car_paint", "p11_Black", "p11_Car_paint"): paint(o, "paint")
for o in take("p10_Black", "Cylinder.003_Black"): paint(o, "black")
# The windows' frames are black on the real car; body colour between two black trims showed as thin broken lines.
frames = paint(cut("p10_Car_paint", lambda lo, hi: .51 < min(abs(lo.x), abs(hi.x)) and max(abs(lo.x), abs(hi.x)) < .72 and lo.z > .76 and -.71 < lo.y and hi.y < .35), "black")
paint(raw["p11_Mirror"], "mirror"); paint(raw["p10_white_light"], "lens")
# The smoked covers of the tail lamps run on over the hatch, where the wing's feet hid them.
flat_ = cut("p10_Glass", lambda f: f.normal.z > .6 and f.calc_center_median().y < at(0, -1.45).y and f.calc_center_median().z < .84 and abs(f.calc_center_median().x) > .5, False); bpy.data.objects.remove(flat_)
glass = join("glass", [paint(cut("p10_Glass", lambda lo, hi: hi.y > at(0, -1.4).y), "glass"), paint(raw["p10_Glass"], "clear"), paint(raw["p10_transglass"], "clear")])
def outward(o, way):
    """Turns every loose piece so that it faces this way; some lamps are inside out in the source."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    for part in islands(bm):
        if sum(f.normal.dot(way) * f.calc_area() for f in part) < 0: bmesh.ops.reverse_faces(bm, faces=part)
    bm.to_mesh(o.data); bm.free(); weld(o, 1e-5, 40); return o
tail = outward(paint(cut("p10_Black", lambda lo, hi: hi.x - lo.x > 1 and hi.y < -1.8 and lo.z > .5), "black"), Vector((0, -1, 0)))
back_ = dup(tail, "tail_back"); back_.data.flip_normals(); tail = join("tail", [tail, back_])   # parts of it are inside out in the source
for n in ("p10_rear_lights", "p10_rear_mid"): outward(raw[n], Vector((0, -1, 0)))
lip.name = "lip_1"; paint(lip, "black")

ind = {}
for s, k in (("l", -1), ("r", 1)):
    side = lambda lo, hi, k=k: (lo.x + hi.x) * k > .1
    ind[s] = join("lamp_ind_" + s, [paint(cut("p10_Side_lights", side), "amber"), paint(cut("p10_rear_lights", lambda lo, hi: side(lo, hi) and min(abs(lo.x), abs(hi.x)) > .62), "amber")])
reverse = paint(cut("p10_rear_mid", lambda lo, hi: hi.z < .6), "lens"); reverse.name = "lamp_reverse"
brake = join("lamp_brake", [paint(o, "red") for o in take("p10_rear_lights", "p10_rear_mid")])

pop = []
for s, n in (("l", "p8"), ("r", "p9")):
    lens = paint(raw[n + "_FrontLights"], "lens"); lid = raw[n + "_Car_paint"]
    # The lid's skin has the body colour; the bucket behind it is black.
    skin = split(lid, lambda f: f.normal.z > .35 and f.calc_center_median().z > .50)
    lid = join("lid_" + s, [paint(skin, "paint"), paint(lid, "black"), paint(raw[n + "_Black"], "black")])
    c = [v.co for v in skin.data.vertices]; hinge = max(c, key=lambda v: v.z - 2 * v.y)
    e = empty("popup_" + s, ((min(v.x for v in c) + max(v.x for v in c)) / 2, hinge.y, hinge.z - .012)); lens.name = "lamp_head_" + s
    pop += [e, pivot(lid, e.location, e), pivot(lens, e.location, e)]

# A dark well under each pop-up, or you would look through the nose when they are up.
wells = []
for s in ("l", "r"):
    c = [v.co + bpy.data.objects["popup_" + s].location for q in bpy.data.objects["lid_" + s].data.polygons if q.normal.z > .35 for v in [bpy.data.objects["lid_" + s].data.vertices[i] for i in q.vertices]]
    x0, x1, y0, y1 = min(v.x for v in c), max(v.x for v in c), min(v.y for v in c), max(v.y for v in c); near = lambda x, y: min(c, key=lambda v: (v.x - x) ** 2 + (v.y - y) ** 2).z - .022
    top_ = [(x, y, near(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    top_ = [(cx + (x - cx) * (.50 if y > cy and x * cx > cx * cx else .93), cy + (y - cy) * (.80 if y > cy else .97), z) for x, y, z in top_]; v = top_ + [(cx + (x - cx) * .7, cy + (y - cy) * .7, .50) for x, y, _ in top_]
    o = solid("well", "black", v, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7)], smooth=20); mid = Vector((cx, cy, .56))
    if sum(q.normal.dot(mid - q.center) for q in o.data.polygons) < 0: o.data.flip_normals()
    wells.append(o)
wing = join("spoiler_1", [paint(o, "black") for o in take("p5_Black", "p6_Black", "p7_Black")])
for n in ("p5_rear_lights",): bpy.data.objects.remove(raw.pop(n))
paint(hatch, "paint"); paint(hatch_glass, "glass")
# Under the wing's feet the source has no sheet metal: close it for the car without a wing.
near_ = [v.co.copy() for o in (hatch, raw["p10_Car_paint"]) for v in o.data.vertices if v.co.z > .7]
patches = []
for k in (-1, 1):
    spots = [Vector((k * abs(at(x, 0).x), at(0, y).y)) for x, y in ((-4.105, -1.462), (-3.98, -1.460), (-3.975, -1.59), (-3.97, -1.737), (-4.07, -1.708))]
    v = [min(near_, key=lambda c: (c.xy - s).length_squared) for s in spots]; print("PATCH", k, [tuple(round(c, 3) for c in q) for q in v], [round((q.xy - s).length, 3) for q, s in zip(v, spots)])
    o = solid("patch", "paint", [tuple(q) for q in v], [(0, 1, 2), (0, 2, 4), (2, 3, 4)], smooth=60)
    if sum(q.normal.z for q in o.data.polygons) < 0: o.data.flip_normals()
    patches.append(o)
HATCH_HINGE = Vector((0, max(v.co.y for v in hatch.data.vertices), max(v.co.z for v in hatch.data.vertices) - .01))
gate = pivot(join("hatch", [hatch, hatch_glass] + patches), HATCH_HINGE)
# A seal under the trunk lid's edge: through the gap one saw the cabin and out of the far windows.
near_ = BVHTree.FromPolygons([v.co + HATCH_HINGE for v in gate.data.vertices] + [v.co.copy() for v in raw["p10_Car_paint"].data.vertices], [list(q.vertices) for q in gate.data.polygons] + [[len(gate.data.vertices) + i for i in q.vertices] for q in raw["p10_Car_paint"].data.polygons])
loop_ = []
for p_, q_ in zip(HATCH, HATCH[1:] + HATCH[:1]):
    n_ = max(1, round(math.dist(p_, q_) / .06)); loop_ += [Vector(p_).lerp(Vector(q_), i / n_) for i in range(n_)]
def under_gap(p, n):
    z = [h.z for d in (-.022, -.012, .012, .022) for h in [near_.ray_cast(Vector((*(p + n * d), 1.5)), Vector((0, 0, -1)))[0]] if h and h.z > .6]; return min(z) - .010 if z else None
rim_ = []
for i, p_ in enumerate(loop_):
    t_ = (loop_[(i + 1) % len(loop_)] - loop_[i - 1]).normalized(); n_ = Vector((t_.y, -t_.x)); z_ = under_gap(p_, n_)
    if z_: back_ = p_.y < -1.93 and abs(p_.x) < .5; rim_.append([Vector((*(p_ - n_ * .020), z_)), Vector((*(p_ + n_ * (.036 if back_ else .020)), z_ - (.012 if back_ else 0)))])
seal = solid("seal", "black", [tuple(q) for r in rim_ for q in r], [(i * 2, i * 2 + 1, (i * 2 + 3) % (2 * len(rim_)), (i * 2 + 2) % (2 * len(rim_))) for i in range(len(rim_))], smooth=60)
for q in seal.data.polygons:
    if q.normal.z < 0: q.flip()
print("SEAL", len(rim_), "of", len(loop_))
HOOD_HINGE = Vector((0, at(0, .80).y, .78))
lid = empty("hood", HOOD_HINGE); hood.name = "hood_paint"; pivot(paint(hood, "paint"), HOOD_HINGE, lid)

def facing_up(o): o.data.flip_normals() if sum(q.normal.z for q in o.data.polygons) < 0 else None; return o
# A closed floor; the source has a hole there.
floor = [block("fl", "black", (-.57, -1.72, .170), (.57, 1.62, .185)), block("fl", "black", (-.845, -.80, .125), (.845, .80, .150))]
# Dark sheets behind the openings in the bumpers and the tail panel.
curve = [(x, -2.075 + .30 * x * x) for x in [i * .12 for i in range(-5, 6)]]
back = solid("bk", "black", [(x, y, z) for x, y in curve for z in (.665, .800 if abs(x) < .4 else .770)], [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(10)])
if sum(q.normal.y for q in back.data.polygons) > 0: back.data.flip_normals()
floor += [back, block("bk", "black", (-.76, 1.60, .17), (.76, 1.615, .47))] + [block("bk", "black", (min(k * .34, k * .70), -2.03, .41), (max(k * .34, k * .70), -1.98, .51)) for k in (-1, 1)]
# The black panel under the windscreen, between dash and hood: with the hood shut the bay is switched off, and without this panel you
# look down on the road from the driver's seat.
low_ = [v.co + HOOD_HINGE for v in hood.data.vertices]
def rear(x):
    c = min((v for v in low_ if abs(abs(v.x) - min(abs(x), .645)) < .06), key=lambda v: v.y); return c.y, c.z
xs_ = [-.70 + i * .10 for i in range(15)]; rows_ = []
for x in xs_: y, z = rear(x); rows_.append([(x, y - (.13 if abs(x) < .45 else .05), z - .012), (x, y - .03, z - .014), (x, y + .012, z - .020), (x, y + .040, z - .040), (x, y + .044, z - .085)])
cowl = solid("cowl", "black", [q for r in rows_ for q in r], [(i * 5 + j, i * 5 + 5 + j, i * 5 + 6 + j, i * 5 + 1 + j) for i in range(14) for j in range(4)], smooth=50)
if sum(q.normal.z for q in cowl.data.polygons) < 0: cowl.data.flip_normals()
floor.append(cowl)
# What fills the strip between windscreen and hood on the real car: a slotted plastic panel, and two wipers lying on the glass.
over_ = [(n, BVHTree.FromPolygons([v.co + off for v in o.data.vertices], [q.vertices for q in o.data.polygons])) for n, o, off in [("glass", glass, Vector()), ("hood", hood, HOOD_HINGE)] + [("panel", o, Vector()) for o in [top, roof, frames, seal] + [raw[n] for n in ("p11_Black", "p11_Car_paint", "p10_Black", "p10_Car_paint") if n in raw]]]
def above(x, y): return max(((h.z, n) for n, t in over_ for h in [t.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, -1)))[0]] if h), default=(0, ""))
def strip(x): ys = [y for y in np.arange(.44, .84, .003) if above(x, y)[1] == "panel" and above(x, y)[0] > .74]; return (min(ys), max(ys)) if ys else None
bars = []
for x in np.arange(-.57, .571, .0165):
    if min(abs(x - c) for c in (-.20, .20, .42)) < .03 or not strip(x): continue   # solid pieces between the slotted ones
    a_, b_ = strip(x); a_, b_ = a_ + .010, b_ - .010; q = [(x + d, y, above(x, y)[0] + h) for y in (a_, (a_ + b_) / 2, b_) for d, h in ((-.0042, .0005), (-.0030, .0050), (.0030, .0050), (.0042, .0005))]
    if b_ - a_ > .02: bars.append(facing_up(solid("bar", "gloss", q, [(i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j) for i in range(2) for j in range(3)], smooth=20)))
def tube(mt, path, r, n=6): r = r if isinstance(r, (list, tuple)) else [r] * len(path); return solid("tube", mt, [tuple(Vector(p) + Vector((0, math.cos(a) * q, math.sin(a) * q))) for p, q in zip(path, r) for a in (2 * math.pi * i / n for i in range(n))], [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(path) - 1) for j in range(n)] + [tuple(range(n)), tuple((len(path) - 1) * n + j for j in range(n))], smooth=50)
def foot(x, up): a_ = strip(x)[0] - .020 - up; return Vector((x, a_, above(x, a_)[0]))
for x0, x1, x2 in ((.50, .36, -.10), (.02, -.14, -.56)):
    bars.append(tube("black", [foot(x1 + (x2 - x1) * i / 8, .012) + Vector((0, 0, .006)) for i in range(9)], .0055)); mid_ = foot((x1 + x2) / 2, .012) + Vector((0, 0, .016)); hub_ = Vector((x0, sum(strip(x0)) / 2, above(x0, sum(strip(x0)) / 2)[0] + .012))
    bars.append(tube("gloss", [hub_, hub_.lerp(mid_, .30) + Vector((0, 0, .010)), hub_.lerp(mid_, .65) + Vector((0, 0, .007)), mid_], [.0095, .0075, .0060, .0045])); bars.append(facing_up(solid("hub", "gloss", [(hub_.x + .015 * math.cos(a), hub_.y + .015 * math.sin(a), hub_.z + h) for h in (-.010, .008) for a in (2 * math.pi * i / 10 for i in range(10))], [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)] + [tuple(range(10, 20))])))
print("STRIP", len(bars), sum(len(q.vertices) - 2 for o in bars for q in o.data.polygons), [tuple(round(float(v), 3) for v in strip(x)) for x in (0, .3, .55)]); floor += bars
# And the corners between dash and fender, where light came in by the windscreen pillars.
skin_ = raw["p10_Car_paint"].data; skin_ = BVHTree.FromPolygons([v.co for v in skin_.vertices], [q.vertices for q in skin_.polygons])
for k in (-1, 1):
    tops = [(x, q.z - .008) for x in [.56 + i * .03 for i in range(11)] for q in [skin_.ray_cast(Vector((k * x, .66, 1.2)), Vector((0, 0, -1)))[0]] if q and q.z > .6]
    o = solid("corner", "black", [(k * x, .66, h) for x, z in tops for h in (z, .45)], [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(tops) - 1)])
    if sum(q.normal.y for q in o.data.polygons) > 0: o.data.flip_normals()
    floor.append(o)
# The fenders and pillar feet have only an outside: a black inside for them, seen over the ends of the dash.
lining = dup(raw["p10_Car_paint"], "lining"); bm = bmesh.new(); bm.from_mesh(lining.data)
def near_dash(f): c = f.calc_center_median(); return .52 < abs(c.x) < .92 and .12 < c.y < .78 and .66 < c.z < .87 and (c.y > .40 or c.z < .71)   # the rest has the cabin's own lining
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not near_dash(f) or abs(f.normal.y) > .6], context="FACES"); bm.normal_update()   # not the walls of the door gap, which would show as a second line
for v in bm.verts: v.co -= v.normal * .003
bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(lining.data); bm.free(); paint(lining, "black"); print("LINING", sum(len(q.vertices) - 2 for q in lining.data.polygons)); floor.append(lining)
body = join("body", take("p10_Car_paint") + [top, roof, tail, frames, seal] + take("p11_Black", "p11_Car_paint", "p10_Black", "Cylinder.003_Black", "p11_Mirror", "p10_white_light") + floor + wells)
for q in body.data.polygons:   # the bumper's lower edge behind the front wheels, which showed as a white scrap
    if (q.center.z < .185 and q.center.y > 1.45 and abs(q.center.x) > .7 or q.center.z > .80 and q.center.y < -2.02 and abs(q.center.x) < .5) and body.data.materials[q.material_index].name == "paint": q.material_index = [m.name for m in body.data.materials].index("black")
# The walls of the panel gaps are dark: lit in body colour they made the lines between door and fender look broken.
bpy.context.view_layer.update(); metal = [body, hood, gate]; from_ = np.cumsum([0] + [len(o.data.vertices) for o in metal])
walls = BVHTree.FromPolygons([o.matrix_world @ v.co for o in metal for v in o.data.vertices], [[n + i for i in q.vertices] for o, n in zip(metal, from_) for q in o.data.polygons])
for o in metal:
    names_ = [m.name for m in o.data.materials]; dark_ = []
    for q in o.data.polygons:
        if names_[q.material_index] != "paint": continue
        h, n_, i, d = walls.ray_cast(o.matrix_world @ q.center + q.normal * 1e-4, q.normal, .012)
        c = o.matrix_world @ q.center; fold = .69 < abs(c.x) < .715 and -.802 < c.y < -.770 and .835 < c.z < .857 or o is hood and abs(c.x) > .679 and c.y < .47   # folds in the corners of side window and hood; the hood's rolled rear edge, next, would glare white at the driver
        if fold or o is hood and c.y < .78 and q.normal.y < -.08 or h and n_.dot(q.normal) < -.5: dark_.append(q.index)
    if "black" not in names_: o.data.materials.append(bpy.data.materials["black"]); names_.append("black")
    for i in dark_: o.data.polygons[i].material_index = names_.index("black")
    print("GAP WALLS", o.name, len(dark_))
# The wing's feet end at the trunk lid's skin; what reached through it hung below the rear window.
bpy.context.view_layer.update(); skin_ = BVHTree.FromPolygons([gate.matrix_world @ v.co for v in gate.data.vertices], [q.vertices for q in gate.data.polygons]); bm = bmesh.new(); bm.from_mesh(wing.data)
below = lambda c: (lambda h: h is not None and c.z < h.z - .003)(skin_.ray_cast(Vector((c.x, c.y, 1.6)), Vector((0, 0, -1)))[0])
gone = [f for f in bm.faces if all(below(wing.matrix_world @ v.co) for v in f.verts)]; print("FEET", len(gone), "of", len(bm.faces)); bmesh.ops.delete(bm, geom=gone, context="FACES"); bm.to_mesh(wing.data); bm.free()
nodes = [body, glass, lid, hood, gate, pivot(wing, HATCH_HINGE, gate), lip, brake, reverse, *ind.values(), *pop]

# ---- wheels: a turned tyre without a maker's name, and the source's rim ------------------------------------------------------------
for src_ in ("Circle.008", "Circle.009", "Circle.010", "Circle.012"):
    tv = [v.co for v in raw[src_ + "_TIRE"].data.vertices]; mid = Vector([(min(v[i] for v in tv) + max(v[i] for v in tv)) / 2 for i in range(3)])
    n = ("f" if mid.y > 0 else "r") + ("l" if mid.x < 0 else "r"); w = max(abs(v.x - mid.x) for v in tv); R = max(math.hypot(v.y - mid.y, v.z - mid.z) for v in tv)
    face = take(src_ + "_Black", src_ + "_Glass"); ri = max(math.hypot(v.co.y - mid.y, v.co.z - mid.z) for o in face for v in o.data.vertices) - .004
    side = [(.012, R), (.012, R - .006), (.022, R - .006), (.022, R), (w * .72, R - .002), (w * .93, R - .012), (w, R - .028), (w * .95, ri + .010), (w * .86, ri)]
    tyre = lathe("tyre", "tyre", [(-x, r) for x, r in reversed(side)] + side); tyre.data.transform(Matrix.Translation(mid)); tyre.name = "wheel_" + n
    rim = join("rim_" + n, [paint(o, "rim") for o in face] + [paint(raw[src_ + "_Pure_black"], "black")]); weld(rim, 2e-4, 30)
    # The barrel behind the spokes, so nobody looks through the wheel.
    barrel = lathe("br", "black", [(-w * .84, ri), (w * .80, ri), (w * .80, ri - .012), (-w * .84, ri - .012)]); barrel.data.transform(Matrix.Translation(mid)); rim = join("rim_" + n, [rim, barrel])
    nodes += [pivot(tyre, mid), pivot(rim, mid, tyre)]

# ---- under the hood --------------------------------------------------------------------------------------------------------------
OPEN = 50  # degrees the hood opens; Bay.HoodAngle in the mod
hv = [v.co + HOOD_HINGE for v in hood.data.vertices]
def edge_at(y): c = max((v for v in hv if abs(v.y - y) < .09 and v.x > 0), key=lambda v: v.x); return (y, min(c.x, .684), c.z)
RIM = [edge_at(y) for y in (.50, .62, .76, .90, 1.04, 1.18, 1.32, 1.46)]
under = dup(hood, "hood_under"); weld(under, 1e-3, 40); bm = bmesh.new(); bm.from_mesh(under.data); bmesh.ops.reverse_faces(bm, faces=bm.faces)
for v in bm.verts: v.co.z -= 0 if v.is_boundary else .010  # paint and underside meet at the rim
bm.to_mesh(under.data); bm.free(); paint(under, "black")
lid_in = BVHTree.FromPolygons([v.co + HOOD_HINGE for v in under.data.vertices], [q.vertices for q in under.data.polygons])
def below(x, y): return lid_in.ray_cast(Vector((x, y, 0)), Vector((0, 0, 1)))[0]
ribs = []
for path in [[(k * .60, .52 + i * .085) for i in range(11)] for k in (-1, 1)] + [[(-.60 + i * .12, y) for i in range(11)] for y in (.62, 1.38)] + [[(k * (.52 - i * .046), .66 + i * .070) for i in range(11)] for k in (-1, 1)]:
    q = [c for c in (below(*c) for c in path) if c]; d = (q[-1] - q[0]).normalized(); w = Vector((-d.y, d.x, 0)).normalized() * .022
    o = solid("rib", "black", [tuple(c + e) for c in q for e in (-w, -w * .6 - Vector((0, 0, .009)), w * .6 - Vector((0, 0, .009)), w)], [(i * 4 + j, i * 4 + j + 1, i * 4 + 5 + j, i * 4 + 4 + j) for i in range(len(q) - 1) for j in range(3)], smooth=25)
    if sum(f.normal.z * f.area for f in o.data.polygons) > 0: o.data.flip_normals()
    o.data.transform(Matrix.Translation(-HOOD_HINGE)); o.parent = lid; ribs.append(o)
under.parent = lid; under.location = (0, 0, 0); bpy.context.view_layer.update(); under = join("hood_under", [under] + ribs)
lid_in = BVHTree.FromPolygons([v.co + HOOD_HINGE for v in under.data.vertices], [q.vertices for q in under.data.polygons])
eng = bay.build(solid, block, lathe, join, RIM)
# Panels that only show with the hood open, so they belong to the bay. First the wall from the firewall up to the hood's rear edge, and
# the strip the hood's rear corners lie on; without them you look at the back of the dash.
top_ = BVHTree.FromPolygons([v.co + HOOD_HINGE for v in hood.data.vertices] + [v.co.copy() for v in body.data.vertices], [list(q.vertices) for q in hood.data.polygons] + [[len(hood.data.vertices) + i for i in q.vertices] for q in body.data.polygons])
def under_lid(x, y): h = top_.ray_cast(Vector((x, y, .70)), Vector((0, 0, 1)))[0]; return (h.z if h else .775) - .018
rows_ = []
for x in [-.684] + [-.66 + i * .06 for i in range(23)] + [.684]:
    y_, z_ = rear(x); a = max(y_ - .015, .656); b_ = min(y_ - .004, a - .002)
    rows_.append([(x, b_, under_lid(x, b_)), (x, a, under_lid(x, a)), (x, .5 * a + .328, .70), (x, .656, .620)])
wall = solid("wall", "black", [q for r in rows_ for q in r], [(i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j) for i in range(24) for j in range(3)], smooth=50)
if sum(q.normal.y * q.area for q in wall.data.polygons) < 0: wall.data.flip_normals()
# Then the inside of nose and fenders, which have only an outside, and a tray under the nose.
nose = dup(body, "nose"); bm = bmesh.new(); bm.from_mesh(nose.data); mid_ = Vector((0, 1.30, .45))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < 1.15 or f.normal.dot((f.calc_center_median() - mid_).normalized()) < -.35], context="FACES"); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.normal_update()
for v in bm.verts: v.co -= v.normal * .005
bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(nose.data); bm.free(); paint(nose, "black"); simplify(weld(nose, 1e-4, 50), .8)
for v in nose.data.vertices:   # clear of the closed hood
    h = below(v.co.x, v.co.y)
    if h: v.co.z = min(v.co.z, h.z - .008)
print("NOSE", sum(len(q.vertices) - 2 for q in nose.data.polygons))
TRAY = [(.80, 1.45), (.74, 1.78), (.59, 1.85), (.45, 1.842), (.20, 1.842)]   # stays behind both cars' bumpers
eng["bay"] = join("bay", [eng["bay"], wall, nose, facing_up(solid("tray", "black", [(k * x, y, .20) for k, side_ in ((1, TRAY), (-1, TRAY[::-1])) for x, y in side_], [tuple(range(2 * len(TRAY)))]))])
# Nothing under the closed hood may touch it.
for n, o in eng.items():
    high = [(round(v.co.x, 2), round(v.co.y, 2), round(v.co.z - h.z, 3)) for v in o.data.vertices for h in [below(v.co.x, v.co.y)] if h and v.co.z > h.z - .006 and abs(v.co.x) < .62]
    if high: print("TOUCHES", n, len(high), sorted(high, key=lambda c: -c[2])[:6])
ENGINE_PNG = os.path.join(bpy.app.tempdir, "engine.png"); bay.bake(eng, None if "--nobake" in args else ENGINE_PNG)
swing = Matrix.Rotation(math.radians(OPEN), 3, "X")
hook = min((below(bay.ROD.x, .9 + i * .001) for i in range(520)), key=lambda c: abs((HOOD_HINGE + swing @ (c - HOOD_HINGE) - bay.ROD).length - bay.ROD_LONG)); print("ROD off by %.4f" % ((HOOD_HINGE + swing @ (hook - HOOD_HINGE) - bay.ROD).length - bay.ROD_LONG), tuple(hook))
motor = eng["motor"]; bayo = eng["bay"]
nodes += [under, empty("hood_hook", hook, lid), bayo, pivot(eng["rod"], bay.ROD, bayo), pivot(motor, bay.AXIS, bayo)] + [pivot(eng[n], c, bayo) for n, c in zip(("fan_l", "fan_r"), bay.FANS)] + [pivot(eng[n], c, motor) for n, c in (("pulley_crank", bay.CRANK), ("pulley_water", bay.WATER), ("pulley_alt", bay.ALT), ("pulley_ac", bay.AC), ("belt", bay.CRANK), ("belt_ac", bay.CRANK))]
if "--nobake" not in args:
    for n in ("engine", "engine_metal"): m = bpy.data.materials[n]; x = m.node_tree.nodes.new("ShaderNodeTexImage"); x.image = bpy.data.images["engine"]; m.node_tree.links.new(x.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])

# ---- inside ------------------------------------------------------------------------------------------------------------------
bpy.context.view_layer.update(); over = BVHTree.FromPolygons([o.matrix_world @ v.co for o in (glass, hood, body) for v in o.data.vertices], [[k + i for i in q.vertices] for o, k in ((glass, 0), (hood, len(glass.data.vertices)), (body, len(glass.data.vertices) + len(hood.data.vertices))) for q in o.data.polygons])
def ceiling(x, y):
    h = over.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, -1)))[0]
    return h.z if h else None
def wall(k, y, z):
    hs = [over.ray_cast(Vector((k * .45, y + a, z + b)), Vector((k, 0, 0)))[0] for a in (-.02, 0) for b in ((-.01, 0, .01) if z < .8 else (0,))]; return min([abs(h.x) for h in hs if h] or [.66])   # the nearest thing around the point
cab = inside.build(ceiling, wall, rim_)
def on_mirror(c): return abs(c.x) > .715 and c.y > .05 and (c.z > .785 or .17 < c.y < .30)   # housing, arm and foot: closed, nobody sees their inside
def inner(f):
    """The source's inner sheets of doors and pillars, painted like the outside."""
    c, n = f.calc_center_median(), f.normal; return not on_mirror(c) and (n.x * c.x < -.3 * abs(c.x) or n.z < -.3)
ROOF = ((Vector((0, -.045, 1.115)), Vector((0, -.8, .6))), (Vector((0, 0, 1.05)), Vector((0, 0, 1))))
def roof(o):
    """Light cloth above both planes, with a clean edge: the pillars are black, as on the real car. After thinning, which would fray the edge."""
    b = bmesh.new(); b.from_mesh(o.data)
    for at_, way in ROOF: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=at_, plane_no=way)
    uv = b.loops.layers.uv.active
    for f in b.faces:
        if all((f.calc_center_median() - at_).dot(way) > 0 for at_, way in ROOF) and all((l[uv].uv - Vector(inside.DARK)).length < 1e-3 for l in f.loops):
            for l in f.loops: l[uv].uv = inside.SW["roof"]
    light = lambda f: (f.loops[0][uv].uv - Vector(inside.SW["roof"])).length < 1e-3
    bmesh.ops.split_edges(b, edges=[e for e in b.edges if len(e.link_faces) == 2 and light(e.link_faces[0]) != light(e.link_faces[1])])   # or the two colours run into each other when baked
    b.to_mesh(o.data); b.free()
def lining(objs, name, pick):
    """The inside of the shell: the same faces turned inwards. Inner sheets already look inwards."""
    out = []
    for o in objs:
        n = dup(o, "ln"); b = bmesh.new(); b.from_mesh(n.data); bmesh.ops.delete(b, geom=[f for f in b.faces if not pick(f) or o.data.materials[f.material_index].name in ("glass", "clear")], context="FACES")
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.normal_update(); bmesh.ops.reverse_faces(b, faces=[f for f in b.faces if o is not body or not inner(f)]); b.to_mesh(n.data); b.free(); weld(n, 1e-5, 50); paint(n, "atlas"); 
        for l in n.data.uv_layers.active.data: l.uv = inside.DARK
        out.append(n)
    return join(name, out)
# Nothing of the cabin may reach through the shell: from every point there has to be bodywork or glass above and beside it.
bpy.context.view_layer.update(); V_, F_ = [], []
for o in (body, glass, hatch, hood):
    n = len(V_); V_ += [o.matrix_world @ v.co for v in o.data.vertices]; F_ += [[n + i for i in f.vertices] for f in o.data.polygons]
around = BVHTree.FromPolygons(V_, F_)
def shut(p, d):  # several rays, because one alone slips through a panel gap
    return any(around.ray_cast(p + Vector(j), d)[0] for j in ((0, 0, 0), (0, .03, 0), (0, -.03, 0), (0, .06, .02), (0, -.06, -.02)))
bad = {tuple(round(c, 2) for c in v.co) for v in cab["interior"].data.vertices if not shut(v.co, Vector((0, 0, 1))) or abs(v.co.x) > .3 and v.co.z > .2 and not shut(v.co, Vector((math.copysign(1, v.co.x), 0, 0)))}
print("POKES", len(bad), sorted(bad)[:24])
def in_cabin(f): c = f.calc_center_median(); return c.z > .70 and -1.98 < c.y < .62
# The ends of the dash reach out under the hood's rear corners and would lie in the open bay as grey sheets. They are a part of their own,
# cut along the hood's edge, which the mod hides while the hood is open.
bm = bmesh.new(); bm.from_mesh(cab["interior"].data)
for k in (-1, 1):
    p_, q_ = [Vector((k * x, rear(x)[0] - .006, 0)) for x in (.44, .66)]; n_ = Vector((-(q_ - p_).y, (q_ - p_).x, 0)) * k
    end = lambda f: k * f.calc_center_median().x > .40 and f.calc_center_median().z > .70 and f.calc_center_median().y > .35
    beyond = lambda f: end(f) and k * f.calc_center_median().x > .44 and (f.calc_center_median() - p_).dot(n_) > 0
    part = [f for f in bm.faces if end(f)]
    bmesh.ops.bisect_plane(bm, geom=part + list({e for f in part for e in f.edges} | {v for f in part for v in f.verts}), plane_co=p_, plane_no=n_)
    for f in bm.faces: f.select = f.select and k > 0 or beyond(f)
ends = dup(cab["interior"], "dash_ends"); nodes.append(ends)
for o, keep in ((ends, True), (cab["interior"], False)):
    b2 = bm.copy(); bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.select != keep], context="FACES"); b2.to_mesh(o.data); b2.free()
bm.free()
# From outside nobody may meet the cabin before the car's own skin or glass.
def pokes():
    bpy.context.view_layer.update(); tree = lambda names: BVHTree.FromPolygons(*(lambda os, at_: ([o.matrix_world @ v.co for o in os for v in o.data.vertices], [[n + i for i in q.vertices] for o, n in zip(os, at_) for q in o.data.polygons]))(*(lambda os: (os, np.cumsum([0] + [len(o.data.vertices) for o in os])))([bpy.data.objects[n] for n in names])))
    shell_, cab_ = tree(["body", "glass", "hatch", "hood_paint", "lid_l", "lid_r"]), tree(["interior", "dash_ends"]); out = []
    for way, a0, a1, b0, b1 in ((Vector((1, 0, 0)), -2.0, .8, .64, 1.25), (Vector((-1, 0, 0)), -2.0, .8, .64, 1.25), (Vector((0, 0, -1)), -.95, .95, -2.0, .8)):
        for a in np.arange(a0, a1, .007):
            for b in np.arange(b0, b1, .007):
                p = Vector((a, b, 2)) if way.z else Vector((-2 * way.x, a, b)); h = cab_.ray_cast(p, way)
                if not h[0]: continue
                s = shell_.ray_cast(p, way, h[3] + .03)
                if s[0] and s[3] < h[3] - .0004: continue
                # In a panel gap the skin beside the point is nearer than the cabin is.
                side_ = [c[3] for d in (-.016, .016) for e in (Vector((d, 0, 0)) if way.z else Vector((0, d, 0)), Vector((0, d, 0)) if way.z else Vector((0, 0, d))) for c in [shell_.ray_cast(p + e, way)] if c[0]]
                if side_ and min(side_) < h[3] - .002: continue
                out.append(tuple(round(c, 2) for c in h[0]))
    return out
# In the windscreen's corners the body's black ledge and the dash cut through each other; where the dash lies, the ledge goes.
bpy.context.view_layer.update(); dash_ = BVHTree.FromPolygons(*(lambda os: ([o.matrix_world @ v.co for o in os for v in o.data.vertices], [[n + i for i in q.vertices] for o, n in zip(os, (0, len(os[0].data.vertices))) for q in o.data.polygons]))([cab["interior"], ends]))
b = bmesh.new(); b.from_mesh(body.data); black_ = [m.name for m in body.data.materials].index("black"); on_dash = lambda p: bool(dash_.ray_cast(p + Vector((0, 0, .03)), Vector((0, 0, -1)), .065)[0])
gone = [f for f in b.faces if f.material_index == black_ and abs(f.normal.z) > .5 and abs(f.calc_center_median().x) > .5 and .30 < f.calc_center_median().y < .62 and .70 < f.calc_center_median().z < .80 and all(on_dash(f.calc_center_median().lerp(v.co, .9)) for v in f.verts)]
dull = [f for f in b.faces if body.data.materials[f.material_index].name == "gloss" and f.normal.z > .5 and f.calc_center_median().y > .30 and .74 < f.calc_center_median().z < .84]   # the panel under the wipers is matt plastic; glossy, it threw the sun at the driver
for f in dull: f.material_index = black_
print("DULL", len(dull), "LEDGE", len(gone)); bmesh.ops.delete(b, geom=gone, context="FACES"); b.to_mesh(body.data); b.free()
out_ = pokes(); print("OUTSIDE", len(out_), sorted(set(out_))[:30])
if out_ and "--nobake" not in args: sys.exit("the cabin pokes through the car's skin")
shell = lining([body], "ln", lambda f: in_cabin(f) and not on_mirror(f.calc_center_median()))
# The body gives its inner sheets to the cabin; from outside nobody sees them.
b = bmesh.new(); b.from_mesh(body.data); paint_ = [m.name for m in body.data.materials].index("paint"); gone = [f for f in b.faces if f.material_index == paint_ and in_cabin(f) and inner(f)]; print("INNER", len(gone)); bmesh.ops.delete(b, geom=gone, context="FACES"); b.to_mesh(body.data); b.free()
interior = join("interior", [cab["interior"], shell]); gate_in = lining([gate], "hatch_lining", lambda f: True); gate_in.parent = gate; gate_in.location = (0, 0, 0)
nodes += [interior, gate_in] + [cab[n] for n in ("steering", "gear_stick", "glovebox_lid", "ignition_key", "needle_speed", "needle_rpm", "glass_rear")] + [empty("ignition_lock", inside.LOCK)] + [empty("seat_%d" % i, (k * inside.SEAT.x, inside.SEAT.y, inside.SEAT.z)) for i, k in enumerate((1, -1))]
ATLAS = inside.atlas(os.path.join(HERE, "..", "assets", "cabin.png")); im = bpy.data.images.new("atlas", ATLAS.shape[1], ATLAS.shape[0]); im.pixels = ATLAS.ravel().tolist(); ATLAS_PNG = os.path.join(bpy.app.tempdir, "atlas.png"); im.filepath_raw = ATLAS_PNG; im.file_format = "PNG"; im.save(); im.pack()
bpy.data.images.load(os.path.join(HERE, "controls.png")).name = "controls"
for n in ("atlas", "gauges", "controls"): m = bpy.data.materials[n]; x = m.node_tree.nodes.new("ShaderNodeTexImage"); x.image = bpy.data.images["controls"] if n == "controls" else im; m.node_tree.links.new(x.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])

for n in list(raw):
    if n.endswith("_TIRE"): bpy.data.objects.remove(raw.pop(n))
# ---- simpler versions for distance ---------------------------------------------------------------------------------------------------
def slim(o, angle, ratio=1.):
    weld(o, 1e-4, 40); flatten(o, angle); simplify(o, ratio) if ratio < 1 else None; weld(o, 1e-5, 40)
slim(wing, 2, .45); slim(lip, 2); simplify(weld(cab["steering"], 1e-5, 40), .66)  # the body stays whole: a slimmer door reflects as if it had dents
for w in ("fl", "fr", "rl", "rr"): simplify(bpy.data.objects["rim_" + w], .55)
for n in ("lid_l", "lid_r", "lamp_ind_l", "lamp_ind_r"): simplify(bpy.data.objects[n], .5)
simplify(glass, .6); inside.unseen(weld(interior, 1e-5, 40), [body]); simplify(interior, .515, "keep"); roof(interior); roof(gate_in)   # joined first, or thinning eats the caps
# Looking back from the seats or down into the open trunk, every ray below the rear window has to meet the cabin's front side; the game does not draw backs.
bpy.context.view_layer.update(); back_ = BVHTree.FromPolygons([interior.matrix_world @ v.co for v in interior.data.vertices], [q.vertices for q in interior.data.polygons])
def meets(p, d):
    for _ in range(12):
        h, n, i, l = back_.ray_cast(p, d)
        if not h: return False
        if n.dot(d) < 0: return True
        p = h + d * 1e-4
    return False
spots = [Vector((x, -2.0 + .25 * abs(x), z)) for x in np.arange(-.54, .55, .04) for z in np.arange(.58, .745, .02)]; eyes = [Vector((x, y, z)) for x in (-.36, 0, .36) for y in (-.35, -.2) for z in (.9, 1.02)]
open_ = [(e, s) for e in eyes for s in spots if not meets(e, (s - e).normalized())]; print("SEE-THROUGH", len(open_), "of", len(eyes) * len(spots), [tuple(round(c, 2) for c in s) for _, s in open_[:6]])
if open_: sys.exit("one can look out through the back")
CABIN_PNG = os.path.join(bpy.app.tempdir, "cabin.png")
if "--nobake" not in args or "--cabin" in args: inside.bake([interior, bpy.data.objects["dash_ends"], cab["steering"], cab["glovebox_lid"]], bpy.data.images["controls"], CABIN_PNG)
if WIDE:
    import wide
    mat("carbon", (.5, .5, .5), .0, .78, tex="carbon"); mat("steel", (.50, .50, .51), .75, .62); mat("smoke", (.03, .033, .038), .0, .95, .58); mat("burnt", (.10, .08, .46), .85, .8)
    CARBON_PNG = os.path.join(bpy.app.tempdir, "carbon.png"); weave_ = wide.carbon_png(CARBON_PNG); m = bpy.data.materials["carbon"]; x = m.node_tree.nodes.new("ShaderNodeTexImage"); x.image = weave_; m.node_tree.links.new(x.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    bpy.context.view_layer.update(); wide.apply({o.name: o for o in nodes}, HOOD_HINGE, HATCH_HINGE); body = bpy.data.objects["body"]
def bare(o, least):
    """Drops every loose piece smaller than this, like knobs and slats, before simplifying."""
    b = bmesh.new(); b.from_mesh(o.data); small = []
    for part in islands(b):
        co = [v.co for f in part for v in f.verts]
        if max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) < least: small += part
    bmesh.ops.delete(b, geom=small, context="FACES"); bmesh.ops.remove_doubles(b, verts=b.verts, dist=least * .04); b.to_mesh(o.data); b.free()
def lod(o, ratios, angle=0, drop=0):
    for i, r in enumerate(ratios, 1):
        n = dup(o, "%s@%d" % (o.name, i)); n.parent = o; n.location = (0, 0, 0); n.rotation_euler = (0, 0, 0); weld(n, 1e-3, 40)
        if angle: flatten(n, angle * i)
        if drop: bare(n, drop)
        simplify(n, r) if r < 1 else None; nodes.append(n)
lod(body, (.40, .095) if WIDE else (.45, .135)); lod(glass, (.5, .2), 3); lod(gate, (.7, .4), 3); lod(hood, (.6, .3), 3); lod(interior, (.18,), drop=.17); lod(cab["steering"], (.25, .08)); lod(wing, (.4, .12)); lod(lip, (.5, .2)); lod(bayo, (.4, .09), drop=.035); lod(motor, (.4, .07), drop=.035)
# From a few metres the glove box is just shut, as one mesh with the cabin.
shut_ = dup(cab["glovebox_lid"], "shut"); shut_.data.transform(Matrix.Translation(shut_.location)); shut_.location = (0, 0, 0); bpy.context.view_layer.update(); join("interior@1", [bpy.data.objects["interior@1"], shut_])
for w in ("fl", "fr", "rl", "rr"): lod(bpy.data.objects["wheel_" + w], (.5, .2)); lod(bpy.data.objects["rim_" + w], (.6, .18))
for n in ("lid_l", "lid_r", "lamp_ind_l", "lamp_ind_r", "lamp_brake"): lod(bpy.data.objects[n], (.4, .12))
# From afar: plain blocks and the bare lining. Simplifying the real cabin this far would push it out through the doors.
far = [block("f", "atlas", lo, hi, uv=inside.DARK) for lo, hi in [((-.76, -.70, .19), (.76, .60, .21)), ((-.70, .47, .50), (.70, .60, .75)), ((-.12, -.50, .19), (.12, .40, .42)), ((-.55, -1.90, .55), (.55, -.70, .57))] + [((k * .36 - .23, -.40, .20), (k * .36 + .23, .06, .34)) for k in (-1, 1)] + [((min(k * .765, k * .785), -.66, .20), (max(k * .765, k * .785), .60, .74)) for k in (-1, 1)]]
far += [block("f", "atlas", (k * .36 - .22, -.47, .30), (k * .36 + .22, -.37, .98), uv=inside.DARK, rot=((0, -.42, .30), 14)) for k in (-1, 1)]
bare_shell = lining([body], "lf", lambda f: in_cabin(f) and not on_mirror(f.calc_center_median())); slim(bare_shell, 20, .4)
afar = join("interior@2", far + [bare_shell]); roof(afar); afar.parent = interior; nodes.append(afar)

# The mirrors' faces as parts of their own: the mod gives Chassis's live glass their shape. The numbers are for src/Mirrors.cs.
for s, k in (("l", -1), ("r", 1)):
    g = dup(body, "glass_" + s); g.location = (0, 0, 0); b = bmesh.new(); b.from_mesh(g.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if not (g.data.materials[f.material_index].name == "mirror" and f.normal.y < -.7 and f.calc_center_median().x * k > 0)], context="FACES")
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); n = sum((f.normal * f.calc_area() for f in b.faces), Vector()).normalized()
    for v in b.verts: v.co += n * .0010
    b.to_mesh(g.data); b.free(); paint(g, "mirror"); nodes.append(g)
    wide = Vector((-n.y, n.x, 0)).normalized(); tall = n.cross(wide); c = [v.co for v in g.data.vertices]; lo, hi = zip(*[(min(v.dot(d) for v in c), max(v.dot(d) for v in c)) for d in (wide, tall, n)]); mid = wide * (lo[0] + hi[0]) / 2 + tall * (lo[1] + hi[1]) / 2 + n * hi[2]
    print("MIRROR", s, "middle", tuple(round(v * GROW, 4) for v in mid), "looks", tuple(round(v, 4) for v in n), "size", round((hi[0] - lo[0]) * GROW, 4), round((hi[1] - lo[1]) * GROW, 4), "bulge", round((hi[2] - lo[2]) * GROW, 4))

for o in nodes:
    if o.type == "MESH": o.data.transform(Matrix.Scale(GROW, 4)); o.data.update()
    o.location = o.location * GROW
# The belts' picture: ribs, and pale print that shows them running.
strip = np.ones((8, 128, 4), np.float32); strip[..., :3] = .055; strip[:, ::8, :3] = strip[:, 1::8, :3] = .10; strip[2:6, 20:58, :3] = .42; strip[2:6, 30:34, :3] = strip[2:6, 44:47, :3] = .055
bl = bpy.data.images.new("belt", 128, 8); bl.pixels = strip.ravel().tolist(); BELT_PNG = os.path.join(bpy.app.tempdir, "belt.png"); bl.filepath_raw = BELT_PNG; bl.file_format = "PNG"; bl.save(); bl.pack()
m = bpy.data.materials["belt"]; x = m.node_tree.nodes.new("ShaderNodeTexImage"); x.image = bl; m.node_tree.links.new(x.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
bpy.context.view_layer.update()
size = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons) if o.type == "MESH" else 0
for o in nodes: print("NODE %-16s %5d at %s" % (o.name, size(o), tuple(round(c, 3) for c in o.location)))
if "--nobake" not in args: export.write(args[0], nodes, {"atlas": ATLAS_PNG, "cabin": CABIN_PNG, "belt": BELT_PNG, "engine": ENGINE_PNG, **({"carbon": CARBON_PNG} if WIDE else {})}, os.path.join(HERE, "..", "assets", "rx7.bin") if WIDE else None)
if len(args) > 1:
    for o in list(bpy.data.objects):
        if o not in nodes: bpy.data.objects.remove(o)
        elif "@" in o.name: o.hide_render = True
    if "--up" in args:
        for e in pop[::3]: e.rotation_euler.x = math.radians(RAISE)
        lid.rotation_euler.x = math.radians(OPEN); gate.rotation_euler.x = math.radians(-55)
    if "--stock" in args: wing.hide_render = lip.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[1]))

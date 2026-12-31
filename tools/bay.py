"""The engine bay and the twin-turbo two-rotor engine under the hood, all modelled here. Used by tools/prepare.py, in its units:
x right, y forward, z up, before the car grows. Laid out after photos of a standard FD3S: turbochargers and air box on the car's
right, throttle body, intake pipe and battery on its left, black ducts over the radiator."""
import math
import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector

AHEAD = .07                            # the engine is written down this much further back than it sits
AXIS = Vector((0, .82, .37))           # the engine rocks about this line, front to back
CRANK, WATER, ALT, AC = Vector((0, 1.105, .300)), Vector((0, 1.105, .435)), Vector((-.045, 1.105, .545)), Vector((-.200, 1.133, .420))
FANS = (Vector((-.165, 1.330, .385)), Vector((.165, 1.330, .385)))
ROD, ROD_LONG = Vector((-.40, 1.452, .624)), .8243   # foot of the prop rod, lying across the nose panel
SIZE = 1024                            # of the baked picture
PARTS = ("bay", "motor", "fan_l", "fan_r", "pulley_crank", "pulley_water", "pulley_alt", "pulley_ac", "belt", "belt_ac", "rod")
# What things are made of: colour, and whether it is bare metal. bake() turns all of them into one picture and two materials.
STUFF = {"cover": (.76, .755, .73, 1), "cast": (.60, .60, .59, 1), "shield": (.56, .54, .50, 1), "metal": (.68, .68, .70, 1), "iron": (.29, .27, .25, 1), "zinc": (.70, .60, .38, 1),
         "black": (.13, .13, .135, 0), "gloss": (.085, .085, .09, 0), "dark": (.20, .20, .21, 0), "rubber": (.085, .085, .09, 0), "core": (.27, .27, .27, 1), "block": (.17, .17, .175, 0),
         "white": (.84, .84, .78, 0), "tank": (.78, .80, .70, 0), "cream": (.86, .79, .62, 0), "red": (.66, .08, .06, 0), "blue": (.10, .38, .62, 0), "yellow": (.84, .64, .14, 0), "plate": (.72, .72, .70, 0), "ink": (.06, .06, .065, 0)}
step = lambda t: min(max(t, 0), 1) ** 2 * (3 - 2 * min(max(t, 0), 1))
_lin = lambda c: tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def build(solid, block, lathe, join, rim):
    """Returns the objects by name, still in place. rim: the hood's edge from the windscreen to the pop-ups as (y, x, z)."""
    for n, c in STUFF.items():
        m = bpy.data.materials.new("bay:" + n); m.use_nodes = True; m.diffuse_color = (*_lin(c[:3]), 1)
        m = bpy.data.materials.new("text:" + n); m.use_nodes = True
    parts = {n: [] for n in PARTS}
    now = ["bay"]
    def add(o): parts[now[0]].append(o); return o
    def look(m): return "bay:" + m if m in STUFF else m  # "text:" + m: flat colour, for what is too fine to bake
    def box(m, lo, hi, bevel=.004, **k): return add(block("b", look(m), lo, hi, bevel, **k))
    def mesh(m, v, f, smooth=40, bevel=0.): return add(solid("m", look(m), v, f, bevel, smooth=smooth))
    def facing(o, way):
        """An open sheet shows from one side only: turns it so that is the side the arrow points to."""
        if sum((p.normal.dot(Vector(way)) * p.area for p in o.data.polygons)) < 0: o.data.flip_normals()
        return o
    def turned(m, at, axis, profile, n=16):
        """profile: (along, radius) pairs, turned about axis through at."""
        o = lathe("t", look(m), profile, n)
        o.data.transform(Matrix.Translation(Vector(at)) @ Vector((1, 0, 0)).rotation_difference(Vector(axis)).to_matrix().to_4x4()); return add(o)
    def rod(m, a, b, r, n=10):
        d = Vector(b) - Vector(a); return turned(m, a, d, [(0, 0), (0, r), (d.length, r), (d.length, 0)], n)
    def loft(m, rings, smooth=40, bevel=0.):
        """A skin over outlines with the same number of points, closed at both ends."""
        n = len(rings[0]); v = [tuple(p) for r in rings for p in r]; k = len(rings)
        return mesh(m, v, [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(k - 1) for j in range(n)] + [tuple(range(n)), tuple(range((k - 1) * n, k * n))], smooth, bevel)
    def prism(m, profile, y0, y1, smooth=40, bevel=0.): return loft(m, [[(x, y, z) for x, z in profile] for y in (y0, y1)], smooth, bevel)
    def tube(m, points, r, n=8, steps=4, ribs=0):
        """A hose through the points, rounded where it bends; ribs makes it a corrugated one."""
        p = [Vector(q) for q in points]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; path = []
        steps = ribs or steps
        for i in range(1, len(p) - 2):
            for k in range(steps):
                t = k / steps; a, b, c, d = p[i - 1:i + 3]
                path.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        path.append(p[-2]); rings, up = [], None
        for i, q in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            up = (up - d * up.dot(d)).normalized() if up else d.orthogonal().normalized()
            w = d.cross(up); R = r * (.86 if ribs and i % 2 else 1)
            rings.append([tuple(q + (up * math.cos(a) + w * math.sin(a)) * R) for a in (2 * math.pi * j / n for j in range(n))])
        return loft(m, rings, 25 if ribs else 60)
    def clamp(at, axis, r):
        a = Vector(axis).normalized(); turned("metal", Vector(at) - a * .005, a, [(0, 0), (0, r), (.010, r), (.010, 0)], 14)
        s = a.orthogonal().normalized(); s = s if s.z > 0 else -s; rod("metal", Vector(at) + s * r - a.cross(s) * .008, Vector(at) + s * r + a.cross(s) * .008, .004, 6)
    def bolt(at, axis=(0, 0, 1), r=.007, m="metal"):
        """A hexagon head on its washer."""
        turned(m, at, axis, [(0, 0), (0, r * 1.45), (.0018, r * 1.45), (.0018, r * .8)], 8); turned(m, Vector(at) + Vector(axis).normalized() * .0015, axis, [(0, r), (.0055, r), (.0068, r * .8), (.0068, 0)], 6)
    def text(m, body, size, at, right, up, wide=None, deep=.0016):
        """Raised letters; wide stretches the line to that length."""
        c = bpy.data.curves.new("t", "FONT"); c.body = body; c.size = 1; c.resolution_u = 2; c.align_x = c.align_y = "CENTER"; c.offset = .012; c.extrude = .5
        t = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
        me = t.to_mesh(); xs = [x.co.x for x in me.vertices]; sx = wide / (max(xs) - min(xs)) if wide else size; mid = (max(xs) + min(xs)) / 2
        right, up = Vector(right).normalized(), Vector(up).normalized(); out = right.cross(up)
        v = [tuple(Vector(at) + right * (x.co.x - mid) * sx + up * x.co.y * size + out * x.co.z * deep * 2) for x in me.vertices]; f = [tuple(p.vertices) for p in me.polygons if p.normal.z > -.5]
        t.to_mesh_clear(); bpy.data.objects.remove(t); return add(solid("t", "text:" + m, v, f, smooth=20))
    def plug(at, axis, m="yellow"):
        """A wiring connector with its boot."""
        a = Vector(axis).normalized(); rod(m, at, Vector(at) + a * .020, .0085, 6); rod("rubber", Vector(at) + a * .018, Vector(at) + a * .034, .0062, 8)

    # ---- the bay in the car's own colour: rails, inner wings, strut towers, firewall, nose ------------------------------------------
    over = lambda y: max(.625, .325 + math.sqrt(max(0, .352 ** 2 - (y - 1.215) ** 2)))   # clear of the front tyre
    for k in (-1, 1):
        rows = []
        for y, x, z in rim: rows += [(k * a, y if b > .622 else max(y, .652), b) for a, b in ((x + .006, z - .006), (x - .010, z - .012), (x - .016, z - .038), (x - .040, z - .042), (max(x - .052, .604), over(y)), (.600, over(y)), (.596, .614), (.530, .610), (.515, .19))]
        n = 9; facing(mesh("paint", rows, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(rim) - 1) for j in range(n - 1)], 30), (-k, 0, 1))
        t = (k * .545, 1.12, .585); turned("paint", t, (0, 0, 1), [(0, .088), (.030, .086), (.050, .080), (.060, .068), (.062, 0)], 28)
        turned("dark", (t[0], t[1], .646), (0, 0, 1), [(0, .050), (.006, .048), (.007, .030), (.003, .026), (.010, .016), (.012, 0)], 22)
        for a in range(3): bolt((t[0] + .058 * math.cos(a * 2.094 + .5), t[1] + .058 * math.sin(a * 2.094 + .5), .648), r=.0065)
        box("paint", (min(k * .47, k * .69), rim[-1][0] - .012, .19), (max(k * .47, k * .69), rim[-1][0], .625), .002)          # behind the pop-up's bucket
        facing(mesh("black", [(k * .474, 1.48, .635), (k * .474, 1.80, .52), (k * .474, 1.80, .20), (k * .474, 1.48, .20)], [(0, 1, 2, 3)]), (-k, 0, 0))
        for y in (.62, .90, 1.36): bolt((k * .655, y, min(z for yy, x, z in rim if abs(yy - y) < .12) - .040), r=.006, m="dark")
        tube("metal", [(k * .520, .66, .60), (k * .524, .80, .615), (k * .527, 1.02, .618), (k * .500, 1.30, .622)], .003, 6, 3)
    # The firewall stands back for the footwells and leaves out the gauges, whose own back closes the gap. One-sided, so that nobody
    # sees it from inside the car while the hood is open.
    wall = lambda m, x0, x1, y, z0, z1: facing(mesh(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)]), (0, 1, 0))
    wall("paint", -.66, .66, .650, .19, .622); wall("black", -.42, .42, .652, .30, .60); [facing(mesh("paint", [(x0, y0, .622), (x1, y0, .622), (x1, .650, .622), (x0, .650, .622)], [(0, 1, 2, 3)]), (0, 0, 1)) for x0, x1, y0 in ((-.66, .105, .463), (.105, .66, .609))]
    wall("paint", -.66, .105, .465, .622, .735); wall("black", -.40, .095, .467, .63, .700); box("paint", (-.62, .466, .705), (.105, .500, .735), .006)
    box("gloss", (-.52, .652, .175), (.52, 1.50, .188), 0)
    box("text:plate", (-.300, .4995, .708), (-.190, .502, .732), 0); [box("text:ink", (-.292, .5018, .7255 - i * .0065), (-.292 + (.085, .060, .078)[i], .5026, .7278 - i * .0065), 0) for i in range(3)]
    facing(mesh("black", [(-.474, 1.44, .590), (.474, 1.44, .590), (.474, 1.80, .495), (-.474, 1.80, .495)], [(0, 1, 2, 3)]), (0, 0, 1))
    for k, x in ((-1, .285), (1, .365)):   # painted rails between the ducts and the pop-ups, with their holes and bolts
        facing(mesh("paint", [(k * a, y, z) for y, z in ((1.44, .600), (1.60, .580), (1.80, .512)) for a in (x, .474)], [(0, 1, 3, 2), (2, 3, 5, 4)]), (0, 0, 1))
        for y, z in ((1.50, .5925), (1.70, .546)): turned("ink", (k * .440, y, z), (0, .2, 1), [(0, .013), (.0012, .013), (.0012, 0)], 16)
        bolt((k * .410, 1.60, .580), (0, .2, 1), .006, "dark")
    def slab(m, outline, top, deep, edge=.010):
        """A moulded lid: outline of (x, y), top(x, y) its height, with a rounded edge."""
        c = Vector((sum(q[0] for q in outline) / len(outline), sum(q[1] for q in outline) / len(outline))); shrink = lambda q, d: Vector(q) + (c - Vector(q)).normalized() * d
        return loft(m, [[(q.x, q.y, top(q.x, q.y) - z) for q in (shrink(o, d) for o in outline)] for d, z in ((0, deep), (0, edge), (edge * .3, edge * .3), (edge, 0))], 50)
    # The two black ducts over the radiator, the seam between them, their clips, and the hood's catch in front.
    slope = lambda x, y: .622 - .012 * step((y - 1.46) / .12) - .070 * step((y - 1.56) / .30)
    slab("black", [(.350, 1.475), (.350, 1.640), (.300, 1.740), (.235, 1.775), (.045, 1.775), (.045, 1.725), (-.052, 1.725), (-.052, 1.468), (.330, 1.468)], slope, .045)
    slab("black", [(-.058, 1.468), (-.058, 1.725), (-.090, 1.775), (-.190, 1.775), (-.245, 1.720), (-.262, 1.600), (-.262, 1.480), (-.250, 1.468)], slope, .045)
    for x, y in ((.315, 1.50), (.315, 1.65), (.09, 1.50), (.09, 1.745), (-.09, 1.50), (-.09, 1.745), (-.225, 1.50), (-.205, 1.735)): turned("dark", (x, y, slope(x, y) - .001), (0, .1, 1), [(0, .010), (.003, .009), (.004, .004), (.004, 0)], 14)
    for x in (.15, .22): box("dark", (x, 1.49, .6115), (x + .004, 1.60, .616), .001)
    box("metal", (-.050, 1.735, .520), (.043, 1.790, .548), .004); box("zinc", (-.022, 1.745, .545), (.014, 1.780, .562), .003); rod("metal", (-.030, 1.762, .566), (.022, 1.762, .566), .004, 8)

    # ---- radiator with its two electric fans, leaning back; intercooler, battery, air box, tanks --------------------------------------
    box("gloss", (-.33, 1.375, .22), (.33, 1.405, .56), 0); prism("gloss", [(-.345, .552), (.345, .552), (.345, .582), (.33, .598), (-.33, .598), (-.345, .582)], 1.362, 1.412, 40, .005)
    for i in range(34): box("dark", (-.342 + i * .0204, 1.357, .550), (-.334 + i * .0204, 1.363, .560), 0)
    turned("metal", (.24, 1.387, .600), (0, 0, 1), [(0, .024), (.008, .024), (.010, .019), (.0085, .012), (.012, .010), (.012, 0)], 22)
    box("black", (-.335, 1.340, .225), (.335, 1.376, .548), .010)
    for at in FANS:
        turned("ink", (at.x, 1.3385, at.z), (0, -1, 0), [(0, .147), (.0008, .147), (.0008, 0)], 36); turned("black", (at.x, 1.340, at.z), (0, -1, 0), [(0, .160), (.026, .157), (.026, .149), (0, .149)], 36)
        for a in range(3): t = math.radians(90 + 120 * a); rod("black", (at.x + .03 * math.cos(t), 1.314, at.z + .03 * math.sin(t)), (at.x + .152 * math.cos(t), 1.316, at.z + .152 * math.sin(t)), .0055, 6)
        rod("gloss", (at.x, 1.282, at.z), (at.x, 1.318, at.z), .034, 20)
    # Air box, front right: tub and lid with its step, clips and ribs. The intercooler hides under the ducts; its hose ends in the lip here.
    box("black", (.118, 1.222, .552), (.418, 1.452, .592), .010); box("dark", (.114, 1.218, .590), (.422, 1.456, .597), .002)
    slab("black", [(.122, 1.226), (.122, 1.448), (.414, 1.448), (.414, 1.250), (.390, 1.226)], lambda x, y: .640 - .03 * max(0, y - 1.30), .045, .014)
    slab("black", [(.145, 1.262), (.145, 1.420), (.352, 1.420), (.352, 1.262)], lambda x, y: .6435 - .03 * max(0, y - 1.30), .012, .006)
    for i in range(7): box("dark", (.366 + i * .0062, 1.262, .634), (.3685 + i * .0062, 1.430, .6385), 0)
    for x, y in ((.112, 1.27), (.112, 1.40), (.424, 1.29), (.424, 1.40)): box("metal", (x - .004, y - .010, .575), (x + .004, y + .010, .612), .002)
    slab("black", [(-.235, 1.395), (-.235, 1.455), (.100, 1.455), (.100, 1.395)], lambda x, y: .612, .060, .008); turned("black", (-.120, 1.398, .570), (0, -1, 0), [(0, .046), (.030, .044), (.030, 0)], 24)
    # Battery under its flat cover, front left, with the fuse strip along it.
    box("dark", (-.446, 1.185, .470), (-.268, 1.418, .600), .006)
    slab("black", [(-.262, 1.178), (-.262, 1.400), (-.285, 1.426), (-.452, 1.426), (-.452, 1.345), (-.462, 1.335), (-.462, 1.290), (-.452, 1.280), (-.452, 1.200), (-.430, 1.178)], lambda x, y: .646, .055, .010)
    turned("dark", (-.355, 1.265, .645), (0, 0, 1), [(0, .012), (.002, .011), (.0015, 0)], 16)
    box("dark", (-.505, 1.265, .585), (-.468, 1.395, .632), .003); [box(("white", "plate", "cream")[i % 3], (-.500, 1.272 + i * .0148, .6315), (-.473, 1.283 + i * .0148, .6365), .001) for i in range(8)]
    # Main fuse box behind it, relays on their bracket opposite, both filler necks by the pop-ups.
    box("black", (-.452, .945, .545), (-.374, 1.060, .640), .005); box("black", (-.456, .941, .636), (-.370, 1.064, .664), .006); [box("dark", (-.448, .953 + i * .017, .663), (-.378, .961 + i * .017, .6665), .001) for i in range(6)]
    tube("rubber", [(-.413, 1.060, .600), (-.410, 1.110, .590), (-.380, 1.185, .600)], .010, 8, ribs=8)
    box("zinc", (.436, 1.205, .600), (.444, 1.365, .640), .001)
    for i in range(3): box("gloss", (.446, 1.212 + i * .052, .592), (.486, 1.252 + i * .052, .642), .004)
    for k, c in ((1, "gloss"), (-1, "white")):
        loft("tank", [[(k * .585 + a * w, y + b * d, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, z, w, d in ((1.330, .56, .040, .055), (1.330, .636, .043, .058), (1.325, .652, .034, .044))], 40, .009)
        turned("tank", (k * .585, 1.330, .648), (0, 0, 1), [(0, .020), (.014, .018), (.014, 0)], 16); turned(c, (k * .585, 1.330, .660), (0, 0, 1), [(0, .024), (.008, .024), (.011, .020), (.011, 0)], 20)
    # Brake pressure unit with its pipes, rear left.
    box("zinc", (-.515, .760, .560), (-.395, .775, .660), .001); box("cast", (-.500, .775, .575), (-.410, .835, .640), .005)
    for i in range(3): turned("zinc", (-.482 + i * .027, .806, .640), (0, 0, 1), [(0, .011), (.024, .011), (.026, .008), (.026, 0)], 12)
    turned("cast", (-.455, .835, .605), (0, 1, 0), [(0, .030), (.060, .030), (.064, .024), (.064, 0)], 20); box("gloss", (-.408, .785, .590), (-.385, .825, .625), .003)
    for i in range(5): tube("metal", [(-.492 + i * .018, .778, .642), (-.494 + i * .018, .745, .668 + i * .004), (-.45 - i * .012, .690, .672 + i * .005), (-.540, .660 - i * .006, .655 + i * .006)], .003, 6, 4)
    box("black", (-.625, .800, .615), (-.545, .965, .672), .006); box("dark", (-.629, .796, .668), (-.541, .969, .684), .006); box("white", (-.612, .830, .6835), (-.560, .930, .6845), 0)
    # Brake servo and cylinder on the driver's side, clutch cylinder beside it, wiper motor opposite.
    turned("gloss", (.445, .652, .590), (0, 1, 0), [(0, .060), (.010, .088), (.030, .094), (.040, .097), (.044, .092), (.060, .083), (.072, .060), (.082, .034), (.082, 0)], 32); rod("cast", (.445, .726, .590), (.445, .866, .590), .017, 14)
    box("tank", (.420, .751, .606), (.470, .856, .646), .008); turned("dark", (.445, .803, .644), (0, 0, 1), [(0, .021), (.012, .021), (.014, .016), (.014, 0)], 18); rod("cast", (.575, .652, .560), (.575, .750, .560), .013, 12); turned("tank", (.575, .725, .570), (0, 0, 1), [(0, .017), (.045, .018), (.045, 0)], 14); turned("dark", (.575, .725, .615), (0, 0, 1), [(0, .019), (.010, .019), (.010, 0)], 14)
    for y in (.776, .836): tube("metal", [(.462, y, .590), (.490, y + .01, .588), (.512, y + .06, .600), (.520, .96, .612)], .003, 6, 4)
    rod("gloss", (-.150, .492, .660), (-.050, .492, .660), .024, 18); turned("cast", (-.050, .492, .660), (1, 0, 0), [(0, .026), (.028, .024), (.030, 0)], 16)
    # Loom round the back, strut brace from tower to tower.
    tube("rubber", [(-.585, .97, .645), (-.560, .74, .690), (-.500, .530, .690), (-.200, .498, .696), (.110, .510, .696), (.190, .640, .690), (.420, .640, .700), (.565, .640, .690)], .010, 8, ribs=12)
    # The brace between the towers: a flat black bar with lightening holes, on cast feet.
    for k in (-1, 1):
        loft("cast", [[(k * x, y, z) for x, y in ((.600, 1.060), (.600, 1.180), (.480, 1.180), (.375, 1.138), (.375, 1.102), (.480, 1.060))] for z in (.652, .661)], 40, .002)
        loft("cast", [[(k * x, 1.12 + d * w, z + h) for d, h in ((-1, 0), (1, 0), (1, .010), (-1, .010))] for x, z, w in ((.500, .660, .012), (.420, .666, .014), (.345, .690, .012))], 40, .002); bolt((k * .356, 1.12, .706), r=.007)
        for a in (-.045, .045): bolt((k * .565, 1.12 + a, .661), r=.007)
    box("gloss", (-.372, 1.103, .689), (.372, 1.137, .707), .005)
    for x in (-.265, -.215, -.165, -.115, .115, .165, .215, .265): turned("ink", (x, 1.12, .7065), (0, 0, 1), [(0, .0095), (.0008, .0095), (.0008, 0)], 16); turned("ink", (x, 1.1375, .698), (0, 1, 0), [(0, .0055), (.0006, .0055), (.0006, 0)], 12)
    box("plate", (-.050, 1.110, .7065), (.050, 1.130, .7078), .0005)

    # ---- the engine: front, two rotor housings and three irons, bolted together lengthways ---------------------------------------------
    now[0] = "motor"
    outline = [(-.150, .315), (-.120, .245), (.120, .245), (.150, .315), (.150, .425), (.105, .495), (-.105, .495), (-.150, .425)]
    y = .600
    for m, d in (("iron", .062), ("cast", .074), ("iron", .052), ("cast", .074), ("iron", .062)):
        s = 1.0 if m == "iron" else .965; prism(m, [(x * s, .37 + (z - .37) * s) for x, z in outline], y + .0015, y + d - .0015, 40, .004); y += d
    prism("cast", [(x * .93, .37 + (z - .37) * .95) for x, z in outline], y, y + .070, 40, .008); front = y + .070
    for x, z in ((-.128, .30), (.128, .30), (-.128, .43), (.128, .43), (-.07, .478), (.07, .478), (0, .482)): bolt((x, front, z), (0, 1, 0), .008)
    prism("gloss", [(-.115, .195), (.115, .195), (.135, .250), (-.135, .250)], .62, .98); turned("cast", (0, front, WATER.z), (0, 1, 0), [(0, .058), (.014, .054), (.030, .026), (.030, 0)], 24)
    # Spark plugs, two to a rotor, with their leads up to the coils.
    for i, yy in enumerate((.698, .824)):
        for z in (.335, .400):
            rod("metal", (-.146, yy, z), (-.170, yy, z), .008, 6); rod("rubber", (-.165, yy, z), (-.212, yy, z + .006), .0095, 10); tube("rubber", [(-.210, yy, z + .006), (-.262, yy + .01, z + .035), (-.262, yy + .03, .520), (-.205, .74 + i * .06 + (z - .335) * .4, .565)], .0048, 8, 4)
    box("black", (-.235, .700, .555), (-.165, .880, .590), .005); [turned("dark", (-.200, .725 + i * .043, .588), (0, 0, 1), [(0, .013), (.014, .012), (.016, 0)], 12) for i in range(4)]
    # Intake: three fat runners rise over the turbochargers, bend across the block and meet in the throttle body on the left.
    for i in range(3):
        a = .688 + i * .084; b = .772 + (i - 1) * .068; tube("cover", [(.190, a, .490), (.196, a, .570), (.176, a, .632), (.110, a, .660), (.030, (a + b) / 2, .662), (-.060, b, .658), (-.110, b, .655)], .0345, 16, 6)
    box("cover", (.075, .652, .622), (.120, .892, .662), .010); loft("cover", [[(x, .772 + d * w, .655 + h * t) for d, h in ((-1, -.6), (-.7, -1), (.7, -1), (1, -.6), (1, .6), (.7, 1), (-.7, 1), (-1, .6))] for x, w, t in ((-.045, .088, .034), (-.075, .098, .041), (-.128, .098, .042), (-.132, .098, .042))], 40, .003)
    for i in range(3): box("cover", (-.040 + .012 * abs(i - 1), .708 + i * .061, .690), (.085, .716 + i * .061, .7025), .002)
    box("cast", (-.140, .672, .608), (-.131, .872, .700), .004); box("cast", (-.192, .690, .612), (-.138, .856, .694), .008); box("cast", (-.200, .684, .608), (-.191, .862, .698), .004)
    for yy in (.685, .772, .859):
        for z in (.616, .690): bolt((-.1405, yy, z), (-1, 0, 0), .0055)
    for yy, m in ((.722, "zinc"), (.772, "cast"), (.822, "zinc")): turned(m, (-.166, yy, .692), (0, 0, 1), [(0, .019), (.006, .019), (.008, .010), (.013, .010), (.013, 0)], 18)
    box("gloss", (-.186, .855, .630), (-.146, .880, .680), .004); plug((-.166, .880, .655), (0, 1, .1), "dark"); box("dark", (-.186, .664, .636), (-.150, .692, .678), .004); plug((-.168, .668, .690), (-.2, -1, .3), "yellow")
    # The wide pipe from the intercooler: round the left side in alloy, the rest in black corrugated hose.
    tube("cover", [(-.198, .772, .652), (-.262, .782, .653), (-.312, .850, .648), (-.322, .950, .634), (-.290, 1.045, .612), (-.232, 1.115, .592)], .0410, 20, 6); clamp((-.204, .772, .652), (-1, 0, 0), .0440)
    tube("rubber", [(-.238, 1.108, .594), (-.195, 1.165, .582), (-.145, 1.240, .572), (-.120, 1.310, .570)], .0445, 20, ribs=9); clamp((-.234, 1.112, .593), (-.6, .7, -.2), .0475); clamp((-.124, 1.292, .570), (-.2, 1, 0), .0480)
    # Throttle cable, and the vacuum hoses this engine is known for.
    tube("rubber", [(-.166, .735, .706), (-.120, .650, .722), (.020, .600, .716), (.200, .580, .700), (.330, .510, .660)], .0048, 8)
    for i in range(6): tube("rubber", [(-.110 + i * .044, .905 + .004 * (i % 2), .625), (-.080 + i * .046, .945, .610 + .008 * (i % 3)), (.030 + i * .030, .962 - i * .004, .585 + i * .005), (.205 + i * .006, .915 - i * .036, .575 + i * .003)], .0038, 6, 4)
    tube("rubber", [(.215, .905, .600), (.130, .915, .690), (.040, .905, .716), (-.080, .885, .706), (-.150, .868, .690)], .0062, 8)
    # Exhaust side: manifold, two turbochargers in a row, each a cast-iron snail and an alloy one, heat shield, downpipe.
    box("iron", (.146, .640, .330), (.162, .900, .420), .005); prism("iron", [(.155, .335), (.225, .350), (.235, .425), (.160, .425)], .655, .890, 40, .012)
    def snail(m, at, way, R, r, exit_):
        """A scroll about the shaft: a pipe that winds once round and grows, then leaves along exit_."""
        c = Vector(at); rings = []
        for i in range(21):
            t = i / 20; a = -math.pi / 2 + 2 * math.pi * t * way; q = r * (.45 + .55 * t); d = Vector((math.cos(a), 0, math.sin(a))); e = c + d * (R + q * .35)
            rings.append([tuple(e + (d * math.cos(b) + Vector((0, 1, 0)) * math.sin(b)) * q) for b in (2 * math.pi * j / 12 for j in range(12))])
        loft(m, rings, 60); turned(m, c - Vector((0, r * .8, 0)), (0, 1, 0), [(0, 0), (0, R * .8), (r * .25, R * 1.05), (r * 1.35, R * 1.05), (r * 1.6, R * .8), (r * 1.6, 0)], 24)
    for y0 in (.655, .855):
        snail("iron", (.262, y0 + .010, .455), 1, .036, .027, None); rod("cast", (.262, y0 + .030, .455), (.262, y0 + .078, .455), .024, 16); snail("cast", (.262, y0 + .092, .455), -1, .037, .025, None)
        turned("cast", (.262, y0 + .112, .455), (0, 1, 0), [(0, .030), (.030, .030), (.030, .025), (.018, .022), (.018, 0)], 20); turned("zinc", (.330, y0 + .060, .520), (0, 1, 0), [(0, 0), (0, .019), (.022, .022), (.034, .019), (.034, 0)], 16); rod("metal", (.330, y0 + .060, .520), (.322, y0 + .006, .480), .003, 6)
        tube("metal", [(.262, y0 + .054, .478), (.262, y0 + .050, .530), (.215, y0 + .030, .560), (.160, y0 + .020, .500)], .005, 8, 4)
    s = [(.196, .520), (.222, .548), (.300, .552), (.338, .520), (.346, .455)]; prism("shield", s + [(x - .004, z - .004) for x, z in reversed(s)], .656, .706, 30); prism("shield", s + [(x - .004, z - .004) for x, z in reversed(s)], .828, .906, 30)
    for yy in (.668, .696, .842, .892): bolt((.262, yy, .5505), r=.006, m="zinc")
    tube("iron", [(.262, .690, .420), (.275, .700, .350), (.262, .705, .260), (.220, .705, .200)], .033, 14, 5)
    # From the air box to both turbos in black hose, the wide one corrugated; the turbos' own pipe comes forward in alloy and dives under the ducts.
    tube("rubber", [(.300, 1.158, .585), (.306, 1.070, .598), (.312, .960, .602), (.300, .870, .590)], .0385, 18, ribs=10); tube("dark", [(.302, .885, .592), (.292, .830, .578), (.272, .800, .530)], .0400, 18, 5); clamp((.302, .882, .592), (-.1, -1, -.1), .0425); clamp((.301, 1.146, .586), (0, 1, 0), .0415)
    tube("rubber", [(.225, 1.158, .590), (.232, 1.070, .600), (.240, .985, .572), (.258, .965, .480)], .0215, 14, 6); clamp((.226, 1.146, .590), (0, 1, 0), .0240)
    tube("cover", [(.268, .905, .520), (.225, .935, .572), (.165, .990, .592), (.110, 1.045, .580), (.080, 1.110, .548)], .0330, 18, 6); tube("cover", [(.262, .760, .545), (.236, .850, .580), (.205, .930, .588), (.160, .992, .590)], .0270, 14, 5)
    clamp((.084, 1.102, .552), (-.4, .8, -.4), .0365); tube("rubber", [(.084, 1.100, .553), (.066, 1.165, .515), (.055, 1.240, .480), (.050, 1.320, .470)], .0350, 18, 5); clamp((.074, 1.140, .530), (-.3, .8, -.5), .0375)
    # Alternator, compressor, oil filler, filter, dipstick, coolant neck with its hose.
    turned("cast", (ALT.x, ALT.y - AHEAD - .035, ALT.z), (0, -1, 0), [(0, 0), (0, .040), (.010, .055), (.034, .058), (.050, .058), (.078, .055), (.092, .044), (.092, 0)], 28)
    for i in range(12): a = i * math.pi / 6; box("ink", (ALT.x + .0555 * math.cos(a) - .004, .940, ALT.z + .0555 * math.sin(a) - .004), (ALT.x + .0555 * math.cos(a) + .004, .956, ALT.z + .0555 * math.sin(a) + .004), 0)
    rod("cast", (AC.x, .870, AC.z), (AC.x, 1.000, AC.z), .050, 24); [turned("cast", (AC.x, yy, AC.z), (0, 1, 0), [(0, .053), (.008, .053), (.008, 0)], 24) for yy in (.890, .930, .970)]; box("block", (-.16, .90, .47), (-.09, .98, .51), .004)
    # The filler neck and the cooling water's, both with a yellow cap.
    tube("cast", [(.110, .955, .490), (.140, 1.010, .520), (.172, 1.060, .560), (.176, 1.085, .604)], .0175, 14, 4); turned("yellow", (.176, 1.087, .604), (0, .15, 1), [(0, .021), (.004, .027), (.013, .027), (.017, .020), (.017, 0)], 20); box("yellow", (.158, 1.086, .618), (.194, 1.094, .628), .002)
    tube("cast", [(-.050, 1.005, .480), (-.055, 1.190, .500), (-.040, 1.230, .550), (-.040, 1.235, .612)], .0150, 14, 4); turned("cast", (-.040, 1.235, .606), (0, 0, 1), [(0, .022), (.006, .024), (.006, 0)], 20); turned("yellow", (-.040, 1.235, .612), (0, 0, 1), [(0, .027), (.007, .027), (.010, .018), (.014, .018), (.014, 0)], 22)
    tube("metal", [(-.150, .925, .40), (-.215, .930, .50), (-.225, .935, .600)], .0042, 8, 4); turned("yellow", (-.225, .935, .598), (0, .2, 1), [(0, .007), (.020, .010), (.024, 0)], 10)
    turned("cast", (.040, 1.000, .480), (0, .8, .4), [(0, .026), (.030, .024), (.050, .021), (.050, 0)], 18); tube("rubber", [(.040, 1.030, .495), (.120, 1.095, .490), (.190, 1.180, .490), (.200, 1.290, .500)], .019, 14, 6)
    for i in range(3): turned("dark", (.240, .705 + i * .040, .552), (0, 0, 1), [(0, .013), (.030, .013), (.032, .008), (.032, 0)], 12); plug((.252, .705 + i * .040, .566), (1, 0, .2), "dark")

    for o in parts["motor"]: o.data.transform(Matrix.Translation((0, AHEAD, 0)))

    # ---- what turns -------------------------------------------------------------------------------------------------------------------
    for name, at in zip(("fan_l", "fan_r"), FANS):
        now[0] = name; turned("black", (at.x, at.y - .012, at.z), (0, 1, 0), [(0, 0), (0, .036), (.022, .036), (.022, 0)], 20)
        for i in range(7):
            T = Matrix.Translation(at) @ Matrix.Rotation(2 * math.pi * i / 7, 4, "Y"); rings = []
            for r, w, tilt in ((.032, .016, 38), (.070, .024, 32), (.110, .029, 26), (.142, .027, 22)): a = math.radians(tilt); d = Vector((math.cos(a), math.sin(a), 0)) * w; q = Vector((-math.sin(a), math.cos(a), 0)); c = Vector((r * .10, 0, r)); rings.append([tuple(T @ (c + e)) for e in (-d, q * .004, d, q * .001)])
            loft("text:black", rings, 50)
    def pulley(at, r, grooves=1, m="gloss"):
        v = [(0, 0)]
        for g in range(grooves): b = g * .026; v += [(b, r + .005), (b + .006, r + .005), (b + .010, r - .004), (b + .018, r - .004), (b + .022, r + .005)]
        e = grooves * .026 + .002; v += [(e, r + .005), (e, r - .008), (e - .008, r - .010), (e - .008, .016), (e + .002, .014), (e + .002, 0)]
        turned(m, at - Vector((0, .014, 0)), (0, 1, 0), v, 26); turned("metal", at + Vector((0, e - .013, 0)), (0, 1, 0), [(0, .011), (.008, .011), (.009, .009), (.009, 0)], 6)
        for i in range(4): t = math.pi / 2 * i; turned("metal", (at.x + r * .55 * math.cos(t), at.y - .014 + e - .0085, at.z + r * .55 * math.sin(t)), (0, 1, 0), [(0, r * .15), (.0018, r * .15), (.0018, 0)], 10)
    now[0] = "pulley_crank"; pulley(CRANK, .064, 2)
    now[0] = "pulley_water"; pulley(WATER, .050)
    now[0] = "pulley_alt"; pulley(ALT, .031, 1, "metal")
    now[0] = "pulley_ac"; pulley(AC, .050)
    # Two belts, each with a picture that runs along it so the mod can make it travel. The outline is the hull of the circles.
    def belt(name, y, circles):
        now[0] = name; pts = []; half = []
        for c, r in circles: pts += [(c.x + r * math.cos(a), c.z + r * math.sin(a)) for a in (2 * math.pi * i / 48 for i in range(48))]
        pts = sorted(pts)
        for seq in (pts, pts[::-1]):
            h = []
            for q in seq:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
                h.append(q)
            half += h[:-1]
        n = len(half); mid = Vector((sum(q[0] for q in half) / n, sum(q[1] for q in half) / n)); run = [0]
        for i in range(n): run.append(run[-1] + math.dist(half[i], half[(i + 1) % n]))
        y0, y1 = y - .0055, y + .0075; v = []
        for x, z in half: d = (Vector((x, z)) - mid).normalized() * .0065; v += [(x, y0, z), (x, y1, z), (x + d.x, y1, z + d.y), (x + d.x, y0, z + d.y)]
        f = [(i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + j) for i in range(n) for j in range(4)]
        o = add(solid("belt", "belt", v, f, smooth=50)); uv = o.data.uv_layers.active.data; turns = round(run[-1] / .12)
        for p in o.data.polygons:
            ids = [i // 4 for i in p.vertices]; wrap = max(ids) - min(ids) > 1
            for l, i in zip(p.loop_indices, ids): uv[l].uv = (run[n if wrap and i == 0 else i] / run[-1] * turns, .5)
    belt("belt", CRANK.y, ((CRANK, .065), (ALT, .032), (WATER, .051))); belt("belt_ac", AC.y, ((CRANK, .065), (AC, .051)))
    now[0] = "rod"; rod("metal", ROD, ROD + Vector((ROD_LONG, 0, 0)), .0045, 8); turned("black", ROD - Vector((.012, 0, 0)), (1, 0, 0), [(0, 0), (0, .009), (.024, .009), (.024, 0)], 8)
    # The engine's back reaches a little into the footwells' wall: without its rear faces nobody sees that from the seats.
    for o in parts["motor"]:
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.y < -.5 and f.calc_center_median().y < .655 + AHEAD], context="FACES"); b.to_mesh(o.data); b.free()
    return {n: join(n, p) for n, p in parts.items()}

def bake(parts, picture):
    """One picture for everything but paint and belts: colour, wear, and the soft shadow in every corner. Two materials stay, bare
    metal and the rest. picture: where to save it, or None for a quick look without it."""
    if not picture:   # a quick look: plain colours instead
        for m in bpy.data.materials:
            if m.name[:4] in ("bay:", "text") : c = STUFF[m.name.split(":")[1]]; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*_lin(c[:3]), 1); b.inputs["Metallic"].default_value = .3 * c[3]; b.inputs["Roughness"].default_value = .5
        return
    objs = list(parts.values()); mine = lambda m: m.name.startswith("bay:")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        for p in o.data.polygons: p.select = mine(o.data.materials[p.material_index])
    bpy.context.view_layer.objects.active = objs[0]
    bpy.context.scene.tool_settings.use_uv_select_sync = False
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE"); bpy.ops.uv.smart_project(angle_limit=math.radians(75), island_margin=.0014, margin_method="FRACTION"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0014, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
    # The top rows of the picture hold one patch of plain colour each, for lettering.
    names = list(STUFF); patch = 16; top = 1 - patch / SIZE
    for o in objs:
        uv = o.data.uv_layers.active.data
        for p in o.data.polygons:
            m = o.data.materials[p.material_index].name
            for l in p.loop_indices:
                if m.startswith("bay:"): uv[l].uv.y *= top
                elif m.startswith("text:"): uv[l].uv = ((names.index(m[5:]) + .5) * patch / SIZE, 1 - patch / 2 / SIZE)
    if picture:
        im = bpy.data.images.new("engine", SIZE, SIZE); im.colorspace_settings.name = "sRGB"
        for m in bpy.data.materials:
            if not m.use_nodes: m.use_nodes = True
            t = m.node_tree; pic = t.nodes.new("ShaderNodeTexImage"); pic.image = im; t.nodes.active = pic
            if not mine(m): continue
            metal = STUFF[m.name[4:]][3]; out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
            ao, noise, ramp, mix, shade, glow = (t.nodes.new("ShaderNode" + n) for n in ("AmbientOcclusion", "TexNoise", "MapRange", "MixRGB", "Math", "Emission"))
            ao.samples = 32; ao.inputs["Distance"].default_value = .09
            noise.inputs["Scale"].default_value = 38; noise.inputs["Detail"].default_value = 5
            where = t.nodes.new("ShaderNodeTexCoord"); t.links.new(where.outputs["Object"], noise.inputs["Vector"])
            ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .3, .7; ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = (.80, 1.06) if metal else (.90, 1.05)
            t.links.new(noise.outputs[0], ramp.inputs["Value"]); shade.operation = "MULTIPLY_ADD"; shade.inputs[1].default_value, shade.inputs[2].default_value = .82, .18
            t.links.new(ao.outputs["AO"], shade.inputs[0]); mul = t.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; t.links.new(shade.outputs[0], mul.inputs[0]); t.links.new(ramp.outputs["Result"], mul.inputs[1])
            mix.blend_type = "MULTIPLY"; mix.inputs["Fac"].default_value = 1; mix.inputs["Color1"].default_value = m.diffuse_color; t.links.new(mul.outputs[0], mix.inputs["Color2"])
            t.links.new(mix.outputs[0], glow.inputs["Color"]); t.links.new(glow.outputs[0], out.inputs["Surface"])
        # Baked as one object, so parts shade each other but nothing else of the car does.
        copies = []
        for o in objs:
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); copies.append(c)
        hidden = [o for o in bpy.data.objects if o not in copies and not o.hide_render]
        for o in hidden: o.hide_render = True
        bpy.ops.object.select_all(action="DESELECT")
        for c in copies: c.select_set(True)
        bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); one = bpy.context.view_layer.objects.active
        s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 8; s.cycles.device = "CPU"
        bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
        px = np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4); on = px[..., :3].sum(-1) > .002; print("BAKED %.0f%% of the picture" % (on.mean() * 100))
        # Colour runs on past every piece's edge, or black would show at the seams, more so in the smaller pictures for distance.
        for _ in range(10):
            total, count = np.zeros_like(px), np.zeros(on.shape, np.float32)
            for s, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)): total += np.roll(px * on[..., None], s, axis); count += np.roll(on, s, axis)
            new = ~on & (count > 0); px[new] = total[new] / count[new][:, None]; on |= new
        px[..., 3] = 1; px[-patch:] = (0, 0, 0, 1)
        for i, c in enumerate(STUFF.values()): px[-patch:, i * patch:(i + 1) * patch, :3] = c[:3]
        im.pixels = px.ravel().tolist(); im.filepath_raw = picture; im.file_format = "PNG"; im.save(); im.pack()
        bpy.data.objects.remove(one)
        for o in hidden: o.hide_render = False
    for o in objs:
        names = [m.name for m in o.data.materials]; final = ["engine" if n.startswith("text:") else n if not n.startswith("bay:") else "engine_metal" if STUFF[n[4:]][3] else "engine" for n in names]
        kinds = sorted(set(final)); to = [kinds.index(final[p.material_index]) for p in o.data.polygons]; o.data.materials.clear()
        for k in kinds: o.data.materials.append(bpy.data.materials[k])
        o.data.polygons.foreach_set("material_index", to); o.data.update()

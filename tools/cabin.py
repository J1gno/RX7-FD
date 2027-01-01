"""Draws the cabin's part of the texture atlas: five round gauges, seat cloth, carpet, heater, radio, shift pattern.
Run from the project folder: python tools/cabin.py   (needs Pillow). tools/inside.py takes the places of the parts from here."""
import math, os, random
SIZE = 1024
# Left, bottom, width, height in the atlas.
PARTS = {"cluster": (0, 80, 720, 260), "cloth": (740, 80, 256, 256), "carpet": (0, 360, 256, 256), "radio": (280, 490, 460, 131), "knob": (560, 360, 96, 96)}
# Zero mark (degrees, counted like in mathematics) and how far the needle turns clockwise; src/Gauges.cs has the same numbers.
REVS = dict(at=(336, 130), start=225, sweep=270, last=9, r=112)
SPEED = dict(at=(545, 122), start=225, sweep=270, last=180, r=88)
SMALL = [((166, 204), "OIL"), ((96, 130), "TEMP"), ((166, 56), "FUEL")]

# The heater's controls on the middle panel, in metres from its middle and up: knobs with their radius, hazard button, air conditioning, air from outside or inside.
KNOBS = [((-.050, .648), .0205), ((.066, .670), .0170), ((.040, .628), .0125)]
HAZARD, COOLER, AIR = (-.096, .632), (.012, .682), (.090, .634)

def draw():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    random.seed(7); S = 4; sheet = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)); font = lambda px: ImageFont.load_default(px * S)
    def part(name, base): w, h = PARTS[name][2:]; im = Image.new("RGB", (w * S, h * S), base); return im, ImageDraw.Draw(im), w, h
    def put(name, im): x, y, w, h = PARTS[name]; sheet.paste(im.resize((w, h), Image.LANCZOS).convert("RGBA"), (x, SIZE - y - h))
    white, red, dim = (232, 234, 230), (226, 44, 36), (92, 96, 98)
    im, d, W, H = part("cluster", (13, 13, 14))
    line = lambda x0, y0, x1, y1, c, w: d.line((x0 * S, (H - y0) * S, x1 * S, (H - y1) * S), fill=c, width=int(w * S))
    text = lambda x, y, t, px, c=white: d.text((x * S, (H - y) * S), t, font=font(px), fill=c, anchor="mm")
    def ring(at, r): d.ellipse([(at[0] - r) * S, (H - at[1] - r) * S, (at[0] + r) * S, (H - at[1] + r) * S], fill=(6, 6, 7), outline=(120, 122, 124), width=int(2.5 * S))
    def dial(g, n, long, step, px, hot, label):
        (cx, cy), r = g["at"], g["r"]; ring(g["at"], r)
        if hot < g["last"]: d.arc([(cx - r + 5) * S, (H - cy - r + 5) * S, (cx + r - 5) * S, (H - cy + r - 5) * S], -g["start"] + g["sweep"] * hot / g["last"], -g["start"] + g["sweep"], fill=red, width=int(11 * S))
        for i in range(n + 1):
            a = math.radians(g["start"] - g["sweep"] * i / n); big = i % long == 0; c = red if i / n * g["last"] >= hot else white; q = r - 6 - (13 if big else 7)
            line(cx + q * math.cos(a), cy + q * math.sin(a), cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a), c, 3 if big else 1.4)
        for v in range(0, g["last"] + 1, step):
            a = math.radians(g["start"] - g["sweep"] * v / g["last"]); text(cx + (r - 32) * math.cos(a), cy + (r - 31) * math.sin(a), str(v), px, red if v >= hot else white)
        text(cx, cy - r * .55, label, 11, dim)
    dial(REVS, 45, 5, 1, 21, 8, "x1000 r/min"); dial(SPEED, 36, 4, 20, 13, 999, "km/h")
    d.rectangle([(545 - 27) * S, (H - 100) * S, (545 + 27) * S, (H - 84) * S], fill=(24, 26, 24)); text(545, 92, "013713", 12, (190, 196, 188))
    for i, (at, n) in enumerate(SMALL):
        r = 44; ring(at, r)
        for k in range(9):
            a = math.radians(210 - 30 * k); q = r - (13 if k % 4 == 0 else 9); line(at[0] + q * math.cos(a), at[1] + q * math.sin(a), at[0] + (r - 5) * math.cos(a), at[1] + (r - 5) * math.sin(a), red if k == 8 else white, 2 if k % 4 == 0 else 1.2)
        a = math.radians((150, 110, 100)[i]); line(at[0], at[1], at[0] + 30 * math.cos(a), at[1] + 30 * math.sin(a), (226, 44, 36), 2.6); text(at[0], at[1] - 24, n, 9, dim)
    put("cluster", im)
    im, d, W, H = part("cloth", (40, 40, 44))
    for y in range(0, H, 8):   # a basket weave: dashes lying and standing in turn
        for x in range(0, W, 8):
            k, lies = random.randint(-3, 4), (x // 8 + y // 8) % 2; d.rounded_rectangle([(x + .5) * S, (y + (1.5 if lies else .5)) * S, (x + 7.3) * S, (y + (6.3 if lies else 7.3)) * S] if lies else [(x + 1.5) * S, (y + .5) * S, (x + 6.3) * S, (y + 7.3) * S], radius=2 * S, fill=(84 + k, 85 + k, 92 + k) if lies else (62 + k, 63 + k, 70 + k))
    put("cloth", im.filter(ImageFilter.GaussianBlur(S * .4)))
    im, d, W, H = part("carpet", (26, 26, 28)); put("carpet", Image.blend(im, Image.effect_noise((W * 2, H * 2), 70).resize(im.size).convert("RGB"), .10))
    im, d, W, H = part("radio", (9, 9, 10)); box = lambda x0, y0, x1, y1, r, **k: d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, **k); word = lambda x, y, t, px, c=white: d.text((x * S, y * S), t, font=font(px), fill=c, anchor="mm")
    box(92, 12, 368, 24, 5, fill=(2, 2, 2), outline=(50, 52, 54), width=S); box(92, 36, 300, 82, 4, fill=(5, 14, 12), outline=(64, 66, 68), width=S)
    word(150, 59, "FM1", 15, (80, 190, 150)); word(226, 58, "86.3", 32, (120, 236, 190)); word(282, 66, "MHz", 11, (80, 190, 150)); [d.rectangle([(106 + i * 5) * S, (72 - i * 3) * S, (109 + i * 5) * S, 74 * S], fill=(90, 210, 165)) for i in range(4)]
    for i in range(6): box(92 + i * 35, 94, 122 + i * 35, 116, 3, fill=(38, 39, 42), outline=(74, 76, 78), width=S); word(107 + i * 35, 105, str(i + 1), 13)
    for i, t in enumerate(("TUNE", "SEEK", "AM/FM", "CD")): x, y = 314 + (i % 2) * 64, 36 + (i // 2) * 42; box(x, y, x + 58, y + 34, 4, fill=(36, 37, 40), outline=(74, 76, 78), width=S); word(x + 29, y + 17, t, 12)
    word(50, 24, "VOL", 11, dim); put("radio", im)
    im, d, W, H = part("knob", (18, 18, 19))
    for i, (x, y) in enumerate(((26, 24), (26, 72), (48, 24), (48, 72), (70, 24))): d.text((x * S, y * S), str(i + 1), font=font(17), fill=white, anchor="mm")
    d.text((70 * S, 72 * S), "R", font=font(17), fill=white, anchor="mm"); d.line([26 * S, 48 * S, 70 * S, 48 * S], fill=white, width=2 * S)
    for x in (26, 48, 70): d.line([x * S, 36 * S, x * S, 60 * S], fill=white, width=2 * S)
    put("knob", im); sheet.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "cabin.png"), optimize=True)

def controls(path):
    """The middle panel's own picture, 26 cm square, for the baked one only: scales and signs round the knobs."""
    from PIL import Image, ImageDraw, ImageFont
    S = 8; im = Image.new("RGB", (260 * S, 260 * S), (77, 77, 79)); d = ImageDraw.Draw(im); at = lambda p: ((p[0] + .13) * 1000 * S, (.715 - p[1]) * 1000 * S); white, dim = (226, 228, 222), (150, 153, 150)
    def text(x, y, t, px, c=white): d.text((x, y), t, font=ImageFont.load_default(px * S), fill=c, anchor="mm")
    (x, y), r = at(KNOBS[0][0]), (KNOBS[0][1] * 1000 + 4.2) * S
    for i in range(14): a = 142 + i * 18.4; d.arc([x - r, y - r, x + r, y + r], a, a + 16.4, fill=(58, 140, 200) if i < 7 else (212, 42, 36), width=int(2.1 * S))
    (x, y), r = at(KNOBS[1][0]), (KNOBS[1][1] * 1000 + 6.0) * S
    for i in range(5):   # where the air goes: a seated figure with arrows, and the windscreen
        a = math.radians(188 - 49 * i); u, v = x + r * math.cos(a), y - r * math.sin(a); q = 1.9 * S
        if i == 4: d.arc([u - 2 * q, v - q * 1.2, u + 2 * q, v + q * 2], 200, 340, fill=white, width=int(.7 * S)); [d.line([u + j * q, v + q * 1.1, u + j * q, v - q * .2], fill=white, width=int(.5 * S)) for j in (-.9, 0, .9)]; continue
        d.ellipse([u - q * .4, v - q * 1.5, u + q * .4, v - q * .7], fill=white); d.line([u, v - q * .5, u, v + q * .6, u + q * 1.1, v + q * .6, u + q * 1.1, v + q * 1.5], fill=white, width=int(.75 * S), joint="curve")
        if i in (0, 1, 3): d.line([u + q * 2.0, v - q * .5, u + q * .7, v - q * .5], fill=white, width=int(.5 * S))
        if i in (1, 2): d.line([u - q * .9, v + q * 1.4, u + q * .4, v + q * 1.4], fill=white, width=int(.5 * S))
    (x, y), r = at(KNOBS[2][0]), (KNOBS[2][1] * 1000 + 3.9) * S
    for i, t in enumerate(("0", "1", "2", "3", "4")): a = math.radians(212 - 36 * i); text(x + r * math.cos(a), y - r * math.sin(a), t, 4.4)
    x, y = at(COOLER); text(x, y + 13.2 * S, "A/C", 4.0); x, y = at(HAZARD); text(x, y + 16.5 * S, "HAZARD", 2.8, dim); x, y = at(AIR); text(x, y + 9.6 * S, "FRESH   REC", 2.8, dim)
    im.resize((1040, 1040), Image.LANCZOS).save(path)
if __name__ == "__main__": draw(); controls(os.path.join(os.path.dirname(os.path.abspath(__file__)), "controls.png"))

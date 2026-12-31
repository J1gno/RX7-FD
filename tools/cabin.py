"""Draws the cabin's part of the texture atlas: five round gauges, seat cloth, carpet, heater, radio, shift pattern.
Run from the project folder: python tools/cabin.py   (needs Pillow). tools/inside.py takes the places of the parts from here."""
import math, os, random
SIZE = 1024
# Left, bottom, width, height in the atlas.
PARTS = {"cluster": (0, 80, 720, 260), "cloth": (740, 80, 256, 256), "carpet": (0, 360, 256, 256), "heater": (280, 360, 260, 110), "radio": (280, 490, 260, 90), "knob": (560, 360, 96, 96)}
# Zero mark (degrees, counted like in mathematics) and how far the needle turns clockwise; src/Gauges.cs has the same numbers.
REVS = dict(at=(336, 130), start=225, sweep=270, last=9, r=112)
SPEED = dict(at=(545, 122), start=225, sweep=270, last=180, r=88)
SMALL = [((166, 204), "OIL"), ((96, 130), "TEMP"), ((166, 56), "FUEL")]

KNOBS = [(52, 60, 44), (150, 48, 44), (224, 66, 30)]   # middle from the left and top, and radius, in the heater's picture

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
    im, d, W, H = part("cloth", (30, 30, 32))
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            k = random.randint(-4, 5) + (5 if (x // 4 + y // 4) % 2 else 0); d.rectangle([x * S, y * S, (x + 3.4) * S, (y + 3.2) * S], fill=(37 + k, 37 + k, 40 + k))
    put("cloth", im.filter(ImageFilter.GaussianBlur(S * .4)))
    im, d, W, H = part("carpet", (26, 26, 28)); put("carpet", Image.blend(im, Image.effect_noise((W * 2, H * 2), 70).resize(im.size).convert("RGB"), .10))
    # Heater: marks round three knobs, which are modelled, on the colour of the panel itself so that no edge shows.
    im, d, W, H = part("heater", (70, 70, 72))
    for (x, y, r), marks in zip(KNOBS, (9, 5, 7)):
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=(16, 16, 17))
        for i in range(marks):
            a = math.radians(225 - 270 * i / (marks - 1)); c = ((90, 150, 230) if i < marks // 2 else red) if marks == 9 and i != 4 else white
            d.line([(x + r * .80 * math.cos(a)) * S, (y - r * .80 * math.sin(a)) * S, (x + r * .93 * math.cos(a)) * S, (y - r * .93 * math.sin(a)) * S], fill=c, width=int(2.4 * S))
    put("heater", im)
    im, d, W, H = part("radio", (15, 15, 17)); d.rounded_rectangle([44 * S, 12 * S, 216 * S, 42 * S], radius=3 * S, fill=(6, 12, 12), outline=(70, 72, 74), width=S); d.text((130 * S, 27 * S), "FM  86.3", font=font(17), fill=(110, 226, 190), anchor="mm")
    for i in range(6): d.rounded_rectangle([(44 + i * 29) * S, 54 * S, (68 + i * 29) * S, 74 * S], radius=2 * S, fill=(44, 45, 48)); d.text(((56 + i * 29) * S, 64 * S), str(i + 1), font=font(9), fill=white, anchor="mm")
    for x in (22, 238): d.ellipse([(x - 14) * S, 24 * S, (x + 14) * S, 52 * S], fill=(46, 47, 50), outline=(110, 112, 114), width=2 * S)
    put("radio", im)
    im, d, W, H = part("knob", (18, 18, 19))
    for i, (x, y) in enumerate(((26, 24), (26, 72), (48, 24), (48, 72), (70, 24))): d.text((x * S, y * S), str(i + 1), font=font(17), fill=white, anchor="mm")
    d.text((70 * S, 72 * S), "R", font=font(17), fill=white, anchor="mm"); d.line([26 * S, 48 * S, 70 * S, 48 * S], fill=white, width=2 * S)
    for x in (26, 48, 70): d.line([x * S, 36 * S, x * S, 60 * S], fill=white, width=2 * S)
    put("knob", im); sheet.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "cabin.png"), optimize=True)
if __name__ == "__main__": draw()

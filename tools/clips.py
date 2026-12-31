"""Makes the engine loops, the starter and the engine stop from the recordings in sounds/ (see README, Credits).
The revs in the clips rise and fall. The script follows the firing frequency (a rotary with two rotors fires twice per turn
of its shaft, so rpm / 30) and re-times each piece so the bangs come evenly; pieces then join bang on bang into a loop.
Run from the project folder: blender -b --factory-startup -P tools/clips.py   (Blender's Python has numpy)"""
import glob, os, wave
import numpy as np
RATE = 44100
# rpm of the loop: clip, then its pieces as (start s, end s, firing Hz at the start)
LOOPS = {1500: ("start", [(2.75, 3.85, 69)]), 2300: ("start", [(1.95, 2.85, 92)]), 3600: ("downshift", [(5.35, 6.90, 122)]), 5300: ("downshift", [(.80, 2.30, 168)]),
         6100: ("driving", [(8.85, 10.40, 193)]), 7200: ("driving", [(10.55, 12.20, 222)])}
IDLE = 750

def clip(name):
    w = wave.open("sounds/%s.wav" % name); assert w.getsampwidth() == 2
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1) / 32768
    return x, w.getframerate()

def band(x, rate, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / rate); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))

def firing(x, rate, f):
    """Counts bangs over time: finds the firing line near f, follows it, then reads its exact phase."""
    step, size = rate // 100, rate // 8; win = np.hanning(size); mids, track = [], []
    for i in range(0, len(x) - size, step):
        s = np.abs(np.fft.rfft(x[i:i + size] * win, rate * 2)); lo, hi = int(f * 2 * .97), int(f * 2 * 1.03) + 1
        f = (lo + np.argmax(s[lo:hi])) / 2; mids.append(i + size / 2); track.append(f)
    track = np.convolve(np.pad(track, 4, "edge"), np.ones(9) / 9, "valid")
    n = np.arange(len(x)); rough = np.cumsum(np.interp(n, mids, track)) / rate
    base = x * np.exp(-2j * np.pi * rough); k = np.hanning(rate // 12); k /= k.sum()
    fine = np.unwrap(np.angle(np.convolve(base, k, "same"))) / (2 * np.pi)
    return rough + fine, track

def even(name, start, end, f, rpm):
    """The piece at a steady speed and loudness, starting on a bang; also how many bangs it has."""
    x, rate = clip(name); pad = rate // 8
    a, b = int(start * rate), int(end * rate); y = band(x, rate, 25, 17000)[a - pad:b + pad]
    count, track = firing(y, rate, f); assert (np.diff(count) > 0).all(), name
    first = np.ceil(count[pad]); bangs = int(count[-pad] - first); per = RATE * 30 / rpm
    at = np.interp(first + np.arange(int(bangs * per)) / per, count, np.arange(len(y)))
    up = np.fft.irfft(np.fft.rfft(y), len(y) * 4) * 4  # fine steps, so reading between samples adds no hiss
    out = np.interp(at * 4, np.arange(len(up)), up)
    k = np.hanning(int(per * 12)); k /= k.sum(); loud = np.sqrt(np.convolve(np.pad(out ** 2, len(k), "reflect"), k, "same")[len(k):-len(k)])
    print("  %s %.2f-%.2f s: %.0f to %.0f rpm, %d bangs" % (name, start, end, track[0] * 30, track[-1] * 30, bangs))
    return out / loud, per

def ring(pieces, per):
    """Joins pieces into a circle. One engine cycle is four bangs, each a little different: only whole cycles line up."""
    fade = 8; cut = []
    for p in pieces:
        if cut:  # which of the four bangs fits the end of the last piece
            tail = cut[-1][-int(fade * per):]
            shift = max(range(4), key=lambda s: np.dot(tail, p[int(s * per):int(s * per) + len(tail)])); p = p[int(round(shift * per)):]
        cut.append(p[:int(round(int(len(p) / per) // 4 * 4 * per))])
    w = int(round(fade * per)); ramp = np.linspace(0, 1, w); out = []
    for i, p in enumerate(cut):
        before = cut[i - 1][-w:]; mix = before * (1 - ramp) + p[:w] * ramp
        out += [mix * np.sqrt((p[:w] ** 2).mean() / (mix ** 2).mean()) ** .5, p[w:-w]]
    return np.concatenate(out)

def save(name, x, rms=None, peak=.85):
    if rms: x = x * rms / np.sqrt((x ** 2).mean()); x = np.where(np.abs(x) > .6, np.sign(x) * (.6 + .4 * np.tanh((np.abs(x) - .6) / .4)), x)
    else: x = x * peak / np.abs(x).max()
    (np.clip(x, -1, 1) * 32000).astype("<i2").tofile("assets/%s.pcm" % name)
    print("SOUND %s: %.2f s, seam %.3f, largest step %.3f, peak %.2f" % (name, len(x) / RATE, abs(x[0] - x[-1]), np.abs(np.diff(x)).max(), np.abs(x).max()))

def shot(name, start, end, fade):
    x, rate = clip(name); x = band(x, rate, 25, 17000)[int(start * rate):int(end * rate)]
    x = np.interp(np.arange(int(len(x) * RATE / rate)) * rate / RATE, np.arange(len(x)), x)
    n = int(fade * RATE); x[-n:] *= np.linspace(1, 0, n) ** 2; x[:200] *= np.linspace(0, 1, 200); return x

for old in glob.glob("assets/engine_*.pcm"): os.remove(old)
for rpm, (name, parts) in LOOPS.items():
    made = [even(name, *p, rpm) for p in parts]; save("engine_%d" % rpm, ring([m[0] for m in made], made[0][1]), .24)

# The idle is steady already: take a stretch and close it where the end sounds most like the start.
x, rate = clip("idling"); x = band(x, rate, 25, 17000)
s = np.abs(np.fft.rfft(x[rate * 5:rate * 17 // 2] * np.hanning(rate * 7 // 2), rate * 8)); g = np.arange(22 * 8, 27 * 8)
hz = g[np.argmax(sum(s[g * k] / s[g * k].max() for k in (1, 2, 3)))] / 8; print("  idling: %.0f rpm" % (hz * 30))
a, w = rate * 9 // 2, rate // 3; head = x[a:a + w]
L = max(range(int(3.0 * rate), int(3.4 * rate)), key=lambda l: np.dot(head, x[a + l:a + l + w]))
r = np.linspace(0, 1, w); loop = x[a:a + L].copy(); loop[:w] = head * np.sqrt(r) + x[a + L:a + L + w] * np.sqrt(1 - r)
n = int(round(L * RATE / rate * hz * 30 / IDLE))
save("engine_%d" % IDLE, np.interp(np.arange(n) * L / n, np.arange(L + 1), np.append(loop, loop[0])), .15)

save("start", shot("start", .05, 4.0, 1.4)); save("stop", shot("stop", 1.60, 3.2, .4))

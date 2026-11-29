"""Synthesizes the soundtrack for fastpass-motion.html: an original 120 BPM electronic
track plus sound effects placed on the animation's own timeline. Everything is generated
from oscillators and noise, so there is nothing to license.

    python3 motion/sound.py            -> motion/fastpass-motion-audio.wav (48 kHz stereo, 55 s)

Times below are the same seconds the render(t) function in fastpass-motion.html uses.
"""
import os
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
DUR = 55.0
N = int((DUR + 3) * SR)
rng = np.random.default_rng(7)
HERE = os.path.dirname(os.path.abspath(__file__))

music = np.zeros((2, N))
sfx = np.zeros((2, N))
send = np.zeros((2, N))          # reverb send


# ---------------------------------------------------------------- helpers
def T(n):
    return np.arange(n) / SR


def ns(sec):
    return int(sec * SR)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def sos(kind, fc, order=2):
    nyq = SR / 2 * 0.98
    if isinstance(fc, (list, tuple)):
        fc = [min(max(20, f), nyq) for f in fc]
    else:
        fc = min(max(20, fc), nyq)
    return butter(order, fc, kind, fs=SR, output="sos")


def lp(x, fc, o=2):
    return sosfilt(sos("low", fc, o), x)


def hp(x, fc, o=2):
    return sosfilt(sos("high", fc, o), x)


def bp(x, lo, hi, o=2):
    return sosfilt(sos("band", [lo, hi], o), x)


def sweep_bp(x, f0, f1, width=0.7, block=256):
    """Band-pass whose centre glides exponentially from f0 to f1."""
    out = np.zeros_like(x)
    nb = max(1, len(x) // block)
    zi = None
    for i in range(nb + 1):
        a, b = i * block, min(len(x), (i + 1) * block)
        if a >= b:
            break
        fc = f0 * (f1 / f0) ** (i / nb)
        s = sos("band", [fc * (1 - width / 2), fc * (1 + width / 2)], 2)
        if zi is None:
            zi = np.zeros((s.shape[0], 2))
        out[a:b], zi = sosfilt(s, x[a:b], zi=zi)
    return out


def phase(freq, n):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    return np.cumsum(f) / SR


def saw(freq, n, ph0=0.0):
    return 2 * ((phase(freq, n) + ph0) % 1.0) - 1


def square(freq, n, duty=0.5):
    return np.where((phase(freq, n) % 1.0) < duty, 1.0, -1.0)


def sine(freq, n):
    return np.sin(2 * np.pi * phase(freq, n))


def fade(x, a=0.003, r=0.02):
    n = len(x)
    env = np.ones(n)
    na, nr = min(n, ns(a)), min(n, ns(r))
    if na:
        env[:na] = np.linspace(0, 1, na)
    if nr:
        env[-nr:] *= np.linspace(1, 0, nr)
    return x * env


def panned(x, pan):
    a = (pan + 1) * np.pi / 4
    return np.vstack([x * np.cos(a), x * np.sin(a)]) * np.sqrt(2)


def place(bus, t0, sig, gain=1.0, pan=0.0, rev=0.0):
    if sig.ndim == 1:
        sig = panned(sig, pan)
    i = ns(t0)
    if i >= N:
        return
    j = min(N, i + sig.shape[1])
    bus[:, i:j] += sig[:, : j - i] * gain
    if rev:
        send[:, i:j] += sig[:, : j - i] * gain * rev


# ---------------------------------------------------------------- instruments
def kick():
    n = ns(0.5); t = T(n)
    f = 46 + 120 * np.exp(-t * 30)
    body = np.sin(2 * np.pi * phase(f, n)) * np.exp(-t * 6.0)
    click = hp(rng.standard_normal(n), 2500) * np.exp(-t * 400) * 0.5
    return np.tanh(1.8 * (body + click))


def clap():
    n = ns(0.4); t = T(n)
    noise = bp(rng.standard_normal(n), 900, 4200)
    env = np.zeros(n)
    for d in (0, 0.011, 0.023):
        env += np.where(t >= d, np.exp(-(t - d) * 190), 0)
    env += np.where(t >= 0.03, 0.55 * np.exp(-(t - 0.03) * 13), 0)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40) * 0.3
    return (noise * env + body) * 0.9


def hat(open_=False):
    n = ns(0.32 if open_ else 0.07); t = T(n)
    return hp(rng.standard_normal(n), 7500, 2) * np.exp(-t * (11 if open_ else 75))


def snare():
    n = ns(0.25); t = T(n)
    tone = np.sin(2 * np.pi * 200 * t) * np.exp(-t * 30)
    noise = bp(rng.standard_normal(n), 1500, 7000) * np.exp(-t * 22)
    return tone * 0.5 + noise * 0.8


def bass_note(m, dur, cutoff):
    n = ns(dur + 0.04); t = T(n); f = mtof(m)
    s = saw(f, n) + 0.6 * saw(f * 1.006, n, 0.3) + 0.8 * np.sin(2 * np.pi * f * t)
    env = np.minimum(1, t / 0.004) * (0.55 + 0.45 * np.exp(-t * 9))
    return fade(lp(s, cutoff, 2) * env, 0.002, 0.03) * 0.5


def supersaw(m, n, detunes=(-16, -8, 0, 8, 16)):
    L = np.zeros(n); R = np.zeros(n)
    for k, c in enumerate(detunes):
        v = saw(mtof(m) * 2 ** (c / 1200), n, rng.random())
        if k % 2:
            L += v
        else:
            R += v
        if c == 0:
            L += v * 0.5; R += v * 0.5
    return np.vstack([L, R]) / len(detunes)


def pad_chord(notes, dur, cutoff=1900):
    n = ns(dur + 0.6); t = T(n)
    s = sum(supersaw(m, n) for m in notes)
    env = np.minimum(1, t / 0.35) * np.where(t > dur, np.exp(-(t - dur) * 6), 1)
    s = np.vstack([lp(s[0], cutoff), lp(s[1], cutoff)]) * env
    return s / len(notes)


def stab(notes):
    n = ns(0.35); t = T(n)
    s = sum(supersaw(m, n) for m in notes) / len(notes)
    env = np.exp(-t * 8) * np.minimum(1, t / 0.003)
    return np.vstack([lp(s[0], 4200), lp(s[1], 4200)]) * env


def arp_note(m, cutoff=3800):
    n = ns(0.28); t = T(n)
    s = square(mtof(m), n, 0.3) * 0.7 + saw(mtof(m) * 1.003, n) * 0.3
    return lp(s, cutoff, 2) * np.exp(-t * 13) * np.minimum(1, t / 0.002)


def bell(f, dur=1.4, ratio=3.5, index=2.4, decay=3.2):
    n = ns(dur); t = T(n)
    mod = index * np.exp(-t * 5) * np.sin(2 * np.pi * f * ratio * t)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-t * decay) * np.minimum(1, t / 0.002)


def blip(f, dur=0.08, decay=45):
    n = ns(dur); t = T(n)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return s * np.exp(-t * decay) * np.minimum(1, t / 0.0015)


def tick(f=3200):
    n = ns(0.018); t = T(n)
    s = np.sin(2 * np.pi * f * t) * 0.6 + hp(rng.standard_normal(n), 4000) * 0.4
    return s * np.exp(-t * 380)


def whoosh(dur=0.7, f0=250, f1=4500, peak=0.6):
    n = ns(dur); t = T(n) / dur
    s = sweep_bp(rng.standard_normal(n), f0, f1, 0.9)
    env = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.5)
    return s * env * 1.6


def riser(dur, f0=180, f1=7000):
    n = ns(dur); t = T(n) / dur
    noise = sweep_bp(rng.standard_normal(n), f0, f1, 0.8)
    tone = saw(90 * (8 ** t), n) * 0.25
    tone = lp(tone, 3000)
    env = t ** 2.2
    return (noise * 1.2 + tone) * env


def impact(size=1.0):
    n = ns(2.6); t = T(n)
    sub = np.sin(2 * np.pi * phase(36 + 40 * np.exp(-t * 9), n)) * np.exp(-t * 2.0)
    crash = lp(rng.standard_normal(n), 7000) * np.exp(-t * 3.4) * 0.35
    out = sub * 1.1 + crash
    out[: len(kick())] += kick() * 0.9
    return np.tanh(out * 1.3 * size)


def thud():
    n = ns(0.5); t = T(n)
    return np.sin(2 * np.pi * phase(55 + 80 * np.exp(-t * 25), n)) * np.exp(-t * 9) * 1.2


def pop(f=600):
    n = ns(0.16); t = T(n)
    s = np.sin(2 * np.pi * phase(f * (1 + 0.8 * np.exp(-t * 60)), n)) * np.exp(-t * 28)
    return s + bp(rng.standard_normal(n), 1500, 5000) * np.exp(-t * 120) * 0.3


def glide(f0, f1, dur, wob=0.0, curve=None):
    n = ns(dur); t = T(n) / dur
    k = t if curve is None else curve(t)
    f = f0 * (f1 / f0) ** k
    s = np.sin(2 * np.pi * phase(f, n))
    if wob:
        s *= 0.75 + 0.25 * np.sin(2 * np.pi * wob * T(n))
    return fade(s, 0.02, 0.06)


def rumble(dur):
    n = ns(dur)
    s = lp(np.cumsum(rng.standard_normal(n)) * 0.02, 160, 2)
    s = hp(s, 30)
    return fade(s / (np.abs(s).max() + 1e-9), 0.3, 0.4)


# ---------------------------------------------------------------- easing helpers (match the HTML)
def eio(x):
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def eo(x):
    return 1 - (1 - x) ** 3


def inv(fn, y):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if fn(mid) < y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ================================================================ MUSIC
BPM = 120
STEP = 60 / BPM / 4                                  # one 16th = 0.125 s
PROG = [  # bass note, pad voicing   (A minor: Am - F - C - G)
    (33, [57, 60, 64, 69]),
    (29, [53, 57, 60, 65]),
    (36, [55, 60, 64, 67]),
    (31, [55, 59, 62, 67]),
]
ARP_ORDER = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 3, 2, 1, 2]
STAB_STEPS = {0, 3, 6, 10, 12}


def section(t):
    if t < 4.5: return "intro"
    if t < 17.0: return "A"
    if t < 31.0: return "B"
    if t < 33.0: return "break"
    if t < 37.0: return "drop"
    if t < 42.5: return "bd"
    if t < 48.5: return "build"
    if t < 52.0: return "fin"
    return "end"


kick_times = []
K, CL, HC, HO, SN = kick(), clap(), hat(), hat(True), snare()

for s in range(int(DUR / STEP)):
    t = s * STEP
    k = s % 16
    bar = s // 16
    root, chord = PROG[bar % 4]
    sec = section(t)

    # pads: one chord per bar, everywhere
    if k == 0 and sec != "end":
        cut = {"intro": 1200, "A": 1500, "B": 1900, "break": 2400, "drop": 2600, "bd": 1700,
               "build": 2000, "fin": 2600}[sec]
        g = {"intro": 0.32, "bd": 0.42, "drop": 0.30}.get(sec, 0.26)
        place(music, t, pad_chord(chord, 2.0, cut), g, rev=0.35)

    drums = sec in ("A", "B", "drop", "build", "fin")
    if sec == "build" and t < 42.5:
        drums = False

    if drums and k % 4 == 0:
        place(music, t, K, 0.95); kick_times.append(t)
    clap_on = (sec in ("B", "drop", "fin")) or (sec == "A" and t >= 11.5) or (sec == "build" and t >= 44.5)
    if clap_on and k in (4, 12):
        place(music, t, CL, 0.5, pan=0.05, rev=0.25)
    if drums and k % 4 == 2:
        if sec == "drop":
            place(music, t, HO, 0.28, pan=0.25)
        else:
            place(music, t, HC, 0.30, pan=0.25)
    if sec in ("B", "drop", "fin") and k % 2 == 1:
        place(music, t, HC, 0.13, pan=-0.3)
    if sec == "bd" and t >= 39.5 and k % 4 == 2:
        place(music, t, HC, 0.16, pan=0.2)

    # bass: 8ths
    if drums and k % 2 == 0:
        cut = {"A": 520, "B": 850, "drop": 1300, "fin": 1100}.get(sec, 0)
        if sec == "build":
            cut = 600 + 700 * (t - 42.5) / 6.0
        note = root + (12 if k == 14 else 0)
        place(music, t, bass_note(note, STEP * 1.8, cut), 0.95)

    # arp: 16ths
    if sec in ("B", "drop", "bd", "build", "fin"):
        notes = [m + 12 for m in chord]
        m = notes[ARP_ORDER[k] % len(notes)]
        cut = 1500 if sec == "bd" else (4500 if sec in ("drop", "fin") else 3200)
        g = 0.10 if sec == "bd" else 0.14
        a = arp_note(m, cut)
        place(music, t, a, g, pan=-0.35 if k % 2 else 0.35, rev=0.3)
        place(music, t + 3 * STEP, a, g * 0.4, pan=0.6 if k % 2 else -0.6)        # ping-pong delay
        place(music, t + 6 * STEP, a, g * 0.18, pan=-0.6 if k % 2 else 0.6)

    # supersaw stabs in the drop and finale
    if sec in ("drop", "fin") and k in STAB_STEPS:
        place(music, t, stab([m + 12 for m in chord[:3]]), 0.22, rev=0.3)

# snare rolls into the drop and into the finale
for a, b in ((32.0, 32.95), (47.5, 48.45)):
    t = a
    while t < b:
        p = (t - a) / (b - a)
        place(music, t, SN, 0.15 + 0.35 * p, rev=0.2)
        t += STEP if p < 0.5 else STEP / 2

# final chord (C major) at 52.0, ringing out
place(music, 52.0, pad_chord([48, 55, 60, 64, 67, 72], 2.2, 3000), 0.42, rev=0.6)
place(music, 52.0, bass_note(36, 2.0, 700), 1.0)
place(music, 52.0, impact(0.7), 0.6)

# sidechain: duck bass, pads and arps under every kick
sc = np.ones(N)
tt = np.arange(N) / SR
for kt in kick_times:
    i = ns(kt); j = min(N, i + ns(0.35))
    seg = tt[i:j] - kt
    sc[i:j] = np.minimum(sc[i:j], 1 - 0.55 * np.exp(-seg * 11))
kick_bus = np.zeros((2, N))
for kt in kick_times:
    place(kick_bus, kt, K, 0.95)
music = (music - kick_bus) * sc + kick_bus

# ================================================================ SOUND EFFECTS
def counter_ticks(a, b, count, f0, f1, gain=0.32, curve=eo):
    """Ticks at the moments the on-screen counter passes each step."""
    for i in range(1, count + 1):
        p = inv(curve, i / count)
        place(sfx, a + p * (b - a), tick(f0 * (f1 / f0) ** (i / count)), gain, pan=rng.uniform(-0.2, 0.2))


def typing(a, dur, gain=0.22):
    t = a
    while t < a + dur:
        place(sfx, t, tick(rng.uniform(2200, 3600)), gain, pan=rng.uniform(-0.3, 0.3))
        t += rng.uniform(0.035, 0.06)


# S1 logo
place(sfx, 0.0, riser(1.2, 200, 6000), 0.35, rev=0.2)
place(sfx, 0.15, whoosh(1.0, 300, 5000, 0.85), 0.35, pan=-0.3)
place(sfx, 1.2, impact(1.0), 0.8, rev=0.4)
place(sfx, 0.6, glide(500, 1800, 1.0, wob=18), 0.06, rev=0.5)
place(sfx, 1.5, bell(mtof(88), 1.6), 0.18, rev=0.6)
place(sfx, 1.55, pop(900), 0.25)
place(sfx, 1.0, whoosh(0.6, 400, 3000), 0.18, pan=0.2)
typing(1.7, 0.55, 0.12)
place(sfx, 3.85, whoosh(0.75, 5000, 300, 0.4), 0.4, pan=0.4, rev=0.2)

# S2 numbers
place(sfx, 4.6, thud(), 0.6)
counter_ticks(4.7, 6.0, 30, 1400, 3200)
place(sfx, 6.0, bell(mtof(84), 0.9), 0.16, rev=0.3)
place(sfx, 6.3, whoosh(0.5, 600, 4000), 0.28, pan=0.6)
counter_ticks(6.4, 7.1, 6, 1800, 2600, 0.4)
place(sfx, 7.1, bell(mtof(86), 0.9), 0.14, rev=0.3)
place(sfx, 7.6, whoosh(0.7, 2000, 400), 0.3, pan=-0.2)
place(sfx, 7.9, impact(0.55), 0.5, rev=0.3)
counter_ticks(8.0, 9.0, 24, 1200, 3600, 0.3)
place(sfx, 9.0, bell(mtof(81), 1.4), 0.22, rev=0.5)
place(sfx, 9.0, bell(mtof(88), 1.4), 0.14, rev=0.5)
for i in range(42):                                    # 167 figures lighting up
    tt_ = 9.0 + 1.2 * i / 42
    place(sfx, tt_, blip(900 * 2 ** (i / 42 * 1.5), 0.05, 70), 0.07, pan=-0.8 + 1.6 * i / 42)
place(sfx, 9.6, whoosh(0.5, 500, 3000), 0.2)
typing(10.2, 0.5)
place(sfx, 10.95, whoosh(0.7, 4000, 300, 0.4), 0.38, pan=-0.4, rev=0.2)

# S3 growth chart
place(sfx, 11.7, whoosh(0.6, 400, 3500), 0.25)
place(sfx, 12.3, glide(260, 1300, 2.0, curve=lambda x: np.vectorize(eio)(x)), 0.10, rev=0.3)
place(sfx, 12.3, pop(500), 0.3)
place(sfx, 12.3 + 2.0 * inv(eio, 0.706), pop(700), 0.32, pan=0.3)
place(sfx, 14.3, bell(mtof(84), 1.6), 0.24, pan=0.5, rev=0.5)
place(sfx, 14.3, pop(950), 0.3, pan=0.5)
place(sfx, 13.6, glide(2000, 3000, 0.8), 0.03, rev=0.6)
place(sfx, 14.6, whoosh(0.5, 800, 5000), 0.25, pan=0.6)
place(sfx, 14.75, blip(1500), 0.12, pan=0.6)
place(sfx, 16.55, whoosh(0.7, 4000, 300, 0.4), 0.38, pan=0.4, rev=0.2)

# S4 AI judging (video tc 3.40-4.60 plays over 18.2-21.8 s)
vt = lambda tc: 18.2 + (tc - 3.4) * 3.0
place(sfx, 17.3, whoosh(0.6, 400, 4000), 0.25, pan=-0.5)
place(sfx, 17.4, whoosh(0.8, 300, 3000), 0.3, pan=0.5)
place(sfx, 18.2, blip(1000, 0.1), 0.18)
place(sfx, 18.28, blip(1500, 0.1), 0.15)
place(sfx, 18.2, rumble(3.7), 0.35)
place(sfx, vt(3.60), blip(880, 0.12, 25), 0.12, pan=0.5)          # signal: amber
place(sfx, vt(4.12), blip(660, 0.14, 22), 0.14, pan=0.5)          # signal: red
place(sfx, vt(4.32) - 0.15, whoosh(0.45, 200, 1200), 0.2)          # car crosses the line
place(sfx, 21.8, glide(500, 2600, 0.8, wob=28), 0.10, rev=0.25)    # scan line
place(sfx, 21.8, whoosh(0.8, 3000, 8000, 0.5), 0.10)
for i, f in enumerate((1400, 1400, 2100)):                         # lock-on
    place(sfx, 22.6 + i * 0.08, blip(f, 0.07), 0.2)
place(sfx, 22.85, blip(1046, 0.16, 18), 0.14)                      # detection alert
place(sfx, 23.05, blip(784, 0.2, 14), 0.14)
place(sfx, 23.2, bell(mtof(81), 0.8, 2.0, 1.5, 6), 0.18, pan=-0.2)  # amber marker
place(sfx, 23.32, bell(mtof(76), 0.8, 2.0, 1.5, 6), 0.18, pan=0.3)  # red marker
place(sfx, 23.5, blip(2400, 0.05), 0.12)
for r in range(4):                                                  # findings fill in
    typing(24.4 + r * 0.5, 0.3, 0.18)
    place(sfx, 24.75 + r * 0.5, blip(1200 + r * 200, 0.06), 0.1)
for st in (18.2, 23.2, 24.4):
    place(sfx, st, tick(1800), 0.25)
# approve
place(sfx, 26.98, tick(1500), 0.4)
for i, m in enumerate((72, 76, 79, 84)):
    place(sfx, 27.0 + i * 0.07, bell(mtof(m), 1.8, 2.0, 1.2, 2.6), 0.2, pan=-0.3 + i * 0.2, rev=0.5)
place(sfx, 27.0, impact(0.5), 0.45, rev=0.3)
place(sfx, 27.0, whoosh(0.9, 2000, 9000, 0.2), 0.15)
place(sfx, 30.35, whoosh(0.75, 4000, 300, 0.4), 0.4, pan=-0.4, rev=0.2)

# S5 6 min -> 1 min
place(sfx, 31.1, thud(), 0.7)
place(sfx, 31.45, whoosh(0.5, 600, 5000), 0.28, pan=0.3)
place(sfx, 31.4, glide(80, 240, 1.0), 0.18)
place(sfx, 31.4, riser(1.55, 150, 8000), 0.45, rev=0.2)
place(sfx, 32.9, impact(1.25), 0.95, rev=0.45)                      # 1분대
place(sfx, 32.9, bell(mtof(84), 2.0), 0.18, rev=0.6)
place(sfx, 32.95, whoosh(0.4, 1000, 6000), 0.2)
place(sfx, 33.4, blip(1800, 0.08), 0.12)
place(sfx, 34.3, whoosh(0.6, 500, 3500), 0.25)
counter_ticks(34.4, 35.4, 24, 1300, 3300, 0.28)
counter_ticks(34.6, 35.6, 20, 1100, 2900, 0.22)
place(sfx, 35.4, bell(mtof(84), 1.0), 0.15, pan=-0.3, rev=0.4)
place(sfx, 35.6, bell(mtof(88), 1.0), 0.15, pan=0.3, rev=0.4)
place(sfx, 35.0, blip(2000, 0.06), 0.12, pan=0.5)
place(sfx, 36.35, whoosh(0.75, 4000, 300, 0.4), 0.4, rev=0.2)

# S6 security (light)
place(sfx, 37.0, whoosh(0.8, 300, 7000, 0.7), 0.35, rev=0.3)
place(sfx, 37.0, glide(400, 1600, 0.7), 0.05, rev=0.6)
place(sfx, 37.5, bell(mtof(79), 1.4), 0.12, rev=0.6)
for i in range(3):
    place(sfx, 37.9 + i * 0.4, pop(520 + i * 160), 0.4, pan=-0.6 + i * 0.6)
    place(sfx, 37.95 + i * 0.4, bell(mtof(76 + i * 3), 0.9), 0.08, pan=-0.6 + i * 0.6, rev=0.5)
place(sfx, 41.55, whoosh(0.7, 6000, 300, 0.4), 0.38, rev=0.2)

# S7 roadmap
place(sfx, 42.3, whoosh(0.6, 400, 3500), 0.25)
place(sfx, 42.5, whoosh(0.8, 200, 2500, 0.7), 0.3, pan=-0.6)
place(sfx, 43.1, blip(700, 0.12), 0.15)
n_eng = ns(4.0); te = T(n_eng)
prog_ = np.vectorize(eio)(np.clip(te / 3.9, 0, 1))
speed = np.gradient(prog_)
speed = speed / speed.max()
eng = saw(55 + 70 * speed + 30 * prog_, n_eng) + 0.5 * saw(110 + 140 * speed, n_eng)
eng = fade(lp(eng, 500 + 1500 * float(speed.mean())) * (0.3 + 0.7 * speed), 0.2, 0.3)
place(sfx, 43.4, np.vstack([eng * np.linspace(1.2, 0.3, n_eng), eng * np.linspace(0.3, 1.2, n_eng)]), 0.16)
for i, x in enumerate((300, 640, 980, 1320, 1660)):
    tt_ = 43.4 + 3.9 * inv(eio, (x - 4 - 160) / 1500)
    place(sfx, tt_, bell(mtof((69, 72, 76, 79, 84)[i]), 1.2), 0.2, pan=-0.7 + i * 0.35, rev=0.45)
    place(sfx, tt_, pop(800 + i * 100), 0.2, pan=-0.7 + i * 0.35)
place(sfx, 46.45, riser(2.0, 150, 9000), 0.45, rev=0.2)
place(sfx, 47.75, whoosh(0.7, 4000, 300, 0.4), 0.35, rev=0.2)

# S8 ending
place(sfx, 48.5, whoosh(0.85, 300, 6000, 0.85), 0.35)
place(sfx, 49.3, impact(1.1), 0.85, rev=0.45)
place(sfx, 48.8, whoosh(0.6, 500, 4000), 0.22, pan=-0.3)
place(sfx, 49.2, whoosh(0.6, 500, 4000), 0.22, pan=0.3)
for i, m in enumerate((79, 84, 88, 91)):
    place(sfx, 49.8 + i * 0.06, bell(mtof(m), 2.2, 2.0, 1.2, 2.0), 0.16, pan=-0.3 + i * 0.2, rev=0.6)
place(sfx, 50.4, glide(1500, 3000, 1.2), 0.03, rev=0.7)

# ================================================================ MIX
# duck the music briefly under the big hits
duck = np.ones(N)
for ti, depth in ((1.2, .35), (7.9, .25), (27.0, .3), (32.9, .4), (49.3, .4)):
    i = ns(ti); seg = tt[i:] - ti
    duck[i:] = np.minimum(duck[i:], 1 - depth * np.exp(-seg * 2.5))
music *= duck

# reverb: stereo noise impulse response, 2.2 s
ir_n = ns(2.2); ti_ = T(ir_n)
irs = []
for c in range(2):
    ir = lp(rng.standard_normal(ir_n), 6500) * np.exp(-ti_ * 3.0)
    ir[: ns(0.012)] = 0
    irs.append(ir / np.sqrt(np.sum(ir ** 2)))
wet = np.vstack([fftconvolve(send[c], irs[c])[:N] for c in range(2)])

mix = music * 0.62 + sfx * 1.6 + wet * 0.6
mix = np.vstack([hp(mix[0], 28), hp(mix[1], 28)])

# master fade out and trim
end = ns(DUR)
mix = mix[:, :end]
fo = ns(1.6)
mix[:, -fo:] *= np.linspace(1, 0, fo) ** 1.5
mix[:, : ns(0.01)] *= np.linspace(0, 1, ns(0.01))

# gentle glue + soft clip
mix = mix / (np.percentile(np.abs(mix), 99.9) + 1e-9) * 0.7
mix = np.tanh(mix * 1.15) / np.tanh(1.15)
mix = mix / np.abs(mix).max() * 0.95

out = os.path.join(HERE, "fastpass-motion-audio.wav")
wavfile.write(out, SR, (mix.T * 32767).astype(np.int16))
print("wrote", out, f"{mix.shape[1] / SR:.2f}s")

"""Small synthesis kit shared by the Shorts soundtracks (same instruments as motion/sound.py).
Everything is generated from oscillators and noise, so nothing needs licensing."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(11)


# ---------------------------------------------------------------- helpers
def T(n): return np.arange(n) / SR
def ns(sec): return int(sec * SR)
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)


def _sos(kind, fc, order=2):
    nyq = SR / 2 * 0.98
    fc = [min(max(20, f), nyq) for f in fc] if isinstance(fc, (list, tuple)) else min(max(20, fc), nyq)
    return butter(order, fc, kind, fs=SR, output="sos")


def lp(x, fc, o=2): return sosfilt(_sos("low", fc, o), x)
def hp(x, fc, o=2): return sosfilt(_sos("high", fc, o), x)
def bp(x, lo, hi, o=2): return sosfilt(_sos("band", [lo, hi], o), x)


def sweep_bp(x, f0, f1, width=0.7, block=256):
    out = np.zeros_like(x); nb = max(1, len(x) // block); zi = None
    for i in range(nb + 1):
        a, b = i * block, min(len(x), (i + 1) * block)
        if a >= b: break
        fc = f0 * (f1 / f0) ** (i / nb)
        s = _sos("band", [fc * (1 - width / 2), fc * (1 + width / 2)], 2)
        if zi is None: zi = np.zeros((s.shape[0], 2))
        out[a:b], zi = sosfilt(s, x[a:b], zi=zi)
    return out


def phase(freq, n): return np.cumsum(np.broadcast_to(np.asarray(freq, dtype=float), (n,))) / SR
def saw(freq, n, ph0=0.0): return 2 * ((phase(freq, n) + ph0) % 1.0) - 1
def square(freq, n, duty=0.5): return np.where((phase(freq, n) % 1.0) < duty, 1.0, -1.0)
def sine(freq, n): return np.sin(2 * np.pi * phase(freq, n))


def fade(x, a=0.003, r=0.02):
    n = len(x); env = np.ones(n); na, nr = min(n, ns(a)), min(n, ns(r))
    if na: env[:na] = np.linspace(0, 1, na)
    if nr: env[-nr:] *= np.linspace(1, 0, nr)
    return x * env


def panned(x, pan):
    a = (pan + 1) * np.pi / 4
    return np.vstack([x * np.cos(a), x * np.sin(a)]) * np.sqrt(2)


# ---------------------------------------------------------------- instruments
def kick(punch=1.0):
    n = ns(0.5); t = T(n)
    f = 44 + 130 * punch * np.exp(-t * 30)
    body = np.sin(2 * np.pi * phase(f, n)) * np.exp(-t * 6.0)
    click = hp(rng.standard_normal(n), 2500) * np.exp(-t * 400) * 0.5
    return np.tanh(1.8 * (body + click))


def clap():
    n = ns(0.4); t = T(n); noise = bp(rng.standard_normal(n), 900, 4200); env = np.zeros(n)
    for d in (0, 0.011, 0.023): env += np.where(t >= d, np.exp(-(t - d) * 190), 0)
    env += np.where(t >= 0.03, 0.55 * np.exp(-(t - 0.03) * 13), 0)
    return (noise * env + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40) * 0.3) * 0.9


def hat(open_=False):
    n = ns(0.32 if open_ else 0.07); t = T(n)
    return hp(rng.standard_normal(n), 7500, 2) * np.exp(-t * (11 if open_ else 75))


def snare():
    n = ns(0.25); t = T(n)
    return np.sin(2 * np.pi * 200 * t) * np.exp(-t * 30) * 0.5 + bp(rng.standard_normal(n), 1500, 7000) * np.exp(-t * 22) * 0.8


def bass_note(m, dur, cutoff, drive=1.0):
    n = ns(dur + 0.04); t = T(n); f = mtof(m)
    s = saw(f, n) + 0.6 * saw(f * 1.006, n, 0.3) + 0.8 * np.sin(2 * np.pi * f * t)
    env = np.minimum(1, t / 0.004) * (0.55 + 0.45 * np.exp(-t * 9))
    return fade(np.tanh(lp(s, cutoff, 2) * env * drive), 0.002, 0.03) * 0.5


def supersaw(m, n, detunes=(-16, -8, 0, 8, 16)):
    L = np.zeros(n); R = np.zeros(n)
    for k, c in enumerate(detunes):
        v = saw(mtof(m) * 2 ** (c / 1200), n, rng.random())
        if k % 2: L += v
        else: R += v
        if c == 0: L += v * 0.5; R += v * 0.5
    return np.vstack([L, R]) / len(detunes)


def pad_chord(notes, dur, cutoff=1900, attack=0.35):
    n = ns(dur + 0.6); t = T(n)
    s = sum(supersaw(m, n) for m in notes)
    env = np.minimum(1, t / attack) * np.where(t > dur, np.exp(-(t - dur) * 6), 1)
    return np.vstack([lp(s[0], cutoff), lp(s[1], cutoff)]) * env / len(notes)


def stab(notes, cutoff=4200):
    n = ns(0.35); t = T(n); s = sum(supersaw(m, n) for m in notes) / len(notes)
    env = np.exp(-t * 8) * np.minimum(1, t / 0.003)
    return np.vstack([lp(s[0], cutoff), lp(s[1], cutoff)]) * env


def arp_note(m, cutoff=3800):
    n = ns(0.28); t = T(n)
    s = square(mtof(m), n, 0.3) * 0.7 + saw(mtof(m) * 1.003, n) * 0.3
    return lp(s, cutoff, 2) * np.exp(-t * 13) * np.minimum(1, t / 0.002)


def bell(f, dur=1.4, ratio=3.5, index=2.4, decay=3.2):
    n = ns(dur); t = T(n)
    return np.sin(2 * np.pi * f * t + index * np.exp(-t * 5) * np.sin(2 * np.pi * f * ratio * t)) * np.exp(-t * decay) * np.minimum(1, t / 0.002)


def blip(f, dur=0.08, decay=45):
    n = ns(dur); t = T(n)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * decay) * np.minimum(1, t / 0.0015)


def tick(f=3200):
    n = ns(0.018); t = T(n)
    return (np.sin(2 * np.pi * f * t) * 0.6 + hp(rng.standard_normal(n), 4000) * 0.4) * np.exp(-t * 380)


def shutter():
    """Camera-shutter style click for frame steps."""
    n = ns(0.09); t = T(n)
    a = hp(rng.standard_normal(n), 1800) * np.exp(-t * 160)
    b = np.where(t > 0.035, hp(rng.standard_normal(n), 2500) * np.exp(-(t - 0.035) * 220), 0)
    return (a + 0.7 * b) * 0.9


def whoosh(dur=0.7, f0=250, f1=4500, peak=0.6):
    n = ns(dur); t = T(n) / dur
    env = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.5)
    return sweep_bp(rng.standard_normal(n), f0, f1, 0.9) * env * 1.6


def riser(dur, f0=180, f1=7000):
    n = ns(dur); t = T(n) / dur
    return (sweep_bp(rng.standard_normal(n), f0, f1, 0.8) * 1.2 + lp(saw(90 * (8 ** t), n) * 0.25, 3000)) * t ** 2.2


def impact(size=1.0):
    n = ns(2.6); t = T(n)
    out = np.sin(2 * np.pi * phase(36 + 40 * np.exp(-t * 9), n)) * np.exp(-t * 2.0) * 1.1
    out += lp(rng.standard_normal(n), 7000) * np.exp(-t * 3.4) * 0.35
    k = kick(); out[: len(k)] += k * 0.9
    return np.tanh(out * 1.3 * size)


def thud():
    n = ns(0.5); t = T(n)
    return np.sin(2 * np.pi * phase(55 + 80 * np.exp(-t * 25), n)) * np.exp(-t * 9) * 1.2


def pop(f=600):
    n = ns(0.16); t = T(n)
    return np.sin(2 * np.pi * phase(f * (1 + 0.8 * np.exp(-t * 60)), n)) * np.exp(-t * 28) + bp(rng.standard_normal(n), 1500, 5000) * np.exp(-t * 120) * 0.3


def glide(f0, f1, dur, wob=0.0, curve=None):
    n = ns(dur); t = T(n) / dur; k = t if curve is None else curve(t)
    s = np.sin(2 * np.pi * phase(f0 * (f1 / f0) ** k, n))
    if wob: s *= 0.75 + 0.25 * np.sin(2 * np.pi * wob * T(n))
    return fade(s, 0.02, 0.06)


def heartbeat():
    n = ns(0.6); t = T(n)
    def beat(d, f, g):
        tt = np.clip(t - d, 0, None)
        return np.where(t >= d, np.sin(2 * np.pi * phase(f + 40 * np.exp(-tt * 30), n)) * np.exp(-tt * 14) * g, 0)
    return lp(beat(0, 52, 1.0) + beat(0.17, 46, 0.7), 300)


def tape_stop(f0=220, dur=0.45):
    n = ns(dur); t = T(n) / dur
    f = f0 * (1 - t) ** 2 + 20
    s = saw(f, n) + 0.5 * saw(f * 0.5, n)
    return fade(lp(s, 900) * (1 - t) ** 0.5, 0.005, 0.05)


def drone(m, dur, cutoff=260):
    n = ns(dur); t = T(n)
    s = saw(mtof(m), n) + saw(mtof(m) * 1.004, n, 0.5) + 0.6 * np.sin(2 * np.pi * mtof(m - 12) * t)
    s = lp(s, cutoff, 2) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.25 * t))
    return fade(s, 1.2, 1.0)


def glitch(dur=0.25, rate=24):
    n = ns(dur); t = T(n)
    gate = (np.sin(2 * np.pi * rate * t) > 0).astype(float)
    s = bp(rng.standard_normal(n), 300, 6000) * 0.8 + square(110 * (1 + 3 * t / dur), n) * 0.3
    return s * gate * np.linspace(1, 0.4, n)


# ---------------------------------------------------------------- easing (matches the HTML)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def inv(fn, y):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid) < y else (lo, mid)
    return (lo + hi) / 2


# ---------------------------------------------------------------- mixer
class Mix:
    def __init__(self, dur):
        self.dur = dur
        self.N = int((dur + 3) * SR)
        self.music = np.zeros((2, self.N)); self.kicks = np.zeros((2, self.N))
        self.sfx = np.zeros((2, self.N)); self.send = np.zeros((2, self.N))
        self.kick_times = []

    def _place(self, bus, t0, sig, gain, pan, rev):
        if sig.ndim == 1: sig = panned(sig, pan)
        i = ns(t0)
        if i >= self.N or t0 < 0: return
        j = min(self.N, i + sig.shape[1])
        bus[:, i:j] += sig[:, : j - i] * gain
        if rev: self.send[:, i:j] += sig[:, : j - i] * gain * rev

    def m(self, t0, sig, gain=1.0, pan=0.0, rev=0.0): self._place(self.music, t0, sig, gain, pan, rev)
    def s(self, t0, sig, gain=1.0, pan=0.0, rev=0.0): self._place(self.sfx, t0, sig, gain, pan, rev)

    def kick(self, t0, sig, gain=0.95):
        self._place(self.kicks, t0, sig, gain, 0, 0); self.kick_times.append(t0)

    def render(self, path, music_gain=0.62, sfx_gain=1.6, wet_gain=0.6, ducks=(), sc_depth=0.55):
        tt = np.arange(self.N) / SR
        sc = np.ones(self.N)
        for kt in self.kick_times:
            i = ns(kt); j = min(self.N, i + ns(0.35))
            sc[i:j] = np.minimum(sc[i:j], 1 - sc_depth * np.exp(-(tt[i:j] - kt) * 11))
        music = self.music * sc + self.kicks
        duck = np.ones(self.N)
        for ti, depth in ducks:
            i = ns(ti); duck[i:] = np.minimum(duck[i:], 1 - depth * np.exp(-(tt[i:] - ti) * 2.5))
        music *= duck
        ir_n = ns(2.2); ti_ = T(ir_n); irs = []
        for _ in range(2):
            ir = lp(rng.standard_normal(ir_n), 6500) * np.exp(-ti_ * 3.0); ir[: ns(0.012)] = 0
            irs.append(ir / np.sqrt(np.sum(ir ** 2)))
        wet = np.vstack([fftconvolve(self.send[c], irs[c])[: self.N] for c in range(2)])
        mix = music * music_gain + self.sfx * sfx_gain + wet * wet_gain
        mix = np.vstack([hp(mix[0], 28), hp(mix[1], 28)])[:, : ns(self.dur)]
        fo = ns(1.0); mix[:, -fo:] *= np.linspace(1, 0, fo) ** 1.5
        mix[:, : ns(0.01)] *= np.linspace(0, 1, ns(0.01))
        mix = mix / (np.percentile(np.abs(mix), 99.9) + 1e-9) * 0.7
        mix = np.tanh(mix * 1.15) / np.tanh(1.15)
        mix = mix / np.abs(mix).max() * 0.95
        wavfile.write(path, SR, (mix.T * 32767).astype(np.int16))
        return path

"""쇼츠 배경음악 + 효과음 합성 (저작권 걱정 없는 자체 생성 음원).

사용법: python3 music.py cues.json audio.wav
cues.json 은 render.js 가 shorts.html 에서 뽑아 낸 등장 시각 목록이다.
"""
import json
import sys
import wave

import numpy as np

SR = 44100
meta = json.load(open(sys.argv[1]))
DUR = meta["dur"]
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)
rng = np.random.default_rng(7)


def add(sig, t, pan=0.0, gain=1.0):
    i = int(t * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    s = sig[: j - i] * gain
    L[i:j] += s * (1 - pan) * 0.707
    R[i:j] += s * (1 + pan) * 0.707


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


def pluck(f, d=0.45):
    t = np.arange(int(SR * d)) / SR
    env = np.exp(-t * 9) * (1 - np.exp(-t * 400))
    return env * (
        np.sin(2 * np.pi * f * t)
        + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6)
        + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 12)
    )


def bass(f, d=0.5):
    t = np.arange(int(SR * d)) / SR
    env = np.exp(-t * 4) * (1 - np.exp(-t * 200))
    return env * np.tanh(1.4 * np.sin(2 * np.pi * f * t))


def kick():
    t = np.arange(int(SR * 0.25)) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)


def hat():
    t = np.arange(int(SR * 0.05)) / SR
    n = np.diff(rng.standard_normal(len(t)), prepend=0)
    return n * np.exp(-t * 90) * 0.5


def clap():
    t = np.arange(int(SR * 0.15)) / SR
    return rng.standard_normal(len(t)) * np.exp(-t * 30) * 0.4


def pop(f=880):
    t = np.arange(int(SR * 0.12)) / SR
    ff = f * (1 + 0.8 * np.exp(-t * 40))
    return np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t * 30)


def tick():
    t = np.arange(int(SR * 0.06)) / SR
    return np.sin(2 * np.pi * 1400 * t) * np.exp(-t * 70)


def whoosh(d=0.4):
    n = int(SR * d)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    y = 0.0
    for i in range(n):
        a = 0.02 + 0.25 * (i / n)
        y += a * (x[i] - y)
        out[i] = y
    return out * np.sin(np.pi * np.arange(n) / n) ** 2 * 0.9


# 112 BPM, C - Am - F - G 아르페지오
BPM = 112
b = 60 / BPM
chords = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]]
roots = [36, 33, 29, 31]
pattern = [0, 1, 2, 3, 2, 1, 2, 3]
end = DUR - 1.2
bar, t0 = 0, 0.0
while t0 < end:
    c = chords[bar % 4]
    for k in range(8):
        t = t0 + k * b / 2
        if t >= end:
            break
        note = c[pattern[k]] + (12 if k in (3, 7) else 0)
        add(pluck(midi(note)), t, pan=(-0.3 if k % 2 else 0.3), gain=0.16)
        if t >= 0.9 and k % 2 == 1:
            add(hat(), t, pan=0.2, gain=0.35)
    if t0 >= 0.9:
        for k in range(4):
            add(kick(), t0 + k * b, gain=0.42)
            if k in (1, 3):
                add(clap(), t0 + k * b, gain=0.22)
        add(bass(midi(roots[bar % 4] + 12), b * 1.6), t0, gain=0.22)
        add(bass(midi(roots[bar % 4] + 12), b * 1.6), t0 + 2 * b, gain=0.18)
    bar += 1
    t0 += 4 * b

for n in chords[0]:
    add(pluck(midi(n), 2.0), end, gain=0.12)
add(bass(midi(36), 2.0), end, gain=0.2)

# 효과음: 튀어나오는 요소엔 '뽁', 카드엔 '틱', 장면 전환엔 '휙'
for c in meta["cues"]:
    if c["a"] == "pop":
        add(pop(760 + rng.integers(0, 240)), c["t"], gain=0.22)
    elif c["a"] == "left":
        add(tick(), c["t"], gain=0.14)
for s in meta["scenes"][1:]:
    add(whoosh(), s - 0.05, gain=0.35)

mix = np.stack([L, R], 1)
fade = int(SR * 0.6)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= np.max(np.abs(mix)) / 0.89

w = wave.open(sys.argv[2], "wb")
w.setnchannels(2)
w.setsampwidth(2)
w.setframerate(SR)
w.writeframes((mix * 32767).astype("<i2").tobytes())
w.close()
print("audio ok", DUR, "s")

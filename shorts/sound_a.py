"""Soundtrack for short-a.html ('숫자 펀치'): 128 BPM, every cut on the beat grid."""
import os
from audiokit import *

DUR = 25.5
B = 60 / 128                      # one beat = 0.46875 s; scene cuts sit on this grid
STEP = B / 4
mx = Mix(DUR)
PROG = [(33, [57, 60, 64, 69]), (29, [53, 57, 60, 65]), (36, [55, 60, 64, 67]), (31, [55, 59, 62, 67])]
ARP = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 3, 2, 1, 2]
K, CL, HC, HO, SN = kick(1.15), clap(), hat(), hat(True), snare()


def sec(t):
    if t < 6 * B: return "hook"
    if t < 24 * B: return "groove"
    if t < 28 * B: return "break"
    if t < 46 * B: return "drop"
    if t < 50 * B: return "outro"
    return "end"


for s in range(int(DUR / STEP)):
    t = s * STEP; k = s % 16; bar = s // 16
    root, chord = PROG[bar % 4]; sc = sec(t)
    if k == 0 and sc != "end":
        cut = {"hook": 900, "groove": 1500, "break": 2600, "drop": 2600, "outro": 2400}[sc]
        mx.m(t, pad_chord(chord, 4 * B, cut), {"hook": 0.34, "break": 0.4}.get(sc, 0.24), rev=0.35)
    drums = sc in ("groove", "drop", "outro")
    if drums and k % 4 == 0: mx.kick(t, K)
    if sc in ("groove", "drop", "outro") and k in (4, 12): mx.m(t, CL, 0.55, 0.05, rev=0.25)
    if drums and k % 4 == 2: mx.m(t, HO if sc == "drop" else HC, 0.3, 0.25)
    if sc == "drop" and k % 2 == 1: mx.m(t, HC, 0.14, -0.3)
    if drums and k % 2 == 0:
        cut = {"groove": 650, "drop": 1400, "outro": 1100}[sc]
        mx.m(t, bass_note(root + (12 if k in (6, 14) else 0), STEP * 1.8, cut, 1.6), 1.0)
    if (sc == "groove" and t >= 12 * B) or sc == "drop":
        notes = [m + 12 for m in chord]; a = arp_note(notes[ARP[k] % 4], 4200 if sc == "drop" else 3000)
        g = 0.14 if sc == "drop" else 0.1
        mx.m(t, a, g, -0.35 if k % 2 else 0.35, rev=0.3); mx.m(t + 3 * STEP, a, g * 0.4, 0.6 if k % 2 else -0.6)
    if sc == "drop" and k in (0, 3, 6, 10, 12): mx.m(t, stab([m + 12 for m in chord[:3]]), 0.24, rev=0.3)

# snare roll into the drop
t = 26 * B
while t < 28 * B - 0.01:
    p = (t - 26 * B) / (2 * B); mx.m(t, SN, 0.15 + 0.4 * p, rev=0.2); t += STEP if p < 0.5 else STEP / 2
mx.m(50 * B, pad_chord([48, 55, 60, 64, 67, 72], 2.2, 3000), 0.45, rev=0.6)
mx.m(50 * B, bass_note(36, 1.8, 700), 1.0)


def slam(t, size=0.6):
    mx.s(t, impact(size), 0.55, rev=0.25); mx.s(t, thud(), 0.5); mx.s(t - 0.12, whoosh(0.16, 800, 6000, 0.9), 0.25)


def ticks(a, b, n, f0, f1, g=0.3, curve=eo):
    for i in range(1, n + 1):
        mx.s(a + inv(curve, i / n) * (b - a), tick(f0 * (f1 / f0) ** (i / n)), g, rng.uniform(-0.2, 0.2))


def typing(a, dur, g=0.2):
    t = a
    while t < a + dur: mx.s(t, tick(rng.uniform(2200, 3600)), g, rng.uniform(-0.3, 0.3)); t += rng.uniform(0.035, 0.06)


# A1 hook
slam(0.05, 0.6); slam(0.94, 0.7); slam(1.88, 0.85)
mx.s(0.0, glide(80, 160, 2.8), 0.12)
mx.s(1.95, riser(0.87, 200, 8000), 0.45)
# A2
for tt in (2.75,): mx.s(tt, whoosh(0.4, 400, 5000), 0.3)
slam(2.82, 0.6)
for i in range(27): mx.s(2.9 + 1.7 * i / 27, blip(700 + i * 25, 0.04, 80), 0.05, -0.8 + 1.6 * (i % 6) / 5)
slam(3.3, 0.8); ticks(3.3, 4.6, 30, 1400, 3400); mx.s(4.6, bell(mtof(84), 0.9), 0.18, rev=0.4)
# A3
mx.s(5.55, whoosh(0.4, 4000, 300, 0.4), 0.35); slam(5.65, 0.6)
for i in range(13): mx.s(5.8 + i * 0.1, tick(1500 if i % 2 else 2000), 0.35)
mx.s(7.0, bell(mtof(81), 1.0), 0.18, rev=0.4)
for i in range(4): mx.s(6.6 + i * 0.3, pop(500 + i * 120), 0.45, -0.5 + i * 0.33)
# A4
mx.s(8.35, whoosh(0.4, 400, 5000), 0.3); slam(8.44, 1.0)
ticks(8.5, 9.3, 24, 1200, 3600); mx.s(9.3, bell(mtof(84), 1.3), 0.2, rev=0.5); mx.s(9.3, bell(mtof(88), 1.3), 0.14, rev=0.5)
for i in range(40): mx.s(9.4 + 1.2 * i / 40, blip(900 * 2 ** (i / 40 * 1.5), 0.05, 70), 0.07, -0.8 + 1.6 * i / 40)
typing(9.2, 0.35, 0.12)
# A5 break
mx.s(11.2, whoosh(0.4, 4000, 300, 0.4), 0.35); slam(11.27, 1.0)
mx.s(11.3, riser(0.89, 150, 9000), 0.55, rev=0.2)
mx.s(11.95, glitch(0.24, 28), 0.35)
mx.s(12.19, impact(1.3), 0.9, rev=0.5); mx.s(12.19, bell(mtof(88), 2.0), 0.2, rev=0.6); mx.s(12.25, bell(mtof(93), 1.8), 0.12, rev=0.6)
# A6
mx.s(13.05, whoosh(0.4, 400, 5000), 0.3); slam(13.13, 0.8)
mx.s(13.3, glide(60, 90, 1.4), 0.25)
mx.s(14.7, glide(500, 2600, 0.4, wob=28), 0.12, rev=0.2); mx.s(14.7, whoosh(0.4, 3000, 8000, 0.5), 0.12)
for i, f in enumerate((1400, 1400, 2100)): mx.s(15.1 + i * 0.08, blip(f, 0.07), 0.22)
mx.s(15.4, blip(1046, 0.16, 18), 0.14)
slam(15.94, 0.7)
mx.s(16.38, tick(1500), 0.45)
for i, m in enumerate((72, 76, 79, 84)): mx.s(16.4 + i * 0.07, bell(mtof(m), 1.8, 2.0, 1.2, 2.6), 0.22, -0.3 + i * 0.2, rev=0.5)
mx.s(16.4, impact(0.6), 0.5, rev=0.3); mx.s(16.4, whoosh(0.8, 2000, 9000, 0.2), 0.15)
typing(16.55, 0.25, 0.14)
# A7
mx.s(17.75, whoosh(0.4, 4000, 300, 0.4), 0.35); slam(17.81, 0.8)
mx.s(18.0, glide(80, 220, 0.6), 0.18)
mx.s(18.28, whoosh(0.3, 600, 5000), 0.3, 0.4)
slam(18.75, 1.2); mx.s(18.75, bell(mtof(84), 1.8), 0.18, rev=0.5)
ticks(19.7, 20.4, 22, 1300, 3300, 0.28); mx.s(20.4, bell(mtof(84), 0.9), 0.15, -0.3, rev=0.4)
ticks(20.2, 20.9, 20, 1100, 2900, 0.24); mx.s(20.9, bell(mtof(88), 0.9), 0.15, 0.3, rev=0.4)
mx.s(20.4, blip(2000, 0.06), 0.14, 0.5)
# A8 CTA
mx.s(21.5, whoosh(0.5, 300, 6000, 0.85), 0.35)
mx.s(21.6, impact(1.2), 0.85, rev=0.5); slam(21.95, 0.6)
for i, m in enumerate((79, 84, 88, 91)): mx.s(22.4 + i * 0.06, bell(mtof(m), 2.2, 2.0, 1.2, 2.0), 0.16, -0.3 + i * 0.2, rev=0.6)
mx.s(22.8, pop(900), 0.4)

out = mx.render(os.path.join(os.path.dirname(os.path.abspath(__file__)), "short-a-audio.wav"),
                music_gain=0.6, sfx_gain=1.6, ducks=((0.05, .3), (8.44, .3), (12.19, .4), (18.75, .35), (21.6, .4)))
print("wrote", out)

"""Soundtrack for short-b.html ('0.2초 판독'): suspense first (clock, heartbeat, frame clicks),
then a 100 BPM beat from the verdict and a drop on the closing line."""
import os
from audiokit import *

DUR = 31.0
mx = Mix(DUR)

# ---------------- suspense (0 – 14.2): drone, dark pad, clock
mx.m(0.0, drone(33, 14.6, 240), 0.9)
for i, ch in enumerate(([45, 48, 52], [45, 48, 53], [45, 48, 52])):
    mx.m(i * 4.8, pad_chord(ch, 4.6, 700, 1.2), 0.45, rev=0.5)
for i in range(7):                                       # tick-tock until slow motion
    mx.s(0.2 + i * 0.5, tick(1900 if i % 2 == 0 else 1400), 0.32)
mx.s(2.53, blip(880, 0.14, 22), 0.16, 0.5)              # signal turns amber
# slow motion
mx.s(3.35, whoosh(0.5, 4000, 250, 0.85), 0.4, rev=0.4)
mx.s(3.5, impact(0.5), 0.45, rev=0.4)
for i in range(5): mx.s(3.6 + i * 0.85, heartbeat(), 1.0)
mx.s(5.58, stab([57, 58, 64], 2500), 0.6, rev=0.5)      # red: dissonant hit
mx.s(5.58, impact(0.55), 0.5); mx.s(5.58, blip(660, 0.2, 16), 0.18, 0.5)
mx.s(6.7, whoosh(0.5, 200, 1200), 0.3)                  # car crosses the line
# freeze
mx.s(7.4, tape_stop(220, 0.45), 0.6); mx.s(7.4, glitch(0.2, 30), 0.3)
mx.s(7.5, bell(mtof(76), 2.2, 2.0, 1.0, 1.4), 0.22, rev=0.7)
# rewind
mx.s(8.0, glide(2400, 300, 0.4, wob=40), 0.16); mx.s(8.0, glitch(0.4, 18), 0.22)
# frame by frame
for i in range(9):
    t = 8.4 + i * 0.45
    mx.s(t, shutter(), 0.55, rng.uniform(-0.2, 0.2))
    mx.m(t, bass_note(33, 0.3, 300), 0.7)
    mx.s(t, blip(1200 + i * 90, 0.05, 60), 0.08)
mx.s(9.75, bell(mtof(81), 1.0, 2.0, 1.5, 5), 0.22, -0.3, rev=0.4)   # amber marker
mx.s(12.0, bell(mtof(76), 1.0, 2.0, 1.5, 5), 0.24, 0.3, rev=0.4)    # red marker
mx.s(12.05, riser(0.55, 300, 9000), 0.45)
mx.s(12.6, impact(1.2), 0.9, rev=0.5)                                # Δ 0.20초
mx.s(12.6, bell(mtof(88), 2.0), 0.2, rev=0.6); mx.s(12.66, bell(mtof(93), 1.8), 0.12, rev=0.6)

# ---------------- verdict and beat (14.2 – 27)
BEAT = 0.6
K, CL, HC, SN = kick(1.1), clap(), hat(), snare()
mx.s(14.2, impact(1.0), 0.8, rev=0.4); mx.s(14.2, thud(), 0.8); mx.s(14.2, clap(), 0.5, rev=0.4)   # stamp
PROG1 = [(33, [57, 60, 64]), (29, [57, 60, 65]), (36, [55, 60, 64]), (31, [55, 59, 62])]
PROG2 = [(29, [53, 57, 60, 65]), (31, [55, 59, 62, 67]), (33, [57, 60, 64, 69]), (36, [55, 60, 64, 67])]
t = 14.2; k = 0
while t < 29.0:
    bar = k // 4; drop = t >= 23.2
    root, ch = (PROG2 if drop else PROG1)[bar % 4]
    if k % 4 == 0: mx.m(t, pad_chord(ch, 4 * BEAT, 2600 if drop else 1500), 0.3 if drop else 0.24, rev=0.35)
    if t < 27.0 or k % 2 == 0: mx.kick(t, K)
    if (k % 4 == 2) or (drop and k % 2 == 1): mx.m(t, CL, 0.5, rev=0.25)
    mx.m(t + BEAT / 2, HC, 0.28, 0.25)
    if drop: mx.m(t + BEAT / 4, HC, 0.12, -0.3); mx.m(t + 3 * BEAT / 4, HC, 0.12, -0.3)
    mx.m(t, bass_note(root, BEAT * 0.45, 1200 if drop else 650, 1.5), 1.0)
    mx.m(t + BEAT / 2, bass_note(root + 12 if drop else root, BEAT * 0.4, 1200 if drop else 650, 1.5), 0.8)
    if drop:
        mx.m(t, stab([m + 12 for m in ch[:3]]), 0.22, rev=0.3)
        for j in range(4):
            a = arp_note(ch[(k * 4 + j) % len(ch)] + 12, 4500)
            mx.m(t + j * BEAT / 4, a, 0.12, -0.35 if j % 2 else 0.35, rev=0.3)
    t += BEAT; k += 1
# rows typing in
for r in range(4):
    a = 15.0 + r * 0.55; tt = a
    while tt < a + 0.3: mx.s(tt, tick(rng.uniform(2200, 3600)), 0.2, rng.uniform(-0.3, 0.3)); tt += rng.uniform(0.035, 0.06)
    mx.s(a + 0.32, blip(1200 + r * 200, 0.06), 0.1)
mx.s(14.6, whoosh(0.5, 400, 4000), 0.25)
mx.s(19.0, whoosh(0.5, 4000, 300, 0.4), 0.3); mx.s(19.2, whoosh(0.5, 400, 4000), 0.25)
mx.s(20.38, tick(1500), 0.45)
for i, m in enumerate((72, 76, 79, 84)): mx.s(20.4 + i * 0.07, bell(mtof(m), 1.8, 2.0, 1.2, 2.6), 0.22, -0.3 + i * 0.2, rev=0.5)
mx.s(20.4, impact(0.6), 0.5, rev=0.3)
# drop on the closing line
mx.s(22.0, riser(1.2, 150, 9000), 0.5, rev=0.2)
t = 22.6
while t < 23.18:
    p = (t - 22.6) / 0.58; mx.m(t, SN, 0.15 + 0.4 * p, rev=0.2); t += 0.15 if p < 0.5 else 0.075
mx.s(23.2, impact(1.25), 0.95, rev=0.5)
mx.s(23.75, impact(0.6), 0.5); mx.s(23.75, thud(), 0.5)
mx.s(24.5, bell(mtof(84), 1.4), 0.14, rev=0.5)
# CTA
mx.s(26.9, whoosh(0.5, 300, 6000, 0.85), 0.35)
mx.s(27.05, impact(1.1), 0.85, rev=0.5)
for i, m in enumerate((79, 84, 88, 91)): mx.s(27.4 + i * 0.06, bell(mtof(m), 2.2, 2.0, 1.2, 2.0), 0.16, -0.3 + i * 0.2, rev=0.6)
mx.s(28.1, pop(900), 0.4)
mx.m(29.0, pad_chord([48, 55, 60, 64, 67, 72], 2.0, 3000), 0.45, rev=0.6)
mx.m(29.0, bass_note(36, 1.8, 700), 1.0)

out = mx.render(os.path.join(os.path.dirname(os.path.abspath(__file__)), "short-b-audio.wav"),
                music_gain=0.62, sfx_gain=1.55, ducks=((7.4, .6), (12.6, .4), (14.2, .35), (23.2, .4), (27.05, .4)))
print("wrote", out)

"""Part 2: everything you hear, synthesised and timed by film2.py -> 48 kHz stereo WAV. No music.   sound2.py OUT.wav

Finger taps, the narrator's breath, creaking bed, hands on mattress, floor, wall and ceiling, dust, AC hum, one low drone.
The whispered lines (film2.SAY) come from voice/, made by voice.py. Digital silence in film2.SILENT."""
import os, sys, wave
from types import SimpleNamespace
import numpy as np
from scipy.signal import resample_poly
import film2 as film
import sound as s1
from sound import SR, env, filt, loop_noise, modes, verb

OFF = -film.START                                                           # the film opens before time 0
N = s1.N = int((film.LEN + OFF) * SR)
T = s1.T = np.arange(N) / SR - OFF
R = s1.R = np.random.default_rng(22)
CAM = film.CAM


def add(mix, t, y, gain=1.0, pan=0.0):
    s1.add(mix, t + OFF, y, gain, pan)


def at(t):
    return int((t + OFF) * SR)


def pat(size=1.0, cloth=1.0, nail=0.0):
    """A fingertip or hand on fabric: a soft low knock, a puff of cloth, and for the close ones the tick of a nail."""
    y = modes(np.array((92, 148, 236, 372)) / size, (.055, .040, .026, .016), (1, .8, .5, .3), .28, .05) * .55
    n = int(.045 * SR)
    y[:n] += filt(R.normal(0, 1, n), 'bandpass', (420, 2600)) * np.exp(-np.arange(n) / (.010 * SR)) * .75 * cloth
    if nail:
        m = int(.006 * SR)
        y[:m] += filt(R.normal(0, 1, m), 'bandpass', (2200, 6500)) * np.exp(-np.arange(m) / (.0011 * SR)) * 2.2 * nail
    return y


def knock(kind):
    """The same hands on hard surfaces, as in part 1."""
    fr, lp = dict(floor=((74, 118, 196, 330), 2600), ceil=((128, 205, 340, 560), 3400), wall=((98, 160, 262, 430), 3000))[kind]
    y = modes(fr, (.050, .040, .028, .018), (1, .8, .6, .4), .3, .06) * .5
    for f in range(4):
        j, n = int((.004 + .009 * f + R.uniform(0, .004)) * SR), int(.010 * SR)
        y[j:j + n] += R.normal(0, .55, n) * np.exp(-np.arange(n) / (.0018 * SR))
    return filt(y, 'lowpass', lp)


def creak(dur, f0, f1, rough=.25):
    """Stick-slip: a train of little slips gliding in pitch, ringing the wood and springs of the bed."""
    n = int(dur * SR)
    x, t = np.zeros(n + SR // 4), 0.0
    while t < dur:
        k = t / dur
        a = np.sin(np.pi * k) ** .6 * R.uniform(.5, 1)
        x[int(t * SR)] += a
        t += R.uniform(1 - rough, 1 + rough) / (f0 + (f1 - f0) * k)
    ring = modes((310, 520, 860, 1370, 2150), (.030, .024, .018, .012, .007), (1, .9, .7, .45, .2), .16, .03)
    return np.convolve(x, ring)[:n + SR // 4] * .5


def crack():
    y = modes((640, 1130, 1980, 3150), (.012, .009, .006, .004), (1, .9, .7, .5), .08, .15)
    return y * R.uniform(.7, 1.1)


def rub(dur, lo, hi, flutter):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) * np.sin(np.pi * t / dur) ** 1.2 * (1 + .55 * np.sin(2 * np.pi * flutter * t + 2 * np.sin(5 * t)))


def pan_of(p, t):
    _, yaw, _ = film.camera(t)
    a = (yaw - np.degrees(np.arctan2(p[1] - CAM[1], p[0] - CAM[0])) + 180) % 360 - 180
    return float(np.clip(a / 40, -.75, .75))


def near(p, ref=1.3):
    return min(1.35, (ref / max(.35, np.linalg.norm(np.asarray(p) - CAM))) ** .9)


def events():
    """Every hand that lands, from the animation itself: (time, position, surface)."""
    out = []
    film.foot_pose(12, CAM), film.shoot_pose(13.5, CAM)
    kind = lambda p: 'bed' if p[0] < 2.06 and .3 < p[2] < .95 and p[1] > .03 else ('floor' if p[2] < .05 else ('ceil' if p[2] > film.H - .05 else 'wall'))
    for steps in film._foot['steps'] + film._route[0].steps:
        out += [(t1, h['at'], kind(h['at'])) for t0, t1, h, _ in steps if t1 > 0]
    for steps in film.down.steps:
        for t0, t1, h in steps:
            p = np.asarray(h[0]) * (1, -1, 1) + (0, film.W, 0)
            if t1 > 20:
                out.append((t1, p, kind(p) if p[2] > 2.45 else 'wall'))
    return sorted(((t, p, k) for t, p, k in out if t < 25), key=lambda e: e[0])


def build():
    L, whole, mix = film.LEN, film.LEN + OFF, np.zeros((N, 2))
    # ---- AC hum: whole cycles in the film, so it runs straight through the loop. It thins out while the thing stares.
    hum = sum(a * np.sin(2 * np.pi * f * T + p) for f, a, p in ((60, .55, 0), (120, 1, 1), (180, .35, 2), (240, .5, .5), (360, .22, 3), (480, .10, 1)))
    hum *= 1 + .10 * np.sin(2 * np.pi * 6 / whole * T) + .05 * np.sin(2 * np.pi * 37 / whole * T)
    h = env([(0, 1), (10.6, 1), (11.5, .42), (13.0, .42), (13.9, .30), (14, 0), (17.0, 0), (18.4, .8), (20.5, .55), (25.0, .5), (25.9, .35), (26, 0), (31.0, 0), (33.5, .7), (L, 1)])
    for c in (0, 1):
        mix[:, c] += (hum * .022 + loop_noise(160, 900) * .013) * h
    # ---- one low drone
    dr = np.zeros(N)
    for f, a in ((41, 1), (43.5, .8), (82, .8), (87, .6), (123.03, .5), (164, .35), (174, .34), (246.06, .34), (261, .30), (328, .24), (348.03, .20), (492, .09)):
        dr += a * np.sin(2 * np.pi * round(f * whole) / whole * T + 1.7 * np.sin(2 * np.pi * 5 / whole * T))
    mix += (dr * .055 * env([(0, .5), (2.0, .95), (2.46, .9), (2.62, 0), (9.0, 0), (10.8, .22), (12.9, .42), (13.0, 0), (18.4, 0), (19.6, .55), (21.0, .7), (24.0, .95), (25.9, 1),
                             (26, 0), (31.0, 0), (31.8, .40), (36.5, .75), (L, .5)]))[:, None]
    # ---- the narrator breathing through the nose, in step with the camera; it stops when the thing looks
    br = np.zeros(N)
    c = np.cos(2 * np.pi * .27 * T)
    g = env([(0, .55), (2.5, .6), (3.2, 1), (9.4, 1), (10.4, .8), (10.95, 0), (18.7, 0), (19.4, .7), (20.8, .9), (21.15, .25), (24.9, .35), (25.9, 0), (31.2, 0), (33, .45), (L, .55)])
    shaky = 1 + .35 * np.sin(2 * np.pi * 7.3 * T) * env([(0, .4), (18, .4), (18.5, 1), (L, 1)])
    for lo, hi, w in ((900, 2600, np.clip(c, 0, 1) ** 1.3), (450, 1500, .85 * np.clip(-c, 0, 1) ** 1.1)):
        br += loop_noise(lo, hi) * w
    s1.film = SimpleNamespace(HERE=film.HERE, SAY=[(n, t + OFF) for n, t in film.SAY])
    voice, duck = s1.narration()
    mix += (br * g * shaky * .020 * (1 - np.clip(duck * 1.3, 0, 1)))[:, None]                    # nobody breathes and whispers at once
    # ---- the hook, and the same finger again at the end
    close = np.zeros((N, 2))
    for i, (t, f) in enumerate(film.TAPS):
        add(close, t - .004, pat(1 + .10 * f, .8, .55), (.80, .62, .60, .56, .80, .62, .60, .56, 1.0)[i], .10 - .12 * f)
    # ---- the hand from part 1 lets go
    add(mix, 3.60, creak(.30, 26, 34), .10, -.1)
    add(mix, 4.85, rub(1.15, 500, 3000, 13), .055, -.12)
    add(mix, 5.55, creak(.42, 40, 24), .13, -.12)
    # ---- climbing over the foot of the bed: every hand is a real landing from the animation
    hands, heavy = np.zeros((N, 2)), np.zeros((N, 2))
    for t, p, k in events():
        fast = 1 if t < 11 else .8
        y = pat(1.25, 1.0, .25) * 1.15 if k == 'bed' else knock(k)
        add(hands, t - .010, y, fast * near(p) * R.uniform(.85, 1.1), pan_of(p, t))
    for t, d, a, b, g_ in ((6.80, .34, 38, 30, .20), (7.58, .50, 30, 46, .26), (8.17, .62, 26, 52, .34), (9.24, .75, 24, 58, .42), (9.72, .40, 50, 32, .16), (10.1, .55, 22, 30, .10), (13.0, .38, 60, 90, .55)):
        add(heavy, t, creak(d, a, b), g_, .05)
    for t in (10.02, 10.21, 10.33, 10.55, 10.70, 10.79):                    # the neck, as the head comes up and turns
        add(heavy, t, crack(), .17, .05)
    for t in (19.55, 19.72, 19.98, 20.17, 21.95, 22.10, 23.10, 24.05, 24.22, 24.41):
        add(heavy, t, crack(), .12 if t < 21 else .17, .2)
    add(heavy, 13.0, rub(.8, 300, 2600, 21), .10, .35)
    # ---- dust: grains ticking down on blanket and pillow
    for t0, p, v, size, _ in film.DUST:
        n = int(.004 * SR)
        add(close, t0 + .62 / v, filt(R.normal(0, 1, n), 'bandpass', (2600, 7500)) * np.exp(-np.arange(n) / (.0009 * SR)), R.uniform(.05, .15), R.uniform(-.6, .6))
    mix += hands * .95 + verb(hands, .38, 160, 3800, 5) * .28 + heavy + verb(heavy, .40, 200, 3000, 6) * .30 + close + verb(close, .22, 300, 4000, 7) * .10
    # ---- levels, then hard gates so silence is really silence
    mix = np.tanh(mix * 1.75)
    mix *= .78 / np.abs(mix).max()
    gate = np.ones(N)
    for a, b in film.SILENT:
        gate[at(a):at(b)] = 0
        k = int(.018 * SR)
        gate[at(a) - k:at(a)] *= np.linspace(1, 0, k)
    mix *= gate[:, None]
    # ---- in the silence: heel and fingers settle on the pillow, then one tap. Nothing else.
    last = np.zeros((N, 2))
    for i, t in enumerate(film.LAND):
        add(last, t, pat(1.5 if i == 0 else 1.1, 1.2, 0 if i == 0 else .15), .20 if i == 0 else .11, .15 - .08 * i)
    add(last, film.LAST_TAP[0] - .004, pat(1.0, .8, .6), .57, .1)
    mix += last + verb(last, .22, 300, 4000, 8) * .10
    mix = mix * (1 - .62 * duck)[:, None] + voice[:, None]
    return np.clip(mix, -.84, .84)


def write(path):
    x = build()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    m = x.mean(1)
    phone = filt(m, 'highpass', 350)                                        # roughly what a phone speaker leaves over
    db = lambda y, a, b: 20 * np.log10(np.sqrt((y[at(a):at(b)] ** 2).mean()) + 1e-9)
    for n, a, b in (('you chose', film.START, 0), ('hook', 0, 2.3), ('breath+hum', 2.9, 4.8), ('hand slides', 4.9, 6), ('climb', 6.6, 9.8), ('head rises', 9.9, 10.9), ('stare', 11.2, 12.9), ('bolts', 13, 13.95),
                    ('SILENCE', 14, 17), ('dust', 17, 18.4), ('look up', 18.6, 21), ('wall', 21.1, 24), ('last freeze', 24, 25.8), ('SILENCE 2', 26, 29.8), ('hand lands', 29.82, 30.3),
                    ('one tap', 30.5, 30.8), ('question', 31.3, 37.9)):
        print('%-12s %6.1f dB | on a phone %6.1f dB | peak %.2f' % (n, db(m, a, b), db(phone, a, b), np.abs(x[at(a):at(b)]).max()))
    print('loop jump %.4f | clipped samples %d | hands heard: %d' % (np.abs(x[0] - x[-1]).max(), (np.abs(x) >= .8399).sum(), len(events())))


if __name__ == '__main__':
    film.room2.build_scene()
    write(sys.argv[1])

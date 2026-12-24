"""Part 4: everything you hear, synthesised and timed by film4.py -> 48 kHz stereo WAV. No music.   sound4.py OUT.wav

Bare feet and creaking stairs, a hinge, the vent cover squeaking on its one screw, metal scraping, hand taps, one low drone, two people
running and panting, lamps dying, the front door, night air. Digital silence in film4.SILENT. film4.SAY: the voices (voice/, made by voice.py and people.py)."""
import math, os, sys, wave
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly
import film4 as film
import house as h
import house4 as h4
import sound as s1
import sound2 as s2                                                         # hands, creaks, cracks
import sound3 as s3                                                         # feet, slams, lamps, breath
from sound import SR, add, env, filt, loop_noise, metal_hit, modes, verb
from sound3 import burst, db, foot, lamp_dies, slam

N = s1.N = int(film.LEN * SR)
T = s1.T = np.arange(N) / SR
R = s1.R = s2.R = s3.R = np.random.default_rng(44)
at = lambda t: int(t * SR)
RUN, UP = film.RUN, film.UP_


def place_of(p, t):
    """-> how loud (nearer = louder), left or right, for a sound at p while you look where you look at time t."""
    loc, yaw, _, _ = film.camera(t)
    d = np.asarray(p, float)[:2] - loc[:2]
    a = math.radians(yaw) - math.atan2(-d[0], d[1])
    return min(1.5, (2.2 / max(.8, float(np.linalg.norm(np.asarray(p, float) - loc)))) ** 1.05), float(np.clip(math.sin(a) * .8, -.8, .8))


def breath(dur, out):
    """Air through an open mouth: noise in the shape of a throat, swelling and dying away. On the quiet porch it has to pass for a person."""
    n = int(dur * SR)
    x, e = np.linspace(0, 1, n), R.normal(0, 1, n)
    F = ((520, .85), (1250, .9), (2500, .55), (3700, .38)) if out else ((640, .37), (1700, .8), (2900, .8), (4200, .62))
    y = sum(g * filt(e, 'bandpass', (f * .833, f * 1.167)) * 1.73 for f, g in F) + (.24 if out else .4) * filt(e, 'highpass', 1800)
    a = np.sin(np.pi / 2 * np.where(x < .43, x / .43, (1 - x) / .57)) ** (1.6 if out else 1.3)
    a *= 1 + .06 * gaussian_filter1d(R.normal(0, 1, n), SR * .010) * math.sqrt(SR * .010) * 1.9
    y *= a
    return y / np.abs(y).max() * .95


def squeak(up, dur=.42):
    """Dry metal on one screw: it sticks and slips about 1700 times a second."""
    n = int(dur * SR)
    x, slips, t = np.linspace(0, 1, n), np.zeros(n), 0.0
    j = np.cumsum(R.normal(0, 1, n // 200 + 2))
    j = np.interp(np.arange(n) / 200, np.arange(len(j)), j - j.mean()) * .015
    while t < dur:
        i = min(n - 1, int(t * SR))
        slips[i] = R.uniform(.6, 1)
        t += R.uniform(.985, 1.015) / (1700 * (1 if up else .86) * (1 + (.30 if up else -.18) * math.sin(math.pi * .6 * t / dur)) * (1 + j[i]))
    ring = modes((3300, 6270, 10230, 14520), (.006, .005, .004, .003), (1, .9, .6, .4), .05, .01)
    y = np.convolve(slips, ring)[:n]
    return (y / np.abs(y).max() + .02 * filt(R.normal(0, 1, n), 'bandpass', (1800, 6500))) * np.minimum(1, x / .08) * np.minimum(1, (1 - x) / .25) * .45


def scrape(dur, lo=1500, hi=4300, flutter=29):
    """Nails and bone dragging along the inside of the duct."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) * (1 + .8 * np.sin(2 * np.pi * flutter * t + 3 * np.sin(4 * t)))
    y += filt(R.normal(0, 1, n), 'bandpass', (240, 520)) * 1.2
    return y * np.sin(np.pi * t / dur) ** 1.4


def iron(big=1.0):
    """A hand slapping round the steel railing: the slap, and the whole railing rings."""
    y = modes((173, 311, 498, 842, 1370, 2210), (.24, .20, .15, .10, .07, .04), (1, .9, .7, .5, .35, .2), .9, .02) * .40 * big
    k = slam('wall', .8) * .8
    y[:len(k)] += k
    return y


def front_slam():
    """The heavy front door falling shut: the air it pushes, the leaf in its frame, the lock rattling after it. It hits .10 s after the start."""
    y = np.zeros(int(.9 * SR))

    def put(a, k, g):
        i = int(a * SR)
        y[i:i + len(k)] += k * g
    n = int(.10 * SR)
    put(0, filt(R.normal(0, 1, n), 'bandpass', (200, 1500)) * np.linspace(0, 1, n) ** 2, .35)
    put(.10, burst(260, 90, 2600, 45), 2.2)
    put(.10, modes((88, 131, 177, 243, 318, 421, 560, 735), (.045, .042, .038, .032, .026, .020, .016, .012), (1, 1, 1, 1, .9, .8, .6, .4), .5, .09), .5)
    put(.122, burst(90, 135, 3100, 22), 1.1)
    for a, g in ((.055, 1), (.074, .7), (.118, .45), (.150, .25)):
        put(.10 + a, burst(12, 900, 5200, 1.8), 1.2 * g)
    return y


def lighter(y, k=1.16):
    """The same sound from a smaller body."""
    return resample_poly(y, 100, int(100 * k))


def vent_hands():
    """Every hand that really lands while it climbs out: (time it lands, how long the move took, position, on what)."""
    out = []
    for st in film.vent.steps:
        for t0, t1, q, _ in st:
            if 15 < t1 < 20.6:
                x, _, z = np.asarray(q['at']) - np.array((h4.OX, h4.OY, h.GZ))
                kind = 'ceil' if z > h4.HIGH - .05 else ('edge' if abs(z - h4.VENT[2]) < .02 and x > h4.LEN else ('board' if abs(z - film.TOP) < .02 else 'wall'))
                out.append((t1, t1 - t0, q['at'], kind))
    return sorted(out, key=lambda e: e[0])


def rail_hands():
    out = []
    for st in film.rail.steps:
        for t0, t1, q, _ in st:
            if 28.35 < t1 < 30.4:
                z = q['at'][2] - h.GZ
                out.append((t1, q['at'], 'rail' if z > .9 else ('floor' if z > -.01 else 'wall')))
    return sorted(out, key=lambda e: e[0])


def unseen():
    """While you are not looking: it drops out of the vent onto her bed and tears through the room; later it comes down after you."""
    out, t = [], 23.70
    while t < 27.35:
        k = (t - 23.7) / 3.65
        p = film.R(3.6 - 2.3 * k + R.uniform(-.4, .4), -1.3 + R.uniform(-.6, .6), 0)
        out.append((t, p, 'floor' if R.uniform() < .6 else 'wall', .85 + .3 * k))
        t += .070 * R.uniform(.7, 1.6) + (.26 if R.uniform() < .08 else 0)
    t = 30.66
    while t < 31.98:
        k = (t - 30.66) / 1.32
        you = film.camera(t)[0]
        out.append((t, you + np.array((-2.6 + .9 * k, .5 * (1 - k), -1.2)), 'floor', .9 + .4 * k))
        t += .058 * R.uniform(.7, 1.45)
    return out


def voices():
    """-> everything that is said, and 0..1 how far all other sound steps back for it."""
    v, duck = np.zeros((N, 2)), np.zeros(N)
    for name, t, g, where in film.SAY:
        with wave.open(os.path.join(film.HERE, '..', 'voice', name + '.wav')) as w:
            y = resample_poly(np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768, SR, w.getframerate()) * db(g)
        one = np.zeros((N, 2))
        if where == 'vent':                                                 # a little of it runs up and down a tin duct above mom, about 70 cm long
            tin = np.zeros(len(y) + int(.16 * SR))
            for k in range(1, 24):
                i = int(k * .0041 * SR)
                tin[i:i + len(y)] += y * .80 ** k * (-1) ** k
            tin = filt(tin, 'bandpass', (420, 5200))
            tin *= np.sqrt((y ** 2).mean() / (tin ** 2).mean())
            add(one, t, y, .86, 0)
            add(one, t + .004, tin, .36, -.25)
            one += verb(one, .55, 500, 5200, 12) * .10
        elif where == 'ear':
            add(one, t, y, 1, 0)
        else:                                                               # a real voice in a real place
            add(one, t, y, 1, 0 if where == 'you' else (.12 if t < 30 else -.22))
            one += verb(one, *((.40, 180, 4200, 5) if t < 30 else (.7, 200, 3000, 8))) * (.16 if t < 30 else .07)
        v += one
        duck[max(0, at(t) - int(.10 * SR)):at(t) + len(y)] = 1
    k = np.hanning(int(.24 * SR))
    return v, np.clip(np.convolve(duck, k / k.sum(), 'same'), 0, 1)


def build():
    dry, room, hall, out, door = (np.zeros((N, 2)) for _ in range(5))       # as is | her room | the high living room | outside | the slam
    # ---- the air of the house: the AC ducts hum everywhere, most of all in her room
    hum = sum(a * np.sin(2 * np.pi * f * T + p) for f, a, p in ((60, .55, 0), (120, 1, 1), (180, .35, 2), (240, .5, .5), (360, .22, 3), (480, .10, 1)))
    e = env([(0, .8), (2, .6), (6.3, .5), (7.1, .9), (7.6, .9), (9.02, .8), (14.6, .9), (15.4, .6), (20.5, .5), (23.0, .5), (24.4, .4), (27, .3), (28.1, .16), (31.6, .12), (32.0, 0), (42, 0)])
    for c in (0, 1):
        dry[:, c] += (hum * .020 + loop_noise(160, 900) * .012) * e
    lit = env([(0, .5), (5, .5), (6.6, .4), (7.1, .05), (7.5, 0), (24.2, 0), (24.9, .8), (27, 1), (42, 1)])                       # white lamps
    lit *= np.interp(T, np.arange(0, 42, .01), [film.power(t) if t < 32 else 0 for t in np.arange(0, 42, .01)])
    dry += (sum(a * np.sin(2 * np.pi * f * T + f) for f, a in ((120, .5), (240, 1), (360, .6), (480, .7), (720, .4), (960, .3), (1440, .18), (2160, .10))) * .0065 * lit)[:, None]
    # ---- one low drone
    dr = np.zeros(N)
    for f, a in ((41, 1), (43.5, .8), (82, .8), (87, .6), (123.03, .5), (164, .35), (174, .34), (246.06, .34), (261, .30), (328, .24), (348.03, .20), (492, .09)):
        dr += a * np.sin(2 * np.pi * f * T + 1.7 * np.sin(2 * np.pi * .12 * T))
    dry += (dr * .055 * env([(0, .75), (1.0, .95), (1.8, .5), (2.4, .22), (5.2, .40), (6.3, .62), (6.9, .25), (7.55, 0), (9.05, 0), (10.0, .20), (11.8, .34), (13.2, .22), (14.7, .26), (15.4, .55), (16.8, .80), (17.2, 1.0), (18.5, 1.05), (19.8, 1.15), (20.59, 1.35), (20.6, 0),
                                 (22.99, 0), (23.02, 1.25), (24.2, .80), (27.0, .60), (28.1, .42), (28.45, .50), (28.9, 1.35), (29.9, 1.50), (30.5, .95), (31.9, .75), (32.1, .3), (32.2, 0), (36.9, 0), (37.6, .16), (39.0, .42), (39.02, 0), (42, 0)]))[:, None]
    # ---- 0-2: fingertips on her door, they let go, the lamp flickers, the door moves
    for t, i, f in film.RIPPLE:
        g, pan = place_of(h.mom_edge(27, (1.30, 1.66)[i]), t)
        add(hall, t, s2.pat(.62, .4, 1.0), .52, .30)
        add(hall, t, s2.knock('wall') * .5, .30, .30)
    for t0 in film.LETS_GO:
        add(hall, t0 + .02, s2.rub(.42, 500, 3400, 19), .20, .35)
        for i in range(3):
            add(hall, t0 + .05 + .045 * i, s2.pat(.55, .4, .9), .26, .35)
    for t in (1.18, 1.30, 1.42):
        add(hall, t, lamp_dies(), .13, .0)
    add(hall, 1.12, s2.creak(.66, 24, 15, .35), .42, .15)
    # ---- 2-7: up the open stairs, along the gallery, her door
    for i, t in enumerate(UP.STEPS):
        v = UP.at(t)[1]
        if v < .15 or 7.45 < t < 9.1:
            continue
        stairs = t < 4.75
        add(hall if t < 6.8 else room, t, foot(), (.44 if stairs else .36) * (1 if t < 6.7 else .7), .10 * (-1) ** i)
        if stairs and i % 2 == 0 or 4.9 < t < 6.2 and i % 3 == 0:           # the treads give a little
            add(hall, t + .05, s2.creak(R.uniform(.22, .34), R.uniform(26, 40), R.uniform(18, 26), .4), .24, .12 * (-1) ** i)
    for t, d, o in ((2.35, .55, False), (3.05, .75, True), (3.95, .50, False), (4.6, .75, True), (5.45, .55, False), (6.95, .60, False)):                   # you breathe quietly; at her bed you hold it
        add(dry, t, breath(d, o), .040, 0)
    add(room, film.PUSH - .04, s2.creak(.40, 19, 34, .3), .60, -.15)
    add(room, film.PUSH + .30, s2.creak(.52, 38, 23, .3), .52, -.35)
    add(room, 6.93, s2.knock('wall') * .5, .30, -.45)
    # ---- 9-15: the cover still swings
    vent_at = film.R(h4.LEN, -1.0, 2.0)
    for n in range(40):
        t = (math.pi / 2 + n * math.pi) / 4.3
        if 9.02 < t < 14.4:
            g, pan = place_of(vent_at, t)
            k = (.42 if t < 9.6 else .28) * math.exp(-(t - 9) / 4.5) * (.6 + .5 * g)
            add(room, t - .20, squeak(n % 2), k, pan)
            add(room, t + .20, metal_hit(.8), k * .5, pan)                  # and its corner knocks against the wall
    add(room, 12.45, s2.rub(.34, 350, 2400, 11), .13, 0)
    add(room, 13.02, modes((61, 98, 150), (.06, .05, .03), (1, .7, .4), .25, .05), .34, 0)                             # knees on the rug
    add(room, 13.10, s2.pat(1.3, 1.2, 0), .28, .05)
    # ---- 15-20.6: it comes out of her vent
    for t, d, g in ((14.70, .52, .15), (15.42, .60, .12), (16.10, .44, .10), (16.72, .46, .17), (17.95, .50, .15), (19.34, .28, .07)):
        add(room, t, scrape(d), g, -.12)
    for t, z, g in ((14.76, 1.5, .20), (15.02, 1.2, .11), (16.76, 1.6, .30), (17.00, 1.1, .20), (17.98, 1.5, .20), (18.12, 1.2, .16)):                 # the duct buckles, the cover is pushed aside
        add(room, t, filt(metal_hit(z), 'lowpass', 1700 if t < 16 else 3600), g, -.15)
    for t0, k in ((17.02, 9), (18.10, 7), (19.40, 3), (20.36, 3)):
        for n in range(5):
            t = t0 + (math.pi / 2 + n * math.pi) / 9.5
            if t < 20.55:
                add(room, t - .05, squeak(n % 2, .20), .026 * k * math.exp(-(t - t0) / .55), -.25)
    for t, d, p, kind in vent_hands():
        g, pan = place_of(p, t)
        if kind == 'edge':                                                  # finger by finger over the edge of the vent
            for i in range(4):
                a = t - .24 + .075 * i
                add(room, a, s2.pat(.55, .3, 1.2), .50, pan)
                add(room, a, metal_hit(.42), .13, pan)
        else:
            add(room, t - .006, slam('ceil' if kind == 'ceil' else 'wall', .7) if kind != 'board' else slam('wall', 1.0), .46 * g * (1 if d < .2 else .7), pan)
    for a, b in ((17.24, 17.50), (18.54, 18.80), (20.45, 20.58)):           # frozen: only its neck
        for t in np.arange(a, b, .052):
            add(room, t, s2.crack(), .24, .05)
    for t, d in ((17.60, .30), (19.72, .52)):                               # one wet slow breath that is not yours
        add(room, t, filt(breath(d, True), 'lowpass', 1500), .070, .05)
    add(dry, 17.12, breath(.24, False), .085, 0)                            # and one gasp that is
    # ---- 23-32: "RUN!", and you run. Two pairs of bare feet
    add(room, 23.32, s2.rub(.34, 350, 3000, 14), .34, .15)                  # the quilt
    add(room, 23.40, s2.creak(.34, 52, 31), .34, .2)
    add(room, 23.62, slam('wall', 1.5), .75, -.4)                           # it lets go of the vent and lands on her bed
    add(room, 23.64, s2.creak(.40, 64, 30), .52, -.4)
    for a, y in ((0, burst(26, 500, 3200, 6)), (.02, s2.rub(.16, 500, 2600, 18))):                                       # her hand grabs yours
        add(dry, 24.10 + a, y, .20, .15)
    steps = [t for t in RUN.STEPS if RUN.at(t)[1] > .3 and t < 32.0]
    for i, t in enumerate(steps):
        b = room if t < 24.5 else hall
        add(b, t, foot(), .60 * (.6 + .4 * min(1, RUN.at(t)[1] / 3)), .10 * (-1) ** i)
        gap = (steps[i + 1] - t) if i + 1 < len(steps) else .3
        add(b, t + min(.2, gap * .52) + R.uniform(-.015, .015), lighter(foot()), .42, .32)                               # mom, half a step ahead
    # ---- panting: yours, and hers a little higher. You stop breathing when you look back
    pn = np.zeros((N, 2))
    t = 23.98
    while t < 32.0:
        if 28.55 < t < 30.0:
            add(pn, 28.90, breath(.26, False), .20, 0)
            t = 30.02
            continue
        d = .29 if t < 30 else .25
        add(pn, t, breath(d * .92, False), .105, 0)
        add(pn, t + d, breath(d * .95, True), .140, 0)
        add(pn, t + d * .45, lighter(breath(d * 1.05, False)), .075, .35)
        add(pn, t + d * 1.45, lighter(breath(d * 1.1, True)), .105, .35)
        t += 2 * d * R.uniform(.96, 1.05)
    # ---- what you hear behind you
    for t, p, k, big in unseen():
        g, pan = place_of(p, t)
        add(room if t < 24.4 else hall, t, slam(k, big), .62 * g * big, pan)
    for t, y, g in ((24.86, s3.frame_hits(), .40), (25.9, s3.frame_hits(), .22)):                                        # her lamp, her glass
        add(hall, t, y, g, -.35)
    for i, t in enumerate(film.DIE):
        g, pan = place_of((h.BAR[0], h.BAR[1], h.BAR[3]), t)
        add(hall, t, lamp_dies(), .52, pan)
    # ---- 28-30: out of her room and over the railing
    for t, p, k in rail_hands():
        g, pan = place_of(p, t)
        y = iron(.9 if t < 29.3 else 1.2) if k == 'rail' else slam(k, 1.1)
        add(hall, t - .006, y, (.70 if k == 'rail' else .85) * g * R.uniform(.85, 1.1) + .10, pan)
    for a, b in ((28.86, 29.00), (29.60, 29.80)):
        for t in np.arange(a, b, .045):
            add(hall, t, s2.crack(), .30, -.1)
    add(hall, 29.66, filt(breath(.32, True), 'lowpass', 1500), .10, -.1)
    for a, g in ((0, 1.5), (.02, 1.0), (.06, .8)):                          # it drops onto the living-room floor
        add(hall, 30.60 + a, slam('floor', 1.8), .75 * g, -.35)
    # ---- 31-32: the front door
    add(hall, film.OPENS - .07, burst(18, 1500, 6500, 3), .50, .1)
    add(hall, film.OPENS - .03, s2.rub(.32, 180, 1500, 8), .40, .0)
    add(hall, film.OPENS + .29, modes((71, 124, 205, 340, 560), (.11, .09, .06, .04, .025), (1, 1, .8, .6, .4), .5, .06), .62, -.4)
    add(door, film.SLAM - .10, front_slam(), 1.05, -.05)
    # ---- 32-39: night air. The crickets stop just before it speaks
    wind = loop_noise(140, 620) * (1 + .35 * np.sin(2 * np.pi * .21 * T + 1) + .2 * np.sin(2 * np.pi * .47 * T))
    e = env([(0, 0), (31.35, 0), (31.8, .6), (32.3, 1), (36.6, 1), (38.2, .7), (39.0, .5), (39.02, 0), (42, 0)])
    dry += (wind * .0135 * e)[:, None]
    dry[:, 0] += loop_noise(900, 2600) * .0035 * e
    dry[:, 1] += loop_noise(900, 2600) * .0035 * e
    for f, rate, pan, g, off in ((4230, 2.15, -.6, .050, 0), (4610, 1.80, .55, .034, .21)):
        for t in np.arange(31.9 + off, 34.72, 1 / rate):
            n = int(.150 * SR)
            x = np.arange(n) / SR
            add(dry, t + R.uniform(0, .02), np.sin(2 * np.pi * f * x) * np.maximum(0, np.sin(2 * np.pi * 27 * x)) ** 2 * np.sin(np.pi * x / .150), g * min(1, (t - 31.5) / 1.0), pan)
    for i in range(3):                                                      # out of breath: mom's chest moves with it (film4.mom_outside)
        t = film.PORCH + .24 + i / .74 if i else film.PORCH + .30
        k = (1, .8, .55)[i]
        add(out, t, lighter(breath(.50, False)), .070 * k, -.30)
        add(out, t + .62, lighter(breath(.62, True)), .095 * k, -.30)
        add(out, t + .40, breath(.34, False), .036 * k, .12)                # yours, quieter, in between
        add(out, t + 1.02, breath(.40, True), .046 * k, .12)
    add(out, 34.45, lighter(breath(.80, True)), .060, -.30)                 # she lets it go: it is over
    add(out, 36.98, s2.rub(.75, 400, 2200, 6), .035, -.3)                   # her collar, as she turns
    # ---- rooms
    mix = dry + room * .95 + verb(room, .40, 180, 3800, 5) * .28 + hall * .92 + verb(hall, 1.30, 170, 4800, 6) * .36 + pn + verb(pn, .6, 400, 4000, 7) * .12 + out * .95 + verb(out, .8, 200, 2600, 8) * .16 + door + verb(door, .9, 150, 3200, 3) * .7
    mix = np.tanh(mix * 1.55)
    mix *= .64 / np.abs(mix).max()
    # ---- silence is really silence
    gate = np.ones(N)
    for a, b in film.SILENT:
        k = int(.018 * SR)
        gate[at(a):at(b)] = 0
        gate[at(a) - k:at(a)] *= np.linspace(1, 0, k)
    mix *= gate[:, None]
    said, dk = voices()
    mix = mix * (1 - .68 * dk)[:, None] + said * np.where((T >= 39.02) | ((T > 7.62) & (T < 9.02)), 0, 1)[:, None]
    k = int(.012 * SR)
    mix[:k] *= np.linspace(.3, 1, k)[:, None]
    return np.clip(mix, -.80, .80)


def write(path):
    x = build()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    m = x.mean(1)
    phone = filt(m, 'highpass', 350)
    lv = lambda y, a, b: 20 * np.log10(np.sqrt((y[at(a):at(b)] ** 2).mean()) + 1e-9)
    for n, a, b in (('fingers', 0, 1.9), ('stairs', 2.3, 6.2), ('door', 6.3, 7.5), ('SILENCE 1', 7.63, 9.0), ('squeak', 9.03, 11.9), ('kneel', 12, 14.6), ('scraping', 14.7, 16.7), ('head out', 16.75, 17.6), ('drops', 17.95, 18.6), ('stares', 18.8, 20.5), ('SILENCE 2', 20.61, 22.99),
                    ('run', 23.4, 27), ('lamps die', 27.05, 28.1), ('quiet', 28.1, 28.38), ('railing', 28.4, 29.9), ('sprint', 30.4, 32), ('SLAM', 32.1, 32.5), ('porch', 32.6, 34.9), ('it speaks', 35, 36.8), ('mom turns', 37, 39), ('SILENCE 3', 39.03, 41.99)):
        print('%-12s %6.1f dB | on a phone %6.1f dB | peak %.2f' % (n, lv(m, a, b), lv(phone, a, b), np.abs(x[at(a):at(b)]).max()))
    said, _ = voices()
    for name, t, g, where in film.SAY:
        with wave.open(os.path.join(film.HERE, '..', 'voice', name + '.wav')) as w:
            e = t + w.getnframes() / w.getframerate()
        r = x - said
        print('%-9s %5.2f-%5.2f s | voice %.1f dB, peak %.2f | everything else under it %.1f dB' % (name, t, e, lv(said.mean(1), t, e), np.abs(said[at(t):at(e)]).max(), lv(r.mean(1), t, e)))
    print('samples at the limit %d | hands heard: vent %d, railing %d, unseen %d | your steps: %d up, %d running' % ((np.abs(x) >= .7999).sum(), len(vent_hands()), len(rail_hands()), len(unseen()), len(UP.STEPS), len(RUN.STEPS)))


if __name__ == '__main__':
    write(sys.argv[1])

"""Part 3: everything you hear, synthesised and timed by film3.py -> 48 kHz stereo WAV. No music.   sound3.py OUT.wav

The scream (voice/p3_help.wav, made by scream.py), bare feet, panting, hands slamming on walls and ceiling, falling paintings, lamps
dying, the vent cover, doors, AC hum, one low drone. Digital silence in film3.SILENT. film3.SAY: whispered lines, added in step 5."""
import math, os, sys, wave
from types import SimpleNamespace
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly
import film3 as film
import house as h
import sound as s1
from sound import SR, add, env, filt, loop_noise, metal_hit, modes, verb

N = s1.N = int(film.LEN * SR)
T = s1.T = np.arange(N) / SR
R = s1.R = np.random.default_rng(33)
import sound2 as s2                                                         # its hands, creaks and cracks

s1.N, s1.T, s1.R = N, T, R                                                  # sound2 set them for part 2
at = lambda t: int(t * SR)
CRY, GASP = .62, .26                                                         # how loud your scream is, and the breaths around it
db = lambda x: 10 ** (x / 20)


def burst(ms, lo, hi, decay):
    n = int(ms * SR / 1000)
    return filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) * np.exp(-np.arange(n) / (decay * SR / 1000))


def foot(hard=1.0):
    """A bare foot on a wooden floor: the heel thumps, the sole slaps, the boards answer."""
    y = modes((58, 96, 171, 262), (.060, .050, .032, .020), (1, .9, .5, .3), .30, .08) * .60
    k = burst(45, 260, 2100, 7) * .85
    y[:len(k)] += k
    j = int(R.uniform(.016, .028) * SR)                                     # ball of the foot, right after the heel
    k = burst(38, 420, 3400, 5) * .75
    y[j:j + len(k)] += k
    return y * hard * R.uniform(.88, 1.08)


def slam(kind, big=1.0):
    """One of its hands hitting wall or ceiling at full speed: palm, then fingertips."""
    y = np.zeros(int(.5 * SR))
    k = s2.knock(kind)
    y[:len(k)] += k * 1.3
    k = modes((66, 109, 173, 281), (.075, .055, .035, .022), (1, .8, .5, .3), .42, .06) * .55 * big
    y[:len(k)] += k
    k = burst(60, 600, 4800, 9) * .75
    y[:len(k)] += k
    return y


def lamp_dies():
    """The tube snaps, crackles and is gone."""
    y = np.zeros(int(.42 * SR))
    for a, g in ((0, 1.0), (.034, .45), (.067, .75), (.100, .35), (.134, .6)):
        k = burst(16, 1800, 9000, 1.6) * g
        i = int(a * SR)
        y[i:i + len(k)] += k
    n = int(.15 * SR)
    t = np.arange(n) / SR
    y[:n] += np.sign(np.sin(2 * np.pi * 120 * t)) * np.sin(2 * np.pi * 1870 * t) * .16 * (R.uniform(0, 1, n) > .35) * np.linspace(1, .2, n)
    k = modes((2350, 3720, 5130), (.060, .045, .03), (1, .6, .4), .28, .03) * .16                                          # glass and metal cooling
    y[int(.13 * SR):int(.13 * SR) + len(k)] += k
    return y


def frame_hits():
    """A picture frame hitting the floor: corner, then flat, and the glass inside it."""
    y = np.zeros(int(.9 * SR))
    for a, g in ((0, 1), (.105, .7), (.19, .45), (.25, .25)):
        k = modes((210, 390, 640, 1080, 1720), (.05, .04, .03, .02, .012), (1, .9, .8, .5, .4), .22, .1) * .5 * g
        i = int(a * SR)
        y[i:i + len(k)] += k
        k = burst(24, 900, 6000, 4) * .8 * g
        y[i:i + len(k)] += k
    for _ in range(16):                                                     # splinters of glass
        k = modes((R.uniform(3200, 7600), R.uniform(5200, 9500)), (.03, .02), (1, .6), .12, .02) * R.uniform(.03, .13)
        i = int(R.uniform(.0, .42) ** 1.2 * SR)
        y[i:i + len(k)] += k
    return y


def breath(dur, out, voice=.0, R=R):
    """One panting breath through an open mouth."""
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    lo, hi = ((420, 1900) if out else (900, 3600))
    y = filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) + .5 * filt(R.normal(0, 1, n), 'bandpass', (lo * 1.9, hi * 1.6))
    y *= np.sin(np.pi * x ** (.55 if out else .85)) ** 1.3
    if voice:                                                               # fear: the voice slips into it
        f = 205 * (1 + .10 * np.sin(np.pi * x)) + gaussian_filter1d(R.normal(0, 1, n), 700) * 260
        p = np.cumsum(f) / SR
        z = sum(np.sin(2 * np.pi * k * p) / k ** 1.1 * g for k, g in ((1, .5), (2, .9), (3, 1), (4, .7), (5, .4), (6, .25)))
        y += z * np.sin(np.pi * x) ** 2 * voice
    return y


def place_of(p, t):
    """-> how loud (nearer = louder), left or right, for a sound at p while you look where you look at time t."""
    loc, yaw, _, _ = film.camera(t)
    d = np.asarray(p, float)[:2] - loc[:2]
    a = math.radians(yaw) - math.atan2(-d[0], d[1])
    return min(1.5, (2.2 / max(.8, float(np.linalg.norm(np.asarray(p, float) - loc)))) ** 1.05), float(np.clip(math.sin(a) * .8, -.8, .8))


def hands():
    """Every hand of the creature that lands in the chase, from the animation itself: (time, position, surface)."""
    out = []
    for a, b, c in film.SHOTS:
        for st in c.steps:
            for t0, t1, q in st:
                if t1 > a - .4:
                    p = film.chase.world(q[0])
                    out.append((t1, p, 'floor' if p[2] < .05 else ('ceil' if p[2] > h.HH - .06 else 'wall')))
    # while you are not looking it keeps coming: the same gait, closer and closer, then right behind you to the corner
    for t0, t1, u0, u1, every in ((12.08, 14.06, 8.3, 0, .062), (16.05, 17.05, 0, 0, .058)):
        t = t0
        while t < t1:
            k = (t - t0) / (t1 - t0)
            you = film.camera(t)[0][1] - h.HY0
            u = (u0 * (1 - k) + (you - 3.6) * k) if u0 else you - 1.7 - .3 * k
            side = R.uniform() < .5
            out.append((t, np.array((h.HX0 if side else film.X + R.uniform(-.5, .5), h.HY0 + u, 1.5 if side else h.HH)), 'wall' if side else 'ceil'))
            t += every * R.uniform(.7, 1.5) + (.22 if R.uniform() < .07 else 0)
    return sorted(out, key=lambda e: e[0])


def pant():
    """(time, length, out?, loudness, voice): fast after the run, held when you look back."""
    out, t = [], 4.42
    while t < 19.02:
        look = 10.0 < t < 11.75 or 14.4 < t < 15.75
        rate = .27 if 12 < t < 17.4 else (.31 if t > 5 else .36)
        if look:                                                            # you see it: one sharp gasp, then no breath
            out.append((t, .30, False, 1.15, .22))
            t = 11.76 if t < 13 else 15.76
            continue
        g = .60 + .40 * film.k_(t, 5, 9) if t < 17.5 else 1 - .35 * (t - 17.5) / 1.5
        out += [(t, rate * .92, False, .75 * g, 0), (t + rate, rate * .95, True, g, .10 * (R.uniform() < .35))]
        t += 2 * rate * R.uniform(.96, 1.05)
    return out


def build():
    L, dry, hall, small = film.LEN, np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2))         # as is | heard in the long hallway | in a room
    S, X = film.SCREAM, film.X
    # ---- AC hum of the bedroom, thin at first; it comes back under the end so the loop closes
    hum = sum(a * np.sin(2 * np.pi * f * T + p) for f, a, p in ((60, .55, 0), (120, 1, 1), (180, .35, 2), (240, .5, .5), (360, .22, 3), (480, .10, 1)))
    e = env([(0, 1), (S - .02, 1), (S, .5), (3.4, .4), (3.5, .6), (5.7, .8), (6.4, .35), (7.2, 0), (24.2, 0), (27, .25), (31, .4), (36, .8), (L, 1)])
    for c in (0, 1):
        dry[:, c] += (hum * .020 + loop_noise(160, 900) * .012) * e
    # ---- the white tubes of the hallway: as many as still burn near you
    lit = np.zeros(N)
    for t0 in np.arange(5.6, 24.2, .02):
        loc = film.camera(t0)[0]
        lit[at(t0):at(t0 + .02)] = 0 if t0 < film.SLAM else sum(film.lamp(i, t0) / (1 + ((y - loc[1]) / 2.4) ** 2) for i, y in enumerate(h.PANELS))
    lit = np.convolve(lit, np.ones(240) / 240, 'same') * env([(5.7, 0), (6.3, 1), (17, 1), (18.4, .25), (19.1, .2), (24, .2)])
    buzz = sum(a * np.sin(2 * np.pi * f * T + f) for f, a in ((120, .5), (240, 1), (360, .6), (480, .7), (720, .4), (960, .3), (1440, .18), (2160, .10)))
    dry += (buzz * .0095 * lit)[:, None]
    # ---- one low drone
    dr = np.zeros(N)
    for f, a in ((41, 1), (43.5, .8), (82, .8), (87, .6), (123.03, .5), (164, .35), (174, .34), (246.06, .34), (261, .30), (328, .24), (348.03, .20), (492, .09)):
        dr += a * np.sin(2 * np.pi * round(f * L) / L * T + 1.7 * np.sin(2 * np.pi * 5 / L * T))
    dry += (dr * .055 * env([(0, .85), (S - .15, 1.0), (S, 0), (3.5, 0), (3.62, .9), (4.2, .45), (7, .35), (10.1, .30), (10.6, .85), (12.2, .55), (14.3, .7), (14.7, 1.15), (15.9, 1.35), (16.5, .9), (17.2, .6), (18.2, .15), (19.1, 0),
                             (24.2, 0), (25.2, .10), (27, .30), (28.4, .65), (30.9, .80), (31.1, .45), (37.6, .75), (38.3, 1.05), (39.9, 1.2), (L, .85)]))[:, None]
    # ---- the face over you: one wet slow breath that is not yours, bones in its neck
    for t, d, g in ((.10, .85, .055), (1.12, .70, .060)):
        y = filt(breath(d, True), 'lowpass', 1500)
        add(small, t, y * (1 + .8 * np.sign(np.sin(2 * np.pi * 27 * np.arange(len(y)) / SR))), g, .12)
    for t in (.62, .93, 1.72):
        add(small, t, s2.crack(), .065, .15)
    # ---- you scream
    with wave.open(os.path.join(film.HERE, '..', 'voice', 'p3_help.wav')) as w:
        y = resample_poly(np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768, SR, w.getframerate())
    y = np.convolve(y, [1], 'full')[:at(film.SILENT[0][0]) - at(S - .02)]
    y[-int(.03 * SR):] *= np.linspace(1, 0, int(.03 * SR))
    cry = np.zeros((N, 2))
    add(cry, S - .02, y, 1.0, 0)
    add(small, S + .09, s2.rub(.26, 350, 3000, 24), .30, .1)                # it snaps back
    for t in (S + .10, S + .13, S + .17, S + .22):
        add(small, t, s2.crack(), .30, .1)
    add(small, S + .11, slam('wall', .8), .42, .2)
    # ---- it comes at you, you fall out of bed
    for t, k, g, p in ((3.505, 'wall', .9, .3), (3.57, 'wall', .75, -.1), (3.64, 'wall', .9, .2)):
        add(small, t, slam(k), g, p)
    add(small, 3.50, s2.rub(.30, 300, 3600, 26), .34, 0)
    add(small, 3.62, s2.creak(.36, 60, 34), .40, 0)
    y = modes((46, 73, 118, 190), (.13, .10, .06, .04), (1, .9, .6, .4), .55, .06)                                         # shoulder on the floor
    add(small, 3.86, y, .62, -.05)
    add(small, 3.86, foot(1.2), .5, 0)
    add(small, 3.84, s2.rub(.34, 400, 2600, 12), .16, 0)
    for t, d, g in ((4.16, .26, .10), (4.44, .30, .13), (4.74, .22, .10)):                                                   # hands and knees
        add(small, t, s2.rub(d, 500, 3200, 14), g, -.1)
        add(small, t + .10, foot(.7), .26, .1)
    for i, t in enumerate((4.02, 4.13, 4.33, 4.41, 4.62, 4.70, 4.93, 5.01, 5.09, 5.33, 5.41, 5.62, 5.69, 5.90, 5.98, 6.17, 6.25)):   # behind you: hands on wall and ceiling
        add(small, t, slam('wall' if i % 3 else 'ceil', .8), (.40, .30)[i % 2] * R.uniform(.8, 1.15), (.35, -.25, .1)[i % 3])
    # ---- the vent cover, the bedroom door
    for a, g in ((0, .27), (.10, .15), (.24, .11), (.41, .08)):
        add(small, film.KICK + a, metal_hit(.62, 1.1), g, -.15 - .5 * a)
    n = int(.62 * SR)
    add(small, film.KICK + .04, filt(R.normal(0, 1, n), 'bandpass', (1500, 6200)) * np.exp(-np.arange(n) / (.22 * SR)) * (1 + .7 * np.sin(2 * np.pi * 43 * np.arange(n) / SR)), .055, -.4)
    for a, y in ((-.05, s2.crack() * 1.2), (0, burst(30, 500, 5000, 5)), (.24, modes((71, 124, 205, 340, 560), (.11, .09, .06, .04, .025), (1, 1, .8, .6, .4), .5, .06))):
        add(small, film.SLAM + a, y, .60, .1 if a < .1 else -.35)
    # ---- your feet
    steps = [(t, .62 + .1 * i / 6) for i, t in enumerate(film.FEET)] + [(t, .55 + .45 * min(1, film.you(t)[1] / 4)) for t in [film.RUN0] + film.STEPS if t < 19.1 and film.you(t)[1] > .15]
    for i, (t, g) in enumerate(steps):
        add(small if t < 6.7 else hall, t, foot(), .66 * g, .10 * (-1) ** i)
    # ---- your breath
    pn = np.zeros((N, 2))
    own = np.random.default_rng(12)                                         # its own dice, so that nothing else in the film changes
    add(pn, S - .30, breath(.29, False, .06, own), GASP, 0)                      # you suck in the air for the scream ...
    y = breath(film.SILENT[0][0] - (S + .84), True, .10, own)
    add(pn, S + .84, y * (1 + .45 * np.sin(2 * np.pi * 9 * np.arange(len(y)) / SR)), GASP * 1.1, 0)                        # ... and what is left of it trembles out
    for t, d, out, g, v in pant():
        add(pn, t, breath(d, out, v), .155 * g, 0)
    add(pn, 24.95, breath(.55, False), .05, 0)
    add(pn, 26.60, breath(.95, True), .060, 0)                                # between the two halves of the sentence
    # ---- the creature: a sound for every hand that really lands
    for t, p, k in hands():
        g, pan = place_of(p, t)
        add(hall, t - .006, slam(k), .60 * g * R.uniform(.8, 1.1), pan)
    for a, b, _ in film.SHOTS:
        for t in np.r_[a + .85:a + 1.02:.045]:                              # it stops: the neck cracks as the head comes round
            add(hall, t, s2.crack(), .20 if a < 12 else .42, .2)
    # ---- paintings
    for n, t in film.HIT.items():
        p = film.picture(n, t)[0]
        g, pan = place_of(p, t)
        add(hall, t, burst(40, 700, 5200, 6), .45 * g, pan)
        z = next(x for x in np.arange(t + .05, t + 2, .01) if film.picture(n, x)[0][2] < .34)
        add(hall, z, frame_hits(), .62 * g, pan)
    # ---- lamps going out
    for i, t in enumerate(film.OUT):
        g, pan = place_of((X, h.PANELS[i], h.HH), t)
        add(hall, t, lamp_dies(), .42 * min(1.2, g + .25), pan)
    # ---- one last slam as you turn the corner, and then nothing
    for a, g in ((0, 1.5), (.018, 1.1), (.05, .9)):
        add(hall, 17.12 + a, slam('wall', 1.6), .78 * g, -.35)
    # ---- mom's part: three slow steps, a board upstairs, the lamp, the door
    for i, t in enumerate(film.LAST):
        add(small, t, foot(.5), .30, .1 * (-1) ** i)
    up = np.zeros((N, 2))
    add(up, 29.62, s2.creak(.75, 13, 21, .4), .42, -.05)
    add(up, 30.32, s2.creak(.45, 24, 15, .4), .28, -.05)
    for t in (37.84, 38.00, 38.17):
        add(up, t, lamp_dies(), .20, -.4)
    for j, t0 in enumerate(film.CREEP):
        for i in range(4):
            add(up, t0 + .19 + .042 * i, s2.pat(.62, .5, 1.0), .34, -.4)
    add(up, film.MOVES_DOOR[0], s2.creak(.80, 17, 42, .3), .66, -.35)
    # ---- rooms: the bedroom is small and soft, the hallway long and hard, upstairs is far away
    mix = dry + small * .95 + verb(small, .38, 180, 3600, 5) * .26 + hall * .92 + verb(hall, 1.05, 180, 5200, 6) * .34 + pn + verb(pn, .7, 400, 4000, 7) * .12 + up * .8 + verb(up, 1.3, 200, 3800, 8) * .45
    # everything steps back under the scream
    duck = np.clip(np.convolve(((T > S - .02) & (T < 3.12)).astype(float), np.hanning(1600) / np.hanning(1600).sum(), 'same'), 0, 1)
    mix = np.tanh(mix * 1.55 * (1 - .62 * duck)[:, None])
    mix *= .70 / np.abs(mix).max()
    mix += (cry + verb(cry, .42, 250, 5200, 9) * .19) * CRY
    # ---- silence is really silence
    gate = np.ones(N)
    for a, b in film.SILENT:
        k = int(.018 * SR)
        gate[at(a):at(b)] = 0
        gate[at(a) - k:at(a)] *= np.linspace(1, 0, k)
    mix *= gate[:, None]
    if getattr(film, 'SAY', None):
        s1.film = SimpleNamespace(HERE=film.HERE, SAY=film.SAY)
        voice, dk = s1.narration()
        voice = voice * db(np.where(T < 3, -5.0, -3.0))                     # a whisper is never louder than the scream
        mix = mix * (1 - .68 * dk)[:, None] + voice[:, None]
    f = np.ones(N)
    f[-int(.012 * SR):] = np.linspace(1, .6, int(.012 * SR))
    return np.clip(np.where(np.abs(mix) > .70, np.sign(mix) * (.70 + .14 * np.tanh((np.abs(mix) - .70) / .14)), mix) * f[:, None], -.84, .84)


def write(path):
    x = build()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    m = x.mean(1)
    phone = filt(m, 'highpass', 350)
    lv = lambda y, a, b: 20 * np.log10(np.sqrt((y[at(a):at(b)] ** 2).mean()) + 1e-9)
    for n, a, b in (('face', 0, 1.95), ('SCREAM', 2, 3.1), ('SILENCE 1', 3.14, 3.5), ('attack+fall', 3.5, 4.1), ('get up', 4.1, 5.6), ('door', 5.6, 6.6), ('run', 7, 9.7), ('look 1', 10.2, 12), ('run 2', 12.1, 14.1),
                    ('look 2', 14.3, 16), ('run 3', 16.1, 17), ('last slam', 17.1, 17.5), ('living', 17.6, 19.1), ('SILENCE 2', 19.15, 24.15), ('portrait', 24.3, 27), ('look up', 27.2, 30.8), ('question', 31.3, 37.7), ('fingers', 37.8, 39.9)):
        print('%-12s %6.1f dB | on a phone %6.1f dB | peak %.2f' % (n, lv(m, a, b), lv(phone, a, b), np.abs(x[at(a):at(b)]).max()))
    print('loop jump %.4f | samples at the limit %d | hands heard %d, steps %d' % (np.abs(x[0] - x[-1]).max(), (np.abs(x) >= .8399).sum(), len(hands()), len(film.STEPS) + len(film.FEET)))


if __name__ == '__main__':
    write(sys.argv[1])

"""Part 2: everything you hear, synthesised and timed by film2.py -> 48 kHz stereo WAV. No music.   zvuk2.py OUT.wav [bez-hlasu]

Three knocks at once, the door at its chain, the cold staircase. In his room a clock ticks: it stops when the one in bed smiles. Then nothing at all, until her neck grows."""
import os, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from scipy.signal import resample_poly
import film, film2
film.LEN = film2.LEN                                                        # sound.py takes its length from 'film'
import zvuk as z1
from zvuk import R, SR, N, T, add, at, both, clack, click, db, env, filt, hinge, knock, lift_door, loop_noise, modes, noise, sock, step, verb
import hlasy

A, B = {n: a for n, (a, b) in film2.SHOTS.items()}, {n: b for n, (a, b) in film2.SHOTS.items()}
G0, G1 = film2.GRIN
SILENT = ((G0 + .03, film2.NECK[0][0] - .005), (36.45, film2.LEN))


def crack(big=1.0, low=1.0):
    """A joint."""
    return both(modes(np.array((240, 520, 1150, 2300, 3900)) * low, (.018, .012, .008, .005, .003), (.9, 1, .9, .6, .4), .10, .12) * .55, noise(12, 900, 7000, 1.6), .9) * big * R.uniform(.7, 1.1)


def joints(t0, t1, n, first=.55, low=1.0):
    """Many joints one after another, faster and faster, as when you pull your fingers, only it does not end. -> when, how loud, how low"""
    x = (np.arange(n) + R.uniform(-.25, .25, n)) / n
    return [(t0 + (t1 - t0) * max(0, q) ** .8, first + (1 - first) * max(0, q), low * R.uniform(.75, 1.2)) for q in x]


def cloth(d, lo=300, hi=2600):
    n = int(d * SR)
    x = np.linspace(0, 1, n)
    return filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) * np.sin(np.pi * x) ** .8 * (.6 + .4 * np.sin(2 * np.pi * 23 * x * d + 3 * np.sin(9 * x)))


def slap(big=1.0):
    """A very large hand on carpet or on a wall."""
    return both(modes((62, 97, 151, 240), (.07, .055, .035, .02), (1, .9, .6, .3), .30, .06) * .6, noise(50, 250, 2400, 9), .55) * big


def breath(d, inhale=True, lo=500, hi=3400, throat=0.0):
    """Air through a mouth. throat: how much it rattles."""
    n = int(d * SR)
    x = np.linspace(0, 1, n)
    e = np.sin(np.pi * x ** (1.7 if inhale else .55)) ** 1.2
    y = filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) + .8 * filt(R.normal(0, 1, n), 'bandpass', (lo * 1.7, lo * 2.3))
    return y * e * (1 - throat + throat * (.5 + .5 * np.sign(np.sin(2 * np.pi * np.cumsum(27 + 14 * x) / SR))))


def bang(big=1.0):
    """Your own front door falls shut."""
    return both(modes((58, 83, 127, 194, 311, 507, 830), (.22, .19, .15, .10, .07, .045, .03), (1.2, 1.2, 1, .8, .6, .4, .3), .9, .03), noise(60, 200, 4800, 7), 1.0) * big


def rattle(d, big=1.0):
    """The chain."""
    y = np.zeros(int((d + .2) * SR))
    t = 0
    while t < d:
        q = modes((1850, 2790, 4120, 5600), (.030, .022, .015, .010), (1, .8, .6, .4), .12, .10) * R.uniform(.4, 1) * (1 - t / d) ** 1.3
        i = int(t * SR)
        y[i:i + len(q)] += q[:len(y) - i]
        t += R.uniform(.012, .034) * (1 + 1.5 * t / d)
    return y * big


def voices():
    out, duck = np.zeros((N, 2)), np.zeros(N)
    for name, t, g in film2.SAY:
        y, sr = z1.voice(name)
        y = resample_poly(hlasy.as_heard(name, y), 2, 1) * g
        add(out, t, y, 1.0, 0)
        duck[max(0, at(t - .05)):at(t + len(y) / SR + .05)] = 1
    k = int(.06 * SR)
    return out, np.convolve(duck, np.ones(k) / k, 'same')


def build(speak=True):
    room, near, stairs, his = (np.zeros((N, 2)) for _ in range(4))
    on = lambda *s: sum(env([(-1, 0), (A[n] - .03 if A[n] else -.5, 0), (A[n] + .03 if A[n] else -.4, 1), (B[n] - .03, 1), (B[n] + .03, 0), (99, 0)]) for n in s).clip(0, 1)
    # ---- the flat: fridge, air. It gets quieter as soon as she stands there
    fridge = sum(g * np.sin(2 * np.pi * f * T + p) for f, g, p in ((50, .5, 0), (100, 1, 1), (150, .35, 2), (200, .4, .5), (300, .2, 1.5))) * (1 + .12 * np.sin(2 * np.pi * 1.7 * T))
    near += ((fridge * .0075 + loop_noise(120, 700) * .0042) * (on('zrcadlo') + .7 * on('postel', 'alik', 'usmev') + .5 * on('retizek', 'otazka', 'dvere2')))[:, None]
    # ---- the hook: he knocks before you know where you are
    for i in range(3):
        add(near, .02 + i * .17, knock(1.15), .52, .1), add(room, .02 + i * .17, knock(), .30, .1)
    f0 = film2.FLICKER[0]
    for t, g in ((f0, .30), (f0 + .10, .20), (f0 + .15, .34)):
        add(near, t, noise(24, 1800, 8000, 2.4), g, 0)
    add(near, f0 + .09, crack(.8), .24, .15)                                # his head
    # ---- the door flies open, the chain holds it. Behind it the staircase, cold
    a, b = film2.SPRING
    add(near, a - .16, both(click(), clack(.8)), .46, .2), add(near, a - .02, hinge(.18, 60, 90), .40, .1)
    add(near, b - .01, both(clack(1.2), rattle(.55), .55), .62, .25), add(stairs, b - .01, lift_door(True), .12, 0)
    cold = on('retizek', 'otazka', 'dvere2', 'utek', 'vyber', 'zavira') + .10 * on('postel', 'alik', 'usmev')
    hum = sum(np.sin(2 * np.pi * f * T) / k for k, f in ((1, 100), (1.6, 200), (2, 300), (3, 600)))
    stairs += ((loop_noise(90, 420) * .0088 * (1 + .35 * np.sin(2 * np.pi * .37 * T)) + hum * .0030) * cold)[:, None]
    for t, d, g in ((3.35, .34, 1), (6.32, .28, .8), (9.70, .26, .7), (11.45, .32, .9), (17.62, .30, .8)):      # he shivers
        n = int(d * SR)
        x = np.linspace(0, 1, n)
        add(near, t, filt(R.normal(0, 1, n), 'bandpass', (900, 3200)) * np.sin(np.pi * x) ** 1.3 * (1 + .75 * np.sin(2 * np.pi * 11.5 * x * d)), .060 * g, .05)
    # ---- the clock in his room. Through the open door you hear it faintly at the front door too
    t, i = .30, 0
    while t < G0 - .05:
        g = 1.0 if on('postel', 'alik', 'usmev')[at(t)] > .5 else .35
        y = both(modes(((2350, 3480), (1980, 2960))[i % 2], (.010, .007), (1, .7), .05, .01), noise(8, 1500, 7000, 1.2), .5)
        add(his, t, y, .40 * g, -.35)
        t, i = t + .5, i + 1
    for t, g in ((7.02 - .22, .5), (12.02, .5)):                            # the bed under him
        add(his, t, hinge(.25, 30, 22), .16 * g, -.1)
    # ---- she unfolds. Two bursts of joints, something tears
    for (p, q, l), n in zip(film2.NECK, (9, 16)):
        for t, g, low in joints(p, q + .04, n):
            add(near, t, crack(g, low), .62, -.05), add(room, t, crack(g, low), .20, -.05)
        add(near, p, cloth(q - p + .15), .11, -.05)
    add(near, 21.34, crack(.5, 1.3), .30, 0)                                # one late one
    for t in (20.95, 21.62, 22.40, 22.53, 22.73, 22.80):                    # the lamp in the hall
        add(near, t, noise(22, 1800, 8000, 2), .26, 0), add(near, t + .07, noise(16, 1800, 8000, 2), .16, 0)
    p, q = film2.DARK                                                       # in the dark: the bed lets go of her, two hands on the carpet
    add(his, p + .01, hinge(.16, 70, 40), .42, -.1), add(near, p + .07, slap(1.0), .75, -.25), add(near, p + .15, slap(1.1), .80, .25)
    air = env([(0, 0), (22.8, 0), (23.0, 1), (26.98, 1.5), (27.0, 0), (99, 0)])
    near += (filt(R.normal(0, 1, N), 'bandpass', (260, 1100)) * .026 * air * (.55 + .45 * np.sin(2 * np.pi * .62 * T - 1.2)))[:, None]     # something large breathes
    for (p, q), n, low in (((23.05, 23.60), 15, .72), ((24.55, 25.08), 12, .62), ((25.42, 25.96), 17, .55)):
        for t, g, l in joints(p, q, n, .4, low):
            add(near, t, crack(g, l), .56, R.uniform(-.2, .2)), add(room, t, crack(g, l), .20, 0)
        add(near, p, cloth(q - p + .1, 160, 1500), .16, 0)
    for t, g, s in ((23.32, .55, -.1), (23.55, .60, .1), (24.86, .60, -.1), (25.10, .70, .1), (25.70, .75, -.1), (25.95, .80, .1)):       # her feet, bare, on wood
        add(near, t - .02, slap(g), .62, s), add(room, t - .02, slap(g), .25, s)
    for t, s in ((24.85, -.7), (25.02, .7), (25.72, -.75), (25.90, .75)):   # her hands on your wallpaper, left and right of you
        add(near, t - .02, slap(.8), .70, s), add(near, t, cloth(.12, 900, 5200), .07, s)
    add(near, 24.12, crack(1.2, .8), .72, 0), add(near, 24.20, crack(.8, 1.1), .50, 0)                                                     # the head tilts
    # ---- the face
    p, q = 26.38, 26.60
    for t, g, l in joints(p, q, 9, .7, .8):
        add(near, t, crack(g, l), .60, 0)
    n = int(.22 * SR)
    add(near, p, filt(R.normal(0, 1, n), 'bandpass', (120, 900)) * np.linspace(0, 1, n) ** 2, .42, 0)
    add(near, q - .03, slap(1.3), .85, 0), add(near, q - .03, both(noise(140, 500, 5200, 34), modes((420, 633, 947, 1410, 2120), (.10, .08, .06, .04, .03), (1, .9, .8, .6, .4), .35, .05), .30), .60, 0), add(near, q - .03, modes((41, 55, 82), (.30, .22, .12), (1, .8, .4), .45, .02), .42, 0)
    add(near, q - .02, breath(.42, True, 620, 3600, .55), .95, 0)           # she draws in the air, right in front of you. The cut takes the rest
    # ---- you run
    a = A['utek']
    add(stairs, a, lift_door(False), .34, .1), add(near, a, bang(.55), .52, .2)
    for i in range(8):
        t = a + .02 + i * film2.RUN['step']
        if t < B['utek'] + .12:
            add(stairs, t, step(1.2), .62, .12 if i % 2 else -.12)
    for t in (27.10, 27.42, 27.75, 28.08):
        add(near, t, sock(1.3), .60, 0)
    for i, t in enumerate(np.arange(27.05, 28.95, .31)):                    # out of breath: you
        add(near, t, breath(.24, i % 2 == 0, 700, 3000), .075, 0)
    for i, t in enumerate(np.arange(28.40, 31.1, .31)):                     # and he, higher
        add(near, t, breath(.22, i % 2 == 0, 1300, 5200), .040 * (1 if t < 29.1 or t > 30.6 else .5), .15)
    motor = sum(g * np.sin(2 * np.pi * f * T + i) for i, (f, g) in enumerate(((47, 1), (94, .9), (141, .6), (188, .5), (282, .35))))
    stairs += (motor * .0045 * on('vyber'))[:, None]                        # the lift waits
    for i in range(4):                                                      # and far down in the staircase something drips
        add(stairs, 28.55 + i * .74, modes((1240, 1890), (.03, .02), (1, .5), .1, .04), .05, -.5)
    # ---- the door
    (c0, c1), (s0, s1), (b0, b1) = film2.CLOSE, film2.SLIP, film2.SLAM
    add(stairs, c0, hinge(c1 - c0, 44, 20), .62, .05), add(near, c0, hinge(c1 - c0, 44, 20), .30, .05)
    for i in range(4):                                                      # four nails on the wood, one after another
        add(near, s0 + i * .035, both(modes((880, 1490, 2310), (.014, .010, .006), (1, .7, .5), .06, .08), noise(60, 1800, 6000, 18), .30), .30, .15)
    add(stairs, b1 - .02, bang(1.0), .42, 0), add(near, b1 - .02, bang(.95), .72, 0), add(near, b1 + .05, rattle(.30), .10, .1)
    add(near, film2.LOOKS - .10, hinge(.16, 24, 16), .20, 0)                # the floor behind the door: somebody steps up to the peephole
    # ---- rooms
    wide = near + verb(room, .35, 200, 3600, 5) * .5 + his * .8 + verb(his, .30, 300, 4200, 8) * .35 + stairs * .55 + verb(stairs, 1.7, 160, 3800, 6) * .75
    wide = np.tanh(wide * 1.35) / 1.35
    said, duck = voices()
    said = said * speak
    mix = wide * (1 - .50 * duck)[:, None] + said + verb(said, .3, 300, 3800, 9) * .05
    mix *= .80 / np.abs(mix).max()
    gate = np.ones(N)
    for a, b in SILENT:
        k = int((.025 if a < 30 else .150) * SR)
        gate[at(a):at(b)] = 0
        gate[at(a) - k:at(a)] *= np.linspace(1, 0, k)
    return np.clip(mix * gate[:, None], -.85, .85)


def write(path, speak=True):
    x = build(speak)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    m = x.mean(1)
    small = filt(m, 'highpass', 350)
    for n, a, b in (('knocks', 0, .55), ('door', 2.78, 3.2), ('staircase', 3.7, 4.3), ('clock', 9.4, 9.58), ('SILENCE', *SILENT[0]), ('neck 1', 20.75, 21.05), ('between', 21.1, 21.6), ('neck 2', 21.65, 22.05), ('dark', 22.6, 22.9),
                    ('stands up', 23.05, 23.62), ('still', 23.7, 24.1), ('tilt', 24.12, 24.3), ('the door', 24.55, 25.1), ('up', 25.42, 25.98), ('still', 26.1, 26.36), ('FACE', 26.55, 27.0), ('run', 27.0, 28.2), ('landing', 28.4, 29.2),
                    ('hinge', 31.55, 32.55), ('nails', 32.95, 33.1), ('SLAM', 33.2, 33.6), ('after', 33.6, 33.8), ('floor', 33.83, 34.05), ('end', *SILENT[1])):
        print('%-10s %6.1f dB | on a phone %6.1f dB | peak %.2f' % (n, db(m[at(a):at(b)]), db(small[at(a):at(b)]), np.abs(x[at(a):at(b)]).max()))
    for name, t, g in film2.SAY:
        y, sr = z1.voice(name)
        e = t + len(y) / sr
        print('%-13s %5.2f-%5.2f s, in "%s" to %.2f | %.1f dB, peak %.2f' % (name, t, e, film2.shot(t), B[film2.shot(t)], db(m[at(t):at(e)]), np.abs(x[at(t):at(e)]).max()))


if __name__ == '__main__':
    write(sys.argv[1], sys.argv[2:] != ['bez-hlasu'])

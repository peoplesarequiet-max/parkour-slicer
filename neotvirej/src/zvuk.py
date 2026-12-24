"""Part 1: everything you hear, synthesised and timed by film.py -> 48 kHz stereo WAV. No music.   zvuk.py OUT.wav

The buzzer, the flat at night, the line with the wind on it, the handset hitting the wall, snow, the lift, seven steps, a quiet knock, the handle of the front door.
Digital silence in SILENT: before he knocks, and all the time the arm comes. The voices lie in ../voice (hlasy.py)."""
import os, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from scipy.signal import resample_poly
import film                                                                 # must be loaded before sound.py, which takes its length from 'film'
sys.path.append(os.path.join(HERE, '..', '..', 'vent_horror', 'src'))
import sound as s1
from sound import N, SR, T, add, env, filt, loop_noise, modes, verb
import hlasy

R = s1.R = np.random.default_rng(66)
at = lambda t: int(t * SR)
A, B = {n: a for n, (a, b) in film.SHOTS.items()}, {n: b for n, (a, b) in film.SHOTS.items()}
SILENT = ((film.CLOSE[1] + .17, film.KNOCK - .02), (A['zrcadlo'], film.LEN))
db = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)


def noise(ms, lo, hi, decay):
    n = int(ms * SR / 1000)
    return filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) * np.exp(-np.arange(n) / (decay * SR / 1000))


def both(a, b, g=1.0):
    y = np.zeros(max(len(a), len(b)))
    y[:len(a)] += a
    y[:len(b)] += b * g
    return y


def click(big=1.0):
    """Hard plastic: a contact lets go."""
    return both(noise(22, 1400, 7000, 2.2), modes((1180, 2050, 3400), (.012, .009, .006), (1, .7, .5), .08, .05), .5) * big


def clack(big=1.0):
    """The handset against the wall."""
    return both(modes((310, 640, 1130, 1870, 2900), (.030, .024, .016, .011, .007), (1, 1, .8, .55, .35), .25, .06) * .5, noise(30, 500, 5200, 4), .7) * big


def sock(big=1.0):
    """You are in socks, the lino is old: a dull tap."""
    return both(modes((74, 128, 205), (.045, .032, .02), (1, .7, .35), .2, .08) * .5, noise(60, 180, 1100, 12), .28) * big * R.uniform(.85, 1.1)


def snow(big=1.0):
    """A boot in dry snow: many little cracks one after another."""
    n = int(.13 * SR)
    x = np.linspace(0, 1, n)
    grains = (R.uniform(0, 1, n) < .035 * np.sin(np.pi * x ** .7)) * R.uniform(.3, 1, n)
    return filt(np.convolve(grains, np.exp(-np.arange(140) / 28))[:n] - .1, 'bandpass', (900, 5200)) * big


def step(big=1.0):
    """A small boot on terrazzo, in an empty staircase."""
    return both(modes((168, 262, 415), (.030, .022, .014), (1, .8, .5), .16, .06) * .42, noise(26, 900, 5200, 4), .8) * big * R.uniform(.88, 1.08)


def knock(big=1.0):
    """A child's knuckles in a mitten on a flat door."""
    return both(modes((118, 196, 372, 615, 940), (.055, .042, .030, .022, .013), (.8, .9, 1, .8, .5), .35, .03), noise(16, 500, 2600, 4), .5) * big


def lift_door(close):
    y = both(modes((96, 171, 268, 431, 730, 1210), (.16, .13, .10, .07, .045, .03), (1, 1, .8, .6, .4, .25), .8, .03), noise(40, 500, 5200, 6), .9)
    return y if close else both(noise(20, 1500, 7000, 3), y * .35)


def hinge(d, f0, f1):
    """Stick and slip of a dry hinge."""
    n, t = int(d * SR), 0.0
    x = np.zeros(n + SR // 5)
    while t < d:
        x[int(t * SR)] += R.uniform(.5, 1) * np.sin(np.pi * t / d) ** .6
        t += R.uniform(.8, 1.2) / (f0 + (f1 - f0) * t / d)
    return np.convolve(x, modes((620, 980, 1710, 2600), (.018, .014, .010, .006), (1, .9, .6, .3), .12, .02))[:n + SR // 5] * .35


def voice(name):
    with wave.open(os.path.join(HERE, '..', 'voice', name + '.wav')) as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768, w.getframerate()


def tinny(y):
    """Out of a handset that hangs a room away."""
    return hlasy.band(y, 430, 3600, 2)


def voices():
    """-> what is said (stereo), and how much everything else has to give way (0..1)"""
    out, duck = np.zeros((N, 2)), np.zeros(N)
    for name, t, g in film.SAY:
        y, sr = voice(name)
        who = hlasy.LINES[name][0]
        if who == 'kuba':
            y = hlasy.phone(y)
            y = tinny(y) if name == 'p1_okno' else y
        y = resample_poly(y, 2, 1)
        y = y / np.sqrt(np.mean(y[np.abs(y) > .1 * np.abs(y).max()] ** 2)) * dict(you=.150, kuba=.165)[who] * g
        y = np.tanh(y * 1.7) / 1.7
        add(out, t, y, 1.0, dict(p1_okno=.22).get(name, 0))
        duck[max(0, at(t - .05)):at(t + len(y) / SR + .05)] = 1
    k = int(.06 * SR)
    return out, np.convolve(duck, np.ones(k) / k, 'same')


def swings():
    """When the falling handset hits the wall: whenever it swings through."""
    return ((10.56, 1.0), (10.80, .55), (11.05, .30), (11.52, .14))


def build():
    room, near, line, yard, stairs = (np.zeros((N, 2)) for _ in range(5))
    on = lambda *s: sum(env([(0, float(A[n] == 0)), (max(.001, A[n] - .03), float(A[n] == 0)), (A[n] + .03, 1), (B[n] - .03, 1), (B[n] + .03, 0), (film.LEN, 0)]) if B[n] < film.LEN else 0 for n in s).clip(0, 1)
    flat = on('zvonek', 'pokoj', 'zvedas', 'boty', 'visi', 'klika', 'nebo')
    # ---- the flat at night: the fridge in the kitchen, the air of the room
    fridge = sum(g * np.sin(2 * np.pi * f * T + p) for f, g, p in ((50, .5, 0), (100, 1, 1), (150, .35, 2), (200, .4, .5), (300, .2, 1.5))) * (1 + .12 * np.sin(2 * np.pi * 1.7 * T))
    near += ((fridge * .0075 + loop_noise(120, 700) * .0042) * (flat + .35 * on('okno')))[:, None]
    # ---- the buzzer. In his room you hear it from behind
    for a, b in film.RINGS:
        y = resample_poly(hlasy.buzz(b - a), 2, 1)
        cut = at(max(0, A['zvedas'] - a)) if a > 1 else 0
        far = filt(y, 'lowpass', 2100) * .42
        y = np.concatenate([far[:cut], y[cut:]])
        add(near, a, y, 1.0, 0)
        add(room, a, y, .25, 0)
    for t in (2.62, 2.98, 3.34):                                            # to his door
        add(near, t, sock(), .42, R.uniform(-.2, .2))
    for t in (4.74, 5.02):
        add(near, t, sock(), .42, .1)
    # ---- you pick up: the click, the line, the wind on it, a child breathing in the cold
    p = film.LIFT_[0]
    add(near, p - .01, click(), .62, .1), add(near, p + .10, clack(.4), .5, .15)
    talk = env([(0, 0), (p + .02, 0), (p + .05, 1), (10.33, 1), (10.45, .55), (B['okno'], .30), (B['okno'] + .02, 0), (film.LEN, 0)])
    talk *= 1 - .6 * on('okno')
    gust = 1 + .5 * np.sin(2 * np.pi * .43 * T + 2) + .3 * np.sin(2 * np.pi * 1.13 * T)
    line += ((hlasy_band(loop_noise(350, 1500), 380, 2600) * .0135 * gust + loop_noise(1500, 3200) * .0045 + .0040 * np.sign(np.sin(2 * np.pi * 100 * T))) * talk)[:, None]
    for t, d, g in ((8.14, .24, .8), (9.86, .22, .9), (10.12, .20, .8), (11.95, .30, .5), (12.55, .28, .5)):              # he shivers
        n = int(d * SR)
        x = np.linspace(0, 1, n)
        y = filt(R.normal(0, 1, n), 'bandpass', (900, 3000)) * np.sin(np.pi * x) ** 1.3 * (1 + .75 * np.sin(2 * np.pi * 11.5 * x * d))
        add(line, t, y, .085 * g, 0)
    # ---- you let it go
    for t, g in swings():
        add(near, t, clack(g), .62, .1), add(room, t, clack(g), .30, .1)
    n = int(.9 * SR)
    add(near, 10.42, filt(R.normal(0, 1, n), 'bandpass', (1700, 5200)) * (.5 + .5 * np.sin(2 * np.pi * 31 * np.arange(n) / SR)) * np.exp(-np.arange(n) / SR / .28), .035, .1)       # the cord
    for t in (11.35, 11.62, 11.90):                                         # to the window
        add(near, t, sock(), .38, .2)
    # ---- the yard, through the glass
    e = on('okno')
    yard += (loop_noise(110, 480) * .0125 * (1 + .4 * np.sin(2 * np.pi * .31 * T)) * e)[:, None]
    buzzing = sum(np.sin(2 * np.pi * f * T) / k for k, f in ((1, 100), (1.6, 200), (2, 300), (3, 600))) * .0045
    yard += (buzzing * e * np.array([film.lamp(t) for t in np.arange(0, film.LEN + 1, .01)])[np.minimum((T * 100).astype(int), int(film.LEN * 100))])[:, None]
    for a, g in ((0, 1), (.067, .6), (.20, 1)):                             # the lamp dies
        add(yard, film.LAMP_OUT + a, both(noise(18, 900, 5200, 2), modes((1650, 2730), (.05, .035), (1, .6), .2, .02), .25), .42 * g, -.15)
    step_, n_, _ = film.RUNS
    for j in range(n_ + 1):                                                 # he runs for the house, right under you
        t = film.RUN + (j + 1) * step_
        if t < B['okno']:
            add(yard, t, filt(snow(), 'lowpass', 2600), .34 + .035 * j, .05)
    # ---- the staircase, through the door: the motor starts by itself, the cabin comes up, stops
    a, b = film.ARRIVE
    motor = sum(g * np.sin(2 * np.pi * f * T * 1.0 + .8 * np.sin(2 * np.pi * 3.1 * T) + i) for i, (f, g) in enumerate(((47, 1), (94, .9), (141, .6), (188, .5), (282, .35), (376, .2))))
    e = env([(0, 0), (a - .45, 0), (a - .30, .5), (b - .5, 1), (b - .02, .9), (b + .05, 0), (film.LEN, 0)])
    stairs += ((motor * .030 + loop_noise(200, 1300) * .013 * (1 + .5 * np.sin(2 * np.pi * 8.2 * T))) * e)[:, None]
    stairs += (loop_noise(90, 420) * .0060 * on('dvere'))[:, None]
    add(stairs, a - .47, lift_door(False), .30, 0)                          # the relay
    add(stairs, b, lift_door(True), .22, 0)
    add(stairs, film.OPEN[0] - .03, lift_door(False), .26, -.05), add(stairs, film.OPEN[0] + .06, hinge(.85, 34, 58), .40, .05)
    step_, n_, _ = film.WALK
    for j in range(n_ + 1):
        add(stairs, film.STEP_OUT + (j + 1) * step_, step(), .30 + .050 * j, .10 if j % 2 else -.10)
    add(stairs, film.CLOSE[0] + .1, hinge(.95, 52, 30), .26, .05), add(stairs, film.CLOSE[1] - .02, lift_door(True), .30, 0)
    for i in range(3):                                                      # quiet, close
        add(near, film.KNOCK + i * .24, knock(), .20, 0), add(room, film.KNOCK + i * .24, knock(), .11, 0)
    # ---- the handle: slowly down, held, let go
    add(near, 25.50, hinge(.36, 26, 44), .30, .25), add(near, 25.86, clack(.5), .34, .25)
    add(near, film.BACK, both(click(), clack(.9)), .42, .1), add(room, film.BACK, clack(.9), .40, .1)
    for t in (25.90, 28.55):                                                # the lamp in the hall gives way
        add(near, t, noise(22, 1800, 8000, 2), .20, 0), add(near, t + .07, noise(16, 1800, 8000, 2), .14, 0)
    for t in (26.98, 27.42):
        add(near, t, sock(), .36, R.uniform(-.2, .2))
    # ---- rooms
    wide = near + verb(room, .35, 200, 3600, 5) * .5 + line + yard + stairs * .55 + verb(stairs, 1.7, 160, 3800, 6) * .75
    wide = np.tanh(wide * 1.35) / 1.35
    said, duck = voices()
    mix = wide * (1 - .55 * duck)[:, None] + said + verb(said, .3, 300, 3800, 9) * .05
    mix *= .80 / np.abs(mix).max()
    gate = np.ones(N)                                                       # silence is really silence
    for a, b in SILENT:
        k = int((.030 if a > 25 else .120) * SR)                            # the echo of the lift door dies away, it is not chopped off
        gate[at(a):at(b)] = 0
        gate[at(a) - k:at(a)] *= np.linspace(1, 0, k)
    return np.clip(mix * gate[:, None], -.85, .85)


def hlasy_band(y, lo, hi):
    return filt(y, 'bandpass', (lo, hi))


def write(path):
    x = build()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    m = x.mean(1)
    small = filt(m, 'highpass', 350)
    for n, a, b in (('buzzer', 0, .72), ('his room', 3, 3.18), ('buzzer 2', 5.1, 5.6), ('line', 7.75, 8.45), ('it falls', 10.4, 11.2), ('yard', 12.3, 13.3), ('lamp', 14.75, 15.05), ('runs', 15.4, 16.3), ('motor', 17.2, 18.9),
                    ('waits', 19.2, 19.7), ('door', 19.72, 20.7), ('steps', 21.5, 23.4), ('door shuts', 23.65, 23.79), ('SILENCE 1', *SILENT[0]), ('knock', 24.13, 24.9), ('handle', 25.5, 26.1), ('snaps back', 28.42, 28.62), ('SILENCE 2', *SILENT[1])):
        print('%-11s %6.1f dB | on a phone %6.1f dB | peak %.2f' % (n, db(m[at(a):at(b)]), db(small[at(a):at(b)]), np.abs(x[at(a):at(b)]).max()))
    said, _ = voices()
    for name, t, g in film.SAY:
        y, sr = voice(name)
        e = t + len(y) / sr
        print('%-9s %5.2f-%5.2f s, in "%s" | %.1f dB, peak %.2f' % (name, t, e, film.shot(t), db(m[at(t):at(e)]), np.abs(x[at(t):at(e)]).max()))


if __name__ == '__main__':
    write(sys.argv[1])

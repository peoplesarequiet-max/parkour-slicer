"""Everything you hear -> 48 kHz stereo WAV.      zvuk.py OUT.wav [bez-hudby | SONG.wav SECOND]

Without anything: with a dance beat made here, only to have something to dance to. bez-hudby: voice and effects only.
SONG.wav SECOND: a real song; that second of it (its drop) falls on the first beat of the dance."""
import os, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from scipy.signal import resample_poly
import film                                                                 # before sound.py, which takes its length from 'film'
sys.path.append(os.path.join(HERE, '..', '..', 'vent_horror', 'src'))
import sound as s1
from sound import N, SR, T, add, env, filt, loop_noise, modes, verb

R = s1.R = np.random.default_rng(12)
at = lambda t: int(t * SR)
Q = 60 / film.BPM                                                           # one beat
B = lambda b: film.DROP + b * Q
db = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
line = lambda d: np.arange(int(d * SR)) / SR
hz = lambda n: 440 * 2 ** ((n - 69) / 12)


def noise(d, lo, hi, decay):
    n = int(d * SR)
    return filt(R.normal(0, 1, n), 'bandpass', (lo, hi)) * np.exp(-np.arange(n) / (decay * SR))


def mix(*ys):
    y = np.zeros(max(len(a) for a in ys))
    for a in ys:
        y[:len(a)] += a
    return y


# ---------------------------------------------------------------- the monster and the town
def throat(d, f0, f1, rough, forms, seed=1):
    """Big vocal cords: pulses that never come quite in time, through a mouth."""
    g, n, x, t = np.random.default_rng(seed), int(d * SR), np.zeros(int(d * SR) + SR // 4), 0.0
    while t < d:
        k = t / d
        x[int(t * SR)] += g.uniform(1 - rough, 1)
        t += (1 + g.uniform(-rough, rough) * .35) / (f0 + (f1 - f0) * k)
    x += g.normal(0, .035 * rough, len(x))
    y = sum(a * filt(x, 'bandpass', (f * .84, f * 1.18)) for f, a in forms)
    return y[:n]


def roar():
    d, t = 1.0, line(1.0)
    y = throat(d, 74, 118, .8, ((210, 1.0), (520, .9), (1150, .55), (2500, .25)), 3) * 3 + throat(d, 51, 70, .9, ((120, 1.2), (300, .8)), 4) * 3
    return np.tanh(y * 9 * np.interp(t, (0, .10, .55, .80, 1.0), (0, .5, 1, 1, .6))) * .8


def growl(d=.9):
    return np.tanh(throat(d, 46, 38, .7, ((130, 1), (330, .7), (700, .25)), 5) * 16) * np.interp(line(d), (0, .2, d - .3, d), (0, 1, .8, 0))


def chomp():
    bang = np.sin(2 * np.pi * np.cumsum(np.interp(line(.35), (0, .05, .35), (190, 70, 42))) / SR) * np.exp(-line(.35) / .10)
    crunch = np.zeros(int(.35 * SR))
    for k in range(26):
        i = int(abs(R.normal(0, .06)) * SR)
        g = modes((R.uniform(700, 3600),), (R.uniform(.002, .006),), (1,), .03)
        crunch[i:i + len(g)] += g * R.uniform(.3, 1)
    return np.tanh(mix(bang * 1.3, crunch * .8, noise(.06, 900, 6000, .010) * 1.4) * 1.5)


def gulp():
    t = line(.24)
    return np.sin(2 * np.pi * np.cumsum(np.interp(t, (0, .06, .12, .24), (130, 330, 170, 95))) / SR) * np.interp(t, (0, .02, .07, .10, .13, .24), (0, 1, .5, .15, .9, 0))


def burp():
    d = .52
    return np.tanh(throat(d, 96, 62, .55, ((420, 1.0), (780, .8), (1700, .25)), 8) * 14) * np.interp(line(d), (0, .04, .30, d), (0, 1, .85, 0))


def drop(k=1.0):
    """The shoe falls over."""
    return mix(modes((150, 260, 410), (.03, .022, .014), (1, .7, .4), .15) * .8, noise(.03, 500, 3000, .006) * .7) * k


def clink(k=1.0):
    return modes((2750, 4310, 6080, 7900), (.09, .07, .05, .03), (1, .8, .5, .3), .35, .01) * .35 * k


def recorder(n, d, off=0.0):
    """The tune in the clerk's head, played by somebody on a plastic recorder, not well."""
    t = line(d)
    f = hz(n + off) * (1 + .010 * np.sin(2 * np.pi * 5.4 * t)) * np.interp(t, (0, .05), (.955, 1))
    p = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(p) + .22 * np.sin(2 * p) + .10 * np.sin(3 * p) + filt(R.normal(0, .10, len(t)), 'bandpass', (1200, 5200))) * np.interp(t, (0, .03, d - .05, d), (0, 1, .8, 0))


# ---------------------------------------------------------------- the beat
def kick(k=1.0):
    t = line(.30)
    return np.tanh((np.sin(2 * np.pi * np.cumsum(np.interp(t, (0, .012, .05, .3), (420, 150, 62, 46))) / SR) * np.exp(-t / .085) + .25 * noise(.30, 1800, 9000, .0025)) * 2.2) * k


def clap():
    y = np.zeros(int(.25 * SR))
    for d, a in ((0, .7), (.011, .8), (.023, 1.0)):
        g = noise(.22, 900, 7500, .008 if d < .02 else .060) * a
        y[int(d * SR):int(d * SR) + len(g)] += g[:len(y) - int(d * SR)]
    return y


def hat(open_=False):
    return filt(noise(.20 if open_ else .05, 6500, 15000, .055 if open_ else .010), 'highpass', 6000)


def bass(n0, n1, d):
    """An 808 that slides."""
    t = line(d)
    f = hz(np.interp(t, (0, d * .55, d * .80, d), (n0, n0, n1, n1)))
    y = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.4 * np.exp(-t / .010))) / SR)
    return np.tanh(y * 2.6) * np.interp(t, (0, .004, d * .8, d), (0, 1, .7, 0))


def box(n, d=.55):
    """A music box: every scary story has one."""
    f = hz(n)
    return modes((f, 2.0 * f, 3.01 * f, 5.4 * f), (.22, .15, .08, .03), (1, .45, .22, .14), d, .0008)


def squeeze(ns, d):
    """An accordion, because this is a Czech square."""
    t = line(d)
    y = np.zeros(len(t))
    for n in ns:
        for det in (-.07, .07):
            p = (hz(n + det) * t) % 1
            y += np.where(p < .32, 1, -.47) + .4 * (2 * p - 1)
    return filt(y, 'bandpass', (260, 5200)) * np.interp(t, (0, .018, d - .035, d), (0, 1, .85, 0)) / len(ns)


# F minor. My own tune: (step of 16, note)
TUNE = [((0, 77), (3, 80), (6, 79), (8, 77), (11, 72), (14, 75)), ((0, 77), (3, 80), (6, 84), (8, 82), (11, 80), (14, 79)), ((0, 77), (3, 80), (6, 79), (8, 77), (11, 72), (14, 75)), ((0, 73), (3, 75), (6, 76), (8, 77), (12, 77), (14, 84))]
ROOT = [(29, 29), (32, 27), (29, 25), (24, 28)]
CHORD = [(65, 68, 72), (68, 72, 75), (65, 68, 72), (64, 67, 70)]


def beat():
    low, top, tune = np.zeros((N, 2)), np.zeros((N, 2)), np.zeros((N, 2))
    s = Q / 4
    for bar in range(film.BEATS // 4):
        t0, part, m = B(bar * 4), bar // 2, bar % 4
        full = part in (0, 1, 4, 5)
        for i in (0, 4, 8, 11, 14) if m != 3 else (0, 4, 8, 10, 12, 14):
            add(low, t0 + i * s, kick(), .62)
        for i in (4, 12):
            add(top, t0 + i * s, clap(), .50)
        if m == 3:
            for j, i in enumerate((13, 14, 14.5, 15, 15.5)):
                add(top, t0 + i * s, clap(), .16 + .05 * j, .2)
        for i in range(0, 16, 2):
            add(top, t0 + i * s, hat(i % 4 == 2), .16 if i % 4 == 2 else .11, .25 if i % 4 else -.2)
        a, b = ROOT[m]
        add(low, t0, bass(a, a, 6.5 * s), .34), add(low, t0 + 8 * s, bass(a, b, 7.6 * s), .34)
        for i, n in TUNE[m]:
            add(tune, t0 + i * s, box(n), .26, .3 * np.sin(n)), add(tune, t0 + i * s, box(n + 12), .07, -.3)
        if full:
            for i in (2, 6, 10, 14):
                add(tune, t0 + i * s, squeeze(CHORD[m], 1.5 * s), .10, -.15)
        if part >= 2:
            for (i, n), nx in zip(TUNE[m], [q[0] for q in TUNE[m][1:]] + [16]):
                add(tune, t0 + i * s, squeeze((n - 12, n), (nx - i) * s * .85), .115, .1)
    add(low, B(film.BEATS), kick(), .7), add(top, B(film.BEATS), clap(), .6), add(low, B(film.BEATS), bass(29, 17, 1.2), .36)
    add(tune, B(film.BEATS), squeeze((53, 65, 68, 72), .30), .3)
    side = 1 - .45 * sum(np.exp(-np.clip(T - B(b), 0, None) / .07) * (T >= B(b)) for b in range(film.BEATS))[:, None].clip(0, 1)
    return low + (top + verb(top, .3, 900, 8000, 21) * .18) + (tune + verb(tune, .8, 300, 5000, 22) * .35) * side


def voice(name):
    with wave.open(os.path.join(HERE, '..', 'voice', name + '.wav')) as w:
        return resample_poly(np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768, SR, w.getframerate())


def hej(big=1.0):
    y = np.zeros(int(.6 * SR))
    for i, n in enumerate(('hej1', 'hej2', 'hej3', 'hej4')):
        a = voice(n)[:int(.55 * SR)]
        y[i * 260:i * 260 + len(a)] += a[:len(y) - i * 260]
    return y * big


def effects(music):
    fx, dry = np.zeros((N, 2)), np.zeros((N, 2))
    S, E = {n: a for n, (a, _) in film.SHOTS.items()}, film.END
    wind = loop_noise(180, 900)[:N]
    add(fx, 0, wind * env([(0, .5), (1.2, 1), (4.9, .8), (5.5, 0), (5.9, .35), (7.0, .35), (7.5, 0), (E, 0), (E + .2, .5), (film.LEN, .5)]), .030)
    # ---- it comes up behind the roofs: the ground shakes, some tiles rattle, a music box somewhere
    t = line(1.7)
    add(fx, .02, np.tanh(filt(R.normal(0, 1, len(t)), 'lowpass', 85) * 9) * np.interp(t, (0, .15, .9, 1.7), (0, 1, .7, 0)), .30)
    for k in range(16):
        add(fx, .15 + R.uniform(0, 1.1) ** 1.3, modes((R.uniform(700, 1500), R.uniform(1700, 2600)), (.02, .012), (1, .6), .08), R.uniform(.03, .10), R.uniform(-.6, .6))
    for i, n in enumerate((77, 80, 79, 72)):
        add(fx, .10 + i * .52, box(n, .9), .17, .3 * (-1) ** i)
    # ---- the clerk dances to a tune of his own
    for i, (n, d, off) in enumerate(((77, .20, 0), (80, .16, .35), (79, .22, -.2), (77, .14, 0), (72, .30, .5))):
        add(dry, 2.36 + (0, .24, .44, .72, .92)[i], recorder(n, d, off), .075, .15)
    for a, k in ((2.30, .6), (2.62, 1), (2.96, .8), (3.22, .9), (3.52, .7), (3.80, .9), (4.10, .8)):
        add(dry, a, drop(k * .5), .30, R.uniform(-.2, .2))
    add(fx, 3.45, growl(1.1), .22)
    # ---- the bite
    add(fx, 5.02, roar(), 1.5)
    add(dry, film.CHOMP - .01, chomp(), .62)
    add(dry, 6.12 + .15, drop(), .55, -.1), add(dry, 6.31, clink(), .50, .2), add(dry, 6.44, clink(.5), .5, .2)
    add(dry, 6.42 + .02, burp(), .72, 0)
    add(dry, 7.02, gulp(), .34)
    for a in (7.10, 7.30):
        add(dry, a, modes((240, 520, 1300), (.016, .012, .006), (1, .7, .3), .06), .30, .4 if a > 7.2 else -.4)               # its eyes move
    if music:
        t = line(film.DROP - 7.05)
        add(fx, 7.05, filt(R.normal(0, 1, len(t)), 'bandpass', (900, 9000)) * (t / t[-1]) ** 2.5, .16)
        for i in range(4):
            add(dry, film.DROP - (4 - i) * Q / 4, clap(), .14 + .07 * i)
        for b in range(4, film.BEATS, 8):
            add(dry, B(b + 3), hej(), .15)
    # ---- it points at you
    add(fx, E + .02, np.sin(2 * np.pi * 41 * line(.7)) * np.exp(-line(.7) / .09), .4)
    add(fx, E + 1.15, growl(.80), .24)
    return dry + fx + verb(fx, 1.1, 150, 4200, 23) * .30 + verb(dry, .5, 250, 4000, 24) * .16


def build(mode='beat', song=None, second=0.0):
    fx = effects(mode != 'nic')
    said, duck = np.zeros((N, 2)), np.zeros(N)
    for n, t in film.SAY:
        y = voice(n)
        add(said, t, y, 1.5 if n == 'm4' else 1.15)
        duck[at(t - .04):at(t + len(y) / SR + .04)] = 1
    k = int(.05 * SR)
    duck = np.convolve(duck, np.ones(k) / k, 'same')[:, None]
    m = np.zeros((N, 2))
    if mode == 'beat':
        m = beat()
        m *= .150 / np.sqrt((m[at(film.DROP):at(film.END)] ** 2).mean())
    elif mode == 'song':
        i, a = at(film.DROP) - int(second * SR), max(0, at(film.DROP) - int(second * SR))
        c = song[max(0, -i):][:N - a]
        m[a:a + len(c)] = c
        m *= (env([(0, .0), (film.DROP - .02, .0), (film.DROP, 1), (film.END + .10, 1), (film.END + .35, 0), (film.LEN, 0)]))[:, None]
        m *= .150 / np.sqrt((m[at(film.DROP):at(film.END)] ** 2).mean())
    y = fx * (1 - .45 * duck) + m + said + verb(said, .7, 250, 4200, 25) * .10
    y = np.tanh(y * 1.25) / 1.25
    quiet = np.ones(N)
    a, b = film.CHOMP + .28, 6.10                                           # after the bite: nothing at all
    quiet[at(a):at(b)] = 0
    quiet[at(a) - 2400:at(a)] *= np.linspace(1, 0, 2400)
    return y * quiet[:, None] * .84 / np.abs(y).max()


if __name__ == '__main__':
    mode, song, sec = 'beat', None, 0.0
    if sys.argv[2:] == ['bez-hudby']:
        mode = 'nic'
    elif len(sys.argv) > 3:
        with wave.open(sys.argv[2]) as w:
            song = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()) / 32768
            song = resample_poly(song[:, [0, -1]], SR, w.getframerate(), axis=0)
        mode, sec = 'song', float(sys.argv[3])
    x = build(mode, song, sec)
    with wave.open(sys.argv[1], 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    m = x.mean(1)
    for n, a, b in (('rising', 0, 2.2), ('clerk', 2.3, 3.4), ('roar', 4.95, 5.6), ('CHOMP', film.CHOMP - .01, film.CHOMP + .25), ('SILENCE', film.CHOMP + .28, 6.1), ('burp', 6.44, 6.95), ('dance 1', B(0), B(16)), ('dance 2', B(16), B(48)), ('end', film.END, film.LEN)):
        print('%-8s %6.1f dB | peak %.2f' % (n, db(m[at(a):at(b)]), np.abs(x[at(a):at(b)]).max()))

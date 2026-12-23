"""Everything you hear, synthesised from scratch and timed by film.py -> 48 kHz stereo WAV. No music.

AC hum, metal banging, vent crash, hand taps, one low drone, and the whispered lines from voice/ (made by voice.py). True digital silence at 14-17 s and 27.45-30 s."""
import os, sys, wave
import numpy as np
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt
import film

SR = 48000
N = int(film.LEN * SR)
T = np.arange(N) / SR
R = np.random.default_rng(7)
VOICE = 1.0


def filt(x, kind, f):
    return sosfilt(butter(2, np.asarray(f) / (SR / 2), kind, output='sos'), x)


def modes(freqs, decays, amps, dur, detune=.02):
    t = np.arange(int(dur * SR)) / SR
    y = sum(a * np.sin(2 * np.pi * f * (1 + R.uniform(-detune, detune)) * t + R.uniform(0, 6.28)) * np.exp(-t / d)
            for f, d, a in zip(freqs, decays, amps))
    return y


def add(buf, t, y, g=1.0, pan=0.0):
    i = int(t * SR)
    y = y[:max(0, N - i)]
    buf[i:i + len(y), 0] += y * g * np.sqrt((1 - pan) / 2) * 1.414
    buf[i:i + len(y), 1] += y * g * np.sqrt((1 + pan) / 2) * 1.414


def verb(x, dur, lo, hi, seed):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros_like(x)
    for c in (0, 1):
        ir = filt(r.normal(0, 1, n), 'bandpass', (lo, hi)) * np.exp(-np.arange(n) / SR / (dur / 5))
        out[:, c] = fftconvolve(x[:, c], ir / np.sqrt((ir ** 2).sum()))[:N]
    return out


def env(points):
    return np.interp(T, *zip(*points))


def loop_noise(lo, hi):
    """Band noise that is seamless across the loop."""
    s = np.fft.rfft(R.normal(0, 1, N))
    f = np.fft.rfftfreq(N, 1 / SR)
    s *= np.exp(-np.maximum(0, lo - f) / (lo * .3)) * np.exp(-np.maximum(0, f - hi) / (hi * .35))
    y = np.fft.irfft(s, N)
    return y / np.abs(y).std()


def metal_hit(size=1.0, bright=1.0):
    f = np.array((142, 233, 377, 561, 842, 1190, 1730, 2480, 3650, 5200)) / size
    y = modes(f, np.array((.20, .17, .13, .11, .085, .07, .05, .04, .028, .018)) * size, np.array((1, .9, .8, .75, .6, .5, .42, .32, .22, .14)), .9, .035)
    n = int(.012 * SR)
    y[:n] += R.normal(0, 1.6, n) * np.exp(-np.arange(n) / (.0025 * SR))
    return y * .22 * bright


def narration():
    """The whispered lines, close and dry, plus how far everything else steps back while they are heard."""
    v, duck = np.zeros(N), np.zeros(N)
    for name, t in film.SAY:
        with wave.open(os.path.join(film.HERE, '..', 'voice', name + '.wav')) as w:
            y = resample_poly(np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768, SR, w.getframerate())
        i = int(t * SR)
        v[i:i + len(y)] += y
        duck[max(0, i - int(.10 * SR)):i + len(y)] = 1
    k = np.hanning(int(.30 * SR))                                           # circular, so the loop point stays smooth
    duck = np.fft.irfft(np.fft.rfft(duck) * np.fft.rfft(np.pad(k / k.sum(), (0, N - len(k)))), N)
    return v, np.clip(np.roll(duck, -len(k) // 2), 0, 1)


def build():
    mix = np.zeros((N, 2))
    L = film.LEN
    # ---- AC hum: whole numbers of cycles in the film, so it runs straight through the loop point
    hum = sum(a * np.sin(2 * np.pi * f * T + p) for f, a, p in ((60, .55, 0), (120, 1, 1), (180, .35, 2), (240, .5, .5), (360, .22, 3), (480, .10, 1)))
    hum *= 1 + .10 * np.sin(2 * np.pi * 6 / L * T) + .05 * np.sin(2 * np.pi * 37 / L * T)
    h_env = env([(0, 1), (13.0, 1), (13.05, .55), (13.6, .35), (13.98, 0), (L - 1.7, 0), (L - .1, 1), (L, 1)])
    for c in (0, 1):
        air = loop_noise(160, 900)
        mix[:, c] += (hum * .024 + air * .015) * h_env
    # ---- one low drone (its upper partials keep it audible on a phone speaker)
    dr = np.zeros(N)
    for f, a in ((41, 1), (43.5, .8), (82, .8), (87, .6), (123.03125, .5), (164, .35), (174.0, .34), (246.0625, .34), (261.0, .30), (328, .24), (348.03125, .20), (492, .09)):
        f = round(f * L) / L
        dr += a * np.sin(2 * np.pi * f * T + 1.7 * np.sin(2 * np.pi * 5 / L * T))
    d_env = env([(0, .62), (1.5, 1), (1.79, 1), (1.80, 0), (17.0, 0), (17.6, .12), (20, .62), (26.6, 1), (27.36, .9), (27.45, 0), (30.0, 0),
                 (30.02, .35), (L, .62)])
    dr *= .055 * d_env
    mix += dr[:, None]
    # ---- hook: fingertips ticking and scraping on the slats
    hook = np.zeros((N, 2))
    for n, t0 in enumerate((.04, .55)):
        for f in range(4):
            add(hook, t0 + .50 + .055 * f + R.uniform(0, .01), metal_hit(.45), .16, (-.3, .3)[n])
        m = int(.42 * SR)
        sc = filt(R.normal(0, 1, m), 'bandpass', (1700, 4200)) * np.sin(np.pi * np.arange(m) / m) ** 2 * (1 + .8 * np.sin(np.arange(m) / SR * 2 * np.pi * 31))
        add(hook, t0 + .08, sc, .05, (-.3, .3)[n])
    for t in np.arange(1.30, 1.78, .06):
        add(hook, t, metal_hit(.7), .10 + .25 * (t - 1.3), 0)
    # ---- banging in the duct: starts muffled and far, ends bright and right there
    near, far = np.zeros((N, 2)), np.zeros((N, 2))
    for t, g in film.BANGS:
        k = min(1, max(0, (t - 6) / 7))
        y = metal_hit(R.uniform(.9, 1.35), 1)
        y = filt(y, 'lowpass', 420 * (22 ** k))
        g_ = .035 + .95 * g
        add(near, t, y, g_ * k ** .8, -.18)
        add(far, t, y, g_ * (1 - .55 * k), -.12)
    # ---- the cover: tears off, hits on an edge, slaps flat, rattles out
    add(near, film.BREAK, metal_hit(1.7), 1.5, -.15)
    m = int(.22 * SR)
    add(near, film.BREAK, filt(R.normal(0, 1, m), 'bandpass', (900, 5200)) * np.exp(-np.arange(m) / (.06 * SR)), .30, -.1)
    crash = np.zeros((N, 2))
    for dt, g, sz in ((0, 1.9, 1.25), (.012, 1.2, .8), (.121, 1.7, 1.45), (.128, 1.0, .7), (.245, .8, 1.0), (.29, .4, .8), (.325, .26, .8), (.35, .16, .7)):
        add(crash, film.LAND + dt, metal_hit(sz, 1.25), g, .05)
    m = int(.16 * SR)
    add(crash, film.LAND, filt(R.normal(0, 1, m), 'lowpass', 210) * np.exp(-np.arange(m) / (.035 * SR)), 2.2, 0)
    mix += hook + verb(hook, .35, 500, 6000, 1) * .25
    mix += near * .85 + verb(near, .45, 180, 5000, 2) * .32
    mix += verb(far, .95, 130, 1500, 3) * .75
    mix += crash * 1.15 + verb(crash, .5, 200, 6000, 4) * .30
    # ---- hands: every tap is a real footfall from the crawl, voiced by what it lands on
    taps = np.zeros((N, 2))
    for i in range(6):
        for t0, t1, h in film.crawl.steps[i]:
            if not 17 < t1 < film.GONE - .05:
                continue
            p = np.asarray(h[0])
            dist = np.linalg.norm(p - np.array(film.room.CAM))
            kind = 'floor' if p[2] < .1 else ('ceil' if p[2] > film.H - .1 else 'wall')
            fr, lp = dict(floor=((74, 118, 196, 330), 2600), ceil=((128, 205, 340, 560), 3400), wall=((98, 160, 262, 430), 3000))[kind]
            y = modes(fr, (.050, .040, .028, .018), (1, .8, .6, .4), .3, .06) * .5
            for f in range(4):                                              # palm, then fingertips
                j, n = int((.004 + .009 * f + R.uniform(0, .004)) * SR), int(.010 * SR)
                y[j:j + n] += R.normal(0, .55, n) * np.exp(-np.arange(n) / (.0018 * SR))
            y = filt(y, 'lowpass', lp)
            yaw = np.degrees(np.arctan2(p[1] - film.room.CAM[1], p[0] - film.room.CAM[0]))
            add(taps, t1 - .012, y, 1.0 * R.uniform(.75, 1.1) * min(1.15, (2.6 / dist) ** 1.1), float(np.clip((22 - yaw) / 45, -.6, .6)))
    mix += taps + verb(taps, .38, 160, 3800, 5) * .30
    # ---- levels, then hard gates so silence is really silence
    mix = np.tanh(mix * .80)
    mix *= .80 / np.abs(mix).max()
    v, duck = narration()
    mix = mix * (1 - .62 * duck)[:, None] + v[:, None] * VOICE
    gate = np.ones(N)
    for a, b in ((film.SILENCE, 17.0), (film.GONE, film.BLACK)):
        gate[int(a * SR):int(b * SR)] = 0
        k = int(.018 * SR)
        gate[int(a * SR) - k:int(a * SR)] *= np.linspace(1, 0, k)
    mix *= gate[:, None]
    return np.clip(mix, -.84, .84)


def write(path):
    x = build()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    db = lambda a, b: 20 * np.log10(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)
    for n, a, b in (('hook', 0, 1.8), ('hum only', 2.2, 6), ('bangs far', 6.2, 8), ('bangs mid', 9, 10.5), ('bangs near', 12, 13), ('crash', 13.55, 13.9),
                    ('SILENCE', 14, 17), ('peek', 18, 20), ('crawl', 20, 27.3), ('SILENCE 2', film.GONE, 30), ('whisper 1', .1, 1.75), ('whisper 2', 2.1, 5.9), ('whisper 3', 30.2, 36.9)):
        print('%-11s %6.1f dB' % (n, db(a, b)))
    print('loop jump %.4f' % np.abs(x[0] - x[-1]).max(), '| peak %.2f' % np.abs(x).max())


if __name__ == '__main__':
    write(sys.argv[1])

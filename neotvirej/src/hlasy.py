"""The Czech voices of part 1 -> voice/p1_*.wav (24 kHz mono), and the approved sample.      hlasy.py MODELDIR OUTDIR [NAME ...]

MODELDIR holds Supertonic 3 (huggingface.co/Supertone/supertonic-3: config.json, onnx/, voice_styles/). Needs: supertonic onnxruntime numpy scipy pyworld.
You = voice M5 without its vocal cords (whisper of vent_horror/src/voice.py). Kuba = F3, 13 % smaller; the intercom is added on top with phone()."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vent_horror', 'src'))
import numpy as np
from scipy.signal import butter, resample, resample_poly, sosfiltfilt
import voice as V

SR = V.SR
#        who, text, speed, which take, how it is acted (act), longest pause.   The takes: the clearest of 6 to 8, heard by a Czech speech recogniser inside the finished soundtrack
LINES = {'p1_zvoni': ('you', 'Dole zvoní brácha.', 1.05, 105, {}, 0),
         'p1_spi': ('you', 'Jenže brácha spí.', .95, 104, {}, 0),
         'p1_ja': ('kuba', 'To jsem já. Otevři mi!', .893, 102, {}, .20),    # in one go: short words on their own come out unclear
         'p1_zima': ('kuba', 'Je mi zima. Prosím!', .957, 107, dict(shiver=.28), 0),      # with a comma "zima" comes out as "zema"
         'p1_okno': ('kuba', 'Vidím tě v okně.', .915, 103, dict(flat=.5), 0),
         'p1_volba': ('you', 'Otevřít, nebo vzbudit bráchu?', .988, 103, {}, 0),
         'p1_co': ('you', 'Co uděláš?', .88 * .94, 102, {}, 0),
         # part 2. klek = whoever lies in Kuba's bed: his voice, far too calm. skrz = your own voice, from behind your own door
         'p2_rozhodli': ('you', 'Rozhodli jste: otevřít.', 1.0, 103, {}, 0),
         'p2_kdo': ('kuba', 'Kdo to spí v mojí posteli?', .92, 101, {}, 0),
         'p2_nepoustej': ('klek', 'Nepouštěj ho. To nejsem já.', .90, 102, dict(flat=.35), .30),
         'p2_pes': ('you', 'Jak se jmenuje náš pes?', .95, 103, {}, 0),
         'p2_alik': ('klek', 'Alík. Jmenuje se Alík.', .85, 112, dict(flat=.5), 0),
         'p2_nemame': ('kuba', 'My přece žádnýho psa nemáme.', .92, 105, {}, 0),
         'p2_volba': ('you', 'Výtah, nebo schody?', .95, 103, {}, 0),
         'p2_ja': ('skrz', 'To jsem já. Otevři mi.', .88, 101, {}, .30)}


def band(y, lo, hi, order=3):
    return sosfiltfilt(butter(order, [lo / (SR / 2), hi / (SR / 2)], 'bandpass', output='sos'), y)


def say(tts, voice, text, speed, steps=16):
    y, _ = tts.synthesize(text, voice_style=tts.get_voice_style(voice), lang='cs', total_steps=steps, speed=speed)
    y = resample_poly(np.asarray(y).ravel().astype(float), SR, 44100)
    a = np.where(np.abs(y) > .02 * np.abs(y).max())[0]
    return np.pad(y[a[0]:a[-1]], int(.04 * SR))


def you(tts, text, speed):
    return V.polish(V.whisper(say(tts, 'M5', text, speed)))


def kuba(tts, text, speed, small=1.13):
    y = say(tts, 'F3', text, speed / small)                                 # a smaller body: pitch and mouth go up together, the tempo stays
    y = resample(y, int(len(y) / small))
    return y / np.sqrt((y ** 2).mean()) * .12


def phone(y):
    """Through the little loudspeaker of the intercom. More distortion than this, and nobody understands him."""
    return np.tanh(band(y, 250, 4300, 2) * 3) / 3 * .8


def tinny(y):
    """Out of a handset that hangs a room away."""
    return band(y, 400, 4200, 2)


def as_heard(name, y):
    """A recorded line as it goes into the soundtrack, still at 24 kHz: through the intercom if it is Kuba, and as loud as it has to be."""
    who = LINES[name][0]
    if name[:2] == 'p2':                                                    # no intercom any more: he stands in front of you
        y = band(y, *dict(kuba=(110, 9500), klek=(140, 5200), you=(60, 11000), skrz=(170, 3300))[who], 2)
    elif who == 'kuba':
        y = phone(y)
        y = tinny(y) if name == 'p1_okno' else y
    y = y / np.sqrt(np.mean(y[np.abs(y) > .1 * np.abs(y).max()] ** 2)) * dict(you=.150, kuba=.165, klek=.140, skrz=.150)[who]
    return np.tanh(y * 1.7) / 1.7


def act(y, flat=1.0, shiver=0.0, seed=1):
    """How it is said. flat < 1: the melody goes out of the voice, he says it far too calmly. shiver: his jaw trembles with cold (pitch and loudness, about 8 times a second)."""
    import pyworld as pw
    x = np.ascontiguousarray(y, float)
    f, t = pw.harvest(x, SR, f0_floor=120, f0_ceil=700, frame_period=5)
    sp, ap = pw.cheaptrick(x, f, t, SR), pw.d4c(x, f, t, SR)
    v = f > 0
    mid = np.median(f[v])
    g = np.random.default_rng(seed)
    n = len(f)
    wob = np.sin(2 * np.pi * np.cumsum(8.2 + 1.6 * np.interp(np.arange(n), np.arange(0, n + 20, 20), g.normal(0, 1, n // 20 + 1 + (n % 20 > 0) + (n % 20 == 0))[:len(np.arange(0, n + 20, 20))])) * .005)
    f = np.where(v, mid * (np.maximum(f, 1) / mid) ** flat * (1 + .045 * shiver * wob), 0)
    z = pw.synthesize(f, sp, ap, SR, 5)[:len(y)]
    return z * (1 + .42 * shiver * np.interp(np.arange(len(z)), np.arange(n) * SR * .005, wob))


def shorter(y, pause):
    """The longest silence in it cut down to so many seconds."""
    k = int(.02 * SR)
    q = np.concatenate([[0], np.sqrt(np.convolve(y ** 2, np.ones(k) / k, 'same')) < .07 * np.abs(y).max() * .5, [0]]).astype(int)
    a, b = np.where(np.diff(q) == 1)[0], np.where(np.diff(q) == -1)[0]
    i = np.argmax(b - a)
    cut = b[i] - a[i] - int(pause * SR)
    if cut <= 0:
        return y
    m, f = (a[i] + b[i]) // 2, int(.01 * SR)
    l, r = y[:m - cut // 2 + f].copy(), y[m - cut // 2 + cut - f:].copy()
    w = np.linspace(0, 1, 2 * f)
    l[-2 * f:] = l[-2 * f:] * (1 - w) + r[:2 * f] * w
    return np.concatenate([l, r[2 * f:]])


def buzz(d):
    """The ring. A 50 Hz rattle was heard as something very different; this one is heard as a telephone bell."""
    n, g = int(d * SR), np.random.default_rng(5)
    t = np.arange(n) / SR
    gate = np.convolve(((t * 25) % 1 < .5).astype(float), np.hanning(25) / np.hanning(25).sum(), 'same')
    x = np.sign(np.sin(2 * np.pi * 520 * t)) + .5 * np.sign(np.sin(2 * np.pi * 781.6 * t))
    x = band(x * (.25 + .75 * gate) + g.normal(0, .08, n), 400, 6000)
    x += .5 * sum(np.sin(2 * np.pi * f * t + p) for f, p in ((2210, 0), (3170, 1), (4480, 2))) * (.3 + .7 * gate)
    return x * np.minimum(1, np.minimum(t / .006, (d - t) / .03)) / np.abs(x).max() * .42


if __name__ == '__main__':
    from supertonic import TTS
    tts, out = TTS(model_dir=sys.argv[1], auto_download=False), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for name, (who, text, speed, take, how, pause) in LINES.items():
        if sys.argv[3:] and name not in sys.argv[3:]:
            continue
        np.random.seed(take)                                                # the same take every time
        y = {'you': you, 'kuba': kuba, 'klek': kuba, 'skrz': you}[who](tts, text, speed)
        y = act(y, **how) if how else y
        y = shorter(y, pause) if pause else y
        y = y / np.abs(y).max() * .7 if who in ('kuba', 'klek') else y
        V.save(os.path.join(out, name + '.wav'), y)
        print('%-9s %.2f s | %s' % (name, len(y) / SR, text))

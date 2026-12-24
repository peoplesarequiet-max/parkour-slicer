"""The Czech voices of part 1 -> voice/p1_*.wav (24 kHz mono), and the approved sample.      hlasy.py MODELDIR OUTDIR [NAME ...]

MODELDIR holds Supertonic 3 (huggingface.co/Supertone/supertonic-3: config.json, onnx/, voice_styles/). Needs: supertonic onnxruntime numpy scipy.
You = voice M5 without its vocal cords (whisper of vent_horror/src/voice.py). Kuba = F3, 13 % smaller; the intercom is added on top with phone()."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vent_horror', 'src'))
import numpy as np
from scipy.signal import butter, resample, resample_poly, sosfiltfilt
import voice as V

SR = V.SR
#        who, text, speed
LINES = {'p1_zvoni': ('you', 'Dole zvoní brácha.', 1.05),
         'p1_spi': ('you', 'Jenže brácha spí.', .95),
         'p1_ja': ('kuba', 'To jsem já. Otevři mi.', .95),                   # in one go: short words on their own come out unclear
         'p1_zima': ('kuba', 'Je mi zima, prosím.', .95),
         'p1_okno': ('kuba', 'Vidím tě v okně.', .88),
         'p1_volba': ('you', 'Otevřít, nebo vzbudit bráchu?', .95),
         'p1_co': ('you', 'Co uděláš?', .88)}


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
    return np.tanh(band(y, 280, 3600, 2) * 3) / 3 * .8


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
    for name, (who, text, speed) in LINES.items():
        if sys.argv[3:] and name not in sys.argv[3:]:
            continue
        y = {'you': you, 'kuba': kuba}[who](tts, text, speed)
        V.save(os.path.join(out, name + '.wav'), y)
        print('%-9s %.2f s | %s' % (name, len(y) / SR, text))

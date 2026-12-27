"""The narrator.   hlas.py MODELDIR OUTDIR VOICE SEED [NAME...]      MODELDIR: Supertonic 3, as in neotvirej/src/hlasy.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'neotvirej', 'src'), os.path.join(HERE, '..', '..', 'vent_horror', 'src')]
import numpy as np
from scipy.signal import resample
import hlasy as H
import voice as V

LINES = dict(m1=('V tomhle městě je monstrum.', .95), m2=('Když se mu nelíbí, jak tancuješ,', 1.0), m3=('tak tě sní!', .82), m4=('A teď ty.', .80))
TOWN = dict(hej1=('M1', 1.0), hej2=('F1', 1.0), hej3=('F3', 1.08), hej4=('M4', 1.0))                    # four of them shout


def make(tts, voice, name, seed, deep=1.05):
    """deep: a bigger body, so it sounds like somebody who tells scary stories."""
    text, speed = LINES[name]
    np.random.seed(seed)
    y = H.say(tts, voice, text, speed * deep)
    y = resample(y, int(len(y) * deep))
    y = y / np.sqrt(np.mean(y[np.abs(y) > .1 * np.abs(y).max()] ** 2)) * .16
    return np.tanh(y * 1.6) / 1.6


if __name__ == '__main__':
    from supertonic import TTS
    tts = TTS(model_dir=sys.argv[1], auto_download=False)
    os.makedirs(sys.argv[2], exist_ok=True)
    for n in sys.argv[5:] or LINES:
        y = make(tts, sys.argv[3], n, int(sys.argv[4]))
        V.save(os.path.join(sys.argv[2], n + '.wav'), y)
        print(n, '%.2f s' % (len(y) / H.SR))
    for n, (v, k) in TOWN.items() if not sys.argv[5:] else ():
        np.random.seed(5)
        y = H.say(tts, v, 'Hej!', .95 / k)
        y = resample(y, int(len(y) / k))
        V.save(os.path.join(sys.argv[2], n + '.wav'), y / np.abs(y).max() * .7)
        print(n, '%.2f s' % (len(y) / H.SR))

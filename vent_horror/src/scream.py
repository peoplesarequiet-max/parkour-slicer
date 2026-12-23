"""The scream of part 3 -> voice/p3_help.wav (24 kHz mono).   scream.py MODEL.onnx VOICEDIR OUT.wav [TAKE]

A speaking voice (Kokoro) says "Help!", then the voice is taken apart (WORLD vocoder: pitch, mouth shape, breath) and put back together as
a scream: pitch far up with a break at the end, the vowel held, a wider open mouth, a tight throat (more high tones) and roughness, the
fast 30-150 Hz flutter that makes the ear hear a scream as alarm. Needs: onnxruntime kokoro-onnx pyworld numpy scipy."""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfilt, sosfiltfilt
import voice as V

SR = V.SR
#        voice, words, speed, peak pitch (Hz), held for (s), mouth (formants up), roughness, breath, the voice cracks near the end
TAKES = {'n': ('af_heart+am_michael', 'Help!', .80, 520, 1.05, 1.12, .75, .34, True),        # half a woman's, half a man's voice: the viewer can be anyone
         'm': ('af_bella+am_michael', 'Help!', .80, 470, .90, 1.10, .85, .38, False),
         'c': ('af_bella', 'Help!', .80, 560, 1.10, 1.07, .80, .38, True),
         'b': ('am_michael', 'Help!', .80, 430, 1.00, 1.14, .80, .32, True)}


def scream(y, peak, hold, mouth, rough, breath, crack, seed=4):
    import pyworld as pw
    r = np.random.default_rng(seed)
    y = np.ascontiguousarray(y / np.abs(y).max() * .7, dtype=np.float64)
    f0, t = pw.harvest(y, SR, f0_floor=70, f0_ceil=600)
    sp, ap = pw.cheaptrick(y, f0, t, SR), pw.d4c(y, f0, t, SR)
    on = np.where(f0 > 0)[0]
    a, b = on[0], on[-1] + 1                                                # the voiced part: e and l
    e = np.array([sp[i].sum() for i in range(len(f0))])
    core = a + int(np.argmax(gaussian_filter1d(e[a:b], 3)))                 # the loudest moment of the vowel is the part that is held
    # ---- a new clock: h a little longer, the vowel held, l and p as spoken
    lead = np.linspace(0, core, int(core * 1.05))
    n = max(4, int(hold / .005 - (core - a) - (b - core)))
    held = core + 3 * np.sin(np.linspace(0, 2.2 * np.pi, n)) + np.linspace(0, .22 * (b - core), n)
    tail = np.linspace(held[-1], len(f0) - 1, len(f0) - core)
    clock = np.clip(np.r_[lead, held, tail], 0, len(f0) - 1)
    i0 = np.floor(clock).astype(int)
    i1, w = np.minimum(i0 + 1, len(f0) - 1), (clock - i0)[:, None]
    S = np.exp(np.log(sp[i0]) * (1 - w) + np.log(sp[i1]) * w)
    P = ap[i0] * (1 - w) + ap[i1] * w
    von = f0[np.round(clock).astype(int)] > 0
    # ---- pitch: leaps up, hangs there trembling, tears and drops
    k = np.where(von)[0]
    x = np.zeros(len(clock))
    x[k[0]:k[-1] + 1] = np.linspace(0, 1, k[-1] + 1 - k[0])
    shape = np.interp(x, [0, .05, .14, .26, .42, .58, .72, .84, .93, 1], [.50, .82, 1.05, .985, 1.0, 1.045, .97, .86, .72, .50])
    if crack:                                                               # the voice tips over into the register below and catches itself
        shape = shape * np.interp(x, [0, .735, .75, .805, .82, 1], [1, 1, .56, .54, .97, 1])
    wob = gaussian_filter1d(r.normal(0, 1, len(x)), 2.0)
    slow = gaussian_filter1d(r.normal(0, 1, len(x)), 9.0)
    F = peak * shape * (1 + .013 * wob / wob.std() + .024 * slow / slow.std() + .014 * np.sin(2 * np.pi * 6.7 * .005 * np.arange(len(x))) * x)
    F[~von] = 0
    # ---- mouth wide open and throat tight: formants move up, high tones gain on the low ones
    f = np.linspace(0, SR / 2, S.shape[1])
    src = np.clip(f / mouth, 0, SR / 2)
    S = np.array([np.exp(np.interp(src, f, np.log(q))) for q in S])
    tilt = 10 ** (np.interp(f, [0, 300, 900, 1500, 3200, 4500, 8000, 12000], [-16, -10, 0, 7, 12, 10, 4, 0]) / 10)
    S = np.where(von[:, None], S * tilt, S * 1.6)
    P = np.clip(P + np.where(von[:, None], breath * np.interp(f, [0, 1200, 3000, 12000], [0, .15, .8, 1.0]) * (.55 + .45 * x[:, None]), 0), 0, 1)
    z = pw.synthesize(F, np.ascontiguousarray(S), np.ascontiguousarray(P), SR)
    # ---- roughness: the cords flutter and double, strongest once the scream is up and again as it breaks
    m = np.arange(len(z)) / SR
    X = np.interp(m, .005 * np.arange(len(x)), x)
    A = np.interp(X, [0, .08, .16, .30, .42, .55, .70, .85, 1], [0, .7, 1.0, .55, .75, 1.0, .8, 1.0, 1.0]) * rough          # comes and goes
    fl = np.cumsum(72 + 14 * np.interp(m, .05 * np.arange(200), r.normal(0, 1, 200))) / SR
    half = np.cumsum(np.interp(m, .005 * np.arange(len(F)), F) / 2) / SR
    z = z * (1 - A * .62 * (.5 + .5 * np.sin(2 * np.pi * fl)) - A * .34 * (.5 + .5 * np.sin(2 * np.pi * half)))
    e = np.sqrt(np.convolve(z ** 2, np.ones(960) / 960, 'same')) + 1e-4     # one loud, even shout
    z = z * (e / e.max()) ** -.60
    z = sosfiltfilt(butter(2, 180 / (SR / 2), 'highpass', output='sos'), z)
    z = np.tanh(2.6 * z / np.abs(z).max())                                  # driven, as a throat (and a microphone) would be
    z = sosfilt(butter(2, 9500 / (SR / 2), output='sos'), z)
    shake = gaussian_filter1d(r.normal(0, 1, len(x)), 6.0)                  # and only then its own swell: bursts out, sags, pushes once more, dies
    swell = np.interp(x, [0, .06, .14, .32, .46, .58, .74, .88, 1], [.55, .9, 1, .80, .78, .92, .66, .42, .16]) * 10 ** (1.3 * shake / shake.std() / 20)
    swell[:k[0]], swell[k[-1] + 1:] = .50, .34                              # h and p
    z = z * np.interp(m, .005 * np.arange(len(x)), gaussian_filter1d(swell, 1.2))
    c = int(.012 * SR)
    z[:c] *= np.linspace(0, 1, c)
    z[-c:] *= np.linspace(1, 0, c)
    return z / np.abs(z).max() * .80


def take(session, tok, voices, name):
    v, text, speed, *how = TAKES[name]
    style = np.mean([np.fromfile('%s/%s.bin' % (voices, q), '<f4').reshape(-1, 1, 256) for q in v.split('+')], 0)
    return scream(V.speak(session, tok, style, text, speed), *how)


if __name__ == '__main__':
    import onnxruntime as ort
    from kokoro_onnx.tokenizer import Tokenizer
    s, tok = ort.InferenceSession(sys.argv[1], providers=['CPUExecutionProvider']), Tokenizer()
    V.save(sys.argv[3], take(s, tok, sys.argv[2], sys.argv[4] if len(sys.argv) > 4 else 'm'))

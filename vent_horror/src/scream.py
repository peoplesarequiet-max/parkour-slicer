"""The scream of part 3 -> voice/p3_help.wav (24 kHz mono).   scream.py MODEL.onnx VOICEDIR OUT.wav [TAKE]

A speaking voice (Kokoro) says "Help!" and stays a voice: its own vocal pulses are cut out one by one and laid down again closer together
(higher), and for longer (PSOLA). So every pulse is a real one, with the mouth and throat it came from. What makes it a frightened person is
only how it moves: it jumps up, holds, wavers, runs out of air and sinks into the p. No distortion, no synthetic roughness: the first
version had both and sounded like a machine. Needs: onnxruntime kokoro-onnx pyworld numpy scipy."""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, resample, sosfiltfilt
import voice as V

SR = V.SR
#         voice, words, speed, highest pitch (Hz), held for (s), mouth (formants up), effort (dB more high tones), fear (how much it wavers), seed
TAKES = {'1': ('af_bella+am_fenrir', 'HELP!!', .85, 290, .22, 1.04, 4, 1.0, 3),            # half a woman's, half a man's voice: the viewer can be anyone
         '2': ('af_bella+am_fenrir', 'Help!', .85, 315, .24, 1.04, 4, 1.2, 5),              # the same person, higher and more afraid
         '3': ('am_michael', 'HELP!!', .85, 222, .28, 1.04, 4, 1.0, 3)}                     # deeper


def pulses(y, f0, t):
    """The moment of every vocal pulse: walk from the loudest one in steps of one period, each time to the nearest peak."""
    low = sosfiltfilt(butter(3, (70, 1100), 'bandpass', fs=SR, output='sos'), y)
    low = low * np.sign(np.mean(low ** 3) + 1e-12)
    on = np.where(f0 > 0)[0]
    a, b = int(t[on[0]] * SR), int(t[on[-1]] * SR)
    per = lambda i: SR / np.interp(i / SR, t[on], f0[on])
    m0 = a + int(np.argmax(low[a:b]))
    out = [m0]
    for d in (-1, 1):
        m = m0
        while True:
            p = per(m)
            c, w = m + d * p, int(.18 * p)
            if not a <= c <= b:
                break
            c = int(c)
            lo = max(0, c - w)
            m = lo + int(np.argmax(low[lo:c + w + 1] * np.hanning(c + w + 3 - lo)[1:-1]))
            out.append(m)
    return np.array(sorted(set(out))), per


def scream(y, peak, hold, mouth, effort, fear, seed):
    import pyworld as pw
    r = np.random.default_rng(seed)
    y = np.ascontiguousarray(y / np.abs(y).max() * .7, dtype=np.float64)
    f0, t = pw.harvest(y, SR, f0_floor=70, f0_ceil=600)
    m, per = pulses(y, f0, t)
    e = np.array([np.sqrt((y[max(0, i - 300):i + 300] ** 2).mean()) for i in m])
    good = np.where(gaussian_filter1d(e, 2) > .72 * gaussian_filter1d(e, 2).max())[0]      # the open part of the vowel: this is what is held
    g0, g1 = good[0], good[-1]
    # ---- which pulse comes when: h-e as spoken, the open vowel wandered through (never a loop), l-p as spoken
    dur = np.diff(m, append=m[-1] + per(m[-1])) / SR
    said = np.r_[0, np.cumsum(dur)]
    lead, mid, tail = said[g0], said[g1] - said[g0], said[len(m)] - said[g1]
    total = lead + mid + hold + tail
    walk = np.interp(np.linspace(0, 1, 9), np.linspace(0, 1, 9), np.r_[0, np.sort(r.uniform(.12, .88, 7))[[1, 3, 2, 5, 3, 4, 6]], 1])      # there and back, uneven

    def source(s):
        if s < lead:
            return s
        if s < lead + mid + hold:
            return lead + mid * np.interp((s - lead) / (mid + hold), np.linspace(0, 1, 9), walk)
        return said[g1] + s - lead - mid - hold

    # ---- how it moves: one arc, as every real shout: up, over the top, down as the air goes (a held flat tone sounds like a siren)
    span = np.linspace(0, 1, 400)
    slow, mid_w = (gaussian_filter1d(r.normal(0, 1, 400), q) for q in (30, 9))
    drift = 1 + fear * (.020 * slow / slow.std() + .010 * mid_w / mid_w.std())
    line = np.interp(span, [0, .08, .19, .30, .42, .56, .70, .84, 1], [.60, .80, .95, 1.0, .99, .95, .88, .76, .58])
    line = gaussian_filter1d(line, 14, mode='nearest')
    loud = np.interp(span, [0, .05, .14, .30, .60, .80, .92, 1], [.55, .80, 1, .95, .90, .74, .50, .30])
    a0 = m[0]
    out, s = np.zeros(int((a0 / SR + total + (len(y) - m[-1]) / SR + .1) * SR)), 0.0
    while s < total:
        x = s / total
        shake = np.sin(2 * np.pi * (6.1 * s + .35 * np.sin(2 * np.pi * 1.3 * s)))                                          # the tremble of a scared voice
        f = peak * np.interp(x, span, line * drift) * (1 + fear * .017 * np.interp(x, [0, .3, 1], [0, .6, 1.3]) * shake)
        f *= 1 + r.normal(0, .0065 + .016 * max(0, x - .82) / .18)                                                        # no two pulses are alike
        i = int(np.argmin(np.abs(said[:len(m)] - source(s))))
        if lead < s < lead + mid + hold:
            i = int(np.clip(i + r.integers(-1, 2), g0, g1))
        p = int(per(m[i]))
        q = y[max(0, m[i] - p):m[i] + p]
        if len(q) == 2 * p:
            q = resample(q * np.hanning(2 * p), int(round(2 * p / mouth)))
            c = a0 + int(s * SR) - len(q) // 2
            g = np.interp(x, span, loud) * (1 + r.normal(0, .035)) * (1 + fear * .06 * shake * x)
            g *= .5 * (e[g0:g1 + 1].mean() / max(e[i], .25 * e.max())) ** .5 * (SR / f / p) ** .5
            if c >= 0:
                out[c:c + len(q)] += q * g
        s += 1 / f
    # ---- the h before it and the p after it, untouched
    k = int(.012 * SR)
    h = y[:a0 + k].copy()
    h[-2 * k:] *= np.linspace(1, 0, 2 * k)
    out[:len(h)] += h * 1.5
    pop = y[m[-1] - k:].copy()
    pop[:2 * k] *= np.linspace(0, 1, 2 * k)
    c = a0 + int(total * SR) - k
    pop = pop[:len(out) - c]
    out[c:c + len(pop)] += pop * .9
    # ---- louder means more high tones, gently
    f = np.fft.rfftfreq(len(out), 1 / SR)
    out = np.fft.irfft(np.fft.rfft(out) * 10 ** (np.interp(f, [0, 90, 250, 900, 1800, 3800, 6000, 12000], [-30, -8, -2, 0, .8, 1, .5, -.3]) * np.where(f < 900, 1, effort) / 20), len(out))
    on = np.where(np.abs(out) > .01 * np.abs(out).max())[0]
    out = out[max(0, on[0] - int(.01 * SR)):on[-1] + int(.02 * SR)]
    c = int(.008 * SR)
    out[:c] *= np.linspace(0, 1, c)
    out[-c:] *= np.linspace(1, 0, c)
    return out / np.abs(out).max() * .80


def take(session, tok, voices, name):
    v, text, speed, *how = TAKES[name]
    style = np.mean([np.fromfile('%s/%s.bin' % (voices, q), '<f4').reshape(-1, 1, 256) for q in v.split('+')], 0)
    return scream(V.speak(session, tok, style, text, speed), *how)


if __name__ == '__main__':
    import onnxruntime as ort
    from kokoro_onnx.tokenizer import Tokenizer
    s, tok = ort.InferenceSession(sys.argv[1], providers=['CPUExecutionProvider']), Tokenizer()
    V.save(sys.argv[3], take(s, tok, sys.argv[2], sys.argv[4] if len(sys.argv) > 4 else '1'))

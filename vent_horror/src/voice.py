"""The whispered narration -> one WAV per line (24 kHz mono), which sound.py places on the timeline.

  voice.py MODEL.onnx VOICE.bin OUTDIR

Speech: Kokoro-82M (open model, Apache-2.0) run offline, voice "af_nicole". That voice is soft but still hums on its
vowels, so voiced frames are rebuilt from breath noise: same mouth shape, no vocal cords. Consonants are left alone.
Needs: onnxruntime kokoro-onnx numpy scipy. The finished WAVs are kept in voice/, so the film builds without the model."""
import os, sys, wave
import numpy as np
from scipy.signal import butter, sosfiltfilt

SR = 24000
# name: (text, speed)
LINES = {'1_vent': ("Something was in my vent.", 1.0),
         '2_woke': ("I woke up at three a.m.", 1.0),
         '3_still': ("I think it's still in there.", .92),
         '4_next': ("What would you do next?", .92),
         '5_run': ("Jump out of bed, and start running?", 1.1),
         '6_sleep': ("Or act like you're asleep?", .80),
         # part 2 (its question is '4_next', the same recording: the line that marks the series)
         'p2_chose': ("You chose to act asleep.", 1.0),
         'p2_awake': ("Don't let it know you're awake.", .90),
         'p2_foot': ("It's at the foot of your bed.", 1.0),
         'p2_check': ("It's checking if you're asleep.", 1.0),
         'p2_scream': ("Scream, for help?", .70),                           # slow, or "scream" is heard as "screen"
         'p2_keep': ("Or, keep pretending?", 1.0),
         # part 3 (its question is '4_next' again; the scream is made by scream.py)
         'p3_chose': ("You chose to scream for help.", 1.2),                # quick: it has to be out before you suck in the air for the scream
         'p3_mom': ("Mom is", .85),                                         # you see her portrait, and the sentence stops ...
         'p3_asleep': ("Still asleep upstairs.", .95),                      # ... until you see her door
         'p3_out': ("Get out of the house?", .90),
         'p3_wake': ("Or, wake up mom?", .85),
         # part 4 (what you and mom say is made by people.py)
         'p4_chose': ("You chose to wake up mom.", 1.15),
         'p4_went': ("That's where it went.", .95),
         'p4_out': ("You made it out.", .85)}                               # the last thing it ever says, and mom hears it too


def speak(session, tok, voice, text, speed):
    ids = tok.tokenize(tok.phonemize(text, 'en-us'))
    y = session.run(None, {'input_ids': np.array([[0, *ids, 0]], np.int64), 'style': voice[len(ids)], 'speed': np.array([speed], np.float32)})[0].ravel()
    a = np.where(np.abs(y) > .015 * np.abs(y).max())[0]
    return np.pad(y[a[0]:a[-1]], int(.03 * SR)).astype(float)


def voiced(y, hop, frames):
    """0..1 per frame: how strongly it repeats at a speaking pitch (75-350 Hz)."""
    n, out = int(.040 * SR), np.zeros(frames)
    y = np.pad(y, (n, 3 * n))
    for f in range(frames):
        i = f * hop + n // 2
        x = y[i:i + n]
        e = (x ** 2).sum()
        if e / n > 1e-6:
            c = max(float((x * y[i + k:i + k + n]).sum() / np.sqrt(e * (y[i + k:i + k + n] ** 2).sum() + 1e-12)) for k in range(SR // 350, SR // 75, 2))
            out[f] = np.clip((c - .45) / .25, 0, 1)
    return np.convolve(np.pad(out, 3, 'edge'), np.hanning(9)[1:-1] / np.hanning(9).sum(), 'valid')


def whisper(y, seed=3):
    """Replace the hum of the vocal cords by breath noise shaped by the same spectral envelope."""
    n, hop = 1024, 128
    win = np.hanning(n + 1)[:-1]
    p = np.pad(y, n)
    frames = (len(p) - n) // hop
    idx = np.arange(n) + hop * np.arange(frames)[:, None]
    S = np.fft.rfft(p[idx] * win)
    noise = np.fft.rfft(np.random.default_rng(seed).normal(0, 1, len(p))[idx] * win) / np.sqrt((win ** 2).sum())
    cep = np.fft.irfft(np.log(np.abs(S) + 1e-6))                            # smooth out the harmonics, keep the formants
    q = SR // 420
    lift = np.zeros(n)
    lift[:q], lift[-q + 1:] = 1, 1
    env = np.exp(np.fft.rfft(cep * lift).real) * 1.33
    f = np.fft.rfftfreq(n, 1 / SR)
    tilt = np.clip(f / 420, .12, 1) * (1 + .9 * np.clip((f - 900) / 2600, 0, 1))      # whispers lose the chest, gain air
    v = voiced(y, hop, frames + 8)
    v = np.concatenate([np.zeros(n // hop // 2 + 1), v])[:frames, None]
    out = np.zeros(len(p))
    norm = np.zeros(len(p))
    Y = np.fft.irfft(S * (1 - v) + env * tilt * noise * v, n) * win
    for k in range(frames):
        out[k * hop:k * hop + n] += Y[k]
        norm[k * hop:k * hop + n] += win ** 2
    return (out / np.maximum(norm, .05))[n:n + len(y)]


def polish(y):
    y = sosfiltfilt(butter(2, 130 / (SR / 2), 'highpass', output='sos'), y)
    e = np.sqrt(np.convolve(y ** 2, np.ones(1200) / 1200, 'same')) + 1e-4            # even out loud and faint syllables
    y = y * (e / e.max()) ** -.35
    k = int(.02 * SR)
    y[:k] *= np.linspace(0, 1, k)
    y[-k:] *= np.linspace(1, 0, k)
    y = y / np.sqrt((y[e > .1 * e.max()] ** 2).mean()) * .16
    return np.tanh(y / .6) * .6                                             # round off the pops of p, t and k


def save(path, y):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    import onnxruntime as ort
    from kokoro_onnx.tokenizer import Tokenizer
    model, voice, out = sys.argv[1:4]
    s, tok = ort.InferenceSession(model, providers=['CPUExecutionProvider']), Tokenizer()
    v = np.fromfile(voice, '<f4').reshape(-1, 1, 256)
    os.makedirs(out, exist_ok=True)
    for name, (text, speed) in LINES.items():
        if os.path.exists(os.path.join(out, name + '.wav')):                # delete a WAV to record that line again
            continue
        raw = speak(s, tok, v, text, speed)
        y = polish(whisper(raw))
        save(os.path.join(out, name + '.wav'), y)
        m = lambda x: 100 * (voiced(x, 480, len(x) // 480) > .6).mean()
        print('%-8s %.2f s | hummed frames %2.0f%% -> %2.0f%% | peak %.2f | %s' % (name, len(y) / SR, m(raw), m(y), np.abs(y).max(), text))
        if len(sys.argv) > 4:                                               # also keep the untouched voice, for comparing
            save(os.path.join(sys.argv[4], name + '_raw.wav'), polish(raw))

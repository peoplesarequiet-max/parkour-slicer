"""Part 4: the two people who really speak -> voice/p4_mom.wav, p4_run.wav, p4_who.wav (24 kHz mono).   people.py MODEL.onnx VOICEDIR OUTDIR

You:  the same person who screams in part 3 (half a woman's, half a man's voice), now quiet and neutral.
Mom:  one woman's voice (Kokoro "af_sarah", 4 % lower). Her "RUN!" is shouted with scream.py, without its long held vowel.
Both keep their vocal cords, so neither can be taken for the whisper (voice.py), which has none. Needs: onnxruntime kokoro-onnx pyworld numpy scipy."""
import os, sys
import numpy as np
from scipy.signal import resample
import scream as C
import voice as V

SR = V.SR
YOU, MOM = 'af_bella+am_fenrir', 'af_sarah'
#            voice, sentences, speed, size of the body, breath in the voice, pause between the sentences (s)
QUIET = {'p4_mom': (YOU, ('Mom.', 'Wake up.'), 1.0, 1.0, .10, .13),
         'p4_who': (MOM, ('Who said that?',), .95, 1.04, .20, 0)}
#            voice, words, speed, highest pitch (Hz), held for (s), mouth, effort, fear, seed
SHOUT = {'p4_run': (MOM, 'RUN!!', .85, 350, .05, .94, 4, 1.0, 3)}


def quiet(say, voice, sentences, speed, size, breath, pause):
    out = []
    for q in sentences:
        y = say(voice, q, speed * size)
        y = resample(y, int(len(y) * size))                                 # a bigger body: pitch and mouth go down together
        y = y / np.sqrt((y ** 2).mean()) * .1
        out += [y + breath * V.whisper(y), np.zeros(int(pause * SR))]
    y = np.concatenate(out[:-1])
    f = np.fft.rfftfreq(len(y), 1 / SR)                                     # somebody who speaks softly has less edge
    return V.polish(np.fft.irfft(np.fft.rfft(y) * 10 ** (np.interp(f, [0, 900, 3000, 12000], [0, 0, -3, -4]) / 20), len(y)))


if __name__ == '__main__':
    import onnxruntime as ort
    from kokoro_onnx.tokenizer import Tokenizer
    model, voices, out = sys.argv[1:4]
    s, tok = ort.InferenceSession(model, providers=['CPUExecutionProvider']), Tokenizer()

    def say(v, text, speed):
        return V.speak(s, tok, np.mean([np.fromfile('%s/%s.bin' % (voices, q), '<f4').reshape(-1, 1, 256) for q in v.split('+')], 0), text, speed)
    made = {n: quiet(say, *k) for n, k in QUIET.items()}
    made.update({n: C.scream(say(*k[:3]), *k[3:]) for n, k in SHOUT.items()})
    for n, y in made.items():
        V.save(os.path.join(out, n + '.wav'), y)
        print('%s %.2f s' % (n, len(y) / SR))

"""Part 1: PS1 look, fades, Czech text and sound -> MP4.   konec.py RAWDIR SOUND.wav OUT.mp4 WIDTH     (or: konec.py text OUT.png = every text on one sheet)   part 2: + film2 at the end

Works on raw frames of any size. A frame that was not rendered holds the previous one."""
import importlib, os, subprocess, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
film = importlib.import_module(sys.argv[-1] if sys.argv[-1] == 'film2' else 'film')
sys.path.append(os.path.join(HERE, '..', '..', 'vent_horror', 'src'))

# 5 x 7 pixel letters, two rows below for tails. The marks (carka, hacek, krouzek) sit in two extra rows above
G = {'A': '01110 10001 10001 11111 10001 10001 10001', 'C': '01111 10000 10000 10000 10000 10000 01111', 'D': '11110 10001 10001 10001 10001 10001 11110', 'J': '00111 00010 00010 00010 00010 10010 01100',
     'K': '10001 10010 10100 11000 10100 10010 10001', 'O': '01110 10001 10001 10001 10001 10001 01110', 'P': '11110 10001 10001 11110 10000 10000 10000', 'R': '11110 10001 10001 11110 10100 10010 10001',
     'S': '01111 10000 10000 01110 00001 00001 11110', 'V': '10001 10001 10001 10001 10001 01010 00100', 'Z': '11111 00001 00010 00100 01000 10000 11111', 'N': '10001 11001 11001 10101 10011 10011 10001',
     'B': '11110 10001 10001 11110 10001 10001 11110', 'E': '11111 10000 10000 11110 10000 10000 11111', 'M': '10001 11011 10101 10101 10001 10001 10001', 'T': '11111 00100 00100 00100 00100 00100 00100', 'U': '10001 10001 10001 10001 10001 10001 01110',
     'a': '00000 00000 01110 00001 01111 10001 01111', 'b': '10000 10000 11110 10001 10001 10001 11110', 'c': '00000 00000 01111 10000 10000 10000 01111', 'd': '00001 00001 01111 10001 10001 10001 01111',
     'e': '00000 00000 01110 10001 11111 10000 01111', 'h': '10000 10000 11110 10001 10001 10001 10001', 'i': '00000 00100 00000 00100 00100 00100 00100', 'I': '00000 00000 00100 00100 00100 00100 00100',
     'j': '00000 00010 00000 00010 00010 00010 00010 10010 01100', 'k': '10000 10000 10010 10100 11000 10100 10010', 'l': '00100 00100 00100 00100 00100 00100 00010', 'm': '00000 00000 11110 10101 10101 10101 10101',
     'n': '00000 00000 11110 10001 10001 10001 10001', 'o': '00000 00000 01110 10001 10001 10001 01110', 'p': '00000 00000 11110 10001 10001 10001 11110 10000 10000', 'r': '00000 00000 10111 11000 10000 10000 10000',
     's': '00000 00000 01111 10000 01110 00001 11110', 't': '01000 01000 11110 01000 01000 01000 00110', 'u': '00000 00000 10001 10001 10001 10001 01111', 'v': '00000 00000 10001 10001 10001 01010 00100',
     'y': '00000 00000 10001 10001 10001 10001 01111 00001 01110', 'z': '00000 00000 11111 00010 00100 01000 11111', '.': '00000 00000 00000 00000 00000 01100 01100', ',': '00000 00000 00000 00000 00000 01100 01100 00100 01000',
     ':': '00000 01100 01100 00000 00000 01100 01100', '?': '01110 10001 00001 00110 00100 00000 00100', '!': '00100 00100 00100 00100 00100 00000 00100', ' ': ''}
CARKA, HACEK, KROUZEK = ('00010', '00100'), ('01010', '00100'), ('00100', '01010')
MARK = dict(zip('áéíóúýřščžěňďůŘŠČŽÚ', [(b, CARKA) for b in 'aeIouy'] + [(b, HACEK) for b in 'rsczen'] + [('d', HACEK), ('u', KROUZEK)] + [(b, HACEK) for b in 'RSCZ'] + [('O', CARKA)]))
# your whisper is white, as in the first series. What Kuba says is warm: even without sound you see that it is somebody else
INK = dict(ty=(232, 228, 216), kuba=(240, 196, 104))
_text = {}


def cell(ch):
    base, mark = MARK.get(ch, (ch, ()))
    low = base.islower() and base not in 'bdhklt' or base == 'I'            # the mark sits close above a small letter
    a = np.zeros((11, 5), int)
    b = np.array([[int(c) for c in r] for r in (G[base].split() + ['00000'] * 9)[:9]])
    a[2:] = b
    for i, r in enumerate(mark):
        a[i + (1 if low else 0)] |= np.array([int(c) for c in r])
    return a


def mask(lines, W, H, cy, size):
    """A large centred block inside the middle 75 % of the width: clear of the buttons of the app."""
    px, lh, rows = max(1, round(size * W / 1080)), 13, []
    for ln in lines:
        w = []
        for ch in ln:
            c = cell(ch)
            q = np.where(c.any(0))[0]
            w.append(np.pad(c[:, q[0]:q[-1] + 1] if len(q) else np.zeros((11, 3), int), ((0, 0), (0, 1))))
        rows.append(np.hstack(w)[:, :-1])
    full = np.zeros((H, W), bool)
    y = int(cy * H - (lh * len(rows) - 2) * px / 2)
    assert y >= .06 * H, 'too high: %s' % lines
    for r in rows:
        big = np.kron(r, np.ones((px, px), int)).astype(bool)
        x = (W - big.shape[1]) // 2
        assert x >= .125 * W, 'too wide: %s' % lines
        full[y:y + big.shape[0], x:x + big.shape[1]] |= big
        y += lh * px
    grow = lambda m, k: np.any([np.roll(m, (dy, dx), (0, 1)) for dy in range(-k, k + 1) for dx in range(-k, k + 1)], 0)
    k = max(1, round(3 * W / 1080))
    bold = grow(full, k)
    return bold, grow(bold, 3 * k)


def write_on(im, t, k=1.0):
    W = im.shape[1]
    for i, (t0, t1, s, cy, size, who) in enumerate(film.TEXTS):
        if t0 <= t < t1:
            if (i, W) not in _text:
                _text[i, W] = mask(s.split('|'), W, im.shape[0], cy, size)
            ink, edge = _text[i, W]
            im[edge] = im[edge] // 5
            im[ink] = np.array(INK[who]) * k
    return im


def one(job):
    raw, f, src, width = job
    t = f / film.FPS
    im = film.finish(np.array(Image.open(os.path.join(raw, 'f%04d.png' % src)).convert('RGB')), t)
    return write_on(np.array(Image.fromarray(im).resize((width, width * 16 // 9), Image.NEAREST)), t, film.fade(t))


def main(raw, wav, out, width):
    have, jobs, last = {int(n[1:5]) for n in os.listdir(raw) if n.endswith('.png')}, [], 0
    for f in range(round(film.LEN * film.FPS)):
        last = f if f in have else last
        jobs.append((raw, f, last, width))
    print('frames missing:', sum(j[1] != j[2] for j in jobs))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (width, width * 16 // 9), '-r', '30', '-i', '-',
                          '-i', wav, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium' if width > 600 else 'veryfast', '-crf', '20',
                          '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                          '-c:a', 'aac', '-b:a', '256k', '-t', str(film.LEN), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    dark = []
    with Pool(3) as pool:
        for im in pool.imap(one, jobs, 6):
            l = im[::6, ::6] @ np.array([.2126, .7152, .0722])
            dark.append((l.mean(), (l < 10).mean(), (l > 250).mean()))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    d, k = np.array(dark), np.array([film.fade(f / 30) for f in range(len(dark))])
    for n, (a, b) in film.SHOTS.items():
        q = np.arange(len(d))[(k == 1) & (np.arange(len(d)) >= a * 30 - .01) & (np.arange(len(d)) < b * 30 - .01)]
        print('%-8s brightness %5.1f to %5.1f, near black at most %2.0f%%, burnt out at most %.1f%%' % (n, d[q, 0].min(), d[q, 0].max(), 100 * d[q, 1].max(), 100 * d[q, 2].max()))
    print('%d frames | first frame %.1f | fades: longest under half brightness %.2f s' % (len(d), d[0, 0], max(len(r) for r in ''.join('x' if q < .5 else ' ' for q in k).split()) / 30))


if __name__ == '__main__':
    if sys.argv[1] == 'text':
        a = np.full((600 * -(-len(film.TEXTS) // 4), 1080 * 4, 3), 70, np.uint8)
        for i, (t0, _, s, cy, size, who) in enumerate(film.TEXTS):
            m = write_on(np.full((1920, 1080, 3), 70, np.uint8), t0)[:600]
            a[(i // 4) * 600:(i // 4) * 600 + 600, (i % 4) * 1080:(i % 4) * 1080 + 1080] = m
        Image.fromarray(a[::2, ::2]).save(sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))

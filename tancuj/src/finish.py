"""Look, fades, text and sound -> MP4.     finish.py RAWDIR SOUND.wav OUT.mp4 WIDTH"""
import os, subprocess, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'vent_horror', 'src')]
import numpy as np
from PIL import Image
import film
import letters

INK = dict(bila=(238, 234, 222), cervena=(255, 74, 58), zluta=(255, 214, 66))
_text = {}


def mask(lines, W, H, cy, size):
    """A large centred block in the middle 75 % of the width: clear of the buttons of the app."""
    px, lh = max(1, round(size * W / 1080)), 13
    full, y = np.zeros((H, W), bool), int(cy * H - (lh * len(lines) - 2) * px / 2)
    assert y >= .06 * H, 'too high: %s' % lines
    for ln in lines:
        big = np.kron(letters.line(ln), np.ones((px, px), int)).astype(bool)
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
        if t0 <= t + 1e-6 < t1:
            if (i, W) not in _text:
                _text[i, W] = mask(s.split('|'), W, im.shape[0], cy, size)
            ink, edge = _text[i, W]
            im[edge] = im[edge] // 6
            im[ink] = (np.array(INK[who]) * k).astype(np.uint8)
    return im


def one(job):
    raw, f, have, width = job
    t = f / film.FPS
    im = Image.fromarray(film.finish(np.array(Image.open(os.path.join(raw, 'f%04d.png' % have)).convert('RGB')), t)).resize((width, width * 16 // 9), Image.NEAREST)
    return write_on(np.array(im), t, film.fade(t))


def main(raw, wav, out, width):
    have, jobs, last = {int(n[1:5]) for n in os.listdir(raw) if n.endswith('.png')}, [], 0
    for f in range(round(film.LEN * film.FPS)):
        last = f if f in have else last
        jobs.append((raw, f, last, width))
    print('frames missing:', sum(j[1] != j[2] for j in jobs))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (width, width * 16 // 9), '-r', '30', '-i', '-', '-i', wav,
                          '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium' if width > 600 else 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-t', str(film.LEN), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    d = []
    with Pool(3) as pool:
        for im in pool.imap(one, jobs, 6):
            l = im[::6, ::6] @ np.array([.2126, .7152, .0722])
            d.append((l.mean(), (l < 10).mean(), (l > 250).mean()))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    d, T = np.array(d), np.arange(len(d)) / film.FPS
    for n, (a, b) in film.SHOTS.items():
        q = (T >= a) & (T < b - 1e-6) & (np.array([film.fade(t) for t in T]) == 1)
        print('%-7s brightness %5.1f to %5.1f, near black at most %2.0f%%, burnt out at most %.1f%%' % (n, d[q, 0].min(), d[q, 0].max(), 100 * d[q, 1].max(), 100 * d[q, 2].max()))
    dark = max(len(r) for r in ''.join('x' if q < 12 else ' ' for q in d[:, 0]).split() or [''])
    print('%d frames | first frame %.1f | longest black stretch %.2f s' % (len(d), d[0, 0], dark / 30))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))

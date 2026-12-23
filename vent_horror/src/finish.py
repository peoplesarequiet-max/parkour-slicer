"""PS1 post, pixel text, black frames and sound -> MP4.   finish.py RAWDIR SOUND.wav OUT.mp4 [SCALE]

Frames that were not rendered hold the previous one (used for the still parts of the preview)."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import ps1, film

# 5x9 pixel letters (rows 0-6 body, 7-8 descender)
G = {'Y': '10001 10001 01010 00100 00100 00100 00100', 'D': '11110 10001 10001 10001 10001 10001 11110', 'K': '10001 10010 10100 11000 10100 10010 10001', 'S': '01110 10001 10000 01110 00001 10001 01110', 'W': '10001 10001 10001 10101 10101 11011 10001',
     'o': '00000 00000 01110 10001 10001 10001 01110', 'm': '00000 00000 11010 10101 10101 10101 10101',
     'e': '00000 00000 01110 10001 11111 10000 01110', 't': '00100 00100 01110 00100 00100 00100 00011',
     'h': '10000 10000 10110 11001 10001 10001 10001', 'i': '00100 00000 01100 00100 00100 00100 01110',
     'n': '00000 00000 10110 11001 10001 10001 10001', 'g': '00000 00000 01111 10001 10001 10001 01111 00001 01110',
     'w': '00000 00000 10001 10001 10101 10101 01010', 'a': '00000 00000 01110 00001 01111 10001 01111',
     's': '00000 00000 01111 10000 01110 00001 11110', 'y': '00000 00000 10001 10001 10001 10001 01111 00001 01110',
     'v': '00000 00000 10001 10001 10001 01010 00100', 'u': '00000 00000 10001 10001 10001 10011 01101',
     'J': '00111 00010 00010 00010 00010 10010 01100', 'A': '01110 10001 10001 11111 10001 10001 10001',
     'b': '10000 10000 10110 11001 10001 10001 11110', 'c': '00000 00000 01110 10001 10000 10001 01110',
     'f': '00110 01001 01000 11100 01000 01000 01000', 'j': '00010 00000 00110 00010 00010 00010 00010 10010 01100',
     'k': '10000 10000 10010 10100 11000 10100 10010', 'p': '00000 00000 11110 10001 10001 10001 11110 10000 10000',
     'r': '00000 00000 10110 11001 10000 10000 10000', "'": '00100 00100 01000 00000 00000 00000 00000',
     'l': '01100 00100 00100 00100 00100 00100 01110', 'd': '00001 00001 01101 10011 10001 10001 01111',
     'x': '00000 00000 10001 01010 00100 01010 10001', '.': '00000 00000 00000 00000 00000 01100 01100',
     '?': '01110 10001 00001 00110 00100 00000 00100', ' ': ''}


def text_mask(lines, W, H, cy, size=15):
    """Large centred block; stays inside the middle 75% of the width, clear of the app's right-hand buttons."""
    px, lh = max(1, int(size * W / 1080)), 11
    rows = []
    for ln in lines:
        cells = [np.array([[int(c) for c in r] for r in (G[ch].split() + ['00000'] * 9)[:9]]) for ch in ln]
        w = [c[:, np.where(c.any(0))[0].min():np.where(c.any(0))[0].max() + 1] if c.any() else np.zeros((9, 3), int) for c in cells]
        rows.append(np.hstack([np.pad(c, ((0, 0), (0, 1))) for c in w])[:, :-1])
    full = np.zeros((H, W), bool)
    y = int(cy * H - (lh * len(rows) - 4) * px / 2)
    for r in rows:
        big = np.kron(r, np.ones((px, px), int)).astype(bool)
        x = (W - big.shape[1]) // 2
        full[y:y + big.shape[0], x:x + big.shape[1]] |= big
        y += lh * px
    cols = np.where(full.any(0))[0]
    assert cols[0] >= .125 * W and cols[-1] <= .875 * W, 'text too wide: %s' % lines
    grow = lambda m, k: np.any([np.roll(m, (dy, dx), (0, 1)) for dy in range(-k, k + 1) for dx in range(-k, k + 1)], 0)
    k = max(1, round(3 * W / 1080))
    bold = grow(full, k)
    return bold, grow(bold, 3 * k)


def frames(raw, scale):
    masks, last = {}, None
    for f in range(int(film.LEN * film.FPS)):
        t = f / film.FPS
        black = film.HOOK_END <= t < film.POV or t >= film.BLACK
        p = os.path.join(raw, 'f%04d.png' % f)
        if not black and (os.path.exists(p) or last is None):
            last = ps1.ps1_post(np.array(Image.open(p).convert('RGB')), scale=scale)
        img = np.zeros_like(last) if black else last
        for i, (a, b, s, cy, size) in enumerate(film.TEXTS):
            if a <= t < b:
                if i not in masks:
                    masks[i] = text_mask(s.split('|'), img.shape[1], img.shape[0], cy, size)
                img = img.copy()
                img[masks[i][1]] = img[masks[i][1]] // 5
                img[masks[i][0]] = (168, 34, 28) if s == 'or' else (232, 228, 216)
        yield f, img


def main(raw, wav, out, scale):
    p = None
    for f, img in frames(raw, scale):
        if p is None:
            h, w = img.shape[:2]
            p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(film.FPS),
                                  '-i', '-', '-i', wav, '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
                                  '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                                  '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                                  '-c:a', 'aac', '-b:a', '256k', '-t', str(film.LEN), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        p.stdin.write(img.tobytes())
    p.stdin.close()
    assert p.wait() == 0


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], int(a[3]) if len(a) > 3 else ps1.SCALE)

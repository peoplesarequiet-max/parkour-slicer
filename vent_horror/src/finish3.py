"""Part 3: eyelids, PS1 look, fades, text and sound -> MP4.   finish3.py RAWDIR SOUND.wav OUT.mp4 WIDTH

Works on raw frames of any size. A frame that was not rendered holds the previous one (still parts of the preview)."""
import os, subprocess, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import eyes, film3, finish, ps1

_text = {}
finish.G = dict(finish.G, c='00000 00000 01111 10000 10000 10000 01111',     # opener 'c': the other one closes up at this size
                H='10001 10001 10001 11111 10001 10001 10001', E='11111 10000 10000 11110 10000 10000 11111',
                L='10000 10000 10000 10000 10000 10000 11111', P='11110 10001 10001 11110 10000 10000 10000', G='01111 10000 10000 10011 10001 10001 01111',
                # m and w one step wider, or they fill up at the size of the two choices
                M='1000001 1100011 1010101 1001001 1000001 1000001 1000001 0000000 0000000', W='1000001 1000001 1001001 1001001 1001001 1010101 0100010 0000000 0000000',
                m='0000000 0000000 1110110 1001001 1001001 1001001 1001001 0000000 0000000', **{'!': '00100 00100 00100 00100 00100 00000 00100'})


def one(job):
    raw, f, src, width = job
    t = f / film3.FPS
    a = np.array(Image.open(os.path.join(raw, 'f%04d.png' % src)).convert('RGB'))
    k, (ex, vig) = film3.fade(t), film3.grade(t)
    if t < film3.OUTBED:                                                    # still in bed: heavy lids, wide open once you scream
        a = eyes.lids(a, film3.eyes_open(t))
    im = ps1.ps1_post(a, exposure=ex * k, vignette=vig, scale=1)
    im = np.array(Image.fromarray(im).resize((width, width * 16 // 9), Image.NEAREST))
    for i, (t0, t1, s, cy, size) in enumerate(film3.TEXTS):
        if t0 <= t < t1:
            if (i, width) not in _text:
                _text[i, width] = finish.text_mask(s.split('|'), width, im.shape[0], cy, size)
            ink, edge = _text[i, width]
            im[edge] = im[edge] // 5
            im[ink] = np.array((190, 40, 32) if s in ('or', 'HELP!') else (232, 228, 216)) * k
    return im


def main(raw, wav, out, width):
    have, jobs, last = {int(n[1:5]) for n in os.listdir(raw) if n.endswith('.png')}, [], round(film3.START * film3.FPS)
    first = round(film3.START * film3.FPS)
    for f in range(first, round(film3.LEN * film3.FPS)):
        last = f if f in have else last
        jobs.append((raw, f, last, width))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (width, width * 16 // 9), '-r', '30', '-i', '-',
                          '-i', wav, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium' if width > 600 else 'veryfast', '-crf', '20',        # 17 makes a 111 MB file, and GitHub takes no more than 100
                          '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                          '-c:a', 'aac', '-b:a', '256k', '-t', str(film3.LEN - film3.START), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    dark = []
    with Pool(3) as pool:
        for im in pool.imap(one, jobs, 6):
            l = im[::6, ::6] @ np.array([.2126, .7152, .0722])
            dark.append((l.mean(), (l < 10).mean()))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    d, k = np.array(dark), np.array([film3.fade(f / 30 + film3.START) for f in range(len(dark))])
    i, j = np.where(k == 1, d[:, 0], 999).argmin(), np.where(k == 1, d[:, 1], 0).argmax()
    print('%d frames | outside the fades: darkest %.1f at %.2f s, most black %.0f%% at %.2f s | fades: %.2f s under half brightness in total, longest %.2f s'
          % (len(d), d[i, 0], i / 30, 100 * d[j, 1], j / 30, (k < .5).sum() / 30, max(len(r) for r in ''.join('x' if q < .5 else ' ' for q in k).split()) / 30))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))

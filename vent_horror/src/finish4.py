"""Part 4: PS1 look, fades, text and sound -> MP4.   finish4.py RAWDIR SOUND.wav OUT.mp4 WIDTH

Works on raw frames of any size. A frame that was not rendered holds the previous one."""
import os, subprocess, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import film4, finish, ps1
import finish3                                                              # its letters: c H E L P G M W m !

finish.G = dict(finish.G, T='11111 00100 00100 00100 00100 00100 00100', R='11110 10001 10001 11110 10100 10010 10001', U='10001 10001 10001 10001 10001 10001 01110', N='10001 11001 11001 10101 10011 10011 10001')
# the whisper is white, as in every part. What you and mom say is smaller and warm: even without sound you see that it is somebody else
INK = dict(whisper=(232, 228, 216), you=(238, 200, 118), mom=(238, 200, 118), shout=(190, 40, 32))
_text = {}


def one(job):
    raw, f, src, width = job
    t = f / film4.FPS
    a = np.array(Image.open(os.path.join(raw, 'f%04d.png' % src)).convert('RGB'))
    k, (ex, vig) = film4.fade(t), film4.grade(t)
    im = ps1.ps1_post(a, exposure=ex * k, vignette=vig, scale=1)
    im = np.array(Image.fromarray(im).resize((width, width * 16 // 9), Image.NEAREST))
    for i, (t0, t1, s, cy, size, who) in enumerate(film4.TEXTS):
        if t0 <= t < t1:
            if (i, width) not in _text:
                _text[i, width] = finish.text_mask(s.split('|'), width, im.shape[0], cy, size)
            ink, edge = _text[i, width]
            im[edge] = im[edge] // 5
            im[ink] = np.array(INK[who]) * k
    return im


def main(raw, wav, out, width):
    have, jobs, last = {int(n[1:5]) for n in os.listdir(raw) if n.endswith('.png')}, [], 0
    for f in range(round(film4.LEN * film4.FPS)):
        last = f if f in have else last
        jobs.append((raw, f, last, width))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (width, width * 16 // 9), '-r', '30', '-i', '-',
                          '-i', wav, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium' if width > 600 else 'veryfast', '-crf', '20',        # GitHub takes no file over 100 MB
                          '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                          '-c:a', 'aac', '-b:a', '256k', '-t', str(film4.LEN), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    dark = []
    with Pool(3) as pool:
        for im in pool.imap(one, jobs, 6):
            l = im[::6, ::6] @ np.array([.2126, .7152, .0722])
            dark.append((l.mean(), (l < 10).mean()))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    d, k = np.array(dark), np.array([film4.fade(f / 30) for f in range(len(dark))])
    i, j = np.where(k == 1, d[:, 0], 999).argmin(), np.where(k == 1, d[:, 1], 0).argmax()
    print('%d frames | outside the fades: darkest %.1f at %.2f s, most black %.0f%% at %.2f s | fades: %.2f s under half brightness in total, longest %.2f s'
          % (len(d), d[i, 0], i / 30, 100 * d[j, 1], j / 30, (k < .5).sum() / 30, max(len(r) for r in ''.join('x' if q < .5 else ' ' for q in k).split()) / 30))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))

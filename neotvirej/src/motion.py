"""Puts rendered frames together to a video without sound.   motion.py RAWDIR OUT.mp4 [film2]"""
import glob, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image


def one(p):
    import importlib
    film = importlib.import_module(sys.argv[3] if len(sys.argv) > 3 else 'film')
    im = film.finish(np.array(Image.open(p).convert('RGB')), int(p[-8:-4]) / film.FPS)
    return np.array(Image.fromarray(im).resize((1080, 1920), Image.NEAREST))


if __name__ == '__main__':
    from multiprocessing import Pool
    files, luma = sorted(glob.glob(os.path.join(sys.argv[1], 'f*.png'))), []
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast',
                          '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[2]], stdin=subprocess.PIPE)
    with Pool(3) as pool:
        for im in pool.imap(one, files, 4):
            luma.append(im[::8, ::8] @ np.array([.2126, .7152, .0722]))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    m, burnt = np.array([l.mean() for l in luma]), np.array([(l > 250).mean() for l in luma])
    n = np.array([int(f[-8:-4]) for f in files])
    print('%d frames, %.1f s, missing inside: %s' % (len(n), len(n) / 30, [int(a) + 1 for a, b in zip(n, n[1:]) if b - a > 1]))
    for a in range(0, len(n), 45):
        print('  %.1f s: brightness %.1f to %.1f, burnt out at most %.1f%%' % (n[a] / 30, m[a:a + 45].min(), m[a:a + 45].max(), 100 * burnt[a:a + 45].max()))

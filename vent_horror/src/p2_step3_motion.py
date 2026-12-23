"""Part 2, step 3: movement test without sound. Three pieces of the timeline, joined with straight cuts.

  frames                    the frame numbers it needs (render them with film2.py, HEIGHT 480)
  encode RAWDIR OUT.mp4
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np

PIECES = [(0, 75), (189, 423), (609, 867)]                                   # hook | over the foot of the bed, stare, gone | ceiling, wall, face
FRAMES = [f for a, b in PIECES for f in range(a, b)]


def encode(raw, out):
    from multiprocessing import Pool
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-c:v', 'libx264',
                          '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    luma = []
    with Pool(3) as pool:
        for im in pool.imap(finish, [(raw, f) for f in FRAMES], 4):
            luma.append((im[::8, ::8] @ np.array([.2126, .7152, .0722])))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    m, dark = np.array([l.mean() for l in luma]), np.array([(l < 10).mean() for l in luma])
    i, j = int(m.argmin()), int(dark.argmax())
    print('%d frames, %.1f s | darkest frame: brightness %.1f at film time %.2f s | most black in any frame: %.0f%% at %.2f s'
          % (len(m), len(m) / 30, m[i], FRAMES[i] / 30, 100 * dark[j], FRAMES[j] / 30))


def finish(job):
    from PIL import Image
    import eyes, film2, ps1
    raw, f = job
    a = np.array(Image.open(os.path.join(raw, 'f%04d.png' % f)).convert('RGB'))
    ex, vig = film2.grade(f / 30)
    im = ps1.ps1_post(eyes.lids(a, film2.eyes_open(f / 30)), exposure=ex, vignette=vig, scale=1)
    return np.array(Image.fromarray(im).resize((1080, 1920), Image.NEAREST))


if __name__ == '__main__':
    print(*FRAMES) if sys.argv[1] == 'frames' else encode(sys.argv[2], sys.argv[3])

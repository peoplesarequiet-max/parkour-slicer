"""Part 1, step 1: stills of the places -> out/part1/step1_NAME.png      step1.py SAMPLES [NAME ...]"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from PIL import Image
import flat as F
import house as h, ps1

#        camera, yaw (0 = towards your brother's room, + = left), pitch, field of view, exposure, darker edges
VIEWS = {'zvonek': ((.60, .74, 1.36), 104, -4, 60, 1.25, .35),
         'pokoj': ((.60, 1.00, 1.50), -4.5, -9, 52, 1.40, .38),
         'okno': ((F.KX1 - .36, 1.80, 1.68), -88, -34, 52, 1.35, .35),
         'kukatko': ((.525, -.20, 1.52), 180, -7, 100, 1.30, .10),
         'boty': ((1.32, 1.72, 1.45), 66, -24, 66, 1.35, .38),
         'zrcadlo': ((1.45, 1.36, 1.50), 175, -7, 68, 1.35, .38)}


def peephole(img):
    """The bent, round picture of a peephole."""
    H, W = img.shape[:2]
    y, x = np.mgrid[0:H, 0:W].astype(float)
    r = W * .60
    u, v = (x - W / 2) / r, (y - H * .46) / r
    d = np.hypot(u, v)
    k = (1 + .55 * d ** 2) / 1.55 * 1.30
    sx, sy = np.clip(W / 2 + u * k * r, 0, W - 1).astype(int), np.clip(H * .46 + v * k * r, 0, H - 1).astype(int)
    out = img[sy, sx].astype(float)
    s = np.clip((1.0 - d) / .10, 0, 1) * (1 - .45 * np.clip(d, 0, 1) ** 3)
    rim = np.exp(-((d - 1.02) / .012) ** 2)[..., None] * np.array((70, 56, 34)) * (.6 + .4 * np.clip(-v, 0, 1))[..., None]
    return np.clip(out * s[..., None] + rim, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    cam, _ = F.build_scene()
    s = ps1.setup_render(int(sys.argv[1]))
    out = os.path.join(HERE, '..', 'out', 'part1')
    os.makedirs(out, exist_ok=True)
    for n in sys.argv[2:] or list(VIEWS):
        at, yaw, pitch, fov, ex, vig = VIEWS[n]
        F.lens(cam, fov), F.show(n == 'kukatko')
        if n == 'okno':                                                     # this lamp lights the kitchen from outside, it would burn out the window bar
            bpy.data.objects['KitchenWindow'].hide_render = True
        h.aim(cam, at, yaw, pitch)
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'n1_%s.png' % n)
        bpy.ops.render.render(write_still=True)
        img = np.array(Image.open(s.render.filepath).convert('RGB'))
        if n == 'kukatko':
            img = peephole(img)
        img = ps1.ps1_post(img, exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(out, 'step1_%s.png' % n))
        l = img @ np.array([.2126, .7152, .0722])
        print('%-8s brightness %.1f, near black %.0f%%, burnt out %.0f%%' % (n, l.mean(), 100 * (l < 10).mean(), 100 * (l > 250).mean()))

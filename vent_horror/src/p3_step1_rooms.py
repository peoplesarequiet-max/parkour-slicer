"""Part 3, step 1: stills of the new rooms -> out/part3/step1_NAME.png      p3_step1_rooms.py SAMPLES [NAME ...]"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from PIL import Image
import house as h, ps1
from room import DOOR_X

#        camera, yaw, pitch, hall lights 0..1 from the bedroom to the living room, exposure, darkening towards the edges
VIEWS = {'hallway': ((DOOR_X, h.HY0 + .25, h.EYE), 0, -4, (1,) * 8, 1.12, .36),
         'living': ((h.LX0 + .10, h.HY1 - .95, h.EYE), -98, 3, (1,) * 8, 1.08, .40),
         'behind': ((DOOR_X, h.HY1 - .75, h.EYE), 180, -4, (0, 0, 0, 0, 0, 0, .8, 1), 1.08, .42),
         # only for checking: what the running camera passes
         '_doors': ((DOOR_X, h.SIDE_Y - 1.7, h.EYE), 26, -6, (1,) * 8, 1.12, .36), '_mom': ((DOOR_X, h.HY1 - 2.0, h.EYE), 0, 0, (1,) * 8, 1.12, .36),
         '_corner': ((DOOR_X, h.HY1 - 1.5, h.EYE), -62, -4, (1,) * 8, 1.12, .36), '_back': ((h.LX0 + 2.6, h.HY1 - 1.2, h.EYE), 95, -2, (0, 0, 0, 0, 0, 0, 0, 1), 1.08, .40)}

if __name__ == '__main__':
    cam = h.build_scene()
    s = ps1.setup_render(int(sys.argv[1]))
    os.makedirs(os.path.join(HERE, '..', 'out', 'part3'), exist_ok=True)
    for n in sys.argv[2:] or [v for v in VIEWS if v[0] != '_']:
        at, yaw, pitch, on, ex, vig = VIEWS[n]
        h.aim(cam, at, yaw, pitch)
        for i, k in enumerate(on):
            h.hall_light(i, k)
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'p3_%s.png' % n)
        bpy.ops.render.render(write_still=True)
        img = ps1.ps1_post(np.array(Image.open(s.render.filepath).convert('RGB')), exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(tempfile.gettempdir(), 'p3%s.png' % n) if n[0] == '_' else os.path.join(HERE, '..', 'out', 'part3', 'step1_%s.png' % n))
        l = img @ np.array([.2126, .7152, .0722])
        print('%-8s brightness %.1f, near black %.0f%%, burnt out %.0f%%' % (n, l.mean(), 100 * (l < 10).mean(), 100 * (l > 250).mean()))

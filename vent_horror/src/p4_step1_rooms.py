"""Part 4, step 1: stills of the new places -> out/part4/step1_NAME.png      p4_step1_rooms.py SAMPLES [NAME ...]"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from PIL import Image
import house as h, house4 as h4, ps1

R = h4.R
#        camera, yaw (0 = down the hallway, + = left), pitch, mom's door (degrees), exposure, darker edges
VIEWS = {'gallery': ((h.GX + .42, h.SY1 - .95, h.GZ + h.EYE), -13, -9, 27, 1.08, .40),
         'momroom': (R(.10, -.66, h.EYE), -94, -5, 88, 1.30, .42),
         'bedside': (R(3.22, .56, .99), -156, 14, 88, 1.30, .42),
         'outside': ((h4.OX + 3.55, (h.FRONT[0] + h.FRONT[1]) / 2 - .05, h.EYE), 90, 9, 16, 1.25, .42)}

if __name__ == '__main__':
    cam, _ = h4.build_scene()
    s = ps1.setup_render(int(sys.argv[1]))
    out = os.path.join(HERE, '..', 'out', 'part4')
    os.makedirs(out, exist_ok=True)
    for i in range(len(h.PANELS)):
        h.hall_light(i, 0)
    for n in sys.argv[2:] or list(VIEWS):
        at, yaw, pitch, deg, ex, vig = VIEWS[n]
        h.aim(cam, at, yaw, pitch)
        h.mom_door(deg)
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'p4_%s.png' % n)
        bpy.ops.render.render(write_still=True)
        img = ps1.ps1_post(np.array(Image.open(s.render.filepath).convert('RGB')), exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(out, 'step1_%s.png' % n))
        l = img @ np.array([.2126, .7152, .0722])
        print('%-8s brightness %.1f, near black %.0f%%, burnt out %.0f%%' % (n, l.mean(), 100 * (l < 10).mean(), 100 * (l > 250).mean()))

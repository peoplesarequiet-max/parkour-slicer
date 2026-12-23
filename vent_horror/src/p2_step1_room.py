"""Part 2, step 1: stills of the room -> out/part2/step1_NAME.png      p2_step1_room.py SAMPLES [NAME ...]"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from PIL import Image
import eyes, ps1, room2

#        yaw, pitch, eyes open, camera, exposure, darkening towards the edges
VIEWS = {'bed': (12, -8, .80, None, 1.12, .35), 'ceiling': (4, 57, .84, None, .86, .62), 'pillow': (60, -12, .86, (.30, .44, .99), .80, .66)}

if __name__ == '__main__':
    cam = room2.build_scene()
    s = ps1.setup_render(int(sys.argv[1]))
    for n in sys.argv[2:] or VIEWS:
        yaw, pitch, o, loc, ex, vig = VIEWS[n]
        room2.aim(cam, yaw, pitch, loc=loc)
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'p2_%s.png' % n)
        bpy.ops.render.render(write_still=True)
        img = ps1.ps1_post(eyes.lids(np.array(Image.open(s.render.filepath).convert('RGB')), o), exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(HERE, '..', 'out', 'part2', 'step1_%s.png' % n))
        l = img @ np.array([.2126, .7152, .0722])
        print('%-8s brightness %.1f, near black %.0f%%' % (n, l.mean(), 100 * (l < 10).mean()))

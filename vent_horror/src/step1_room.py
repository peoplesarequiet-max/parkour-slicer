"""Step 1: still of the empty room -> out/step1_room.png"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from PIL import Image
import ps1, room

OUT = os.path.join(HERE, '..', 'out')
samples = int(sys.argv[1]) if len(sys.argv) > 1 else 16
room.build_scene()
s = ps1.setup_render(samples)
raw = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, 'raw_room.png')
s.render.filepath = raw
for i in range(1 + ('--time' in sys.argv)):
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('RENDER SECONDS', round(time.time() - t, 1))
img = ps1.ps1_post(np.array(Image.open(raw).convert('RGB')))
Image.fromarray(img).save(os.path.join(OUT, 'step1_room.png'))
l = img @ np.array([.2126, .7152, .0722])
print('luma mean %.1f p50 %.1f p95 %.1f  share<16: %.2f' % (l.mean(), np.median(l), np.percentile(l, 95), (l < 16).mean()))

"""Step 2: the creature on the ceiling, seen from the bed, plus a closer look at the model."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image
import creature, ps1, room

OUT, RAW = os.path.join(HERE, '..', 'out'), sys.argv[2]
samples, which = int(sys.argv[1]), sys.argv[3]
room.build_scene()
X, W, H = room.DOOR_X, room.W, room.H
z = H - .17
# out of the vent, across the ceiling, then curling round towards the bed: the whole body shows
pts = [(X, W + .55, 2.235), (X, W + .02, 2.245), (X - .06, W - .40, z), (X - .16, W - .80, z), (X - .38, W - 1.18, z),
       (X - .74, W - 1.40, z), (X - 1.12, W - 1.36, z), (X - 1.44, W - 1.14, z), (X - 1.72, W - .92, z),
       (X - 2.05, W - .78, z)]
down = [(0, 0, -1)] * len(pts)


def foothold(i, p, tan, side):
    right = np.cross(tan, (0, 0, -1.0))
    w = (.50, .54, .56, .52, .46, .54)[i]
    at = np.array((p[0], p[1], H)) + right * side * w
    at[1] = min(at[1], W - .22)
    return dict(at=at, fwd=tan * .75 + right * side * .6, nrm=(0, 0, -1.0))


S_HEAD = float(sys.argv[4]) if len(sys.argv) > 4 else 2.86
pose = creature.path_pose(pts, down, S_HEAD, foothold, room.CAM)
o, b, rep = creature.make_object(pose)
V = np.array(b.v)
print('clipping', creature.clip_report(b))
print('verts', len(b.v), 'faces', len(b.f), 'reach', np.round(rep, 2), 'max z', V[:, 2].max().round(3))
vent = (V[:, 0] > room.VENT[0]) & (V[:, 0] < room.VENT[1]) & (V[:, 2] > room.VENT[2]) & (V[:, 2] < room.VENT[3])
bad = (V[:, 2] > H + .006) | (V[:, 2] < 0) | (V[:, 0] < 0) | (V[:, 0] > room.L) | (V[:, 1] < 0) | ((V[:, 1] > W) & ~vent)
print('vertices through walls/ceiling:', int(bad.sum()), '| lowest point %.2f m (dresser + TV top 1.19 m)' % V[:, 2].min())
# the cover has already been torn off and lies on the floor
v = bpy.data.objects['VentCover']
v.location, v.rotation_euler = (X - .55, W - .62, .035), (math.radians(94), 0, math.radians(35))
cam = bpy.data.objects['BedCam']
if which == 'closeup':
    h = Vector(pose['head_pos'])
    cam.location = h + Vector((-.95, -.42, -.42))
    d = h + Vector((.18, .10, .03)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
else:                                           # small head turn up towards it
    cam.rotation_euler.x += math.radians(3)
ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
s = ps1.setup_render(samples)
s.render.filepath = RAW
bpy.ops.render.render(write_still=True)
img = ps1.ps1_post(np.array(Image.open(RAW).convert('RGB')))
Image.fromarray(img).save(os.path.join(OUT, 'step2_creature%s.png' % ('' if which == 'bed' else '_' + which)))
l = img @ np.array([.2126, .7152, .0722])
print(which, 'luma mean %.1f p50 %.1f share<16 %.2f' % (l.mean(), np.median(l), (l < 16).mean()))

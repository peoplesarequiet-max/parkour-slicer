"""Part 2: the same bedroom right after part 1. Adds what part 1 never showed: the pillow, and light on the ceiling over the bed."""
import math
import bpy
import numpy as np
from mathutils import Euler, Vector
import ps1, room
import textures as T

COVER_AT, COVER_ROT = (room.DOOR_X - .12, room.W - .56, .016), (90, 0, 24)      # where the vent cover landed
PILLOW = (.09, .64, .15, .92, .895)                                             # x0, x1, y0, y1, top


def pillow_z(x, y):
    """Height of the pillow: puffed, sagging to the edges, dented where the head lies."""
    x0, x1, y0, y1, top = PILLOW
    u, v = (x - x0) / (x1 - x0) * 2 - 1, (y - y0) / (y1 - y0) * 2 - 1
    puff = max(0, 1 - abs(u) ** 3.2) ** .5 * max(0, 1 - abs(v) ** 3.6) ** .5
    dent = math.exp(-((x - .36) / .15) ** 2 - ((y - .53) / .15) ** 2)
    fold = .011 * math.sin(26 * (x * .8 + y * .5) + 3 * math.sin(y * 9)) + .006 * math.sin(x * 47 - y * 31)       # creases
    return top - .105 * (1 - puff) - .05 * dent + fold * puff


def pillow(mats):
    c = np.array(T.cloth((.56, .56, .55), 44), dtype=np.float32)                # striped pillowcase: the stripes show its shape in the dark
    n = c.shape[1]
    for i in range(0, n, n // 8):
        c[:, i:i + max(1, n // 32), :3] *= (.60, .63, .72)
    mats['case'] = ps1.material('case', ps1.image('case', c))
    x0, x1, y0, y1, top = PILLOW
    p = room.Mesh('Pillow')
    p.grid((x0, y0, 0), (x1 - x0, 0, 0), (0, y1 - y0, 0), mats['case'], .036, (0, 0, 1.3, 1.7), None, lambda q: (q.x, q.y, pillow_z(q.x, q.y)))
    m = top - .105
    for o, u in (((x0, y0), (x1 - x0, 0)), ((x1, y0), (0, y1 - y0)), ((x1, y1), (x0 - x1, 0)), ((x0, y1), (0, y0 - y1))):
        p.grid((o[0], o[1], m - .10), (u[0], u[1], 0), (0, 0, .10), mats['case'], .09, (0, 0, 1.3, .3), .72)       # the side seam
    b = room.Mesh('PillowUnder')                                                # second pillow it rests on
    b.box((x0 - .01, y0 + .03, .41), (x1 - .05, y1 - .03, m - .095), mats['sheet'], .11, 2, shade=.62)
    return p.build(smooth=True), b.build()


def lights():
    room.lights()
    for n, e, at, to in (('Sky', 1.15, (2.25, .25, .95), (4.6, 1.7, 1.15)), ('Fill', 1.7, (.14, 1.35, 1.35), (4.4, 1.5, 1.2))):
        o = bpy.data.objects[n]                                                 # lower than in part 1: near the ceiling they cut hard lines across it
        o.data.energy *= e
        o.location, o.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    wc = Vector(((room.WIN[0] + room.WIN[1]) / 2, 0, (room.WIN[2] + room.WIN[3]) / 2))
    d = Vector((-1.45, .62, 1.10)).normalized()                                 # street light from below, through the blinds, onto the ceiling
    s = bpy.data.lights.new('Street', 'SPOT')
    s.energy, s.color, s.spot_size, s.spot_blend, s.shadow_soft_size = 470, (.60, .74, 1.0), math.radians(40), .5, .012
    o = bpy.data.objects.new('Street', s)
    o.location = wc - d * 2.2
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    g = bpy.data.lights.new('Glow', 'AREA')                                     # its faint bounce, so shapes over the bed read on a phone
    g.energy, g.color, g.size = 2.5, (.46, .58, .95), 1.2
    o = bpy.data.objects.new('Glow', g)
    o.location = (1.5, 1.1, .75)
    o.rotation_euler = (Vector((.9, .6, 2.5)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    k = bpy.data.lights.new('PillowLight', 'AREA')                              # moonlight grazing the pillow
    k.energy, k.color, k.size = .95, (.62, .74, 1.0), .12
    o = bpy.data.objects.new('PillowLight', k)
    o.location = (1.02, .92, 1.14)
    o.rotation_euler = (Vector((.36, .72, .88)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)


def aim(cam, yaw, pitch, roll=.8, loc=None):
    cam.location = room.CAM if loc is None else loc
    cam.rotation_euler = Euler((math.radians(90 + pitch), math.radians(roll), math.radians(yaw - 90)))


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = room.build_room()
    pillow(m)
    lights()
    v = bpy.data.objects['VentCover']
    v.location, v.rotation_euler = COVER_AT, [math.radians(a) for a in COVER_ROT]
    cam = room.camera()
    ps1.add_snap(ps1.snap_group(cam, room.VFOV))
    return cam

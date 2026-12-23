"""Part 3, step 2: stills of the creature -> out/part3/step2_NAME.png      p3_step2_creature.py SAMPLES [NAME ...]"""
import math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image
import chase, closehand, creature, eyes, house as h, ps1, room, room2
import p2_step2_creature as part2
from chase import ceil, wall
from creature import unit
from room import DOOR_X

A = lambda *v: np.array(v, float)
UP, DN = A(0, 0, 1), A(0, 0, -1)


def scream():
    """The moment you scream: the head whips back and twists, the front hands lose the wall."""
    w = A(0, 1, 0)
    H = room.H
    way = [(1.86, .62, H - .17), (1.62, .36, H - .19), (1.48, .185, H - .42), (1.42, .165, 1.90), (1.36, .20, 1.62), (1.25, .33, 1.40)]
    ups = [DN, unit(DN + w * .5), unit(w + DN * .4), w, w, unit(w + UP * .3)]
    on = lambda x, z, fx, fz, **k: dict(at=A(x, 0, z), fwd=A(fx, 0, fz), nrm=w, **k)
    air = lambda at, f, n: dict(at=A(*at), fwd=A(*f), nrm=unit(A(*n)), curl=(-6, -20, -26), spread=1.5)
    hands = [air((1.12, .665, .925), (-.12, .16, 1), (1, .10, .1)), on(1.66, 1.28, .5, -.85), on(.86, 2.08, -.8, -.5), on(1.84, 1.86, .7, -.7),
             dict(at=A(1.24, .66, H), fwd=A(-.8, .5, 0), nrm=DN), dict(at=A(2.10, .30, H), fwd=A(.6, -.7, 0), nrm=DN)]
    return part2.laid(way, ups, (1.12, .455, 1.215), part2.CAM, hands, .015, up=(.30, -.62, -.80))


def on_wall():
    c = chase.Chase([wall(.2, 1.30), wall(2.2, 1.45), wall(4.2, 1.28), wall(6.2, 1.45), wall(8, 1.6)], 1.8, [(0, 1.2, 3.75)], 5)
    return c.pose(2.0, eye('wall'))


def on_ceiling():
    c = chase.Chase([ceil(12, .7), ceil(14, .9), ceil(16, .74), ceil(18, .84), ceil(20, .8)], 1.7, [(0, .9, 2.55)], 8)
    return c.pose(1.6, eye('ceiling'))


def eye(name):
    return A(*SHOTS[name][1])


#        pose, camera, yaw, pitch, hall lights 0..1, exposure, darkening towards the edges
SHOTS = {'scream': (scream, None, -1, 6, None, 1.15, .50),
         'wall': (on_wall, (h.HX1 - .36, h.HY0 + 7.42, h.EYE), 166, 1, (0, 0, .9, 1, 1, 1, 1, 1), 1.08, .42),
         'ceiling': (on_ceiling, (DOOR_X + .12, h.HY0 + 17.66, h.EYE), 179, 18, (0, 0, 0, 0, 0, 0, .8, 1), 1.08, .42),
         'door': (None, (h.LX0 + 1.90, h.HY1 - 1.78, h.EYE), -90.5, 12, (1,) * 8, 1.08, .40)}
RIM = {'scream': ((.42, .02, 1.30), (1.12, .46, 1.22), 3.0, .10),
       'wall': ((h.HX1 - .15, h.HY0 + 7.1, 2.42), (h.HX0 + .2, h.HY0 + 5.4, 1.4), 17.0, .10),
       'ceiling': ((h.HX1 - .1, h.HY0 + 17.6, 1.2), (DOOR_X, h.HY0 + 16.2, 2.3), 9.5, .10)}


def link(ob, name, skip):
    """These lights skip the creature. It only gets one weak light from the side, so half of it stays dark."""
    col = bpy.data.collections.new('Thing')
    col.objects.link(ob)
    col.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith(skip):
            o.light_linking.receiver_collection = col
    at, to, energy, size = RIM[name]
    r = h.area('Rim', at, to, energy, size, None, (.86, .93, 1.0))
    only = bpy.data.collections.new('OnlyThing')
    only.objects.link(ob)
    only.collection_objects[0].light_linking.link_state = 'INCLUDE'
    r.light_linking.receiver_collection = only


AJAR = 27                                                                   # degrees mom's door is open


def fingers(deg, z=1.42, tilt=.22, size=1.35):
    """A hand comes round the edge of mom's door from the dark side."""
    e, a = h.mom_edge(deg, z), math.radians(deg)
    along, n = A(-math.sin(a), math.cos(a), 0), A(-math.cos(a), -math.sin(a), 0)          # across the door, and out of it
    q = dict(at=e + n * .018 - along * .030, fwd=along + UP * tilt, nrm=n, side=1, curl=np.array([(8, -14, -30)] * 5, float), spread=1.7, elbow=e - n * .42 - along * .12 - UP * .22, scale=size)
    return closehand.build(q)


if __name__ == '__main__':
    for name in sys.argv[2:] or SHOTS:
        fn, at, yaw, pitch, on, ex, vig = SHOTS[name]
        if name == 'scream':
            cam = room2.build_scene()
            room2.aim(cam, yaw, pitch)
        else:
            cam = h.build_scene()
            h.aim(cam, at, yaw, pitch)
            for i, k in enumerate(on):
                h.hall_light(i, k)
        s = ps1.setup_render(int(sys.argv[1]))
        if fn:
            ob, b, reach = creature.make_object(fn())
            clip = creature.clip_report(b)
            if name == 'scream':
                link(ob, name, ('Sky', 'Fill', 'PillowLight', 'Glow'))
                wall_ = creature.wall_report(b, room)
            else:
                link(ob, name, ('Hall', 'Bounce'))
                wall_ = chase.in_walls(b)
            print('%s: reach %s | in walls %s | self-clipping %s' % (name, np.round(reach, 2), wall_, clip))
            if name == 'wall':                                              # the picture it just knocked off
                for n, (loc, r) in {'PicL4.5': ((h.HX0 + .52, h.HY0 + 5.25, .66), (16, -14, 62)), 'PicL2.1': ((h.HX0 + .12, h.HY0 + 2.3, .34), (0, 12, 0))}.items():
                    o = bpy.data.objects[n]
                    o.location, o.rotation_euler = loc, [math.radians(q) for q in r]
        else:
            h.mom_door(AJAR)
            skin = ps1.material('skin', ps1.image('skin', creature.T.skin()), (1, .99, .97))
            for z, tilt in ((1.30, .10), (1.66, .34)):
                b = fingers(AJAR, z, tilt)
                me = bpy.data.meshes.new('Hand')
                me.from_pydata([tuple(p) for p in b.v], [], b.f)
                me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
                c = np.ones((len(b.v), 4), np.float32)
                c[:, :3] = b.c
                me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
                me.materials.append(skin)
                bpy.context.scene.collection.objects.link(bpy.data.objects.new('Hand', me))
        ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'p3c_%s.png' % name)
        bpy.ops.render.render(write_still=True)
        a = np.array(Image.open(s.render.filepath).convert('RGB'))
        img = ps1.ps1_post(eyes.lids(a, .97) if name == 'scream' else a, exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(HERE, '..', 'out', 'part3', 'step2_%s.png' % name))
        l = img @ np.array([.2126, .7152, .0722])
        print('%s: brightness %.1f, near black %.0f%%' % (name, l.mean(), 100 * (l < 10).mean()))

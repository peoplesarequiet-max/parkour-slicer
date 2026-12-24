"""Part 4, step 2: stills of the creature and of mom -> out/part4/step2_NAME.png      p4_step2.py SAMPLES [NAME ...]"""
import math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import closehand, creature, house as h, house4 as h4, ps1
from creature import unit
from p2_step2_creature import laid

A = lambda *v: np.array(v, float)
R = lambda *p: A(*h4.R(*p))                                                 # mom's room
UP, DN, OUT = A(0, 0, 1), A(0, 0, -1), A(-1, 0, 0)                          # OUT = off the wall behind her bed, and over the railing
GRIP = np.array([(-34, -52, -34), (-30, -56, -36), (-32, -54, -36), (-38, -50, -34), (-18, -30, -20)], float)      # fingers folded over an edge


def duct_hands():
    """The last pair of arms is still in the duct, stretched out behind it."""
    return [dict(at=R(5.25, y, 2.08), fwd=(1, 0, 0), nrm=UP, pole=DN, mix=.9) for y in (-1.05, -.65)]


def vent():
    """Half out of her vent, upside down over her head. Frozen: it looks at you."""
    way = [R(5.3, -.85, 2.14), R(4.5, -.85, 2.15), R(4.08, -.85, 2.17), R(3.82, -.85, 2.08), R(3.71, -.84, 1.84), R(3.70, -.81, 1.60)]
    ups = [UP, UP, UP, unit(UP * .7 + OUT), OUT, OUT]
    hands = [dict(at=R(4, -1.30, 1.44), fwd=(0, -.35, -1), nrm=OUT), dict(at=R(3.968, -.50, 1.12), fwd=(-1, .10, 0), nrm=UP, curl=GRIP, spread=1.35),
             dict(at=R(4, -1.40, 2.20), fwd=(0, -1, .25), nrm=OUT), dict(at=R(3.50, -.42, 2.60), fwd=(-.8, .5, 0), nrm=DN)] + duct_hands()
    return laid(way, ups, R(3.63, -.71, 1.36), eye('vent'), hands, .012, up=(.10, .16, -1))


def above():
    """Further out: the face right over mom's."""
    way = [R(5.0, -.85, 2.14), R(4.4, -.85, 2.15), R(4.06, -.85, 2.17), R(3.80, -.84, 2.02), R(3.70, -.81, 1.74), R(3.70, -.77, 1.42)]
    ups = [UP, UP, UP, unit(UP * .7 + OUT), OUT, OUT]
    hands = [dict(at=R(3.968, -1.12, 1.12), fwd=(-1, -.15, 0), nrm=UP, curl=GRIP, spread=1.35), dict(at=R(3.968, -.36, 1.12), fwd=(-1, .15, 0), nrm=UP, curl=GRIP, spread=1.35),
             dict(at=R(4, -1.36, 1.86), fwd=(0, -1, -.35), nrm=OUT), dict(at=R(3.42, -.40, 2.60), fwd=(-.8, .5, 0), nrm=DN)] + duct_hands()
    return laid(way, ups, R(3.60, -.66, 1.20), R(3.46, -.36, .74), hands, .012, up=(-.55, .10, -.8))


def railing():
    """Out of her room and head first over the railing, after you."""
    y0, x, g = h.HY1 - .50, h.GX, h.GZ
    P = lambda dx, dy, dz: A(x + dx, y0 + dy, g + dz)
    way = [P(1.0, -.22, .42), P(.62, -.16, .84), P(.30, -.08, 1.16), P(-.02, .0, 1.24), P(-.24, .05, 1.02), P(-.31, .10, .68), P(-.32, .15, .38)]
    ups = [UP, unit(UP + OUT * .3), unit(UP + OUT * .5), unit(UP + OUT * .7), unit(UP * .3 + OUT), OUT, OUT]
    rail = lambda dy, f: dict(at=P(.066, dy, 1.02), fwd=(-1, f, 0), nrm=UP, curl=GRIP, spread=1.4)
    hands = [dict(at=P(0, -.38, -.02), fwd=(0, -.35, -1), nrm=OUT), dict(at=P(0, .56, -.03), fwd=(0, .45, -1), nrm=OUT), rail(-.52, -.2), rail(.50, .2), rail(-.86, -.2), rail(.80, .2)]
    return laid(way, ups, P(-.42, .27, .16), eye('railing'), hands, .02, up=(.35, .25, -1))


def eye(name):
    return A(*SHOTS[name][1])


C = (h.FRONT[0] + h.FRONT[1]) / 2
#        pose, camera, yaw, pitch, mom's door, mom's face, exposure, darkening towards the edges
SHOTS = {'vent': (vent, R(3.22, .56, .99), -156, 14, 88, 'sleep', 1.30, .42),
         'awake': (above, R(3.27, .40, .98), -160, 11, 88, 'sees', 1.30, .42),
         'railing': (railing, (h.SX0 - .45, h.HY1 + 1.30, 1.52), -143, 34, 84, 'sleep', 1.15, .45),
         'porch': (None, (h4.OX + 3.02, C + .05, 1.52), 91, 12, 16, 'sleep', 1.25, .45)}
RIM = {'vent': (R(2.30, -.30, 1.35), R(3.72, -.80, 1.60), 5.5, .12), 'awake': (R(2.45, -.55, 1.15), R(3.70, -.78, 1.35), 3.6, .12),
       'railing': ((h.GX - 2.0, h.HY1 - .75, h.GZ + .35), (h.GX - .2, h.HY1 - .4, h.GZ + .55), 42, .12)}


def mesh_of(b, name, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in b.v], [], b.f)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
    c = np.ones((len(b.v), 4), np.float32)
    c[:, :3] = b.c
    me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def slat_fingers(push=(1.0, 1.0), size=1.25):
    """Two hands above the vent in the porch ceiling: the first picture of part 1, seen from below."""
    g = bpy.data.objects['PorchVent']
    bpy.context.view_layer.update()
    m = np.array(g.matrix_world)
    rot, at0 = m[:3, :3], m[:3, 3]
    hh = (h4.GRILLE[1] - h4.GRILLE[0]) / 2 + .035
    out = []
    for (x, gap, side, roll, c), k in zip(((-.120, 3, 1, .12, (0, 4, -3, 6)), (.115, 2, -1, -.16, (5, -4, 3, 8))), push):
        z = -hh + .05 + (gap + .5) * (2 * (hh - .05) / 6) + .0165 - .032
        curl = np.array([(-2 + q, -13 + q, -26 - q) for q in c] + [(0, 0, 0)], float)
        q = dict(at=rot @ A(x, .215 - .185 * k, z) + at0, fwd=rot @ A(roll, -1, 0), nrm=rot @ A(0, 0, 1), side=side, curl=curl, spread=.55, thumb=.2, elbow=rot @ A(x * 1.2, .62, z + .02) + at0, scale=size)
        out.append(closehand.build(q))
    return out


def touching(b, names):
    """Which parts of it cut through which objects: {(part, object): faces}."""
    ends = [('torso', 0)] + [q for i in range(6) for q in (('arm%d' % i, b.arm_at[i]), ('hand%d' % i, b.hand_at[i]))]
    part = lambda f: [n for n, a in ends if a <= min(b.f[f])][-1]
    t = BVHTree.FromPolygons([Vector(p) for p in b.v], [tuple(f) for f in b.f])
    out = {}
    bpy.context.view_layer.update()
    for n in names:
        o = bpy.data.objects[n]
        k = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        for f, _ in t.overlap(k):
            out[part(f), n] = out.get((part(f), n), 0) + 1
    return out


def only(light, *obs, state='INCLUDE'):
    c = bpy.data.collections.new('Only')
    for o in obs:
        c.objects.link(o)
    for q in c.collection_objects:
        q.light_linking.link_state = state
    light.light_linking.receiver_collection = c


if __name__ == '__main__':
    for name in sys.argv[2:] or SHOTS:
        fn, at, yaw, pitch, deg, face, ex, vig = SHOTS[name]
        cam, M = h4.build_scene(face)
        h.aim(cam, at, yaw, pitch)
        h.mom_door(deg)
        for i in range(len(h.PANELS)):
            h.hall_light(i, 0)
        s = ps1.setup_render(int(sys.argv[1]))
        if fn:
            ob, b, reach = creature.make_object(fn())
            only(h.area('Rim', *RIM[name], None, h4.MOON if name != 'railing' else (.86, .93, 1.0)), ob)
            only(bpy.data.objects['Moon'], ob, state='EXCLUDE')             # it stays mostly in shadow: the moon never lights it fully
            near = ('Gallery', 'Stairs', 'LivingDoors', 'Living') if name == 'railing' else ('MomRoom', 'MomCover', 'MomBed', 'MomAsleep', 'MomBody', 'MomPillows', 'MomQuilt', 'MomClock')
            print('%s: reach %s | self-clipping %s | cuts through %s' % (name, np.round(reach, 2), creature.clip_report(b), touching(b, near)))
        if name == 'railing':                                               # the lights are dying behind it: only the one over mom's door is left
            for n, k in (('Bar', .10), ('BarUp', .22), ('MomLight', 1.6)):
                bpy.data.lights[n].energy *= k
            for n in bpy.data.materials['lamp'].node_tree.nodes:
                if n.type == 'EMISSION':
                    n.inputs['Strength'].default_value *= .35
        if name == 'porch':
            mom = h4.standing(M, (h4.OX + 1.66, C - .17, 1.50), 'talk', turn=7, body=44, tilt=5)
            only(h.area('MomKey', (h4.OX + 3.3, C + 1.5, 1.75), (h4.OX + 1.6, C, 1.45), 16, .5, None, (.62, .74, 1.0)), *mom)
            skin = ps1.material('pale', ps1.image('pale', creature.T.skin()), (1, .99, .97))
            hands = [mesh_of(q, 'PorchHand', skin) for q in slat_fingers()]
            only(h.area('HandKey', (h4.OX + 2.6, C - .8, 1.9), (h4.OX + 1.45, C, 2.45), 6, .3, None, (.80, .86, 1.0)), *hands)
        ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'p4c_%s.png' % name)
        bpy.ops.render.render(write_still=True)
        img = ps1.ps1_post(np.array(Image.open(s.render.filepath).convert('RGB')), exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(HERE, '..', 'out', 'part4', 'step2_%s.png' % name))
        l = img @ np.array([.2126, .7152, .0722])
        print('%s: brightness %.1f, near black %.0f%%' % (name, l.mean(), 100 * (l < 10).mean()))

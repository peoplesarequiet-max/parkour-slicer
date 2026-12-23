"""Part 2, step 2: stills of the creature -> out/part2/step2_NAME.png      p2_step2_creature.py SAMPLES [NAME ...]"""
import math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy.interpolate import CubicSpline
import closehand, creature, eyes, ps1, room, room2
from creature import TORSO, ortho, unit

A = lambda *v: np.array(v, float)
H, W, CAM = room.H, room.W, A(*room.CAM)
_trees = {}


def ground(x, y, *names):
    """Height and normal of the highest of these objects straight below (x, y)."""
    best = None
    for n in names:
        if n not in _trees:
            o = bpy.data.objects[n]
            bpy.context.view_layer.update()
            _trees[n] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        p, nr, _, _ = _trees[n].ray_cast(Vector((x, y, 1.02)), Vector((0, 0, -1)))
        if p is not None and (best is None or p.z > best[0]):
            best = p.z, A(*nr) * (1 if nr.z > 0 else -1)
    return best


def rest(x, y, fwd, *names, **kw):
    """A hand lying on something soft: sits on the highest point under palm and fingertips, tilted with the slope."""
    f = unit(A(fwd[0], fwd[1], 0))
    r = np.cross(f, (0, 0, 1.0))
    q = lambda a, b: ground(x + f[0] * a + r[0] * b, y + f[1] * a + r[1] * b, *names)
    z0, tip = q(0, 0)[0], max(q(.17, b)[0] for b in (-.05, 0, .05))
    k = math.atan2(tip - z0, .17)
    n = A(-f[0] * math.sin(k), -f[1] * math.sin(k), math.cos(k))
    lift = max(0, max(q(a, b)[0] - (z0 + a * math.tan(k)) for a in (.04, .09, .13) for b in (-.03, 0, .03)))
    return dict(at=A(x, y, z0 + min(lift, .02) + kw.pop('up', 0)), fwd=f + A(0, 0, math.tan(k)), nrm=n, **kw)


def laid(way, ups, head, look, hands, bend=0.0, up=None):
    """Body along way (tail first), head at a given point looking at look."""
    c = np.asarray(way, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    cs, cn = CubicSpline(t, c), CubicSpline(t, np.asarray(ups, float))
    fine = np.linspace(0, t[-1], 1200)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cs(fine), axis=0), axis=1))]
    at = np.interp(arc[-1] - np.linspace(0, TORSO, creature.NSEG + 1), arc, fine)
    P, U = [], []
    for k, a in enumerate(at):
        n, tg = unit(cn(a)), unit(cs(a, 1))
        P.append(cs(a) + np.cross(tg, n) * bend * math.sin(k * .95))
        U.append(n)
    f = unit(np.asarray(look, float) - head)
    return dict(spine=P, ups=U, head_pos=A(*head), head_fwd=f, head_up=U[0] if up is None else A(*up), hands=hands)


UP, DN = A(0, 0, 1), A(0, 0, -1)


def foot():
    """Risen over the foot of the bed, front hands already on the blanket."""
    way = [(3.35, 1.02, .30), (2.95, .86, .33), (2.62, .66, .44), (2.34, .56, .66), (2.05, .53, .80)]
    h = [rest(1.60, .22, (-1, -.12), 'Blanket', curl=(10, -16, -34), spread=1.25), rest(1.52, .885, (-1, .20), 'Blanket', curl=(10, -16, -34), spread=1.1),
         rest(1.98, .23, (-1, -.15), 'Bed', 'Blanket', spread=1.15), rest(1.98, .85, (-1, .20), 'Bed', 'Blanket', spread=1.15),
         dict(at=A(2.75, .32, 0), fwd=A(-.8, -.5, 0), nrm=UP), dict(at=A(2.85, 1.45, 0), fwd=A(-.6, .7, 0), nrm=UP)]
    for k, q in enumerate(h[:4]):                                           # fingertips follow the folds of the blanket
        q['curl'] = np.array([q.get('curl', creature.FLAT)] * 5, float)
        q['side'] = 1 if k % 2 == 0 else -1
        closehand.settle(q, lambda x, y: (ground(x, y, 'Blanket', 'Bed') or (.41,))[0], .010)
    return laid(way, [UP] * 5, (1.86, .545, .985), CAM, h, .02, up=(0, .16, 1))


def ceiling():
    """Flat on the ceiling straight above, crossing the light from the blinds. The head hangs back to look down."""
    z = H - .165
    way = [(2.75, 1.52, z), (2.45, 1.25, z), (2.12, .95, z), (1.80, .82, z), (1.48, .72, z), (1.17, .60, z)]
    at = lambda x, y, fx, fy: dict(at=A(x, y, H), fwd=A(fx, fy, 0), nrm=DN)
    h = [at(.88, 1.02, -.8, .6), at(.98, .19, -.9, -.4), at(1.34, 1.24, -.5, .8), at(1.62, .24, -.6, -.8), at(1.92, 1.52, -.3, .9), at(2.32, .52, -.2, -.9)]
    return laid(way, [DN] * 6, (.985, .565, H - .315), CAM, h, .05)


def face():
    """Hanging down the wall beside the pillow, upside down, inches away."""
    w = A(0, 1, 0)
    way = [(1.72, .60, H - .17), (1.42, .34, H - .19), (1.26, .185, H - .42), (1.17, .165, 1.90), (1.08, .19, 1.62), (.99, .30, 1.36)]
    ups = [DN, unit(DN + w * .5), unit(w + DN * .4), w, w, unit(w + UP * .3)]
    on = lambda x, z, fx, fz: dict(at=A(x, 0, z), fwd=A(fx, 0, fz), nrm=w)
    h = [on(.66, 1.62, -.5, -.8), on(1.52, 1.30, .5, -.85), on(.72, 2.12, -.8, -.5), on(1.66, 1.86, .7, -.7),
         dict(at=A(1.10, .62, H), fwd=A(-.8, .5, 0), nrm=DN), dict(at=A(1.95, .30, H), fwd=A(.6, -.7, 0), nrm=DN)]
    return laid(way, ups, (.775, .515, 1.075), CAM, h, .015, up=(.10, -.20, -1))


def tapping(lift=1.0):
    """The hook: one hand on the pillow, every fingertip on the cloth, the index finger raised and ready to tap."""
    curl = np.array([(18, -22, -46), (16, -20, -46), (15, -20, -46), (15, -22, -46), (0, -10, -22)], float)
    h = rest(.575, .665, (-1, .10), 'Pillow', curl=curl, spread=1.1, thumb=.62, side=-1, elbow=A(.95, .80, 1.36), scale=1.0)
    h['at'] = h['at'] - UP * .010
    closehand.settle(h, lambda x, y: ground(x, y, 'Pillow')[0])
    h['curl'][0] += np.array((40, 6, 14)) * lift
    return h


def shade_it(ob, shot):
    """The room lights skip the creature; it only gets the street light, the night glow and one weak light of its own."""
    col = bpy.data.collections.get('Thing') or bpy.data.collections.new('Thing')
    if ob.name not in col.objects:
        col.objects.link(ob)
    for q in col.collection_objects:
        q.light_linking.link_state = 'EXCLUDE'
    for n in ('Sky', 'Fill', 'PillowLight', 'Glow'):
        bpy.data.objects[n].light_linking.receiver_collection = col
    at, to, energy, size = RIM[shot]
    l = bpy.data.lights.get('Rim') or bpy.data.lights.new('Rim', 'AREA')
    l.energy, l.size, l.color = energy, size, (.62, .74, 1.0)
    o = bpy.data.objects.get('Rim') or bpy.data.objects.new('Rim', l)
    if not o.users_collection:
        bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    only = bpy.data.collections.get('OnlyThing') or bpy.data.collections.new('OnlyThing')
    if ob.name not in only.objects:
        only.objects.link(ob)
    for q in only.collection_objects:
        q.light_linking.link_state = 'INCLUDE'
    o.light_linking.receiver_collection = only


#      light at, aimed at, energy, size: always from one side, so the other half stays dark
RIM = {'hand': ((.62, .22, 1.36), (.46, .67, .92), 4.0, .10), 'foot': ((1.75, 1.85, 1.45), (1.9, .5, .80), 15.0, .3),
       'ceiling': ((.35, 1.35, 1.75), (1.1, .6, 2.2), 5.5, .25), 'face': ((.50, .06, 1.22), (.76, .5, 1.08), 3.2, .10)}
#        pose, yaw, pitch, eyes open, camera, exposure, darkening towards the edges
SHOTS = {'hand': (tapping, 72, -8, .88, (.33, .30, 1.03), .92, .60), 'foot': (foot, 2, -5, .80, None, 1.12, .40),
         'ceiling': (ceiling, 4, 57, .84, None, .90, .62), 'face': (face, -5, 5, .86, None, 1.0, .60)}


def report(name, b, reach):
    v = np.array(b.v)
    soft, where = 0.0, A(0, 0, 0)
    for p in v[(v[:, 0] < 2.05) & (v[:, 1] > .08) & (v[:, 1] < .98) & (v[:, 2] < 1.0)]:
        g = ground(p[0], p[1], 'Pillow', 'Blanket', 'Bed')
        if g and g[0] - p[2] > soft:
            soft, where = g[0] - p[2], p
    out = np.max([v[:, 2] - H, -v[:, 2], -v[:, 0], v[:, 0] - room.L, -v[:, 1], v[:, 1] - W], 0)
    print('%s: reach %s | deepest into bed or pillow %.3f m at %s | deepest into room %.3f m (%d points) | self-clipping %s'
          % (name, np.round(reach, 2), soft, np.round(where, 2), out.max(), (out > .008).sum(), creature.clip_report(b) if reach else []))


if __name__ == '__main__':
    cam = room2.build_scene()
    s = ps1.setup_render(int(sys.argv[1]))
    for name in sys.argv[2:] or SHOTS:
        fn, yaw, pitch, o, loc, ex, vig = SHOTS[name]
        if name == 'hand':
            b, reach = closehand.build(fn()), []
            me = bpy.data.meshes.new('Hand')
            me.from_pydata([tuple(p) for p in b.v], [], b.f)
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
            c = np.ones((len(b.v), 4), np.float32)
            c[:, :3] = b.c
            me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
            me.materials.append(ps1.material('skin', ps1.image('skin', creature.T.skin()), (.53, .56, .58)))
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
            ob = bpy.data.objects.new('Hand', me)
            bpy.context.scene.collection.objects.link(ob)
        else:
            ob, b, reach = creature.make_object(fn())
        shade_it(ob, name)
        report(name, b, reach)
        ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
        room2.aim(cam, yaw, pitch, loc=loc)
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'p2c_%s.png' % name)
        bpy.ops.render.render(write_still=True)
        img = ps1.ps1_post(eyes.lids(np.array(Image.open(s.render.filepath).convert('RGB')), o), exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(HERE, '..', 'out', 'part2', 'step2_%s.png' % name))
        l = img @ np.array([.2126, .7152, .0722])
        print('%s: brightness %.1f, near black %.0f%%' % (name, l.mean(), 100 * (l < 10).mean()))
        bpy.data.objects.remove(ob)

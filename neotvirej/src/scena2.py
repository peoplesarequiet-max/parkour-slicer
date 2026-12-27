"""Part 2: its scene and stills of the characters -> out/part2/step2_NAME.png      scena2.py SAMPLES [NAME ...]

Hall, his room and the landing are one place here (flat.OPEN): the front door really opens. No mirror world."""
import math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image
import flat as F
F.OPEN = True
import house as h, klekanice as K, postavy as P, ps1

GRIP = 44                                                                   # she pulls the front door shut behind you: how far it is open in the still


def on_door(deg, along, z, off=0.0):
    """A point on the inside of the front door, `along` metres from its free edge, and the two directions there: to the edge, away from the door."""
    a = math.radians(deg)
    e, n = np.array((-math.cos(a), math.sin(a), 0)), np.array((math.sin(a), math.cos(a), 0))
    return np.array((F.FRONT[1], 0, z)) + e * (F.FRONT[1] - F.FRONT[0] - along) + n * (.006 + off), e, n


def zavira(deg):
    """Behind the front door, one hand round its edge, the face in the gap."""
    at, e, n = on_door(deg, .350, 1.44, -.018)
    g = min(1, deg / GRIP)
    return dict(spine=((.62, 2.62, 1.05), (.62, 2.70, 1.45), (.60, 2.62, 1.86), (.54, 2.30, 2.22), (.44, 1.84, 2.36), (.27, 1.40, 2.24), (.19, 1.16, 1.92)), skirt=((.62, 2.62, 1.08), (.62, 2.66, .60), (.62, 2.68, .10)),
                legs=(((.50, 2.66, .06), (.47, 2.42, .015)), ((.72, 2.66, .06), (.76, 2.43, .015))),
                arms=(dict(joints=((.34, 1.74, 1.52), (.32, 1.46, 1.20), (.35, 1.26, .98)), at=(.33, 1.08, .78), fwd=(0, -.3, -1), nrm=(-1, 0, 0), curl=(-6, -14, -22), spread=.8),
                      dict(joints=((.92, 1.66, 1.96), (.98, 1.30, 1.72), (.90, 1.02, 1.58)), at=tuple(at), fwd=tuple(e), nrm=tuple(n), curl=((-22, -96, -172),) * 4 + ((14, 10, 0),), spread=1.0, size=1.7, finger=2.0)),
                head=(6, 14, 14), hem=.22)


#        camera, yaw (0 = to his room, 180 = to the front door), pitch, field of view, exposure, darker edges
VIEWS = {'leze': ((.62, .80, 1.30), 1.5, 2, 58, 2.15, .30), 'pruchod': ((.60, .55, 1.32), 0, 4, 66, 2.05, .30), 'oblicej': ((.60, .46, 1.40), 0, 3, 70, 1.95, .30),
         'retizek': ((.150, .56, 1.29), 190, -9, 58, 1.40, .30),
         'usmev': ((.60, 1.85, 1.34), 4.4, -4, 25, 1.75, .34),
         'stoji': ((.62, .62, 1.26), 1.5, 3, 60, 2.15, .30),
         'dvere': ((.84, .42, 1.32), 5, 10, 74, 1.95, .30),
         'vyber': ((-.62, -.22, 1.50), 224, -9, 84, 1.40, .28),
         'zavira': ((.25, -1.16, 1.44), -2, 3, 62, 1.65, .32)}


def build():
    def people(M):
        P.materials(M), K.materials(M)
        P.build_sleeper(M)
        P.build_kuba(M, 'kuba_talk', 'L_Kuba', snow=True)
        K.build(M, K.STOJI), K.build_neck(M)
    cam, M = F.build_scene(people)
    for o in bpy.data.objects:
        if o.type in ('MESH', 'LIGHT'):
            o.hide_render = o.name[:2] == 'X_'
    F.only('SpacLight', (.30, 3.80, 1.60), (.24, 5.4, 1.05), 2.2, .35, (.72, .78, 1.0), ('Spac', 'SpacHead'))
    F.only('SpacFace', (.55, 2.2, 1.30), (.24, 5.6, 1.05), 0, .25, (1.0, .80, .60), ('SpacHead',))
    F.only('KlekPrsty', (.12, -.75, 1.75), (.36, .50, 1.44), 0, .20, (1.0, .90, .72), ('KlekRuka1',))
    F.spare('KidFill', ('KlekHead',), 'KidFillSpare')
    F.only('KlekFace', (.62, 1.0, 1.25), (.52, 3.4, 2.1), 0, .35, (1.0, .84, .64), ('KlekHead',))
    F.only('KlekLight', (.95, 1.2, .90), (.55, 3.4, 1.9), 0, .5, (.74, .80, 1.0), ('Klek', 'KlekRuka0', 'KlekRuka1', 'KlekKrk'))
    F.only('KubaFace', (.17, .22, 1.34), (.37, -.62, 1.08), 0, .16, (1.0, .90, .76), ('L_Kuba', 'L_KubaHead'))
    h.area('Schody', (F.LX1 + .7, -1.50, 1.9), (F.LX1 + 1.1, -2.6, .3), 0, .5, color=(.62, .72, 1.0))
    return cam, M


def who(sleeper=False, klek=False, kuba=False):
    O = bpy.data.objects
    for n in ('Spac', 'SpacHead'):
        O[n].hide_render = not sleeper
    for n in K.NAMES:
        O[n].hide_render = not klek
    O['KlekKrk'].hide_render = True
    for n in ('L_Kuba', 'L_KubaHead'):
        O[n].hide_render = not kuba
    O['KidHair'].hide_render = sleeper or klek


def landing(k):
    """The lamp on the landing: 1 = somebody pressed the button, 0 = its time is up."""
    bpy.data.objects['L_Lamp'].data.energy, bpy.data.objects['L_Up'].data.energy = .9 + 39 * k, 6.5 + 6.5 * k


def light(n, e):
    bpy.data.objects[n].data.energy = e


def still(n):
    F.handset(F.HANGS)                                                      # you dropped it in part 1
    F.front_door(0), F.lift(0, 0), F.lift_quilt(0), F.dead(.40), landing(1)
    for q in ('KlekFace', 'KlekLight', 'KubaFace', 'Schody', 'SpacFace', 'KlekPrsty'):
        light(q, 0)
    if n == 'retizek':
        who(True, kuba=True), P.pose_sleeper(0, 0)
        F.front_door(31, chain=1), light('KubaFace', 2.0)
        P.pose_kuba('L_Kuba', .37, -.62, 0, 6, 0, 24)
    elif n == 'usmev':
        who(True), F.lift_quilt(0, 1), P.pose_sleeper(1, 1), K.face('SpacHead', 'spac_usmev'), light('SpacLight', 3.0), light('SpacFace', 26)
    elif n in ('leze', 'stoji', 'pruchod', 'dvere', 'oblicej'):
        who(klek=True), F.lift_quilt(0, 1), K.pose(getattr(K, n.upper())), F.dead(.14)
        light('KlekFace', 16 if n in ('stoji', 'leze') else .30), light('KlekLight', 7 if n in ('stoji', 'leze') else 4.4), F.glow('bulb', .012)
    elif n == 'vyber':
        who(kuba=True), F.front_door(88), F.lift(0, 102), landing(.55), F.glow('bulb', .6), light('KubaFace', 0)
        light('Schody', 22)
        P.pose_kuba('L_Kuba', .62, -1.62, 0, 40, 0, 18)
    else:
        who(klek=True), F.front_door(GRIP), K.pose(zavira(GRIP)), F.dead(.10), landing(.45), light('KlekFace', 1.2), light('KlekLight', 3), light('KlekPrsty', 8), F.glow('bulb', .012)


def touches(names, skip=()):
    """What goes through what, right now."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    O, T = bpy.data.objects, {}
    for o in O:
        if o.type == 'MESH' and not o.hide_render and o.name not in skip:
            m = o.matrix_world
            T[o.name] = BVHTree.FromPolygons([m @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    return {a + ' + ' + b: len(T[a].overlap(T[b])) for a in names if a in T for b in T if b not in names and T[a].overlap(T[b])}


if __name__ == '__main__':
    cam, M = build()
    if sys.argv[1] == 'check':
        for n in VIEWS:
            still(n)
            print('CHECK %-8s' % n, touches(K.NAMES + ('Spac', 'SpacHead', 'L_Kuba', 'L_KubaHead')) or 'nothing touches')
        sys.exit()
    s = ps1.setup_render(int(sys.argv[1]))
    out = os.path.join(HERE, '..', 'out', 'part2')
    os.makedirs(out, exist_ok=True)
    for n in sys.argv[2:] or list(VIEWS):
        at, yaw, pitch, fov, ex, vig = VIEWS[n]
        F.lens(cam, fov)
        h.aim(cam, at, yaw, pitch)
        still(n)
        s.render.filepath = os.path.join(tempfile.gettempdir(), 's2_%s.png' % n)
        bpy.ops.render.render(write_still=True)
        img = ps1.ps1_post(np.array(Image.open(s.render.filepath).convert('RGB')), exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(out, 'step2_%s.png' % n))
        l = img @ np.array([.2126, .7152, .0722])
        print('%-8s brightness %.1f, near black %.0f%%, burnt out %.0f%%' % (n, l.mean(), 100 * (l < 10).mean(), 100 * (l > 250).mean()), flush=True)

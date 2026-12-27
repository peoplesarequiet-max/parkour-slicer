"""Tancuj!: the whole film as a function of time.

film.py render RAWDIR SAMPLES HEIGHT FRAMES...   (FRAMES: numbers, a:b or a:b:step)        film.py check
The talking part has fixed times. From DROP on everything is counted in beats of the song: change BPM (and DROP) and the dance fits another song."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'vent_horror', 'src')]
import numpy as np

FPS = 30
BPM = float(os.environ.get('BPM', 150))
DANCE = ['sturdy', 'paty', 'ruce', 'houpacka', 'sturdy', 'finale']
DROP, BEATS = 7.60, 8 * len(DANCE)
END = DROP + BEATS * 60 / BPM
LEN = round((END + 2.0) * FPS) / FPS
SHOTS = {'mesto': (0, 2.20), 'uredni': (2.20, 4.90), 'tlama': (4.90, 5.50), 'uvnitr': (5.50, 5.90), 'boty': (5.90, 7.00), 'oci': (7.00, DROP), 'tanec': (DROP, END), 'ty': (END, LEN)}
CHOMP = 5.74
SAY = (('m1', .25), ('m2', 2.42), ('m3', 4.62), ('m4', END + .28))
#        from, to, words, middle (0 = top), size, colour
TEXTS = ((0, 2.20, 'V tomhle|městě|je monstrum.', .185, 12, 'bila'), (2.35, 4.60, 'Když se mu|nelíbí, jak|tancuješ,', .185, 12, 'bila'), (4.62, 5.50, 'tak tě sní.', .50, 14, 'cervena'), (END + .20, LEN, 'A teď ty!', .118, 16, 'zluta'))
FADES = (2.20, 5.90)                                                        # quick, only between the scenes of the story. The dance is cut on the beat
#       from beat, eye, yaw, where on the picture the ground under the front row lies (0 = top, 1 = bottom), field of view: at its start and at its end
CUTS = ((0, ((0, -9.4, 1.5), 0, .80, 44), ((0, -8.8, 1.4), 0, .81, 44)),
        (4, ((-2.9, -6.4, .70), -21, .83, 56), ((-2.0, -6.2, .70), -15, .83, 56)),
        (8, ((2.3, -5.5, .45), 19, .83, 51), ((-1.6, -5.5, .45), -12, .83, 51)),
        (13, ((0, -8.6, 2.2), 0, .96, 40), ((0, -7.2, 2.4), 0, 1.02, 40)),
        (16, ((.7, -5.0, 1.55), 6, .92, 50), ((-.3, -4.8, 1.55), -2, .93, 50)),
        (20, ((0, -10.4, 3.6), 0, .82, 42), ((0, -9.4, 3.9), 0, .84, 42)),
        (24, ((3.4, -6.8, .70), 23, .82, 49), ((2.4, -6.8, .70), 16, .82, 49)),
        (28, ((-1.1, -5.4, 1.0), -9, .88, 56), ((1.0, -5.4, 1.0), 8, .88, 56)),
        (32, ((0, -10.4, 1.2), 0, .78, 42), ((0, -8.8, 1.2), 0, .80, 43)),
        (36, ((2.4, -6.4, .55), 16, .83, 51), ((-2.4, -6.4, .55), -16, .83, 51)),
        (40, ((0, -7.2, 1.4), 0, .84, 50), ((0, -8.4, 1.4), 0, .81, 48)),
        (44, ((-.6, -9.8, 1.3), -3, .80, 44), ((0, -8.6, 1.3), 0, .81, 44)))
SPOT = dict(teplak=(0, 0), babicka=(-1.42, .15), policajt=(1.45, .15), holka=(-.76, 1.75), kuchar=(.78, 1.75), skolak=(-2.2, 1.95), deda=(2.25, 1.95), zupan=(0, 2.75))
MON = 5.4                                                                   # where the monster dances
cut = lambda b: [c for c in CUTS if c[0] <= b + 1e-6][-1]
beat = lambda t: (t - DROP) * BPM / 60


def shot(t):
    for n, (a, b) in SHOTS.items():
        if a <= t < b - 1e-6:
            return n


def ramp(t, a, b):
    k = float(np.clip((t - a) / (b - a), 0, 1))
    return k * k * (3 - 2 * k)


def rush(t, a, b):
    return float(np.clip((t - a) / (b - a), 0, 1)) ** 2.6


def snap(t, a, b):
    return 1 - (1 - float(np.clip((t - a) / (b - a), 0, 1))) ** 3


def fade(t):
    return min([1.0] + [float(np.clip((abs(t + .5 / FPS - f) - .02) / .11, 0, 1)) for f in FADES])


def pulse(b):
    return math.exp(-3.2 * (b % 1))


def shake(t, at, big, long=.30):
    k = (t - at) / long
    return big * (1 - k) ** 2 * np.array((math.sin(t * 97), math.sin(t * 121 + 1))) if 0 <= k < 1 else np.zeros(2)


def feet(at, low, fov):
    """The pitch that puts the ground at y = 0 so far down in the picture."""
    return math.degrees(math.atan((2 * low - 1) * math.tan(math.radians(fov) / 2)) - math.atan(at[2] / math.hypot(at[0], at[1])))


def camera(t):
    """-> eye, yaw (+ = left), pitch, field of view"""
    n = shot(t)
    if n == 'mesto':
        k = t / 2.2
        return np.array((.10 * k, -9.4 + .7 * k, 1.75)), 0, 15.5 + 1.0 * k, 56
    if n == 'uredni':
        k = ramp(t, 2.2, 4.9)
        return np.array((0, -5.9 + .5 * k, 1.05)), 0, 15.5 + 1.0 * k, 56
    if n in ('tlama', 'uvnitr'):
        return None                                                         # hangs on the head of the monster, see setup
    if n == 'boty':
        k = ramp(t, 5.9, 7.0)
        return np.array((.10, -2.35 + .20 * k, .50)), 0, 3.5, 50
    if n == 'oci':
        return None
    if n == 'ty':
        k = snap(t, END, END + .5)
        s = shake(t, END, .5)
        at, fov = np.array((0, -8.6 + 1.9 * k, 1.3 + .5 * k)), 44 - 1 * k
        return at, s[0], feet(at, .81 + .10 * k, fov) + s[1], fov
    b = beat(t)
    c = cut(b)
    nx = [q[0] for q in CUTS if q[0] > c[0]] + [BEATS]
    k = (b - c[0]) / (nx[0] - c[0])
    at, yaw, pitch, fov = [np.array(u, float) + (np.array(v, float) - np.array(u, float)) * k for u, v in zip(c[1], c[2])]
    fov = float(fov) - 1.2 * pulse(b)
    return at, float(yaw), feet(at, float(pitch), fov), fov


# ---------------------------------------------------------------- the scene
def build():
    import bpy
    import people, ps1, town
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {}
    F = people.crowd(M)
    mo = people.monster(M)
    people.left_over(M)
    town.build(M)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.data.sensor_fit, cam.data.clip_end, cam.data.clip_start = 'VERTICAL', 220, .03
    S = dict(M=M, F=F, mo=mo, cam=cam, snap={}, height=None)
    return S


def lens(fov, height):
    """The grid the corners snap to has to know the field of view."""
    import bpy, ps1
    if 'group' not in S:
        S['group'] = ps1.snap_group(S['cam'], math.radians(fov), height)
        ps1.add_snap(S['group'])
        # every number that depends on the lens is k = (height / 2) / tan(fov / 2)
        k0 = (height / 2) / math.tan(math.radians(fov) / 2)
        S['k'] = [i for n in S['group'].nodes for i in getattr(n, 'inputs', []) if hasattr(i, 'default_value') and isinstance(i.default_value, float) and abs(i.default_value - k0) < 1e-2]
        assert len(S['k']) >= 2, len(S['k'])
    for i in S['k']:
        i.default_value = (height / 2) / math.tan(math.radians(fov) / 2)
    S['cam'].data.angle = math.radians(fov)


def show(names, on):
    import bpy
    for n in names:
        bpy.data.objects[n].hide_render = not on


def lights(**k):
    import bpy
    for n, v in k.items():
        o = bpy.data.objects[n].data
        if isinstance(v, tuple):
            o.energy, o.color = v
        else:
            o.energy = v
        bpy.data.objects[n].hide_render = o.energy <= 0


def hang(cam, f, x, at, yaw, eye, to, roll=0.0):
    """The camera in the head of the monster: eye and target in the axes of its head bone."""
    from mathutils import Vector
    from figure import B, rot
    R, O = f.bones(x)
    W = rot('z', yaw)
    w = lambda p: W @ (O[B['head']] + R[B['head']] @ np.array(p, float)) + (*at, 0)
    e, t = w(eye), w(to)
    cam.location = e
    q = (Vector(t) - Vector(e)).to_track_quat('-Z', 'Y').to_euler()
    q.rotate_axis('Z', math.radians(roll))
    cam.rotation_euler = q


def setup(t, height):
    import bpy
    from mathutils import Euler
    import moves as Mv, people, town
    n, F, mo, cam = shot(t), S['F'], S['mo'], S['cam']
    ob = bpy.data.objects
    dance = n in ('tanec', 'ty')
    b = beat(t) if n == 'tanec' else BEATS if n == 'ty' else 0
    # ---- light
    base = dict(Celni=(5200, (1.0, .92, .84)), Kuzel=0, Lampa0=520, Lampa1=520, LampaV=700, Mesicek=9000)
    for i in range(2):
        base['Disko%d' % i] = base['Zada%d' % i] = 0
    if n == 'mesto':
        base.update(Celni=(1500, (.62, .66, 1.0)), LampaV=900)
    elif n in ('uredni', 'boty'):
        base.update(Celni=(1500, (.70, .72, 1.0)), Kuzel=2600, Lampa0=260, Lampa1=260, LampaV=350)
    elif n in ('tlama', 'uvnitr', 'oci'):
        base.update(Celni=(3000, (.86, .84, 1.0)))
    if dance:
        p, i = (.30 + .70 * pulse(b), int(b)) if n == 'tanec' else (.8, 3)
        base['Celni'] = (2100, (1.0, .92, .84))
        for j in range(2):
            base['Disko%d' % j] = (30000 * p, town.PARTY[(i + 2 * j) % 4])
            base['Zada%d' % j] = (26000 * p, town.PARTY[(i + 1 + 2 * j) % 4])
    lights(**base)
    for i in range(4):
        e = 1.15 if not dance else (.35 + 1.75 * pulse(b) if (int(b) + i) % 2 == 0 else .35)
        for nd in S['M']['party%d' % i].node_tree.nodes:
            if nd.type == 'EMISSION':
                nd.inputs['Strength'].default_value = e
    # ---- who is there
    show(['Cedule'], n == 'mesto')
    show(['BotyL', 'BotyR', 'Bryle'], n == 'boty')
    for q, f in F.items():
        f.ob.hide_render = not (q == 'urednik' and n == 'uredni' or q != 'urednik' and n in ('boty', 'tanec', 'ty', 'uvnitr'))
    mo.ob.hide_render = n == 'boty'
    ob['Cedule'].location, ob['Cedule'].rotation_euler = (-.34, -4.5, 0), (0, 0, math.radians(5))
    # ---- the townspeople
    if n in ('tanec', 'ty'):
        x = Mv.pose(DANCE, b)
        for q, at in SPOT.items():
            F[q].pose(x, at, 180)
    elif n in ('boty', 'uvnitr'):
        for i, (q, at) in enumerate(SPOT.items()):
            j = snap(t, 6.42, 6.52) * (1 - snap(t, 6.60, 6.85))                             # the burp makes them jump
            x = Mv.K(pz=.94 - .06 * j, cpitch=4, hpitch=(14 if n == 'boty' else -10), hyaw=0, hL=(.10, .30, -.62 + .10 * j, .3), hR=(.10, .30, -.62 + .10 * j, .3), cyaw=1.2 * math.sin(t * 60 + i))   # they shiver
            F[q].pose(x, *(((at[0] * .92, at[1] + 2.6), 180) if n == 'boty' else ((at[0] * 1.1, -4.2 - at[1]), 0)))
    if n == 'uredni':
        F['urednik'].pose(Mv.pose(['spatne', 'spatne'], (t - 2.2) * 3.1), (0, 0), 180)
    if n == 'boty':
        k = snap(t, 6.05, 6.25)
        ob['BotyL'].matrix_world = __import__('mathutils').Matrix.Translation((.13, .0, 0)) @ Euler((0, 0, math.radians(172))).to_matrix().to_4x4()
        a = min(1, max(0, (t - 6.12) / .16)) ** 2 * 82                                      # one of them falls over
        ob['BotyR'].matrix_world = __import__('mathutils').Matrix.Translation((-.13, -.02, .055 * a / 82)) @ Euler((0, math.radians(-a), math.radians(196))).to_matrix().to_4x4()
        z = max(.02, 1.5 - 14 * max(0, t - 5.98) ** 2) if t < 6.31 else .02 + .10 * abs(math.sin((t - 6.31) * 16)) * math.exp(-(t - 6.31) * 9)
        ob['Bryle'].matrix_world = __import__('mathutils').Matrix.Translation((.42, -.30, z)) @ Euler((math.radians(12 + (0 if t > 6.31 else 200 * (6.31 - t))), 0, math.radians(24))).to_matrix().to_4x4()
    # ---- the monster
    at, yaw, x = (0, MON), 180, Mv.rest()
    face = dict(jaw=0, angry=0, eyes=(0, 0), wide=0)
    z = 0
    if n == 'mesto':                                                        # it comes up behind the roofs
        k = snap(t, .15, 1.5)
        at, z = (.55, 18.6), 2.5 + 1.8 * k
        x = Mv.K(cpitch=4, hpitch=2, hroll=-7 * ramp(t, 1.2, 2.0), hyaw=5, huL=-.3, huR=-.3, hoL=.7, hoR=.7)
        face = dict(jaw=.10 * ramp(t, 1.3, 1.9), angry=.35, eyes=(.3 - .5 * ramp(t, 1.0, 1.5), -.5), wide=0)
    elif n == 'uredni':
        k, a = snap(t, 3.45, 3.75), snap(t, 4.25, 4.45)
        at = (0, 4.6)
        x = Mv.K(cpitch=10 + 10 * a, hpitch=14 + 4 * a, hroll=-13 * k * (1 - a), pz=.93, hL=(.22, .25, -.80), hR=(.22, .25, -.80))
        face = dict(jaw=.16 * a, angry=k, eyes=(0, -.75), wide=0)
    elif n in ('tlama', 'uvnitr'):
        at = (0, 4.6)
        x = Mv.K(cpitch=10, hpitch=-8 if n == 'tlama' else 12, pz=.80, hL=(.75, .55, -.05), hR=(.75, .55, -.05))
        o = snap(t, 4.95, 5.25) if n == 'tlama' else 1 - rush(t, 5.52, CHOMP)
        face = dict(jaw=.15 + .28 * o if n == 'tlama' else .43 * o, angry=1, eyes=(0, -.6), wide=0, gape=o)
    elif n == 'oci':
        x = Mv.K(cpitch=6, hpitch=4, pz=.95, hroll=4)
        face = dict(jaw=.0, angry=.45 * (1 - snap(t, 7.30, 7.42)), eyes=(-.9 + 1.8 * snap(t, 7.10, 7.22) - .9 * snap(t, 7.30, 7.42), -.35), wide=.6 * snap(t, 7.30, 7.42))
    elif n == 'tanec':
        x = Mv.pose(DANCE, b)
        q = DANCE[int(min(b, BEATS - .01) // 8)]
        face = dict(jaw=.22 + .45 * pulse(b), angry=.25 if q in ('sturdy', 'finale') else 0, eyes=(.5 * math.sin(b * math.pi / 4), -.35), wide=.5)
    elif n == 'ty':
        x = Mv.pose(DANCE, BEATS)
        k = snap(t, END + .10, END + .40)
        x[Mv.I['cpitch']] += 9 * k
        x[Mv.I['hroll']] += -9 * snap(t, END + 1.0, END + 1.2)
        face = dict(jaw=.10 + .5 * snap(t, END + .28, END + .40) * (1 - snap(t, END + .85, END + 1.0)), angry=.75 * k, eyes=(0, -.55), wide=0)
    people.look(mo, **face)
    mo.pose(x, at, yaw)
    mo.ob.location.z = z
    mo.ob.scale = [1.45 if n == 'mesto' else 1] * 3                         # a cheat: it has to look over the roofs
    if n == 'mesto':
        mo.ob.location.x, mo.ob.location.y = -.45 * at[0], -.45 * at[1]
    else:
        mo.ob.location.x = mo.ob.location.y = 0
    # ---- the camera
    c = camera(t)
    if c is None:
        if n == 'tlama':                                                    # it comes at you with its mouth open
            k = rush(t, 4.96, 5.50)
            fov, s = 60 + 14 * k, shake(t, 5.3, .8, .5)
            hang(cam, mo, x, at, yaw, (0, 5.6 - 5.1 * k, .70 - .02 * k), (0, -1, .95 - .20 * k), s[0])
        elif n == 'uvnitr':                                                 # and this is what you see from inside
            fov, s = 78, shake(t, CHOMP, .06, .16)
            hang(cam, mo, x, at, yaw, (s[0], -.42, .52 + s[1]), (0, 2.2, .46))
        else:
            k = ramp(t, 7.0, DROP)
            fov = 40 - 5 * k
            hang(cam, mo, x, at, yaw, (0, 4.6, .8), (0, 0, 1.08))
    else:
        e, yaw_, pitch, fov = c
        cam.location = e
        cam.rotation_euler = Euler((math.radians(90 + pitch), 0, math.radians(yaw_)))
    lens(fov, height)


GRADE = dict(mesto=(1.30, .34), uredni=(1.30, .40), tlama=(1.15, .30), uvnitr=(1.25, .45), boty=(1.45, .40), oci=(1.15, .34), tanec=(1.16, .24), ty=(1.14, .34))


def finish(img, t):
    """What Blender made -> what is shown, still small."""
    import ps1
    ex, vig = GRADE[shot(t)]
    if t >= CHOMP - .01 and shot(t) == 'uvnitr':
        ex *= .25
    return (ps1.ps1_post(img, exposure=ex, vignette=vig, scale=1) * fade(t)).astype(np.uint8)


def frames(a):
    return [f for s in a for f in (range(*map(int, s.split(':'))) if ':' in s else (int(s),))]


def render(raw, samples, height, fr):
    import bpy, ps1
    os.makedirs(raw, exist_ok=True)
    build()
    s = ps1.setup_render(samples, round(height * 9 / 16), height)
    for f in fr:
        p = os.path.join(raw, 'f%04d.png' % f)
        if os.path.exists(p) or not shot(f / FPS):
            continue
        setup(f / FPS, height)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)


def check(step=.25):
    """The dance: does anybody go through anybody else, does a standing foot slide, does anything sink into the ground, does everybody do the same."""
    import bpy                                                              # first, it brings mathutils
    from mathutils.bvhtree import BVHTree
    import moves as Mv
    build()
    who = {**{q: (S['F'][q], at) for q, at in SPOT.items()}, 'monstrum': (S['mo'], (0, MON))}
    poly = {q: [tuple(p.vertices) for p in f.ob.data.polygons] for q, (f, _) in who.items()}
    hits, low, slide, last = {}, {}, {}, {}
    for b in np.arange(0, BEATS, step):
        x, T = Mv.pose(DANCE, b), {}
        for q, (f, at) in who.items():
            v = f.verts(x, at, 180)
            low[q] = min(low.get(q, 9), float(v[:, 2].min()))
            T[q] = BVHTree.FromPolygons([tuple(p) for p in v], poly[q])
        for i, q in enumerate(who):
            for r in list(who)[i + 1:]:
                n = len(T[q].overlap(T[r]))
                if n:
                    hits.setdefault(q + ' + ' + r, []).append((round(float(b), 2), n))
    for s in 'LR':                                                          # standing = on the ground now and a moment later
        i = [Mv.I[n + s] for n in ('fx', 'fy', 'fz')]
        for b in np.arange(0, BEATS, .05):
            p, q = Mv.pose(DANCE, b), Mv.pose(DANCE, b + .05)
            if max(p[i[2]], q[i[2]], p[Mv.I['jump']], q[Mv.I['jump']]) < 1e-3 and p[Mv.I['spin']] == q[Mv.I['spin']]:
                d = math.hypot(p[i[0]] - q[i[0]], p[i[1]] - q[i[1]])
                slide[DANCE[int(b // 8)]] = max(slide.get(DANCE[int(b // 8)], 0), d)
    print('CHECK through each other:', {k: (len(v), 'beats', v[0][0], v[-1][0], 'most', max(n for _, n in v)) for k, v in hits.items()} or 'nobody')
    print('CHECK lowest point in metres:', {k: round(v, 3) for k, v in low.items()})
    print('CHECK a standing foot slides at most (in legs, per 1/20 beat):', {k: round(v, 4) for k, v in slide.items()})


if __name__ == '__main__':
    if sys.argv[1] == 'render':
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), frames(sys.argv[5:]))
    else:
        check()

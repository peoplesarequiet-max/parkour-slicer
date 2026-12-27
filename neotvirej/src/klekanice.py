"""Klekánice, whole. She has lain in Kuba's bed with his face on: a small child's head, his pyjama top torn over her ribs, and under it a body that does not end.

Everything in world coordinates. A pose is a dict of points: spine (hips to skull), skirt (hips to hem), legs, two arms as in postavy.arm_verts, head (turn, nod, tilt)."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
import creature as C, postavy as P, ps1
import tex as X

V = lambda q: np.asarray(q, float)
RINGS, SIDES = 34, 10
#        along the spine: 0 = hips .. 1 = skull | half width, half depth
SHAPE = ((0, .115, .090), (.10, .085, .070), (.20, .066, .056), (.32, .098, .080), (.46, .132, .100), (.58, .150, .086), (.64, .120, .066), (.69, .050, .048), (.75, .036, .036), (.90, .031, .031), (1, .034, .034))
PYJAMA = (11, 23)                                                           # these rings are Kuba's pyjama top
SHOULDER = .575


def materials(M):
    kid = dict(skin=(.84, .70, .62), hair=(.10, .06, .04), fringe=.34, kid=True)
    for n, a in dict(spac_mluvi=dict(eyes=1.5, mouth=.55, worry=.2), spac_usmev=dict(eyes=1.7, worry=-.3, grin=.45, pin=.62), klek_usmev=dict(eyes=1.9, worry=-.8, grin=1.0, pin=.42)).items():
        M[n] = ps1.material(n, ps1.image(n, X.face(**a, **kid)))
    M['dress'] = ps1.material('dress', ps1.image('dress', X.rag()), (.62, .55, .60))
    return M


def smooth_curve(p, n):
    """n points, evenly spaced, on a Catmull-Rom curve through p."""
    p = V(p)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, out[:, k]) for k in range(3)], 1)


def frames(c, side):
    """Across and out of the back, for every point of a curve."""
    t = np.gradient(c, axis=0)
    a = [C.ortho(V(side), C.unit(q)) for q in t]
    return a, [np.cross(C.unit(q), w) for q, w in zip(t, a)]


SKIRT = 9
LEG = (.53, .53)                                                            # thigh, shin
ARM = (.60, .50, .44, .42)                                                  # shoulder, three elbows, wrist


def solve(p):
    """A pose as it is written down -> arrays, all of the same shape, so that two poses can be mixed."""
    if 'c' in p:
        return p
    A = []
    for k, a in enumerate(p['arms']):
        c = V(a.get('curl', C.FLAT))
        A.append(dict(joints=V(a['joints']), at=V(a['at']), fwd=C.unit(V(a['fwd'])), nrm=C.unit(V(a['nrm'])), curl=np.tile(c, (5, 1)) if c.ndim == 1 else c, spread=a.get('spread', 1.2), size=a.get('size', P.HAND), finger=a.get('finger', P.FINGER)))
    return dict(c=smooth_curve(p['spine'], RINGS), d=smooth_curve(p['skirt'], SKIRT), hem=p.get('hem', .25), size=p.get('size', 1.12), head=V(p['head']), legs=[dict(ankle=V(q[-2]), toe=V(q[-1])) for q in p['legs']], arms=A)


PARTS = ('spine', 'head', 'leg0', 'leg1', 'arm0', 'arm1')


def mix(p, q, k, lift=.12, away=.14):
    """k: 0 = p .. 1 = q, one number or one for each of PARTS. A foot is lifted when it moves, a hand comes off the wall."""
    k = {n: k for n in PARTS} if not isinstance(k, dict) else k
    p, q = solve(p), solve(q)
    m = lambda a, b, k_: a + (b - a) * k_
    out = {n: m(p[n], q[n], k['spine']) for n in ('c', 'd', 'hem', 'size')}
    out['head'] = m(p['head'], q['head'], k['head'])
    out['legs'], out['arms'] = [], []
    for i, (a, b) in enumerate(zip(p['legs'], q['legs'])):
        s = k['leg%d' % i]
        up = V((0, 0, lift * math.sin(math.pi * s))) if np.linalg.norm(a['ankle'] - b['ankle']) > .02 else 0
        out['legs'].append({n: m(a[n], b[n], s) + up for n in ('ankle', 'toe')})
    for i, (a, b) in enumerate(zip(p['arms'], q['arms'])):
        s = k['arm%d' % i]
        r = {n: m(a[n], b[n], s) for n in a}
        r['fwd'], r['nrm'] = C.unit(r['fwd']), C.unit(r['nrm'])
        if np.linalg.norm(a['at'] - b['at']) > .02:
            r['at'] = r['at'] + r['nrm'] * away * math.sin(math.pi * s)
        out['arms'].append(r)
    return out


def chain(root, joints, wrist, lengths):
    """The elbows, as near as possible to where they were asked for, with bones that keep their length."""
    J, L = [V(root)] + [V(j) for j in joints] + [V(wrist)], lengths
    d = np.linalg.norm(J[-1] - J[0])
    if d > sum(L) * .995:                                                   # out of reach: the bones give way a little rather than the hand letting go
        L = [l * d / (sum(L) * .995) for l in L]
    for _ in range(14):
        for i in range(len(L) - 1, 0, -1):
            J[i] = J[i + 1] + C.unit(J[i] - J[i + 1]) * L[i]
        for i in range(1, len(L)):
            J[i] = J[i - 1] + C.unit(J[i] - J[i - 1]) * L[i - 1]
    return J[1:-1]


def body(p):
    b = C.Builder()
    p = solve(p)
    side = V((1, 0, 0))
    c = p['c']
    fu, fv = frames(c, side)
    s = np.linspace(0, 1, RINGS)
    ru, rv = [np.interp(s, [q[0] for q in SHAPE], [q[k] for q in SHAPE]) for k in (1, 2)]
    k0, k1 = PYJAMA
    bones = [.010 * (i % 2) for i in range(RINGS)]                          # her backbone, all the way up the neck
    ribs = [1 - .16 * (i % 2) for i in range(RINGS)]
    b.tube(c[:k0 + 2], fu[:k0 + 2], fv[:k0 + 2], ru[:k0 + 2], rv[:k0 + 2], 0, SIDES, [(q * .7,) * 3 for q in ribs[:k0 + 2]], 0, 3, bump=bones)
    a = len(b.v)
    b.tube(c[k0:k1], fu[k0:k1], fv[k0:k1], ru[k0:k1] + .012, rv[k0:k1] + .012, 2, SIDES, [(.55 + .4 * min(1, i / 4),) * 3 for i in range(k1 - k0)], 0, 2, caps=(False, False))
    for i in range(SIDES):                                                  # torn at the bottom
        b.v[a + i] = b.v[a + i] - (c[k0 + 1] - c[k0]) * (.9 * math.sin(i * 2.6) + .5 * math.sin(i * 4.7)) + fu[k0] * math.sin(i * 2 * math.pi / SIDES) * .018
    b.tube(c[k1 - 1:], fu[k1 - 1:], fv[k1 - 1:], ru[k1 - 1:], rv[k1 - 1:], 0, SIDES, [(q,) * 3 for q in ribs[k1 - 1:]], 0, 4, bump=bones[k1 - 1:])
    # a skirt of rags from the hips down
    n, d = SKIRT, p['d']
    gu, gv = frames(d, side)
    w = np.interp(np.linspace(0, 1, n), (0, .12, .5, 1), (.100, .150, .185, p['hem']))
    a = len(b.v)
    b.tube(d, gu, [-q for q in gv], w, w * .78, 1, 14, [(.95 - .45 * i / n,) * 3 for i in range(n)], 0, 2.4, caps=(False, False))
    for i in range(14):
        for j in range(2, n):                                               # folds, and a hem in shreds
            q = a + j * 14 + i
            b.v[q] = d[j] + (b.v[q] - d[j]) * (1 + .13 * j / n * math.cos(i * math.pi))
        b.v[a + (n - 1) * 14 + i] = b.v[a + (n - 1) * 14 + i] + C.unit(d[-1] - d[-2]) * (.08 * math.sin(i * 2.3) + .05 * math.sin(i * 5.3))
    for i, l in enumerate(p['legs']):
        toe = l['toe']
        hip, ankle = c[0] + side * (-.06, .06)[i], l['ankle']
        e, r = ankle - hip, np.linalg.norm(ankle - hip)
        h_ = min(r, sum(LEG) * .999)
        a_ = (LEG[0] ** 2 - LEG[1] ** 2 + h_ * h_) / (2 * h_)
        J = [hip, hip + e / r * a_ * r / h_ + C.ortho(V((0, -1, .15)), e / r) * math.sqrt(max(0, LEG[0] ** 2 - a_ ** 2)), ankle]      # the knee points at you
        ctr, rad = [], []
        for q, r in zip(J, J[1:]):
            for t, w_ in ((0, .050), (.12, .034), (.5, .036), (.9, .030)):
                ctr.append(q + (r - q) * t), rad.append(w_)
        ctr.append(J[-1]), rad.append(.030)
        fu_, fv_ = frames(V(ctr), side)
        b.tube(ctr, fu_, fv_, rad, rad, 0, 6, [(.7,) * 3] * len(ctr), 0, 5)
        f = V(toe) - J[2]                                                   # a long bare foot
        ctr = [J[2] - f * .18, J[2] + f * .25, J[2] + f * .7, V(toe)]
        gu_, gv_ = frames(V(ctr), side)
        b.tube(ctr, gu_, gv_, (.024, .034, .040, .022), (.030, .028, .016, .010), 0, 6, [(.75,) * 3] * 3 + [(.4,) * 3], 0, 2)
    return b, c, fu


def arms(p, c, fu):
    out, p = [], solve(p)
    i = SHOULDER * (RINGS - 1)
    o = c[int(i)] + (c[int(i) + 1] - c[int(i)]) * (i % 1)
    for k, a in enumerate(p['arms']):
        q = (-1, 1)[k]
        s = o + fu[int(i)] * q * .150
        w = a['at'] - a['fwd'] * .016 * a['size'] + a['nrm'] * .030 * a['size']
        out.append(P.arm_verts([s] + chain(s, a['joints'], w, ARM), a['at'], a['fwd'], a['nrm'], side=q, curl=a['curl'], spread=a['spread'], size=a['size'], finger=a['finger']))
    return out


def mesh(M, name, b, mats):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in b.v], [], b.f)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
    c = np.ones((len(b.v), 4), np.float32)
    c[:, :3] = b.c
    me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    for n in mats:
        me.materials.append(M[n])
    me.polygons.foreach_set('material_index', b.m)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


NAMES = ('Klek', 'KlekRuka0', 'KlekRuka1', 'KlekHead')


def build(M, p):
    b, c, fu = body(p)
    mesh(M, 'Klek', b, ('old', 'dress', 'pyzamo'))
    for i, a in enumerate(arms(p, c, fu)):
        mesh(M, 'KlekRuka%d' % i, a, ('old', 'rag'))
    q = bpy.data.objects['SpacHead'].copy()
    q.data, q.name = q.data.copy(), 'KlekHead'
    bpy.context.scene.collection.objects.link(q)
    face('KlekHead', 'klek_usmev')
    pose(p)


def face(o, n):
    d = bpy.data.objects[o].data
    for i, m in enumerate(d.materials):
        if m.name[:4] in ('spac', 'klek'):
            d.materials[i] = bpy.data.materials[n]


def pose(p):
    """Puts her there. Returns the builders, for checks."""
    b, c, fu = body(p)
    a = arms(p, c, fu)
    for n, q in zip(NAMES, [b] + a):
        d = bpy.data.objects[n].data
        d.vertices.foreach_set('co', np.array(q.v, np.float32).ravel())
        d.update()
    p = solve(p)
    turn, nod, tilt = p['head']
    R = lambda x, k: Matrix.Rotation(math.radians(x), 4, k)
    bpy.data.objects['KlekHead'].matrix_world = Matrix.Translation(tuple(c[-1])) @ R(180 + turn, 'Z') @ R(-nod, 'X') @ R(tilt, 'Y') @ Matrix.Scale(p['size'], 4)
    return [b] + a


def build_neck(M):
    """First only the neck grows, out of the child's pyjamas. 'KlekKrk' in world coordinates."""
    mesh(M, 'KlekKrk', neck(.02), ('old',))


def neck(l, base=(.24, 5.67, .93)):
    """l: how long it has become, metres."""
    b, n, c0 = C.Builder(), 17, V(base)
    s = np.linspace(0, 1, n)
    c = np.stack([c0[0] + .06 * l * np.sin(s * 5.2), c0[1] - .42 * l * s ** 2.2, c0[2] + (l + .05) * s], 1)
    fu, fv = frames(c, (1, 0, 0))
    b.tube(c, fu, fv, .036 - .006 * np.sin(s * math.pi), .036 - .006 * np.sin(s * math.pi), 0, 8, [(1 - .16 * (i % 2),) * 3 for i in range(n)], 0, 3, bump=[.010 * (i % 2) for i in range(n)])
    b.top = c[-1]
    return b


def pose_neck(l):
    b = neck(l)
    d = bpy.data.objects['KlekKrk'].data
    d.vertices.foreach_set('co', np.array(b.v, np.float32).ravel())
    d.update()
    return b.top


# ---------------------------------------------------------------- her poses
FLOOR = dict(nrm=(0, 0, 1), fwd=(0, -1, 0), spread=1.4)
#  Out of the bed, on her hands: the back still under the blanket
LEZE = dict(spine=((.30, 5.60, .72), (.30, 5.56, 1.04), (.32, 5.38, 1.40), (.36, 5.08, 1.58), (.42, 4.78, 1.52), (.47, 4.54, 1.36), (.50, 4.40, 1.18)), skirt=((.30, 5.60, .76), (.30, 5.78, .64), (.30, 5.98, .56)),
            legs=(((.24, 5.62, .52), (.24, 5.40, .50)), ((.38, 5.62, .52), (.40, 5.40, .50))),
            arms=(dict(joints=((.06, 5.02, 1.16), (.02, 4.90, .74), (.06, 4.80, .34)), at=(.15, 4.64, .004), **FLOOR), dict(joints=((.78, 4.98, 1.16), (.92, 4.80, .74), (.90, 4.66, .34)), at=(.80, 4.44, .004), **FLOOR)),
            head=(0, 0, 22), hem=.16)
#  In his room, on her feet, as tall as the room lets her be. The head hangs down just under the lintel of his door.
STOJI = dict(spine=((.40, 4.86, 1.02), (.40, 4.90, 1.35), (.42, 4.94, 1.72), (.45, 4.90, 2.06), (.48, 4.70, 2.30), (.50, 4.42, 2.28), (.51, 4.22, 2.04), (.515, 4.12, 1.80)), skirt=((.40, 4.86, 1.06), (.40, 4.86, .62), (.40, 4.84, .10)),
             legs=(((.30, 4.84, .06), (.27, 4.60, .015)), ((.50, 4.84, .06), (.54, 4.61, .015))),
             arms=(dict(joints=((.10, 4.86, 1.62), (.16, 4.66, 1.20), (.10, 4.60, .82)), at=(.13, 4.52, .50), fwd=(.05, -.10, -1), nrm=(-1, -.3, 0), curl=(-6, -14, -22), spread=.8),
                   dict(joints=((.82, 4.86, 1.60), (.76, 4.66, 1.16), (.84, 4.60, .80)), at=(.80, 4.50, .46), fwd=(-.05, -.10, -1), nrm=(1, -.3, 0), curl=(-6, -14, -22), spread=.8)),
             head=(0, 6, 12))
#  Under the lintel: the head first, then the hands round the frame
PRUCHOD = dict(spine=((.44, 4.62, 1.02), (.44, 4.62, 1.36), (.46, 4.44, 1.64), (.48, 4.10, 1.76), (.50, 3.72, 1.76), (.51, 3.34, 1.70), (.52, 3.02, 1.56)), skirt=((.44, 4.62, 1.06), (.44, 4.66, .62), (.44, 4.68, .10)),
               legs=(((.32, 4.56, .06), (.29, 4.32, .015)), ((.56, 4.60, .06), (.60, 4.37, .015))),
               arms=(dict(joints=((.30, 3.66, 1.40), (.34, 3.30, 1.10), (.34, 3.02, 1.00)), at=(.004, 2.98, 1.24), fwd=(0, -.35, 1), nrm=(1, 0, 0), curl=C.FLAT, spread=1.4),
                     dict(joints=((.78, 3.62, 1.44), (.88, 3.18, 1.28), (1.12, 3.02, 1.10)), at=(1.18, 3.394, 1.34), fwd=(.10, 0, 1), nrm=(0, -1, 0), curl=C.FLAT, spread=1.5)),
               head=(0, 0, 24), hem=.23)
#  Through his door: she has bent under the lintel and straightens up again on this side, along the ceiling. The hands hold on to the walls.
DVERE = dict(spine=((.50, 4.20, 1.05), (.50, 4.02, 1.36), (.50, 3.74, 1.66), (.51, 3.36, 1.80), (.55, 2.94, 2.02), (.60, 2.56, 2.28), (.64, 2.24, 2.30), (.66, 2.06, 2.10)), skirt=((.50, 4.20, 1.08), (.50, 4.34, .62), (.50, 4.42, .10)),
             legs=(((.38, 4.30, .06), (.35, 4.06, .015)), ((.62, 4.28, .06), (.66, 4.05, .015))),
             arms=(dict(joints=((.30, 3.02, 1.58), (.34, 2.74, 1.40), (.30, 2.64, 1.62)), at=(.004, 2.56, 1.86), fwd=(0, -.55, 1), nrm=(1, 0, 0), curl=C.FLAT, spread=1.4),
                   dict(joints=((1.06, 3.04, 1.60), (1.34, 2.72, 1.36), (1.44, 2.44, 1.62)), at=(1.696, 2.62, 1.80), fwd=(0, -.45, 1), nrm=(-1, 0, 0), curl=C.FLAT, spread=1.4)),
             head=(-4, 8, -16), hem=.22)
#  Her face comes down to yours. Nothing else of her moves.
OBLICEJ = dict(DVERE, spine=((.50, 4.20, 1.05), (.50, 4.02, 1.36), (.50, 3.74, 1.66), (.51, 3.34, 1.82), (.54, 2.86, 2.08), (.57, 2.36, 2.30), (.60, 1.90, 2.24), (.61, 1.54, 1.90), (.61, 1.34, 1.50), (.61, 1.28, 1.30)), head=(0, 0, 20))

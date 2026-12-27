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


def body(p):
    b = C.Builder()
    side = V(p.get('side', (1, 0, 0)))
    c = smooth_curve(p['spine'], RINGS)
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
    n = 9
    d = smooth_curve(p['skirt'], n)
    gu, gv = frames(d, side)
    w = np.interp(np.linspace(0, 1, n), (0, .12, .5, 1), (.100, .150, .185, p.get('hem', .25)))
    a = len(b.v)
    b.tube(d, gu, [-q for q in gv], w, w * .78, 1, 14, [(.95 - .45 * i / n,) * 3 for i in range(n)], 0, 2.4, caps=(False, False))
    for i in range(14):
        for j in range(2, n):                                               # folds, and a hem in shreds
            q = a + j * 14 + i
            b.v[q] = d[j] + (b.v[q] - d[j]) * (1 + .13 * j / n * math.cos(i * math.pi))
        b.v[a + (n - 1) * 14 + i] = b.v[a + (n - 1) * 14 + i] + C.unit(d[-1] - d[-2]) * (.08 * math.sin(i * 2.3) + .05 * math.sin(i * 5.3))
    for i, (knee, ankle, toe) in enumerate(p['legs']):
        hip = V(p['spine'][0]) + side * (-.06, .06)[i]
        J = [hip, V(knee), V(ankle)]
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
    out = []
    i = SHOULDER * (RINGS - 1)
    o = c[int(i)] + (c[int(i) + 1] - c[int(i)]) * (i % 1)
    for k, a in enumerate(p['arms']):
        q = (-1, 1)[k]
        out.append(P.arm_verts([o + fu[int(i)] * q * .150] + [V(j) for j in a['joints']], a['at'], a['fwd'], a['nrm'], side=a.get('side', q), curl=a.get('curl', C.FLAT), spread=a.get('spread', 1.2), size=a.get('size', P.HAND), finger=a.get('finger', P.FINGER)))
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
    turn, nod, tilt = p['head']
    R = lambda x, k: Matrix.Rotation(math.radians(x), 4, k)
    bpy.data.objects['KlekHead'].matrix_world = Matrix.Translation(tuple(c[-1])) @ R(180 + turn, 'Z') @ R(-nod, 'X') @ R(tilt, 'Y') @ Matrix.Scale(p.get('size', 1.12), 4)
    return [b] + a


# ---------------------------------------------------------------- her poses
#  In his room, on her feet, as tall as the room lets her be. The head hangs down just under the lintel of his door.
STOJI = dict(spine=((.40, 4.86, 1.02), (.40, 4.90, 1.35), (.42, 4.94, 1.72), (.45, 4.90, 2.06), (.48, 4.70, 2.30), (.50, 4.42, 2.28), (.51, 4.22, 2.04), (.515, 4.12, 1.80)), skirt=((.40, 4.86, 1.06), (.40, 4.86, .62), (.40, 4.84, .10)),
             legs=(((.30, 4.76, .54), (.30, 4.84, .06), (.27, 4.60, .015)), ((.50, 4.74, .54), (.50, 4.84, .06), (.54, 4.61, .015))),
             arms=(dict(joints=((.10, 4.86, 1.62), (.16, 4.66, 1.20), (.10, 4.60, .82)), at=(.13, 4.52, .50), fwd=(.05, -.10, -1), nrm=(-1, -.3, 0), curl=(-6, -14, -22), spread=.8),
                   dict(joints=((.82, 4.86, 1.60), (.76, 4.66, 1.16), (.84, 4.60, .80)), at=(.80, 4.50, .46), fwd=(-.05, -.10, -1), nrm=(1, -.3, 0), curl=(-6, -14, -22), spread=.8)),
             head=(0, 6, 12))
#  Through his door: she bends under the lintel and straightens up again on this side, along the ceiling. The hands hold on to the frame and the wall.
DVERE = dict(spine=((.50, 4.20, 1.05), (.50, 4.02, 1.36), (.50, 3.74, 1.66), (.51, 3.36, 1.80), (.55, 2.94, 2.02), (.60, 2.56, 2.28), (.64, 2.24, 2.30), (.66, 2.06, 2.10)), skirt=((.50, 4.20, 1.08), (.50, 4.34, .62), (.50, 4.42, .10)),
             legs=(((.40, 4.02, .56), (.38, 4.30, .06), (.35, 4.06, .015)), ((.60, 4.00, .56), (.62, 4.28, .06), (.66, 4.05, .015))),
             arms=(dict(joints=((.24, 3.02, 1.58), (.20, 2.74, 1.40), (.16, 2.62, 1.68)), at=(.004, 2.56, 1.86), fwd=(0, -.55, 1), nrm=(1, 0, 0), curl=C.FLAT, spread=1.4),
                   dict(joints=((1.06, 3.04, 1.60), (1.34, 2.72, 1.36), (1.44, 2.44, 1.62)), at=(1.696, 2.62, 1.80), fwd=(0, -.45, 1), nrm=(-1, 0, 0), curl=C.FLAT, spread=1.4)),
             head=(-4, 8, -16), hem=.22)

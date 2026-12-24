"""Mom: a low-poly head, hair and shoulders in the colours of her portrait.   Local axes: x = her left, y = the way she looks, z = up; origin = middle of the head."""
import math
import numpy as np
from mathutils import Vector
import ps1
import textures as T
from room import Mesh

#        height,  half width, front, back
RINGS = ((-.1235, .002, .042, -.040), (-.122, .020, .062, -.020), (-.112, .040, .078, .000), (-.090, .055, .086, .030), (-.060, .065, .087, .055), (-.028, .071, .086, .078), (.004, .075, .087, .090),
         (.036, .076, .088, .096), (.068, .072, .083, .094), (.096, .058, .064, .080), (.114, .034, .036, .050), (.121, .004, .004, .006))
N = 14


def materials(M):
    #            eyes, mouth, look, worry          (up towards the ceiling = her right while she lies with her face to the window)
    for n, a in dict(sleep=(0, 0), half=(.35, 0), awake=(.95, .06), glance=(1.15, .12, (-.6, -.1), .5), sees=(1.35, .30, (-1.0, -.1), 1.0), fear=(1.35, .95, (0, 0), 1.0), talk=(1.0, .28, (0, 0), .7), rest=(.85, .10, (0, 0), .5), asks=(1.0, .06, (0, 0), .8)).items():
        M['mom_' + n] = ps1.material('mom_' + n, ps1.image('mom_' + n, T.mom_face(*a)))
    M['hair'] = ps1.material('hair', ps1.image('hair', T.hair()))
    M['skin'] = ps1.material('skin', ps1.image('skin', T.cloth(T.SKIN, 99) * .4 + np.array(T.SKIN) * .58))
    M['yours'] = ps1.material('yours', ps1.image('yours', T.cloth((.62, .47, .39), 104) * .35 + np.array((.62, .47, .39)) * .62))          # your own skin
    M['grey'] = ps1.material('grey', ps1.image('grey', T.cloth((.27, .31, .37), 105)))                                                          # your sleeve
    M['pyjama'] = ps1.material('pyjama', ps1.image('pyjama', T.cloth(T.PYJAMA, 100)))
    return M


def loft(m, rings, mat, uv, shade=None, closed=True):
    """Skin over a list of rings of points; uv(point, i, j) -> (u, v)."""
    k = m._mat(mat)
    b, n = len(m.v), len(rings[0])
    for r in rings:
        for p in r:
            m.v.append(Vector(p))
            m.sh.append(1.0 if shade is None else shade(p))
    for j in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            i2 = (i + 1) % n
            m.f.append((b + j * n + i, b + j * n + i2, b + (j + 1) * n + i2, b + (j + 1) * n + i))
            m.uv += [uv(rings[a][c], c if not (closed and c == 0 and d) else n, a) for a, c, d in ((j, i, 0), (j, i2, 1), (j + 1, i2, 1), (j + 1, i, 0))]
            m.mi.append(k)


def head(M, face='sleep', name='MomHead', long=.185):
    m = Mesh(name)
    rings = []
    for z, w, f, b in RINGS:
        r = []
        for i in range(N):
            a = 2 * math.pi * i / N                                         # 0 = nose
            c, s = math.cos(a), math.sin(a)
            y = (f if c > 0 else b) * math.copysign(abs(c) ** .80, c)
            if i == 0:                                                      # the nose, and the chin
                y += {-.028: .024, .004: .012, -.112: .006, -.122: .004}.get(z, 0)
            r.append((w * math.copysign(abs(s) ** .85, s), y, z))
        rings.append(r)
    loft(m, rings, M['mom_' + face], lambda p, i, j: (.5 + p[0] / .165, (p[2] + .125) / .250))
    # ---- hair: a cap with a fringe, falling to the shoulders at the sides and the back
    H, cols = [], 18
    for t in (0, .04, .12, .25, .42, .62, .82, 1):
        r = []
        for i in range(cols):
            a = 2 * math.pi * i / cols
            c, s = math.cos(a), math.sin(a)
            front = max(0.0, min(1.0, (c - .52) / .22))
            low = -long * (1 - front) + (.040 + .010 * math.sin(i * 2.1)) * front
            z = .136 + (low - .136) * t
            q = min(1.0, max(0.0, (z + .125) / .245))
            w = float(np.interp(z, [g[0] for g in RINGS], [g[1] for g in RINGS])) if z > -.03 else .072
            f = float(np.interp(z, [g[0] for g in RINGS], [g[2] for g in RINGS])) if z > 0 else .055
            b = float(np.interp(z, [g[0] for g in RINGS], [g[3] for g in RINGS])) if z > 0 else .092
            if z > .096:                                                    # the crown closes round, clear of the skull
                k = max(0.0, (.140 - z) / .044) ** .5
                w, f, b = .062 * k, .068 * k, .084 * k
            o = .017 + .010 * (1 - q) + .003 * math.sin(i * 5.3 + t * 4)
            r.append(((w + o) * s, ((f if c > 0 else b) + (o if c < .5 else .010)) * c, z))
        H.append(r)
    loft(m, H, M['hair'], lambda p, i, j: (i / cols * 3, j / 7), lambda p: .62 + .38 * min(1, max(0, (p[2] + .19) / .30)))
    return m


def bust(M, m, arms=True):
    """Neck, shoulders and pyjama top below a head at the origin."""
    ring = lambda z, w, d, y=0.0, n=12: [(w * math.copysign(abs(math.sin(a)) ** .8, math.sin(a)), y + d * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), z) for a in (2 * math.pi * i / n for i in range(n))]
    loft(m, [ring(-.235, .050, .050, -.015), ring(-.09, .044, .046, .0)], M['skin'], lambda p, i, j: (i / 6, j * .5), lambda p: .72)
    loft(m, [ring(-.78, .165, .112), ring(-.60, .158, .108), ring(-.40, .175, .118), ring(-.265, .190, .108, -.01), ring(-.205, .160, .086, -.015), ring(-.165, .068, .062, -.018)], M['pyjama'],
         lambda p, i, j: (i / 4, j * .5), lambda p: .80 + .2 * min(1, (p[2] + .8) / .5))
    loft(m, [ring(-.196, .098, .072, -.012), ring(-.150, .066, .064, -.006)], M['white'], lambda p, i, j: (i / 6, j * .4), lambda p: .55)                 # collar
    for z in (-.29, -.37, -.45, -.53):                                      # buttons
        y = float(np.interp(z, (-.60, -.40, -.265), (.108, .118, .098)))
        m.box((-.009, y - .004, z - .009), (.009, y + .006, z + .009), M['white'])
    if arms:
        for s in (-1, 1):
            tube(m, [(s * .180, -.01, -.245), (s * .225, .0, -.50), (s * .215, .07, -.76)], (.056, .046, .036), M['pyjama'])
    return m


def tube(m, pts, rad, mat, n=8, shade=None):
    pts = [Vector(p) for p in pts]
    R = []
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized()
        w = d.cross(u)
        R.append([tuple(p + rad[k] * (math.cos(a) * u + math.sin(a) * w)) for a in (2 * math.pi * i / n for i in range(n))])
    loft(m, R, mat, lambda p, i, j: (i / 4, j * .8), shade)
    return m


def clasp(M, name='Clasp'):
    """Her hand round yours while you run, seen from your eyes: x = right, y = the way you run, z = up, origin = your eye."""
    m, V = Mesh(name), lambda *q: Vector(q)
    # ---- your bare arm, and your hand under hers
    wrist, C = V(-.005, .335, -.262), V(.045, .425, -.222)
    a = (C - wrist).normalized()
    tube(m, [V(-.105, .09, -.44), V(-.055, .21, -.350), V(-.020, .298, -.286)], (.050, .044, .034), M['grey'], 10, lambda p: .55 + .45 * min(1, max(0, (p[1] - .10) / .2)))
    tube(m, [V(-.030, .272, -.304), wrist, wrist + a * .035], (.029, .027, .031), M['yours'], 10, lambda p: .9)

    def finger(pts, rad, mat, shade):
        tip = (pts[-1] - pts[-2]).normalized()
        tube(m, pts + [pts[-1] + tip * rad[-1] * .5], (*rad, .0008), mat, 6, lambda p: shade)
    n = V(-.12, -.40, .90).normalized()                                     # back of the hands, towards your eyes
    s = a.cross(n).normalized()                                             # to the right
    flat = lambda c, w, t, k=10: [tuple(c + s * w * math.cos(q) + n * t * math.sin(q)) for q in (2 * math.pi * i / k for i in range(k))]
    loft(m, [flat(wrist + a * .025, .029, .022), flat(wrist + a * .055, .039, .020), flat(C + a * .030, .041, .017), flat(C + a * .060, .036, .012)], M['yours'], lambda p, i, j: (i / 5, j * .4), lambda p: .88)
    for i in range(4):                                                      # your fingers hold on to the edge of her hand
        b = C + a * .055 + s * (-.028 + .019 * i)
        finger([b, b + a * .030 + n * .008, b + a * .030 + n * .040, b + a * .002 + n * .050], (.0100, .0094, .0088, .0068), M['yours'], .84)
    # ---- mom's arm comes from the front right: red sleeve with a white cuff, her hand over the back of yours
    w = V(.142, .520, -.178)
    d = (C + n * .030 - w).normalized()                                     # the way her fingers point
    u = (n - d * n.dot(d)).normalized()
    q = d.cross(u).normalized()
    ring = lambda c, x, t, k=10: [tuple(c + q * x * math.cos(o) + u * t * math.sin(o)) for o in (2 * math.pi * i / k for i in range(k))]
    tube(m, [w - d * .012, V(.215, .600, -.158), V(.40, .80, -.120), V(.62, 1.02, -.06)], (.034, .046, .056, .066), M['pyjama'], 10, lambda p: .92)
    tube(m, [w + d * .004, w - d * .026], (.0365, .0385), M['white'], 10, lambda p: .8)
    loft(m, [ring(w, .023, .018), ring(w + d * .030, .030, .018), ring(w + d * .062, .040, .017), ring(w + d * .098, .040, .013)], M['skin'], lambda p, i, j: (i / 5, j * .4), lambda p: 1.0)
    for i in range(4):
        b = w + d * .094 + q * (-.030 + .0195 * i)
        l = (.90, 1.0, .97, .80)[i]
        finger([b, b + (d * .034 + u * .002) * l, b + (d * .050 - u * .022) * l, b + (d * .040 - u * .046) * l], (.0104, .0100, .0088, .0066), M['skin'], .94)
    t = w + d * .036
    finger([t - q * .026, t - q * .046 + d * .030 - u * .010, t - q * .040 + d * .062 - u * .026], (.0125, .0110, .0080), M['skin'], .9)
    return m

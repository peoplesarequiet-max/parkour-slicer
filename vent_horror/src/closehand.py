"""The same hand as creature.hand (same bones, same contact points), modelled finer for shots a few inches away."""
import math
import numpy as np
from creature import A, FINGERS, PALM, THUMB, Builder, ortho, unit


def _finger(b, pts, dirs, side, nrm, w):
    """Skin over three bones: swollen joints, thin in between, a bony tip and a long dirty nail."""
    ctr, fu, fv, ru, rv, col = [], [], [], [], [], []

    def ring(p, d, r, c, flat=1.0):
        s = ortho(side, d)
        ctr.append(p), fu.append(s), fv.append(np.cross(s, d) * (1 if np.dot(np.cross(s, d), nrm) > 0 else -1))
        ru.append(r * w), rv.append(r * w * flat), col.append(c)
    pale, joint, thin = (.96, .93, .92), (.70, .57, .55), (.84, .78, .77)
    ring(pts[0], dirs[0], .0108, joint)
    for k in range(3):
        p, q, d = pts[k], pts[k + 1], dirs[k]
        r = (.0086, .0076, .0066)[k]
        if k:
            m = unit(dirs[k - 1] + d)
            ring(p, m, r + .0030, joint)                                    # knuckle
        ring(p + (q - p) * .28, d, r + .0004, pale)
        ring(p + (q - p) * .66, d, r - .0004, thin if k < 2 else pale, .95)
    ring(pts[3] - dirs[2] * .006, dirs[2], .0060, (.62, .52, .50), .85)
    ring(pts[3], dirs[2], .0030, (.42, .34, .33), .8)
    # tube() expects (right, dorsal) frames; keep one winding for both hands
    b.tube(ctr, fu, fv, ru, rv, 0, 8, col, 0, 1.4)
    t, s = dirs[2], ortho(side, dirs[2])                                    # the nail
    u = np.cross(s, t)
    u = u * (1 if np.dot(u, nrm) > 0 else -1)
    o, n0 = pts[3], len(b.v)
    for y, x, z, c in ((-.0165, .0046, .0058, .50), (-.0165, 0, .0072, .56), (-.0035, .0052, .0046, .40), (-.0035, 0, .0062, .46), (.0105, .0030, .0012, .22), (.0125, 0, .0018, .22)):
        for sx in ((-1, 1) if x else (0,)):
            b.v.append(o + t * y * w + s * x * sx * w + u * z * w), b.c.append((c, c * .92, c * .80))
    for f in ((0, 2, 5, 3), (2, 1, 4, 5), (3, 5, 8, 6), (5, 4, 7, 8)):
        b.f.append(tuple(n0 + i for i in f)), b.m.append(0)
        b.uv += [(.1, .1), (.12, .1), (.12, .12), (.1, .12)]


def _chain(h, fi):
    """Joint positions and directions of one finger."""
    at, n = h['at'], unit(h['nrm'])
    f = ortho(h['fwd'], n)
    right = np.cross(f, n) * h['side']
    x, y, sp, ls = (FINGERS + [THUMB])[fi]
    an = math.radians(sp * (h.get('thumb', h['spread']) if fi == 4 else h['spread']))
    q0 = f * math.cos(an) + right * math.sin(an)
    p = at + right * x + f * y + n * .032
    pts, dirs = [p - q0 * .010], []
    for j, l in enumerate(ls):
        pt = math.radians(h['curl'][fi][j] - (12 if fi == 4 and j == 0 else 0))
        q = q0 * math.cos(pt) + n * math.sin(pt)
        pts.append(pts[-1] + q * (l + (.010 if j == 0 else 0))), dirs.append(q)
    return pts, dirs, q0


def settle(h, ground, clear=.004):
    """Bend each finger from the knuckle until its tip lies on the surface. ground(x, y) -> height."""
    k, at = h.get('scale', 1.0), h['at']
    h['curl'] = np.array(h['curl'], float)

    def gap(fi):
        t = at + (_chain(h, fi)[0][3] - at) * k
        return t[2] - ground(t[0], t[1]) - clear
    for fi in range(5):
        base, lo, hi = h['curl'][fi].copy(), -45.0, 45.0
        for _ in range(22):
            m = (lo + hi) / 2
            h['curl'][fi] = base + np.array((1, .8, .5)) * m
            lo, hi = (lo, m) if gap(fi) > 0 else (m, hi)
    return h


def build(h):
    """h: dict(at, fwd, nrm, side, curl (5 x 3 joint pitches), spread, elbow, scale) -> Builder with hand and forearm."""
    b = Builder()
    at, n, k = h['at'], unit(h['nrm']), h.get('scale', 1.0)
    f = ortho(h['fwd'], n)
    right = np.cross(f, n) * h['side']
    r_ = np.cross(f, n)
    elbow = at + (h['elbow'] - at) / k
    w = at - f * .014 + n * .036
    d = unit(elbow - w)
    ln = np.linalg.norm(elbow - w)
    # ---- forearm, wrist and palm in one skin
    c = [elbow, w + d * ln * .72, w + d * ln * .42, w + d * .085, w + d * .038, w + d * .010]
    dr = [-d] * 4 + [unit(-d * 2 + f), unit(-d + f)]
    ru, rv = [.026, .029, .024, .0165, .0185, .0215], [.026, .029, .023, .0150, .0160, .0165]
    col = [(.7, .62, .62), (1, .97, .97), (.95, .92, .92), (.86, .82, .82), (.70, .62, .61), (.80, .74, .73)]
    for y, z, a, e, g in ((.016, .0355, .0285, .0165, .88), (.042, .037, .0355, .0160, .95), (.070, .0375, .0400, .0145, .90), (PALM - .004, .0365, .0405, .0118, .74), (PALM + .010, .0345, .0340, .0070, .60)):
        c.append(at + f * y + n * z), dr.append(f), ru.append(a), rv.append(e), col.append((g, g * .94, g * .93))
    fa = [ortho(r_, q) for q in dr]
    b.tube(c, fa, [np.cross(a, q) for a, q in zip(fa, dr)], ru, rv, 0, 10, col, 0, 2.6)
    for fi, (x, y, sp, ls) in enumerate(FINGERS + [THUMB]):
        pts, dirs, q0 = _chain(h, fi)
        _finger(b, pts, dirs, np.cross(q0, n), n, 1.14 if fi == 4 else 1.0)
        if fi < 4:                                                          # tendon from the wrist to the knuckle
            t0, t1 = at + right * x * .45 + f * .012 + n * .0505, pts[1] * .15 + pts[0] * .85 + n * .0075
            tt = unit(t1 - t0)
            s = ortho(np.cross(f, n), tt)
            b.tube([t0, (t0 + t1) / 2 + n * .0015, t1], [s] * 3, [np.cross(s, tt)] * 3, (.0015, .0034, .0052), (.0020, .0036, .0050), 0, 5,
                   [(.86, .80, .79), (.98, .94, .93), (.72, .60, .58)], 0, .5)
    b.v = [at + (p - at) * k for p in b.v]
    return b


def round_door(ks, deg, lift=None):
    """Two hands round the edge of mom's door from inside; ks = how far each has come (0 = in the dark, 1 = flat on the door); lift = degrees each finger is off the wood."""
    import house as h
    from crawl import ease
    V, out = lambda *v: np.array(v, float), []
    for i, ((z, tilt), k) in enumerate(zip(((1.30, .10), (1.66, .34)), ks)):
        e, a = h.mom_edge(deg, z), math.radians(deg)
        along, n = V(-math.sin(a), math.cos(a), 0), V(-math.cos(a), -math.sin(a), 0)
        g = ease((k - .35) / .65)                                           # 0 = still pointing out of the gap, 1 = flat on the door
        q = dict(at=(e + n * .018 - along * .030) * g + (e - along * .062 - n * (.17 - .13 * min(1, k / .5))) * (1 - g), fwd=unit(along * g + n * (1.02 - g)) + V(0, 0, tilt), nrm=unit(n * g - along * (1.02 - g)), side=1,
                 curl=np.array([(8, -14, -30)] * 5, float) * g + np.array([(2, -6, -10)] * 5, float) * (1 - g), spread=1.7, elbow=e - n * .42 - along * .12 - V(0, 0, .22), scale=1.6)
        if lift is not None:
            q['curl'][:, 0] += lift[i]
        out.append(build(q))
    return out

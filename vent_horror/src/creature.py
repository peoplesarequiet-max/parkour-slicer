"""The thing in the vent: segmented torso, human head, six arms with human hands.

One fixed-topology low-poly mesh. pose() takes a spine curve, a head aim and six planted hands;
elbows come from an analytic two-bone IK, so a hand stays exactly where it is planted.
"""
import math
import bpy
import numpy as np
import ps1
import textures as T

NSEG, TORSO = 11, 1.50
L1, L2 = .43, .47                               # upper arm, forearm
PAIRS = (.09, .46, .84)                         # where the three arm pairs sit along the torso
PALM = .092
TINT = (.50, .49, .47)
A = lambda *v: np.array(v, float)


def unit(v):
    return v / (np.linalg.norm(v) + 1e-9)


def ortho(v, axis):
    """v made perpendicular to unit axis."""
    return unit(v - axis * np.dot(v, axis))


def ik(shoulder, wrist, pole):
    """Two-bone IK -> elbow, stretch (>1 means the hand is out of reach)."""
    d = wrist - shoulder
    dist = np.linalg.norm(d)
    ax, reach = d / dist, dist / (L1 + L2)
    c = min(dist, (L1 + L2) * .999)
    a = (L1 * L1 - L2 * L2 + c * c) / (2 * c)
    return shoulder + ax * a + ortho(pole, ax) * math.sqrt(max(0, L1 * L1 - a * a)), reach


def arm_pole(h, n, u, out, f, axis):
    """Which way the elbow points. low: 0 = arched up, 1 = folded flat; pole/mix: override (used inside the duct)."""
    c, w = h.get('low', 0.0), h.get('mix', 0.0)
    p = unit(unit(n + u) * .75 + out * .55 - f * .15)
    if c > 0:                                                               # parallel to the floor, trailing behind
        q = unit(np.cross(n, axis))
        p = unit(p * (1 - c) + q * (1 if np.dot(q, out * .3 - f) > 0 else -1) * c)
    return p if w == 0 else unit(p * (1 - w) + np.asarray(h['pole'], float) * w)


class Builder:
    def __init__(self):
        self.v, self.f, self.uv, self.c, self.m = [], [], [], [], []

    def tube(self, ctr, fu, fv, ru, rv, mat, sides=6, col=None, v0=0.0, v1=1.0, vs=None, caps=(True, True), phase=0.0,
             bump=None):
        """Loft rings: centre ctr[i], axes fu/fv, radii ru/rv. bump[i] pushes the +fv vertex out (vertebrae)."""
        n, base = len(ctr), len(self.v)
        vs = np.linspace(v0, v1, n) if vs is None else vs
        col = [(1, 1, 1)] * n if col is None else col
        for i in range(n):
            for k in range(sides):
                t = 2 * math.pi * (k / sides) + phase                       # t = 0 is -fv (belly)
                p = ctr[i] + fu[i] * (math.sin(t) * ru[i]) - fv[i] * (math.cos(t) * rv[i])
                if bump is not None and 2 * k == sides:
                    p = p + fv[i] * bump[i]
                self.v.append(p)
                self.c.append(col[i])
        for i in range(n - 1):
            for k in range(sides):
                a, b = base + i * sides + k, base + i * sides + (k + 1) % sides
                self.f.append((a, b, b + sides, a + sides))
                self.uv += [(k / sides, vs[i]), ((k + 1) / sides, vs[i]), ((k + 1) / sides, vs[i + 1]), (k / sides, vs[i + 1])]
                self.m.append(mat)
        for end, i in zip(caps, (0, n - 1)):
            if end:
                ring = [base + i * sides + k for k in range(sides)]
                self.f.append(tuple(ring[::-1] if i == 0 else ring))
                self.uv += [(.5 + .1 * math.cos(k), .5 + .1 * math.sin(k)) for k in range(sides)]
                self.m.append(mat)


# (height, half width, front depth, back depth) from chin to crown, metres
HEAD = [(.000, .020, .058, .010), (.016, .034, .080, .030), (.044, .046, .083, .046), (.060, .050, .080, .054),
        (.086, .058, .084, .064), (.108, .067, .082, .076), (.126, .069, .077, .085), (.146, .070, .077, .091),
        (.166, .071, .088, .096), (.200, .070, .084, .098), (.232, .057, .062, .080), (.252, .030, .030, .044)]
ANG = [0, 10, 22, 36, 52, 72, 100, 138, 180, -138, -100, -72, -52, -36, -22, -10]
PUSH = {(0, 5): .026, (0, 6): .016, (0, 4): .006, (10, 5): .009, (10, 6): .002,                # nose
        (22, 6): -.026, (36, 6): -.030, (22, 7): -.024, (36, 7): -.028, (10, 7): .002, (52, 6): -.010, (52, 7): -.010,
        (22, 8): .004, (36, 8): .005, (22, 5): .002, (36, 5): .005, (52, 5): .005,             # brow, cheekbone
        (36, 3): -.008, (52, 3): -.013, (52, 4): -.011, (36, 4): -.006, (72, 3): -.008,        # hollow cheeks
        (0, 3): -.007, (10, 3): -.007, (22, 3): -.005, (100, 6): .013, (100, 5): .009}         # mouth, ears
HS = 1.12                                                                   # slightly too tall


def head(b, pos, right, fwd, up):
    """pos = middle of the head."""
    base, rows, cols = len(b.v), len(HEAD), len(ANG)
    for j, (z, a, f, k) in enumerate(HEAD):
        for d in ANG:
            t = math.radians(d)
            x, y = a * math.sin(t), (f if abs(d) < 90 else k) * math.cos(t)
            q = PUSH.get((abs(d), j), 0)
            x, y = x + math.sin(t) * q, y + math.cos(t) * q
            b.v.append(pos + right * x + fwd * y + up * ((z - .125) * HS))
            s = 1.0 if j > 1 else .72
            b.c.append((s, s, s))
    top = HEAD[-1][0]
    for j in range(rows - 1):
        for i in range(cols):
            p, q = base + j * cols + i, base + j * cols + (i + 1) % cols
            b.f.append((p, q, q + cols, p + cols))
            u0, u1 = .5 + ANG[i] / 360, .5 + ANG[(i + 1) % cols] / 360
            if ANG[i] == 180:
                u0 = 0.0
            if u1 < u0:
                u1 += 1
            v0, v1 = HEAD[j][0] / top, HEAD[j + 1][0] / top
            b.uv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            b.m.append(2)
    for j, rev in ((0, True), (rows - 1, False)):
        ring = [base + j * cols + i for i in range(cols)]
        b.f.append(tuple(ring[::-1] if rev else ring))
        b.uv += [(.05 + .02 * math.cos(i), .9 + .02 * math.sin(i)) for i in range(cols)]
        b.m.append(2)


# finger base across the palm, base along it, spread in degrees, three bone lengths
FINGERS = [(.032, .088, 13, (.050, .044, .034)), (.011, .096, 3, (.056, .050, .037)),
           (-.011, .092, -6, (.053, .047, .035)), (-.031, .082, -17, (.044, .037, .030))]
THUMB = (.030, .030, 58, (.044, .036, .028))
FLAT = (14, -20, -50)                           # joint pitches: knuckles arched, fingertips on the surface


def hand(b, at, fwd, nrm, side, curl=FLAT, spread=1.0):
    """Hand resting on a surface: `at` is the heel of the palm on that surface, side = +1 if the thumb is on +right."""
    fwd = ortho(fwd, nrm)
    right = np.cross(fwd, nrm) * side
    lift = [.034, .036, .035, .031]
    ctr = [at + fwd * y + nrm * z for y, z in zip((-.006, .022, .060, PALM + .004), lift)]
    flip = side < 0
    r_ = right if not flip else -right
    b.tube(ctr, [r_] * 4, [nrm] * 4, (.021, .032, .042, .037), (.017, .017, .016, .012), 0, 6,
           [(.80, .76, .75)] * 3 + [(.62, .56, .56)], 0, .4)
    per_finger = np.ndim(curl) == 2                                         # optionally one row of joints per finger
    for fi, (x, y, sp, ls) in enumerate(FINGERS + [THUMB]):
        an = math.radians(sp * spread)
        d = fwd * math.cos(an) + right * math.sin(an)
        s_ = np.cross(d, nrm)
        p = at + right * x + fwd * y + nrm * .032
        pts, dirs = [p - d * .010], []
        thumb = sp == THUMB[2]
        for k, l in enumerate(ls):
            pt = math.radians((curl[fi][k] if per_finger else curl[k]) - (12 if thumb and k == 0 else 0))
            q = d * math.cos(pt) + nrm * math.sin(pt)
            pts.append(pts[-1] + q * (l + (.010 if k == 0 else 0)))
            dirs.append(q)
        ups = [ortho(nrm, dirs[0]), ortho(nrm, unit(dirs[0] + dirs[1])), ortho(nrm + dirs[1] * .01, unit(dirs[1] + dirs[2])),
               ortho(nrm + d * .3, dirs[2])]
        w = 1.15 if thumb else 1.0
        b.tube(pts, [s_] * 4, ups, A(.0105, .0105, .0092, .0040) * w, A(.0095, .0105, .0090, .0040) * w, 0, 4,
               [(.62, .56, .56), (.52, .45, .45), (.42, .36, .36), (.16, .13, .13)], 0, .6, phase=math.pi / 4)


def spine_frames(pts, ups):
    pts = np.asarray(pts, float)
    t = np.gradient(pts, axis=0)
    t = -t / np.linalg.norm(t, axis=1)[:, None]                             # points towards the head
    u = np.array([ortho(a, b) for a, b in zip(ups, t)])
    return t, u, np.cross(t, u)                                             # forward, dorsal, right


def sample(arr, s):
    x = s * (len(arr) - 1)
    i = min(int(x), len(arr) - 2)
    return arr[i] * (1 - (x - i)) + arr[i + 1] * (x - i)


def build(pose):
    """pose: spine (NSEG+1 points, head end first), ups (dorsal directions), head_pos, head_fwd, head_up,
    hands: 6 x dict(at, fwd, nrm[, curl, spread]) ordered front-left, front-right, mid-left, ...
    Returns a Builder plus the IK report."""
    b = Builder()
    P = np.asarray(pose['spine'], float)
    F, U, R = spine_frames(P, pose['ups'])
    # ---- torso: each segment is pinched at the joints and swells in the middle
    ctr, fu, fv, ru, rv, vs, col, bump = [], [], [], [], [], [], [], []
    for k in range(NSEG):
        for q, w in ((.0, .70), (.28, 1.0), (.72, 1.04)):
            s = (k + q) / NSEG
            prof = .058 + .034 * math.exp(-((s - .10) / .11) ** 2) + .012 * math.exp(-((s - .46) / .08) ** 2) \
                + .018 * math.exp(-((s - .84) / .07) ** 2)
            prof *= 1 - .55 * max(0, (s - .90) / .10) ** 1.5
            ctr.append(sample(P, s)), fu.append(unit(sample(R, s))), fv.append(unit(sample(U, s)))
            ru.append(prof * w * 1.14), rv.append(prof * w * .92), vs.append(k + q)
            bump.append(.016 if q == .28 else (.007 if q == .72 else 0))
            dk = 1 - .28 * s
            col.append((.50 * dk, .45 * dk, .45 * dk) if q == 0 else (dk, dk, dk))
    ctr.append(P[-1]), fu.append(R[-1]), fv.append(U[-1]), ru.append(.012), rv.append(.012), vs.append(NSEG)
    bump.append(0), col.append((.4, .35, .35))
    b.tube(ctr, fu, fv, ru, rv, 1, 8, col, vs=vs, bump=bump)
    # ---- neck: bends from the spine into the back of the skull
    hp, hf = np.asarray(pose['head_pos'], float), unit(np.asarray(pose['head_fwd'], float))
    hu = ortho(np.asarray(pose['head_up'], float), hf)
    hr = np.cross(hf, hu)
    p0, p1 = P[0] - F[0] * .02, hp - hu * .075 - hf * .028
    d = np.linalg.norm(p1 - p0)
    m0, m1 = F[0] * d * 1.1, unit(hu * .8 + hf * .25) * d * 1.1
    nc, nt = [], []
    for t in np.linspace(0, 1, 6):
        nc.append((2 * t**3 - 3 * t**2 + 1) * p0 + (t**3 - 2 * t**2 + t) * m0 + (3 * t**2 - 2 * t**3) * p1 + (t**3 - t**2) * m1)
        nt.append(unit((6 * t**2 - 6 * t) * p0 + (3 * t**2 - 4 * t + 1) * m0 + (6 * t - 6 * t**2) * p1 + (3 * t**2 - 2 * t) * m1))
    nu = [ortho(U[0] * (1 - t) - hf * t + U[0] * .001, q) for t, q in zip(np.linspace(0, 1, 6), nt)]
    nr = [np.cross(q, u) for q, u in zip(nt, nu)]
    b.tube(nc[::-1], nr[::-1], nu[::-1], (.034, .027, .025, .027, .034, .052), (.036, .028, .026, .028, .034, .048), 0, 7,
           [(.6, .56, .56)] + [(.82, .78, .78)] * 5, 0, 1.2)
    head(b, hp, hr, hf, hu)
    # ---- arms
    b.arm_at, b.shoulder = [], []               # first vertex of each arm, shoulder positions
    b.hand_at = []                              # first vertex of each hand, for the sliding check
    report, b.caps = [], [('head', hp - hu * .05, hp + hu * .06, .075)]
    b.caps += [('body%d' % k, P[k], P[k + 1], .055) for k in range(NSEG)]
    for i, h in enumerate(pose['hands']):
        s, side = PAIRS[i // 2], (-1 if i % 2 == 0 else 1)
        o, r, u, f = sample(P, s), unit(sample(R, s)), unit(sample(U, s)), unit(sample(F, s))
        sh = o + r * side * .070 + u * .018
        b.arm_at.append(len(b.v)), b.shoulder.append(sh)
        at, n = np.asarray(h['at'], float), unit(np.asarray(h['nrm'], float))
        hf_ = ortho(np.asarray(h['fwd'], float), n)
        wr = at - hf_ * .012 + n * .040
        el, reach = ik(sh, wr, arm_pole(h, n, u, r * side, f, unit(wr - sh)))
        report.append(reach)
        b.caps += [('arm%d upper' % i, sh, el, .018), ('arm%d fore' % i, el, wr, .016), ('arm%d hand' % i, at + n * .02, at + n * .02 + hf_ * .19, .018)]
        d1, d2 = unit(el - sh), unit(wr - el)
        mid = unit(d1 + d2)
        ax = np.cross(d1, d2)
        ax = unit(ax) if np.linalg.norm(ax) > 1e-3 else r
        c = [sh - d1 * .030, sh + d1 * L1 * .30, sh + d1 * L1 * .84, el + unit(d1 - d2) * .006, el + d2 * L2 * .12,
             el + d2 * L2 * .36, el + d2 * L2 * .84, wr]
        dirs = [d1, d1, d1, mid, d2, d2, d2, unit(d2 + hf_ * .7)]
        fa = [ortho(ax, q) for q in dirs]
        fb = [np.cross(q, a) for q, a in zip(dirs, fa)]
        k = 1.0 if i < 2 else .94
        rad = A(.034, .029, .0165, .027, .021, .026, .0125, .017) * k
        g = [(.8, .76, .76), (1, 1, 1), (.9, .86, .86), (.66, .56, .56), (.95, .92, .92), (1, 1, 1), (.85, .81, .81), (.76, .71, .71)]
        b.tube(c, fa, fb, rad, rad, 0, 6, g, 0, 2.2)
        b.hand_at.append(len(b.v))
        hand(b, at, hf_, n, -side, h.get('curl', FLAT), h.get('spread', 1.0))
    return b, report


def seg_dist(p1, q1, p2, q2, n=24):
    t = np.linspace(0, 1, n)[:, None]
    a, c = p1 + (q1 - p1) * t, p2 + (q2 - p2) * t
    return np.sqrt(((a[:, None] - c[None]) ** 2).sum(-1)).min()


def clip_report(b):
    """Body parts passing through each other: [(part, part, depth in metres)]."""
    out = []
    for i, (na, a0, a1, ra) in enumerate(b.caps):
        for nb, c0, c1, rb in b.caps[i + 1:]:
            if na[:4] == nb[:4] or (na.startswith('body') and 'upper' in nb):       # joined at the shoulder
                continue
            d = ra + rb - seg_dist(a0, a1, c0, c1)
            if d > 0:
                out.append((na, nb, round(float(d), 3)))
    return out


def make_object(pose, name='Creature'):
    mats = [ps1.material('skin', ps1.image('skin', T.skin()), TINT), ps1.material('torso', ps1.image('torso', T.torso_skin()), TINT),
            ps1.material('face', ps1.image('face', T.face()), TINT)]
    b, rep = build(pose)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in b.v], [], b.f)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
    c = np.ones((len(b.v), 4), np.float32)
    c[:, :3] = b.c
    me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', b.m)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o, b, rep


def path_pose(points, normals, s_head, footholds, look_at, bend=.10, reach=.10):
    """Lay the body along a smooth path. points: body-centre waypoints from tail end to head end."""
    from scipy.interpolate import CubicSpline
    pts = np.asarray(points, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    cs, cn = CubicSpline(t, pts), CubicSpline(t, np.asarray(normals, float))
    fine = np.linspace(0, t[-1], 1500)
    q = cs(fine)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    at = lambda s: np.interp(s, arc, fine)
    ss = s_head - np.linspace(0, TORSO, NSEG + 1)
    P, U = [], []
    for s in ss:
        p, n, tg = cs(at(s)), unit(cn(at(s))), unit(cs(at(s), 1))
        P.append(p + np.cross(tg, n) * bend * math.sin(s * 2 * math.pi / .95))      # side-to-side body wave
        U.append(n)
    F = unit(P[0] - P[1])
    hp = P[0] + F * .17 + U[0] * reach
    f = unit(np.asarray(look_at, float) - hp)
    hands = [footholds(i, cs(at(min(arc[-1], s_head - TORSO * PAIRS[i // 2] + fo))), unit(cs(at(s_head - TORSO * PAIRS[i // 2]), 1)),
                       (-1 if i % 2 == 0 else 1)) for i, fo in enumerate((.30, .12, -.06, .16, .10, -.14))]
    return dict(spine=P, ups=U, head_pos=hp, head_fwd=f, head_up=U[0], hands=hands)


def update_object(o, pose):
    """Re-pose the mesh for a new frame (topology never changes)."""
    b, rep = build(pose)
    o.data.vertices.foreach_set('co', np.asarray(b.v, np.float32).ravel())
    o.data.update()
    return b, rep


def wall_report(b, room):
    """Vertices inside a wall, the ceiling or the floor. The vent hole is allowed; an arm still partly in the duct is
    judged by where it crosses the wall plane, because whatever is behind the wall cannot be seen."""
    v, e = np.asarray(b.v), .008
    x0, x1, z0, z1 = room.VENT
    ok = (v[:, 0] > x0) & (v[:, 0] < x1) & (v[:, 2] > z0) & (v[:, 2] < z1)
    ends = b.arm_at + [len(v)]
    miss = 0.0
    for i, sh in enumerate(b.shoulder):
        up, fo = [c for c in b.caps if c[0] in ('arm%d upper' % i, 'arm%d fore' % i)]
        if max(sh[1], up[2][1], fo[2][1]) <= room.W + .03:
            continue
        ok[ends[i]:ends[i + 1]] |= v[ends[i]:ends[i + 1], 1] > room.W
        for p, q in ((up[1], up[2]), (fo[1], fo[2])):
            if (p[1] - room.W) * (q[1] - room.W) < 0:
                c = p + (q - p) * (room.W - p[1]) / (q[1] - p[1])
                miss = max(miss, x0 - c[0], c[0] - x1, z0 - c[2], c[2] - z1)
    d = np.max([v[:, 2] - room.H, -v[:, 2], -v[:, 0], v[:, 0] - room.L, -v[:, 1], np.where(ok, -1, v[:, 1] - room.W)], 0)
    return int((d > e).sum()) + int(miss > e), max(float(d.max()), miss)

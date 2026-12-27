"""One skeleton for everybody: the townspeople and the monster dance the same poses, so they are always in sync.

A figure stands in its own axes: y = the way it faces, x = its right, z = up, origin on the floor between the feet. Everything is one mesh; each vertex hangs on one or two bones.
A pose is a row of numbers without units (moves.py): the length of the leg is 1 for the feet and hips, the length of the arm is 1 for the hands. So it fits every body."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'vent_horror', 'src')]
import bpy
import numpy as np
from mathutils import Vector
from room import Mesh
import mother

BONES = ['pelvis', 'chest', 'head'] + [b + s for s in 'LR' for b in ('uarm', 'larm', 'hand', 'thigh', 'shin', 'foot')]
B = {n: i for i, n in enumerate(BONES)}
P = ['px', 'py', 'pz', 'pyaw', 'ppitch', 'proll', 'cyaw', 'cpitch', 'croll', 'hyaw', 'hpitch', 'hroll'] + \
    [a + s for s in 'LR' for a in ('fx', 'fy', 'fz', 'fyaw', 'fpitch', 'ho', 'hf', 'hu', 'meet', 'eye', 'elb', 'curl', 'idx')] + ['spin', 'jump']
I = {n: i for i, n in enumerate(P)}
REST = dict(pz=.95, fxL=-.21, fxR=.21, hoL=.16, hoR=.16, hfL=.10, hfR=.10, huL=-.93, huR=-.93)


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array(dict(x=((1, 0, 0), (0, c, -s), (0, s, c)), y=((c, 0, s), (0, 1, 0), (-s, 0, c)), z=((c, -s, 0), (s, c, 0), (0, 0, 1)))[axis], float)


def turn(yaw, pitch, roll):
    """yaw + = to its left, pitch + = forward / down, roll + = to its right."""
    return rot('z', yaw) @ rot('x', -pitch) @ rot('y', roll)


def unit(v):
    return v / max(1e-9, np.linalg.norm(v))


def two(a, c, l1, l2, pole):
    """Where the knee or elbow is. pole = the way it points."""
    d = c - a
    r = np.linalg.norm(d)
    m = min(r, .992 * (l1 + l2))
    u = unit(d)
    c = a + u * m
    x = (l1 ** 2 - l2 ** 2 + m ** 2) / (2 * m)
    h = math.sqrt(max(0, l1 ** 2 - x ** 2))
    p = unit(pole - u * (pole @ u))
    return a + u * x + p * h, c, p


def frame(a, b, p):
    """Axes of a bone from a to b: -z along it, y = p as far as possible."""
    z = -unit(b - a)
    y = unit(p - z * (p @ z))
    return np.stack([np.cross(y, z), y, z], 1)


class Figure:
    """d: the sizes. ankle, leg, hip (half width), waist, shoulder (height, half width), arm, neck, eye (x, y, z of the right eye from the neck)."""

    def __init__(self, name, d):
        self.d, self.m, self.w, self.name, self.fingers = d, Mesh(name), [], name, []
        z = d['ankle'] + d['leg']
        o = dict(pelvis=(0, 0, z), chest=(0, 0, d['waist']), head=(0, d.get('neckf', 0), d['neck']))
        for s, q in (('L', -1), ('R', 1)):
            o.update({'uarm' + s: (q * d['sw'], 0, d['shoulder']), 'larm' + s: (q * d['sw'], 0, d['shoulder'] - d['arm'] * .52), 'hand' + s: (q * d['sw'], 0, d['shoulder'] - d['arm']),
                      'thigh' + s: (q * d['hip'], 0, z), 'shin' + s: (q * d['hip'], 0, z - d['leg'] * .5), 'foot' + s: (q * d['hip'], 0, d['ankle'])})
        self.o = np.array([o[n] for n in BONES], float)

    def part(self, bones, make, xf=None):
        """make(mesh) in the rest pose (arms and legs straight down). bones: a name, or a function point -> [(bone, weight), ...]"""
        a = len(self.m.v)
        make(self.m)
        for i in range(a, len(self.m.v)):
            if xf:
                self.m.v[i] = Vector(xf(self.m.v[i]))
            w = bones(self.m.v[i]) if callable(bones) else [(bones, 1)]
            w = [(B[n], k) for n, k in w]
            self.w.append((w + [(0, 0)])[:2])

    def limb(self, kind, s, rings, mat, uv=(4, 1.0), shade=None, n=9):
        """rings: (how far along the limb 0..1, half width, half depth). The joint is at .52 (elbow) or .5 (knee)."""
        up, lo, j, L = dict(arm=('uarm', 'larm', .52, self.d['arm']), leg=('thigh', 'shin', .5, self.d['leg']))[kind]
        q = self.o[B[up + s]]
        R = [[(q[0] + w * math.sin(a), q[1] + t * math.cos(a), q[2] - k * L) for a in (2 * math.pi * i / n for i in range(n))] for k, w, t in rings]

        def bones(p):
            k = np.clip(((q[2] - p[2]) / L - j) / .10 + .5, 0, 1)
            return [(lo + s, k), (up + s, 1 - k)]
        self.part(bones, lambda m: mother.loft(m, R, mat, lambda p, i, j_: (i / uv[0], (q[2] - p[2]) * uv[1]), shade))

    def finger(self, s, i, base, a):
        """The vertices from a on are finger i (0 = the one you point with) of hand s; it bends at base."""
        self.fingers.append((s, i, np.array(base, float) - self.o[B['hand' + s]], a, len(self.m.v)))

    def build(self):
        self.ob = self.m.build(smooth=False)
        v = np.array([tuple(p) for p in self.m.v])
        self.bi = np.array([[b for b, _ in w] for w in self.w])
        self.bw = np.array([[k for _, k in w] for w in self.w], float)
        self.loc = v[:, None] - self.o[self.bi]
        return self

    def bones(self, x):
        """pose -> rotation and origin of every bone, still in the figure's own axes"""
        d, g = self.d, lambda n: float(x[I[n]])
        L, A = d['leg'], d['arm']
        lift = g('jump') * L
        R, O = np.zeros((len(BONES), 3, 3)), np.zeros((len(BONES), 3))
        z0 = d['ankle'] + d['leg']
        Rp = turn(g('pyaw'), g('ppitch'), g('proll'))
        hip = np.array((g('px') * L, g('py') * L, d['ankle'] + g('pz') * L + lift))
        Rc = Rp @ turn(g('cyaw'), g('cpitch'), g('croll'))
        ch = hip + Rp @ (self.o[1] - (0, 0, z0))
        Rh = Rc @ turn(g('hyaw'), g('hpitch'), g('hroll'))
        hd = ch + Rc @ (self.o[2] - self.o[1])
        for n, r, o in (('pelvis', Rp, hip), ('chest', Rc, ch), ('head', Rh, hd)):
            R[B[n]], O[B[n]] = r, o
        for s, q in (('L', -1), ('R', 1)):
            # leg: the foot is where the pose says, whatever the hips do
            Rf = turn(g('fyaw' + s), -g('fpitch' + s), 0)
            fo = np.array((g('fx' + s) * L, g('fy' + s) * L, g('fz' + s) * L + lift))
            toe = d['toe']
            # toes up: it stands on the heel. toes down: on the ball of the foot
            piv = np.array((0, toe if g('fpitch' + s) < 0 else -d['foot'] * .28, 0))
            an = fo + piv + Rf @ (np.array((0, 0, d['ankle'])) - piv)
            a = hip + Rp @ np.array((q * d['hip'], 0, 0))
            pole = turn(g('fyaw' + s) * .6 + g('pyaw') * .4, 0, 0) @ np.array((q * .22, 1, 0))
            k, c, p = two(a, an, L * .5, L * .5, pole)
            R[B['thigh' + s]], O[B['thigh' + s]] = frame(a, k, p), a
            R[B['shin' + s]], O[B['shin' + s]] = frame(k, c, p), k
            R[B['foot' + s]], O[B['foot' + s]] = Rf, c
            # arm
            a = np.array((q * d['sw'], 0, d['shoulder'] - d['waist']))
            t = a * (1 - g('meet' + s), 1, 1) + A * np.array((q * g('ho' + s), g('hf' + s), g('hu' + s)))
            e = Rc.T @ (hd + Rh @ (np.array(d['eye']) * (q, 1, 1)) - ch)
            if 'body' in d and t[2] < a[2]:                                  # a hand never goes into the belly
                rx, ry = d['body']
                u = math.hypot(t[0] / rx, t[1] / ry)
                if u < 1:
                    t[:2] = t[:2] / max(u, .35) if abs(t[1]) > .3 * ry else (q * rx, t[1])
            t = t + (e - t) * g('eye' + s)
            a, t = ch + Rc @ a, ch + Rc @ t
            pole = Rc @ np.array((q * (.75 + g('elb' + s)), -.8, -.55 + g('elb' + s)))
            k, c, p = two(a, t, A * .52, A * .48, pole)
            R[B['uarm' + s]], O[B['uarm' + s]] = frame(a, k, -p), a
            R[B['larm' + s]], O[B['larm' + s]] = frame(k, c, -p), k
            R[B['hand' + s]], O[B['hand' + s]] = R[B['larm' + s]], c
        return R, O

    def verts(self, x, at=(0, 0), yaw=0.0, big=1.0):
        R, O = self.bones(x)
        loc = self.loc
        if any(x[I[n + s]] > .01 for n in ('curl', 'idx') for s in 'LR'):
            loc = loc.copy()
            for s, i, p, a, b in self.fingers:                              # towards the palm, which looks at the body; the tip bends further than the root
                k = x[I[('idx' if i == 0 else 'curl') + s]]
                if k > .01:
                    q, u = -1 if s == 'L' else 1, loc[a:b, 0] - p
                    r = np.radians(88 * k * (1 + 1.0 * np.clip(-u[:, 2] / max(1e-6, -u[:, 2].min()) - .35, 0, 1)))
                    loc[a:b, 0, 0] = p[0] + u[:, 0] * np.cos(r) + q * u[:, 2] * np.sin(r)
                    loc[a:b, 0, 2] = p[2] - q * u[:, 0] * np.sin(r) + u[:, 2] * np.cos(r)
        v = (self.bw[..., None] * (np.einsum('nkij,nkj->nki', R[self.bi], loc) + O[self.bi])).sum(1)
        W = rot('z', yaw + x[I['spin']])
        return v @ W.T * big + (*at, 0)

    def pose(self, x, at=(0, 0), yaw=0.0):
        v = self.verts(x, at, yaw)
        self.ob.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
        self.ob.data.update()
        return v

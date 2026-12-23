"""Centipede locomotion.

The ceiling, the door wall and the floor are unfolded into one plane (x, q), so a crawl path is a
single 2D curve. Hands are planted at fixed points of that plane and only move while swinging;
the arms are solved by IK. Everything about the body depends on distance travelled, so when the
creature freezes, only the head can move.
"""
import math
import numpy as np
from scipy.interpolate import CubicSpline
import creature
from creature import unit, ortho, PAIRS, TORSO, NSEG

STRIDE, SWING = .52, .115                       # metres per arm cycle, seconds a hand is in the air
BODY_H, FILLET = .165, .21                      # spine height over the surface, rounding in corners
WAVE = .30                                      # delay between arm pairs, front to back (in cycles)
WIDTH, FORE = (.47, .50, .47), (.24, .05, -.04)
HAND = .205                                     # heel of the palm to fingertip
AIR = np.array((-14., -30., -34.))


def rot(v, axis, ang):
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Crawl:
    def __init__(self, room, way, s0, bursts, end, seed=3, width=lambda q: 1.0):
        """way: (x, q) points. bursts: (t0, t1, metres). s0: path position of the front of the spine at t = 0."""
        self.W, self.H, self.s0, self.bursts, self.end, self.width = room.W, room.H, s0, bursts, end, width
        way = np.asarray(way, float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        cs = CubicSpline(t, way)
        self.uv = cs(np.linspace(0, t[-1], 4000))
        g = np.gradient(self.uv, axis=0)
        self.tan = g / np.linalg.norm(g, axis=1)[:, None]
        cn = [self.centre(x, q) for x, q in self.uv]
        self.c, self.n = np.array([a for a, _ in cn]), np.array([b for _, b in cn])
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.c, axis=0), axis=1))]
        self.rng = np.random.default_rng(seed)
        self._plan()

    # ---- geometry
    def centre(self, x, q):
        W, H, h, r = self.W, self.H, BODY_H, FILLET
        a = h + r
        if q < W - a:
            return (x, q, H - h), (0, 0, -1)
        if q < W + a:
            t = (q - W + a) / (2 * a) * math.pi / 2
            return (x, W - a + r * math.sin(t), H - a + r * math.cos(t)), (0, -math.sin(t), -math.cos(t))
        if q < W + H - a:
            return (x, W - h, H - q + W), (0, -1, 0)
        if q < W + H + a:
            t = (q - W - H + a) / (2 * a) * math.pi / 2
            return (x, W - a + r * math.cos(t), a - r * math.sin(t)), (0, -math.cos(t), math.sin(t))
        return (x, 2 * W + H - q, h), (0, 0, 1)

    def fold(self, p, d):
        """2D foothold and direction -> 3D surface point, direction, normal."""
        (x, q), (dx, dq), W, H = p, d, self.W, self.H
        if q < W:
            return np.array((x, q, H)), np.array((dx, dq, 0)), np.array((0, 0, -1.))
        if q < W + H:
            return np.array((x, W, H - q + W)), np.array((dx, 0, -dq)), np.array((0, -1., 0))
        return np.array((x, 2 * W + H - q, 0)), np.array((dx, -dq, 0)), np.array((0, 0, 1.))

    def at(self, arr, s):
        return np.array([np.interp(s, self.s, arr[:, k]) for k in range(arr.shape[1])])

    # ---- progress along the path
    def S(self, t):
        s = self.s0
        for t0, t1, dist in self.bursts:
            x = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
            up, dn = min(.3, .08 / (t1 - t0)), min(.2, .045 / (t1 - t0))    # explosive start, dead stop
            tot = 1 - up / 2 - dn / 2
            f = x * x / (2 * up) if x < up else (x - up / 2 if x < 1 - dn else tot - (1 - x) ** 2 / (2 * dn))
            s += dist * f / tot
        return s

    def time_of(self, s):
        """First time the body reaches path position s (inf if never)."""
        if s > self.S(self.end + 1):
            return math.inf
        lo, hi = 0.0, self.end + 1
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if self.S(mid) >= s else (mid, hi)
        return hi

    # ---- footfalls
    def _triggers(self, i):
        """(lift time, land time, path position under the middle of the stance) for arm i."""
        pair, side = i // 2, (-1 if i % 2 == 0 else 1)
        off = pair * WAVE + (.5 if side > 0 else 0)
        out, k = [], math.floor(self.s0 / STRIDE - off) - 1
        while True:
            sk = (k + off) * STRIDE
            k += 1
            if sk < self.s0:
                t0, s1 = -9 + sk * .01, sk + .17
            else:
                t0 = self.time_of(sk)
                for j, (b0, b1, _) in enumerate(self.bursts):                # never caught mid-step by a freeze
                    if b0 <= t0 < b1 and t0 + SWING > b1 - .01:
                        nxt = self.bursts[j + 1][0] if j + 1 < len(self.bursts) else math.inf
                        t0 = nxt + .02 * pair
                if t0 == math.inf:
                    return out
                s1 = self.S(t0 + SWING)
            out.append((t0, i, (s1 + sk + STRIDE) / 2 - PAIRS[pair] * TORSO + FORE[pair]))

    def _plan(self):
        """Plant hands in time order; each picks the most natural spot that is clear of the other hands."""
        self.steps = [[] for _ in range(6)]
        for t0, i, mid in sorted(e for i in range(6) for e in self._triggers(i)):
            pair, side = i // 2, (-1 if i % 2 == 0 else 1)
            others = [self.steps[j][-1][2] for j in range(6) if j != i and self.steps[j]]
            jit, best = self.rng.uniform(-1, 1, 3), None
            for dw in (0, -.08, .08, -.16, .16, -.24):
                for ds in (0, .07, -.07, .14, -.14):
                    m = mid + ds + .035 * jit[1]
                    p, tg = self.at(self.uv, m), unit(self.at(self.tan, m))
                    rt = np.array((-tg[1], tg[0]))
                    p = p + rt * side * (WIDTH[pair] * self.width(p[1]) + .035 * jit[0] + dw)
                    d = unit(tg * .80 + rt * side * (.52 + .2 * jit[2]))
                    for corner in (self.W, self.W + self.H):                # the whole hand stays on one surface
                        a, b = min(p[1], p[1] + d[1] * HAND) - .035, max(p[1], p[1] + d[1] * HAND) + .035
                        if a < corner < b:
                            p[1] += (corner - b) if b - corner < corner - a else (corner - a)
                    h = self.fold(p, d)
                    gap = min([creature.seg_dist(h[0], h[0] + h[1] * HAND, o[0], o[0] + o[1] * HAND, 7) for o in others] + [9])
                    cost = abs(dw) + abs(ds) + 12 * max(0, .19 - gap)
                    if best is None or cost < best[0]:
                        best = (cost, h)
            self.steps[i].append((t0, t0 + SWING, best[1]))

    def hand(self, i, t):
        prev = None
        for t0, t1, h in self.steps[i]:
            if t < t0:
                break
            if t < t1 and prev is not None:
                x = (t - t0) / (t1 - t0)
                e = ease(x)
                n = unit(prev[2] * (1 - e) + h[2] * e)
                lift = math.sin(math.pi * x)
                at = prev[0] * (1 - e) + h[0] * e + n * (.085 + .10 * (1 - np.dot(prev[2], h[2]))) * lift
                f = unit(prev[1] * (1 - e) + h[1] * e)
                curl = np.array(creature.FLAT) * (1 - lift) + AIR * lift
                return dict(at=at, fwd=f, nrm=n, curl=curl), False
            prev = h
        return dict(at=prev[0], fwd=prev[1], nrm=prev[2]), True

    # ---- full pose
    def stare(self, t):
        """0 = looking where it is going, 1 = looking at the camera (only ever during a freeze)."""
        g = 0.0
        ends = [b[1] for b in self.bursts]
        starts = [b[0] for b in self.bursts][1:] + [math.inf]
        for e, s in zip(ends, starts):
            if t >= e:
                g = ease((t - e - .07) / .26) if t < s else 1 - ease((t - s) / .13)
        return g

    def pose(self, t, eye):
        S = self.S(t)
        P, U = [], []
        for d in np.linspace(0, TORSO, NSEG + 1):
            s = S - d
            c, n = self.at(self.c, s), unit(self.at(self.n, s))
            tg = unit(self.at(self.c, s + .02) - self.at(self.c, s - .02))
            r = np.cross(tg, n)
            sway = .058 * math.sin(2 * math.pi * s / .86) + .026 * math.sin(2 * math.pi * (S / STRIDE - d / 1.1))
            bob = .012 * math.sin(4 * math.pi * (S / STRIDE - d / 1.5))
            P.append(c + r * sway + n * bob)
            U.append(rot(n, tg, .16 * math.sin(2 * math.pi * (S / STRIDE - d / 1.3) + 1)))
        F, u = unit(P[0] - P[1]), ortho(U[0], unit(P[0] - P[1]))
        # head: looks ahead while running, turns to the camera when frozen, by the shortest neck rotation
        f = unit(F + u * .10 + np.cross(F, u) * .22 * math.sin(2 * math.pi * S / STRIDE))
        g = self.stare(t)
        base = P[0] + F * (.14 + .02 * g) + u * (.095 + .075 * g)               # cranes out from the body to stare
        look = unit(np.asarray(eye, float) - base)
        ax = np.cross(f, look)
        ang = math.atan2(np.linalg.norm(ax), np.dot(f, look))
        ax = unit(ax)
        hf, hu = rot(f, ax, ang * g), rot(ortho(u, f), ax, ang * g)
        hands = [self.hand(i, t) for i in range(6)]
        self.planted = [p for _, p in hands]
        self.neck_angle = math.degrees(ang * g)
        return dict(spine=P, ups=U, head_pos=base + hf * .045, head_fwd=hf, head_up=hu, hands=[h for h, _ in hands])

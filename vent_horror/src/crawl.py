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
BED_IN, BED_Y = .20, .18
GATE, MIX = .13, (.40, .35)                    # leaving the vent: shoulder clearance, when the elbow swings out
HAND = .205                                     # heel of the palm to fingertip
AIR = np.array((-14., -30., -34.))


def rot(v, axis, ang):
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Crawl:
    STRIDE, SWING = STRIDE, SWING                                           # a faster runner can take longer steps

    def __init__(self, room, way, s0, bursts, end, seed=3, width=lambda q: 1.0, vent=None, low=None, stares=None, lip=(), bed=None):
        """way: (x, q) points. bursts: (t0, t1, metres[, 'slow']). s0: path position of the front of the spine at t = 0.
        vent: centre height of the duct if the path starts inside it (q > W there means "behind the wall").
        low: (q0, q1) floor stretch over which it flattens to slip under the bed. stares: extra (on, off) head turns.
        lip: (time, arm) pairs: front hands that hook over the edge of the vent before it comes out."""
        self.vent, self.low, self.stares, self.lip, self.L = vent, low, stares or [], dict((a, t) for t, a in lip), room.L
        self.bed = bed                                                      # (x of the foot, y of the open side)
        self.vent_x, self.vent_z0, self.vent_z1 = (room.VENT[0] + room.VENT[1]) / 2, room.VENT[2], room.VENT[3]
        self.W, self.H, self.s0, self.bursts, self.end, self.width = room.W, room.H, s0, bursts, end, width
        way = np.asarray(way, float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        cs = CubicSpline(t, way)
        self.uv = cs(np.linspace(0, t[-1], 4000))
        g = np.gradient(self.uv, axis=0)
        self.tan = g / np.linalg.norm(g, axis=1)[:, None]
        out = np.argmax(self.uv[:, 1] < self.W - .62) if vent else 0            # still leaving the vent before this
        cn = [self.centre(x, q, i < out) for i, (x, q) in enumerate(self.uv)]
        self.c, self.n = np.array([a for a, _ in cn]), np.array([b for _, b in cn])
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.c, axis=0), axis=1))]
        self.s_vent = self.s[np.argmax(self.uv[:, 1] < self.W)] if vent else -9.0    # path position of the vent opening
        self.rng = np.random.default_rng(seed)
        self._plan()

    # ---- geometry
    def flat(self, q):
        return ease((q - self.low[0]) / (self.low[1] - self.low[0])) if self.low else 0.0

    def centre(self, x, q, leaving=False):
        W, H, h, r = self.W, self.H, BODY_H, FILLET
        if leaving:
            k = ease((W - .06 - q) / .54)
            return (x, q, self.vent * (1 - k) + (H - h) * k), (0, 0, -1)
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
        return (x, 2 * W + H - q, h - .055 * self.flat(q)), (0, 0, 1)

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
        for t0, t1, dist, *slow in self.bursts:
            x = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
            if slow:
                s += dist * ease(x)
                continue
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
        out, k = [], math.floor(self.s0 / self.STRIDE - off) - 1
        gate = self.s_vent + GATE + PAIRS[pair] * TORSO                       # the shoulder clears the vent here
        if gate > self.s0:                                                   # first step out of the duct
            t0 = max(self.time_of(gate), self.bursts[1][0] + .05 * (side > 0) if pair == 0 else 0)
            s1 = self.S(t0 + self.SWING)
            k = math.floor(s1 / self.STRIDE - off + .45) + 1
            out.append((t0, i, (s1 + (k + off) * self.STRIDE) / 2 - PAIRS[pair] * TORSO + FORE[pair]))
        while True:
            sk = (k + off) * self.STRIDE
            k += 1
            if sk < self.s0:
                t0, s1 = -9 + sk * .01, sk + .17
            else:
                t0 = self.time_of(sk)
                for j, (b0, b1, *_) in enumerate(self.bursts):                # never caught mid-step by a freeze
                    if b0 <= t0 < b1 and t0 + self.SWING > b1 - .01:
                        nxt = self.bursts[j + 1][0] if j + 1 < len(self.bursts) else math.inf
                        t0 = nxt + .02 * pair
                if t0 == math.inf:
                    return out
                s1 = self.S(t0 + self.SWING)
            out.append((t0, i, (s1 + sk + self.STRIDE) / 2 - PAIRS[pair] * TORSO + FORE[pair]))

    def _plan(self):
        """Plant hands in time order; each picks the most natural spot that is clear of the other hands."""
        self.steps = [[] for _ in range(6)]
        for t0, i, mid in sorted(e for i in range(6) for e in self._triggers(i)):
            pair, side = i // 2, (-1 if i % 2 == 0 else 1)
            others = [self.steps[j][-1][2][:3] for j in range(6) if j != i and self.steps[j]]
            jit, best = self.rng.uniform(-1, 1, 3), None
            for dw in (0, -.08, .08, -.16, .16, -.24):
                for ds in (0, .07, -.07, .14, -.14):
                    m = mid + ds + .035 * jit[1]
                    p, tg = self.at(self.uv, m), unit(self.at(self.tan, m))
                    rt = np.array((-tg[1], tg[0]))
                    p = p + rt * side * (WIDTH[pair] * self.width(p[1]) * (.62 + .38 * ease((m - self.s_vent) / .9)) + .035 * jit[0] + dw)
                    d = unit(tg * .80 + rt * side * (.52 + .2 * jit[2]))
                    for corner in (self.W, self.W + self.H):                # the whole hand stays on one surface
                        a, b = min(p[1], p[1] + d[1] * HAND) - .035, max(p[1], p[1] + d[1] * HAND) + .035
                        if a < corner < b:
                            p[1] += (corner - b) if b - corner < corner - a else (corner - a)
                    if self.vent and m < self.s_vent + 1.2:
                        p[1] = min(p[1], self.W - .05)                      # onto the ceiling, not back into the wall
                    p[0] = min(self.L - .06, max(.06, p[0]))
                    p[1] = min(2 * self.W + self.H - .19, p[1])
                    if self.bed and p[1] > self.W + self.H and p[0] < self.bed[0] + BED_IN:         # stay under the bed, not through its side
                        p[1] = max(p[1], 2 * self.W + self.H - self.bed[1] + BED_Y)
                    h = self.fold(p, d) + (self.flat(p[1]),)
                    gap = min([creature.seg_dist(h[0], h[0] + h[1] * HAND, o[0], o[0] + o[1] * HAND, 7) for o in others] + [9])
                    cost = abs(dw) + abs(ds) + 12 * max(0, .19 - gap)
                    if best is None or cost < best[0]:
                        best = (cost, h)
            self.steps[i].append((t0, t0 + self.SWING, best[1]))

    def tucked(self, i, t):
        """Arm folded back inside the duct; for the front pair, optionally hooked over the lip of the vent."""
        pair, side = i // 2, (-1 if i % 2 == 0 else 1)
        c = self.at(self.c, self.S(t) - PAIRS[pair] * TORSO)
        x = self.vent_x + side * .15
        back = np.array((x, max(c[1] + .30, self.W + .12), self.vent_z1 - .012))
        d = dict(at=back, fwd=np.array((0, -1., 0)), nrm=np.array((0, 0, -1.)), pole=(0, 1, 0), mix=1.0)
        if i in self.lip and t > self.lip[i]:
            e = ease((t - self.lip[i]) / .55)
            y = self.W + .24 - .165 * e
            hook = np.array((6., -62., -84.)) * e + np.array((10., 0, -8.)) * (1 - e)
            d = dict(at=np.array((self.vent_x + side * .205, y, self.vent_z0 - .012)), fwd=np.array((side * .10, -1., 0)),
                     nrm=np.array((0, 0, 1.)), curl=hook, pole=(0, 1, 0), mix=1.0)
        return d

    def hand(self, i, t):
        prev, inside = None, False
        for t0, t1, h in self.steps[i]:
            if prev is None and self.vent and t0 > 0:                       # still in the vent until its first step
                if t < t0:
                    return self.tucked(i, t), False
                k = self.tucked(i, t0 - 1e-3)
                prev, inside = (k['at'], k['fwd'], k['nrm'], 0.0), True
            if t < t0:
                break
            if t < t1 and prev is not None:
                x = (t - t0) / (t1 - t0)
                e = ease(x)
                n = prev[2] * (1 - e) + h[2] * e
                n = unit(n) if np.linalg.norm(n) > .2 else np.array((0, -1., 0))
                lift = math.sin(math.pi * x)
                at = prev[0] * (1 - e) + h[0] * e + n * (.085 + .10 * (1 - max(0, np.dot(prev[2], h[2])))) * lift
                f = prev[1] * (1 - e) + h[1] * e
                curl = np.array(creature.FLAT) * (1 - lift) + AIR * lift
                return dict(at=at, fwd=f, nrm=n, curl=curl, low=prev[3] * (1 - e) + h[3] * e,
                            pole=(0, 1, 0), mix=1 - ease((x - MIX[0]) / MIX[1]) if inside else 0.0), False
            prev, inside = h, False
        return dict(at=prev[0], fwd=prev[1], nrm=prev[2], low=prev[3]), True

    # ---- full pose
    def stare(self, t):
        """0 = looking where it is going, 1 = looking at the camera (only ever during a freeze)."""
        for on, off, rise in self.stares:
            if on <= t < off + .2:
                return ease((t - on) / rise) if t < off else 1 - ease((t - off) / .13)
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
            free = ease((s - self.s_vent - .05) / .55)                      # no room to sway inside the duct
            sway = .058 * math.sin(2 * math.pi * s / .86) + .026 * math.sin(2 * math.pi * (S / self.STRIDE - d / 1.1))
            bob = .012 * math.sin(4 * math.pi * (S / self.STRIDE - d / 1.5))
            P.append(c + (r * sway + n * bob) * free)
            U.append(rot(n, tg, .16 * free * math.sin(2 * math.pi * (S / self.STRIDE - d / 1.3) + 1)))
        F, u = unit(P[0] - P[1]), ortho(U[0], unit(P[0] - P[1]))
        # head: looks ahead while running, turns to the camera when frozen, by the shortest neck rotation
        f = unit(F + u * .10 + np.cross(F, u) * .22 * math.sin(2 * math.pi * S / self.STRIDE))
        g = self.stare(t)
        out = ease((S - self.s_vent + .02) / .26)
        base = P[0] + F * (.14 + .02 * g) + u * (.095 + .075 * g) * out * (1 - .3 * self.flat(self.at(self.uv, S)[1]))  # cranes out to stare
        look = unit(np.asarray(eye, float) - base)
        ax = np.cross(f, look)
        ang = math.atan2(np.linalg.norm(ax), np.dot(f, look))
        ax = unit(ax)
        hf, hu = rot(f, ax, ang * g), rot(ortho(u, f), ax, ang * g)
        hands = [self.hand(i, t) for i in range(6)]
        for i, (h, _) in enumerate(hands):                                  # elbows fold as soon as the shoulder is low
            h['low'] = max(h.get('low', 0.0), self.flat(self.at(self.uv, S - PAIRS[i // 2] * TORSO)[1]))
        self.planted = [p for _, p in hands]
        self.neck_angle = math.degrees(ang * g)
        return dict(spine=P, ups=U, head_pos=base + hf * .045, head_fwd=hf, head_up=hu, hands=[h for h, _ in hands])

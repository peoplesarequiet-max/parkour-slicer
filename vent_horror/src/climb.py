"""Part 4: the same crawl as before (bursts, freezes, planted hands, arms solved by IK), but along any 3D path: out of a vent, down a wall, over a railing.

The path is given as points of the spine with the direction of its back. Path position 0 is at a point you name (the vent, the top of the railing).
Hands either follow a written list of holds (hold = dict(at, fwd, nrm[, curl, spread, pole, mix])), or are planned from a function that says what there is to hold on to."""
import math
import numpy as np
from scipy.interpolate import CubicSpline
import creature
from crawl import AIR, FORE, HAND, Crawl, ease, rot
from creature import NSEG, PAIRS, TORSO, ortho, unit

FLAT = np.array([creature.FLAT] * 5, float)


def grid(curl):
    return np.array([curl] * 5, float) if np.ndim(curl) == 1 else np.asarray(curl, float)


class Climb(Crawl):
    STRIDE, SWING = .52, .115

    def __init__(self, way, ups, zero, s0, bursts, steps=None, hold=None, sway_from=None, seed=3, roll=None, crane=1.0):
        way, ups = np.asarray(way, float), np.asarray(ups, float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        k = np.linspace(0, t[-1], 4000)
        self.c = CubicSpline(t, way)(k)
        n = np.array([np.interp(k, t, ups[:, i]) for i in range(3)]).T
        self.n = n / np.linalg.norm(n, axis=1)[:, None]
        g = np.gradient(self.c, axis=0)
        self.tan = g / np.linalg.norm(g, axis=1)[:, None]
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.c, axis=0), axis=1))]
        self.s -= self.s[np.argmin(((self.c - np.asarray(zero, float)) ** 2).sum(1))]
        assert s0 - TORSO > self.s[0] and s0 + sum(b[2] for b in bursts) < self.s[-1], ('path too short', self.s[0], self.s[-1])
        self.s0, self.bursts, self.end = s0, bursts, bursts[-1][1]
        self.s_vent = -99.0                                                 # used by the step planner of Crawl only
        self.sway_from, self.roll, self.crane = sway_from, roll, crane
        self.rng = np.random.default_rng(seed)
        self.hold_at = hold
        if hold:
            self._plan()
        else:
            self.steps = steps

    def _triggers(self, i):
        """(lift time, arm, path position under the middle of the stance). A step that a freeze would cut short is taken just before it."""
        pair, side = i // 2, (-1 if i % 2 == 0 else 1)
        off = pair * .30 + (.5 if side > 0 else 0)
        out, k = [], math.floor(self.s0 / self.STRIDE - off) - 1
        while True:
            sk = (k + off) * self.STRIDE
            k += 1
            if sk < self.s0:
                t0, s1 = -9 + sk * .01, sk + .17
            else:
                t0 = self.time_of(sk)
                if t0 == math.inf:
                    return out
                for b0, b1, *_ in self.bursts:
                    if b0 <= t0 and t0 + self.SWING > b1 - .01 and t0 < b1:
                        t0 = b1 - .012 - self.SWING
                if out and t0 < out[-1][0] + self.SWING + .02:
                    continue
                s1 = self.S(t0 + self.SWING)
            out.append((t0, i, (s1 + sk + self.STRIDE) / 2 - PAIRS[pair] * TORSO + FORE[pair]))

    def _plan(self):
        self.steps = [[] for _ in range(6)]
        for t0, i, mid in sorted(e for i in range(6) for e in self._triggers(i)):
            pair, side = i // 2, (-1 if i % 2 == 0 else 1)
            others = [self.steps[j][-1][2] for j in range(6) if j != i and self.steps[j]]
            jit, best = self.rng.uniform(-1, 1, 3), None
            for dw in (0, .08, -.08, .16, -.16, .24, .32):
                for ds in (0, .07, -.07, .14, -.14):
                    q = self.hold_at(self, pair, side, mid + ds + .03 * jit[1], dw + .03 * jit[0], jit[2])
                    f = unit(np.asarray(q['fwd'], float))
                    gap = min([creature.seg_dist(q['at'], q['at'] + f * HAND, o['at'], o['at'] + unit(np.asarray(o['fwd'], float)) * HAND, 7) for o in others] + [9])
                    s1 = self.S(t0 + self.SWING)                            # in reach when it lands, and still when it lets go again
                    s2 = min(max(s1, 2 * (mid + PAIRS[pair] * TORSO - FORE[pair]) - s1), self.S(self.end))
                    far = max(self.shoulder(s_ - PAIRS[pair] * TORSO, side, q['at']) for s_ in (s1, (s1 + s2) / 2, s2))
                    cost = abs(dw) + abs(ds) + 12 * max(0, .17 - gap) + 20 * max(0, far - .80)
                    if best is None or cost < best[0]:
                        best = (cost, q)
            self.steps[i].append((t0, t0 + self.SWING, best[1], None))
        for i, st in enumerate(self.steps):                                 # a hand lets go before the arm is overstretched
            for j in range(1, len(st)):
                a, b = st[j - 1], st[j]
                for t in np.arange(max(a[1], self.bursts[0][0]), b[0], 1 / 120):
                    if self.shoulder(self.S(t) - PAIRS[i // 2] * TORSO, -1 if i % 2 == 0 else 1, a[2]['at'] + unit(np.asarray(a[2]['nrm'], float)) * .04) > .855:
                        if not self.frozen(t):
                            st[j] = (t, t + self.SWING, b[2], None)
                        break

    def shoulder(self, s, side, to):
        c, n, g = self.at(self.c, s), unit(self.at(self.n, s)), unit(self.at(self.tan, s))
        return float(np.linalg.norm(np.asarray(to) - (c + np.cross(g, n) * side * .07)))

    def hand(self, i, t):
        prev = None
        for t0, t1, h, via in self.steps[i]:
            if t < t0:
                break
            h = h(t) if callable(h) else h
            if t < t1 and prev is not None:
                x = (t - t0) / (t1 - t0)
                e, a = ease(x), math.sin(math.pi * x)
                n = unit(np.asarray(prev['nrm'], float)) * (1 - e) + unit(np.asarray(h['nrm'], float)) * e
                n = unit(n) if np.linalg.norm(n) > .2 else unit(np.asarray(prev['nrm'], float))
                p, q = np.asarray(prev['at'], float), np.asarray(h['at'], float)
                slow = t1 - t0 > .3                                         # feeling its way: close to the surface, no swing
                if via is None:
                    at = p * (1 - e) + q * e + n * (.012 if slow else .085 + .10 * (1 - max(0, float(np.dot(unit(prev['nrm']), unit(h['nrm'])))))) * a
                else:
                    at = p * (1 - e) ** 2 + (2 * np.asarray(via, float) - (p + q) / 2) * 2 * e * (1 - e) + q * e * e        # passes through via halfway
                late = np.clip((x - np.arange(5) * .09) / .60, 0, 1)[:, None]      # when slow, the fingers come down one after another
                c0, c1 = grid(prev.get('curl', creature.FLAT)), grid(h.get('curl', creature.FLAT))
                curl = c0 * (1 - late) + c1 * late if slow else (c0 * (1 - e) + c1 * e) * (1 - a) + AIR * a
                f = unit(np.asarray(prev['fwd'], float)) * (1 - e) + unit(np.asarray(h['fwd'], float)) * e
                pole = np.asarray(prev.get('pole', h.get('pole', (0, 0, 1))), float) * (1 - e) + np.asarray(h.get('pole', prev.get('pole', (0, 0, 1))), float) * e
                return dict(at=at, fwd=f, nrm=n, curl=curl, spread=prev.get('spread', 1) * (1 - e) + h.get('spread', 1) * e, pole=pole,
                            mix=prev.get('mix', 0) * (1 - e) + h.get('mix', 0) * e), False
            prev = h
        moving = any(callable(h) for t0, t1, h, _ in self.steps[i] if t0 <= t) and callable([h for t0, _, h, _ in self.steps[i] if t0 <= t][-1])
        return dict(prev), not moving

    def frozen(self, t):
        return not any(a - 1e-6 <= t <= b + 1e-6 for a, b, *_ in self.bursts)

    def pose(self, t, gaze):
        """gaze: list of (point, 0..1, where the crown of the head points): the head turns from where it is going towards each of them in turn."""
        S = self.S(t)
        P, U = [], []
        for d in np.linspace(0, TORSO, NSEG + 1):
            s = S - d
            c, n = self.at(self.c, s), unit(self.at(self.n, s))
            tg = unit(self.at(self.c, s + .02) - self.at(self.c, s - .02))
            n = ortho(n, tg)
            r = np.cross(tg, n)
            free = 1.0 if self.sway_from is None else ease((s - self.sway_from) / .55)
            sway = .050 * math.sin(2 * math.pi * s / .86) + .026 * math.sin(2 * math.pi * (S / self.STRIDE - d / 1.1))
            bob = .010 * math.sin(4 * math.pi * (S / self.STRIDE - d / 1.5))
            P.append(c + (r * sway + n * bob) * free)
            U.append(rot(n, tg, .14 * free * math.sin(2 * math.pi * (S / self.STRIDE - d / 1.3) + 1)))
        F, u = unit(P[0] - P[1]), ortho(U[0], unit(P[0] - P[1]))
        f = unit(F + u * .10 + np.cross(F, u) * .22 * math.sin(2 * math.pi * S / self.STRIDE))
        g = max([w for _, w, _ in gaze] + [0])
        crane = self.crane(S) if callable(self.crane) else self.crane
        over = self.roll(S) if self.roll else 0.0                           # 1 = the head hangs upside down although the body is still level
        out = 1.0 if self.sway_from is None else ease((S - self.sway_from + .02) / .26)
        base = P[0] + F * (.14 + .02 * g) + u * (.095 + .060 * g * crane) * out * (1 - 1.35 * over)
        hf, hu = f, rot(ortho(u, f), f, math.radians(172) * over)
        for to, w, crown in gaze:
            look = unit(np.asarray(to, float) - base)
            ax = np.cross(hf, look)
            ang = math.atan2(np.linalg.norm(ax), float(np.dot(hf, look)))
            ax = unit(ax)
            hf, hu = rot(hf, ax, ang * w), rot(hu, ax, ang * w)
            want = ortho(np.asarray(crown, float), hf)
            hu = ortho(rot(hu, hf, w * math.atan2(float(np.dot(np.cross(hu, want), hf)), float(np.dot(hu, want)))), hf)
        hands = [self.hand(i, t) for i in range(6)]
        self.planted = [p for _, p in hands]
        for i, (q, on) in enumerate(hands):                                 # a hand in the air never gets ahead of its arm
            if not on and not q.get('mix'):
                s = S - PAIRS[i // 2] * TORSO
                sh = self.at(self.c, s) + np.cross(unit(self.at(self.tan, s)), unit(self.at(self.n, s))) * (-.07 if i % 2 == 0 else .07)
                d = np.linalg.norm(q['at'] - sh)
                q['at'] = sh + (q['at'] - sh) * min(1, .84 / d)
        return dict(spine=P, ups=U, head_pos=base + hf * .045, head_fwd=hf, head_up=hu, hands=[h for h, _ in hands])

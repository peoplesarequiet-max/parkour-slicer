"""Part 2 as one timeline (seconds): camera, eyelids, light and everything the creature does. Later steps read their timing here.

  check [FIRST LAST]                          every creature frame: sliding hands, reach, clipping, bed, walls
  render RAWDIR SAMPLES HEIGHT FRAME ...      raw frames (HEIGHT 640 = full style size, 480 = quick preview)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from scipy.interpolate import CubicSpline
import closehand, creature, ps1, room, room2
import film as part1
import p2_step2_creature as still
from crawl import AIR, Crawl, ease, rot
from creature import NSEG, PAIRS, TORSO, ortho, unit

FPS, LEN = 30, 38.0
START = -2.0                                                                 # the film opens here: "You chose to act asleep." was added in front, all other times stayed
A, W, H, CAM = still.A, room.W, room.H, np.array(room.CAM)
UP, DN, SEG = still.UP, still.DN, TORSO / NSEG
HOOK_END, STARE, SHOOT, EMPTY, LOOKUP, SLIDE = 2.5, 11.0, 13.0, 14.0, 18.5, 26.2
AWAY, PILLOW, BACK = 25.23, 29.07, 31.04                                      # looks away | glances at the pillow | back to the face
SILENT = [(14.0, 17.0), (26.0, 29.80)]
# quick fades through black at the scene changes: (starts to fade, black, still black, picture is back). The hook opens on the picture.
FADES = [(2.28, 2.46, 2.56, 2.86), (18.28, 18.46, 18.58, 18.92), (25.02, 25.18, 25.30, 25.62), (28.86, 29.03, 29.11, 29.36), (30.84, 31.00, 31.08, 31.32), (37.70, 37.95, 39, 40)]
# whispered narration (voice/NAME.wav): silent from the first hand on the bed until the question
SAY = [('p2_chose', START + .08), ('p2_awake', .10), ('p2_foot', 2.74), ('p2_check', 4.70), ('4_next', 31.40), ('p2_scream', 33.40), ('p2_keep', 35.62)]
# (from, to, lines, centre height, size of one letter pixel at 1080 wide)
TEXTS = [(START, 0, 'You chose|to act|asleep.', .185, 13), (0, 2.5, "Don't let|it know|you're|awake.", .215, 13), (31.40, LEN, 'What would|you do|next?', .185, 13),
         (33.42, LEN, 'Scream|for help', .600, 9), (35.64, LEN, 'or', .678, 9), (35.92, LEN, 'Keep|pretending', .755, 9)]
FLAT5 = np.array([creature.FLAT] * 5, float)


def k_(t, a, b):
    return ease((t - a) / (b - a))


def keys(t, table):
    """Eased interpolation through (time, value, value ...) rows."""
    if t <= table[0][0]:
        return np.array(table[0][1:], float)
    for p, q in zip(table, table[1:]):
        if t <= q[0]:
            return np.array(p[1:], float) + (np.array(q[1:], float) - np.array(p[1:], float)) * k_(t, p[0], q[0])
    return np.array(table[-1][1:], float)


# ---------------------------------------------------------------- camera: the head never turns. It lies still and breathes; only the eyes follow
HEADS = [(HOOK_END, 3, -6), (LOOKUP, -12, 48), (AWAY, -4, 3), (BACK, -4.5, 1.5)]                      # one still head position per scene, changed only in the black
EYES = [(2.5, 3, -1), (7.92, 1, 0), (10.55, 0, 1), (13.20, -4, 2), (14.85, 3, 1), (15.95, -1, 0), (17.22, 0, 5),           # jumps (time, degrees left, degrees up), then locked
        (18.5, 3, 2), (21.34, 0, 0), (22.74, -2, -2), (23.62, -5, -5), (25.23, 0, 0), (27.32, 0, 2), (31.04, 0, 0)]


def gaze(t):
    """Where the eyes point relative to the still head. Real eyes jump in under a tenth of a second and then hold."""
    y = p = 0.0
    for t0, a, b in EYES:
        if t >= t0:
            k = 1.0 if t0 in (HOOK_END, LOOKUP, AWAY, BACK) else k_(t, t0, t0 + .085)
            y, p = y + (a - y) * k, p + (b - p) * k
    return y, p


OPEN = [(2.5, .76), (5.0, .82), (11.0, .82), (12.2, .72), (13.0, .70), (14.2, .82), (24.9, .84), (25.7, .76), (26.5, .76), (27.8, .86)]    # no black screens: never under .70
LOOK = [(2.5, 1.12, .40), (11.0, 1.12, .40), (12.2, 1.34, .34), (14.0, 1.34, .34), (15.5, 1.12, .40), (18.5, 1.12, .40), (18.6, 1.12, .52), (21.3, 1.12, .52), (22.6, 1.22, .48), (25.0, 1.22, .48), (25.9, 1.45, .34), (27.0, 1.45, .34), (27.9, 1.0, .60), (31.0, 1.0, .60), (33.0, 1.08, .55)]                    # exposure, darker edges


def pillow_view(t):
    return t < HOOK_END or PILLOW <= t < BACK


def fade(t):
    """1 = picture, 0 = black."""
    for a, b, c, d in FADES:
        if a <= t <= d:
            return 1 - ease((t - a) / (b - a)) if t < b else (0.0 if t < c else ease((t - c) / (d - c)))
    return 1.0


def camera(t):
    """-> position, yaw, pitch"""
    hold = 1 - .85 * k_(t, 10.9, 11.4) + .85 * k_(t, 14.4, 16) - .8 * k_(t, 25.9, 26.4)          # the breath is held while it looks
    br = math.sin(2 * math.pi * .27 * t) * hold
    if pillow_view(t):
        return A(.33, .30, 1.03 + .003 * br), 72 + .2 * math.sin(t * 1.3), -8 + .25 * br
    _, yaw, pitch = [h for h in HEADS if t >= h[0]][-1]
    ey, ep = gaze(t)
    return CAM + (0, 0, .005 * br), yaw + ey, pitch + ep + .22 * br


def eyes_open(t):
    return .88 if pillow_view(t) else float(keys(t, OPEN)[0])


def grade(t):
    return (.92, .60) if pillow_view(t) else tuple(keys(t, LOOK))


WALL_RIM = ((.24, 1.20, 1.30), (1.05, .20, 1.80), 6.5, .20)


def rim(t):
    """The one weak light that only touches the creature: position, target, energy, size."""
    if pillow_view(t):
        return still.RIM['hand']
    if t < 16:
        return still.RIM['foot']
    a, b, k = (still.RIM['ceiling'], WALL_RIM, k_(t, 21.1, 22.6)) if t < 24.9 else (WALL_RIM, still.RIM['face'], k_(t, 24.95, 26.3))
    return tuple(np.array(p, float) * (1 - k) + np.array(q, float) * k for p, q in zip(a, b))


# ---------------------------------------------------------------- 1. the hook: fingers tap one at a time
LAND, LAST_TAP = (29.86, 29.98, 30.05, 30.11, 30.16), (30.56, 0)                # the hand comes back: heel and fingers touch down, then one tap
TAPS = [(-1.58, 0), (-1.16, 1), (-.80, 2), (-.50, 3), (.40, 0), (.74, 1), (1.02, 2), (1.24, 3), (2.02, 0)]                 # (contact, finger)
_rest = {}


def hook_hand(t):
    if not _rest:
        _rest.update(still.tapping(0.0))
    h, up = dict(_rest), np.zeros(5)
    for tc, f in TAPS + [LAST_TAP]:
        rise = 1.0 if tc == TAPS[0][0] else k_(t, tc - .30, tc - .09)       # the first finger is already raised on frame one
        up[f] = max(up[f], rise * (1 - ease((t - tc + .06) / .06)))
    h['curl'] = _rest['curl'] + up[:, None] * np.array((40, 6, 14))
    if t > PILLOW:                                                          # the second visit: it comes down slowly, finger by finger
        e = 1 - k_(t, 29.0, LAND[0])
        d = A(.17, .05, .21) * e
        h['at'], h['elbow'] = h['at'] + d, h['elbow'] + d * 1.25
        g = np.array([k_(t, a - .22, a) for a in LAND[1:] + (LAND[1],)])[:, None]
        h['curl'] = h['curl'] * g + np.array([(30, 0, -12)] * 4 + [(12, 4, -8)], float) * (1 - g)
    return h


def grip_hand(t):
    """The hand part 1 ended on: grips the mattress, flexes once, then lets go and slides out of sight."""
    flex = .10 * (k_(t, 3.6, 3.75) - k_(t, 3.95, 4.3))
    return part1.hand_builder(part1.bed_hand(29.95 - flex - 1.95 * ease((t - 4.85) / 1.25)), True)


# ---------------------------------------------------------------- dust shaken off the ceiling, falling past the face
def _dust():
    r, out = np.random.default_rng(9), []
    for t0, n in ((16.99, 34), (17.30, 14), (17.62, 26), (18.0, 16)):
        for _ in range(n):
            x = r.uniform(.72, 1.75)
            out.append((t0 + r.uniform(0, .22), A(x, .53 + r.uniform(-.34, .36) * (x - .42), 1.03 + (x - .42) * .50), r.uniform(.55, 1.15), r.uniform(.0022, .0050) * (.6 + .5 * x), r.uniform(0, 6)))
    return out


DUST = _dust()


def dust(t):
    P, Z = np.zeros((len(DUST), 3)) - 5, np.zeros(len(DUST))
    for i, (t0, p, v, size, ph) in enumerate(DUST):
        a = t - t0
        if 0 <= a < 1.6 and t < 18.6:
            P[i], Z[i] = p + A(.012 * math.sin(a * 3 + ph), .014 * math.cos(a * 2.6 + ph), -v * a), size
    return P, Z


# ---------------------------------------------------------------- hands that are planted, then swing to the next hold
def as5(c):
    return np.array(c, float) if np.ndim(c) == 2 else np.array([c] * 5, float)


def swing(a, b, x, high):
    """Between two holds. The hand lifts first, so it goes over an edge and never through it."""
    e, l = ease(x), math.sin(math.pi * x)
    n = unit(unit(a['nrm']) * (1 - e) + unit(b['nrm']) * e)
    side = ease((x - .18) / .75) if high > .2 else e
    at = a['at'] * (1 - side) + b['at'] * side
    if high > .2:                                                           # out of hiding: straight up, over, down
        at[2] = a['at'][2] * (1 - ease(x / .55)) + b['at'][2] * ease(x / .55) + high * l ** 1.2 * .6
    else:
        at = at + n * high * l
    curl = (as5(a.get('curl', FLAT5)) * (1 - e) + as5(b.get('curl', FLAT5)) * e) * (1 - l) + np.array([AIR] * 5) * l
    m = lambda key, d: a.get(key, d) * (1 - e) + b.get(key, d) * e
    d = dict(at=at, fwd=unit(a['fwd']) * (1 - e) + unit(b['fwd']) * e, nrm=n, curl=curl, spread=m('spread', 1.0), low=m('low', 0.0))
    if 'lean' in b:                                                         # keeps the elbow out of the wall while it swings
        d.update(pole=unit(A(*b['lean'])), mix=l)
    return d


def held(steps, t):
    """steps: [(lift, land, hold, height)] -> hand, planted?"""
    prev = steps[0][2]
    for t0, t1, h, high in steps[1:]:
        if t < t0:
            break
        if t < t1:
            return swing(prev, h, (t - t0) / (t1 - t0), high), False
        prev = h
    return dict(prev), True


# ---------------------------------------------------------------- 2. over the foot of the bed
_foot = {}
RISE = [(7.55, 7.80, .16), (8.15, 8.62, .62), (9.22, 9.66, 1.0)]             # (from, to, how far up it is by then)


def _angles(P):
    d = np.diff(np.asarray(P), axis=0)
    return np.unwrap(np.arctan2(d[:, 1], d[:, 0])), np.arcsin(np.clip(d[:, 2] / np.linalg.norm(d, axis=1), -1, 1))


def _curve(pts):
    """12 spine points along waypoints given head end first."""
    c = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    cs = CubicSpline(s, c)
    f = np.linspace(0, s[-1], 900)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cs(f), axis=0), axis=1))]
    assert arc[-1] >= TORSO, arc[-1]
    return cs(np.interp(np.linspace(0, TORSO, NSEG + 1), arc, f))


def foot_setup():
    end = still.foot()
    hid = _curve([(2.24, .50, .17), (2.42, .37, .125), (2.57, .47, .105), (2.60, .68, .105), (2.50, .87, .105), (2.31, .90, .105), (2.20, .76, .105),
                  (2.30, .64, .105), (2.40, .66, .105)])                    # coiled up tight: nothing shows over the mattress
    ya, pa = _angles(hid)
    yb, pb = _angles(end['spine'])
    yb = yb + 2 * math.pi * np.round((ya[0] - yb[0]) / (2 * math.pi))
    fl = lambda x, y, fx, fy, low=1.0: dict(at=A(x, y, 0), fwd=A(fx, fy, 0), nrm=UP, low=low)
    edge = lambda y, d: still.rest(1.98, y, (-1, d), 'Bed', 'Blanket', spread=1.15)
    e = end['hands']
    for q in e:
        q['curl'], q['low'] = as5(q.get('curl', FLAT5)), 0.0
    mid = still.rest(1.76, .87, (-1, .16), 'Blanket', 'Bed', curl=(10, -16, -34), spread=1.1)
    mid.update(curl=as5(mid['curl']), side=-1)
    closehand.settle(mid, lambda x, y: (still.ground(x, y, 'Blanket', 'Bed') or (.41,))[0], .010)
    f1, f0 = dict(e[3], at=e[3]['at'] + 0), dict(e[2], at=e[2]['at'] + 0, lean=(.3, .7, 1.0))
    N = -9
    fa = lambda x, y, a, low=1.0: fl(x, y, math.cos(a), math.sin(a), low)
    steps = [[(N, N, fa(2.70, .73, 3.14), 0), (7.55, 7.78, f0, .30), (9.22, 9.38, e[0], .13)],
             [(N, N, fa(2.57, .98, 3.13), 0), (6.60, 6.84, f1, .30), (8.15, 8.31, mid, .13), (9.28, 9.44, e[1], .13)],
             [(N, N, fa(2.44, .12, 2.49), 0), (9.44, 9.64, e[2], .30)],
             [(N, N, fa(2.73, .83, 3.46, .8), 0), (9.32, 9.52, e[3], .30)],
             [(N, N, fa(2.54, .62, .10), 0), (8.44, 8.58, fl(2.78, .78, -.5, -.8, .5), .07), (9.56, 9.68, e[4], .07)],
             [(N, N, fa(2.15, .80, 1.11), 0), (8.32, 8.46, fl(2.62, 1.46, -.4, .9, .5), .07), (9.50, 9.62, e[5], .07)]]
    _foot.update(end=end, hid=hid, ang=(ya, pa, yb, pb), steps=steps)


def foot_pose(t, eye):
    if not _foot:
        foot_setup()
    end, hid, (ya, pa, yb, pb) = _foot['end'], _foot['hid'], _foot['ang']
    u = 0.0
    for a, b, to in RISE:
        u += (to - u) * k_(t, a, b)
    P = [hid[0] * (1 - u) + end['spine'][0] * u + A(.10, 0, .02) * math.sin(math.pi * u)]
    for k in range(NSEG):
        y, p = ya[k] * (1 - u) + yb[k] * u, pa[k] * (1 - u) + pb[k] * u
        P.append(P[-1] + SEG * A(math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)))
    for q in P:
        q[2] = max(q[2], .105)
    # the head hangs between the shoulders, comes up last, then turns to the bed
    F = unit(P[0] - P[1])
    up, turn = k_(t, 9.98, 10.72), k_(t, 10.58, 10.92)
    hang = P[0] + ortho(F, UP) * .155 + A(0, 0, -.035 - .04 * u)
    top = np.array(end['head_pos'])
    hp = hang * (1 - up) + top * up + A(-.05, 0, 0) * math.sin(math.pi * up)
    look = unit(np.asarray(eye, float) - hp)
    f0 = unit(ortho(F, UP) * (.35 + .75 * up) + A(0, .55 * up, -1 + .72 * up))
    hf = unit(f0 * (1 - turn) + look * turn)
    hu = unit(ortho(UP * (.15 + up) + ortho(F, UP) * (1 - up), hf))
    hu = ortho(hu * (1 - turn) + A(0, .16, 1) * turn, hf)
    hands = [held(s, t) for s in _foot['steps']]
    return dict(spine=P, ups=[UP] * (NSEG + 1), head_pos=hp, head_fwd=hf, head_up=hu, hands=[h for h, _ in hands]), [p for _, p in hands]


# ---------------------------------------------------------------- 3. off to the right and up the wall
class Route(Crawl):
    """A run along any 3D curve. Starts from an existing pose; hands land on the wall, the bed or the floor."""
    STRIDE, SWING = .74, .085

    def __init__(self, pose, onward, normals, t0, t1, dist):
        P = np.asarray(pose['spine'])[::-1]
        self.H0, self.head0 = pose['hands'], pose
        c = np.r_[P, np.asarray(onward, float)]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        cs, cn = CubicSpline(s, c), CubicSpline(s, np.r_[np.tile(UP, (len(P), 1)), np.asarray(normals, float)])
        f = np.linspace(0, s[-1], 3000)
        self.c = cs(f)
        self.n = np.array([unit(q) for q in cn(f)])
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.c, axis=0), axis=1))]
        self.s0 = float(np.interp(s[len(P) - 1], f, self.s))
        self.bursts, self.end, self.t0, self.t1 = [(t0, t1, dist)], t1, t0, t1
        self.steps = []
        for i in range(6):
            pair, side = i // 2, (-1 if i % 2 == 0 else 1)
            st, k = [(-9, -9, self.H0[i], 0)], 0
            while True:
                sk = self.s0 + (pair * .20 + (.30 if side > 0 else .02) + k) * self.STRIDE
                a = self.time_of(sk)
                if a > t1 - .02:
                    break
                m = (self.S(a + self.SWING) + sk + self.STRIDE) / 2 - PAIRS[pair] * TORSO + .10
                st.append((a, a + self.SWING, self.hold(min(m, self.s[-1] - .03), pair, side), .09))
                k += 1
            self.steps.append(st)

    def hold(self, m, pair, side):
        c, n = self.at(self.c, m), unit(self.at(self.n, m))
        tg = unit(self.at(self.c, m + .02) - self.at(self.c, m - .02))
        r = np.cross(tg, n)
        for w in (.46, .40, .34, .28, .22):
            p, d = c + r * side * w, unit(tg * .8 + r * side * .5)
            if n[1] > .55 or p[1] < .05:                                    # the wall beside the bed
                return dict(at=A(min(max(p[0], .1), 2.02), 0, min(max(p[2], .72), H - .26)), fwd=A(d[0], 0, d[2]), nrm=A(0, 1, 0))
            if n[2] < -.55:
                return dict(at=A(p[0], max(p[1], .24), H), fwd=A(d[0], d[1], 0), nrm=DN)
            if p[0] < 1.99:                                                 # on the bed
                if .16 < p[1] < .90:
                    return still.rest(p[0], p[1], (d[0], d[1]), 'Bed', 'Blanket')
            elif p[0] > 2.34:
                return dict(at=A(p[0], max(p[1], .1), 0), fwd=A(d[0], d[1], 0), nrm=UP)
        return still.rest(min(p[0], 1.98), min(max(p[1], .2), .86), (-1, 0), 'Bed', 'Blanket')

    def pose(self, t, eye):
        S = self.S(t)
        grow = ease((S - self.s0) / .5)
        P, U = [], []
        for d in np.linspace(0, TORSO, NSEG + 1):
            s = S - d
            c, n = self.at(self.c, s), unit(self.at(self.n, s))
            tg = unit(self.at(self.c, s + .02) - self.at(self.c, s - .02))
            P.append(c + np.cross(tg, n) * .035 * grow * math.sin(2 * math.pi * s / .86))
            U.append(n)
        F, u = unit(P[0] - P[1]), ortho(U[0], unit(P[0] - P[1]))
        g = 1 - ease((t - self.t0) / .15)
        run = P[0] + F * .17 + u * .10
        hp = self.head0['head_pos'] * g + run * (1 - g)
        hf = unit(unit(np.asarray(eye, float) - hp) * g + unit(F + u * .1) * (1 - g))
        hu = ortho(self.head0['head_up'] * g + u * (1 - g), hf)
        hands = [held(s, t) for s in self.steps]
        return dict(spine=P, ups=U, head_pos=hp, head_fwd=hf, head_up=hu, hands=[h for h, _ in hands]), [p for _, p in hands]


_route = []


def shoot_pose(t, eye):
    if not _route:
        p, _ = foot_pose(SHOOT, CAM)
        Y = A(0, 1, 0)
        _route.append(Route(p, [(1.84, .40, .88), (1.66, .235, 1.04), (1.52, .170, 1.30), (1.42, .165, 1.62), (1.34, .165, 1.95), (1.26, .23, 2.23), (1.20, .46, 2.33), (1.14, .82, 2.335), (1.1, 1.2, 2.335)],
                            [unit(UP + Y * .35), unit(UP * .5 + Y), Y, Y, Y, unit(Y + DN), DN, DN, DN], SHOOT, 13.92, 2.75))
    return _route[0].pose(t, eye)


# ---------------------------------------------------------------- 4. ceiling, down the wall beside the pillow, face to face
C_ = lambda x, y: (x, W - y)                                                 # ceiling and wall unfolded, mirrored: that wall is y = 0
D_ = lambda x, z: (x, W + H - z)
WAY = [C_(2.75, 1.52), C_(2.45, 1.25), C_(2.12, .95), C_(1.80, .82), C_(1.48, .72), C_(1.17, .60), C_(1.00, .42), C_(.97, .16), D_(1.06, 2.28),
       D_(1.24, 2.02), D_(1.23, 1.76), D_(1.03, 1.55), D_(.88, 1.38), D_(.80, 1.15)]
_p = Crawl(room, WAY, 1.8, [(0, 1, .1), (1, 2, .1)], 2)
near = lambda x, q: float(_p.s[np.argmin(((_p.uv - (x, q)) ** 2).sum(1))])
STOPS = [near(*C_(1.17, .60)), near(*D_(1.05, 2.30)), near(*D_(1.24, 1.93)), near(*D_(1.00, 1.53))]
BURSTS = [(21.10, 21.72), (22.55, 22.93), (23.38, 23.92)]
down = Crawl(room, WAY, STOPS[0], [(a, b, q - p) for (a, b), p, q in zip(BURSTS, STOPS, STOPS[1:])], 27, seed=16, stares=[(19.35, 21.10, 1.0)])     # on the ceiling only the head turns, slowly, to the bed
FACE_AT, LEAN_AT = A(.775, .515, 1.075), A(.99, .30, 1.36)


def _first_holds():
    for i, h in enumerate(still.ceiling()['hands']):                        # hands start where the approved still has them
        j = i ^ 1
        h = (h['at'] * (1, -1, 1) + (0, W, 0), unit(h['fwd'] * (1, -1, 1)), h['nrm'], 0.0)
        down.steps[j] = [(-9, -8.9, h)] + [s for s in down.steps[j] if s[0] > 0]


_first_holds()


def wall_pose(t, eye):
    flip = lambda v, o=0: np.asarray(v, float) * (1, -1, 1) + (0, o, 0)
    p = down.pose(t, flip(eye, W))
    planted = [down.planted[i ^ 1] for i in range(6)]
    P, U = [flip(q, W) for q in p['spine']], [flip(q) for q in p['ups']]
    hands = [dict(p['hands'][i ^ 1]) for i in range(6)]
    for h in hands:
        h['at'], h['fwd'], h['nrm'] = flip(h['at'], W), flip(h['fwd']), flip(h['nrm'])
    hp, hf, g = flip(p['head_pos'], W), flip(p['head_fwd']), down.stare(t)
    hu = ortho(flip(p['head_up']) * (1 - g) + DN * g, hf)                    # on the wall the head twists until it hangs upside down
    e = k_(t, SLIDE, 27.9)
    if e > 0:                                                               # hands stay on the wall, the body peels off it
        d, Q = (LEAN_AT - P[0]) * e, list(P)
        for k in range(6, -1, -1):
            want = P[k] + d * ease(1 - k / 7)
            Q[k] = Q[k + 1] + unit(want - Q[k + 1]) * SEG
        U = [unit(u + UP * .3 * e * max(0, 1 - k / 5)) for k, u in enumerate(U)]
        P = Q
        hp = hp * (1 - e) + FACE_AT * e + A(.04, -.05, 0) * math.sin(math.pi * e)
        look = unit(np.asarray(eye, float) - hp)
        hf = unit(hf * (1 - e) + look * e)
        a = math.radians(24 * k_(t, 28.0, 28.7) - 40 * k_(t, 31.9, 35.6))    # the slow tilt, and at the end the other way
        hp = hp + A(-.045, .002, -.012) * k_(t, 34.5, 37.6)                 # closer
        hu = ortho(hu * (1 - e) + A(.10, -.20, -1) * e, hf)
        hu = rot(hu, hf, a)
    return dict(spine=P, ups=U, head_pos=hp, head_fwd=hf, head_up=hu, hands=hands), planted


def thing(t, eye):
    """(pose, which hands are planted) or None when it is not in the room to be seen."""
    if pillow_view(t):
        return None
    if t < SHOOT:
        return foot_pose(t, eye)
    if SHOOT <= t < 13.92:
        return shoot_pose(t, eye)
    if t >= 17.0:
        return wall_pose(t, eye)
    return None


# ---------------------------------------------------------------- checks
def check(t0, t1):
    prev, slide, still_, reach, wall, clips, soft, far, arms = None, 0, 0, (0, 0), {}, {}, {}, 0, [(0, 0)] * 6
    for f in range(round(t0 * FPS), round(t1 * FPS)):
        t = f / FPS
        r = thing(t, camera(t)[0])
        if r is None:
            prev = None
            continue
        b, rep = creature.build(r[0])
        v = np.asarray(b.v)
        hands = [v[a:a + 104] for a in b.hand_at]
        if prev is not None:
            for i in range(6):
                if prev[1][i] and r[1][i]:
                    slide = max(slide, float(np.abs(hands[i] - prev[0][i]).max()))
            jump = float(np.linalg.norm(np.asarray(r[0]['spine']) - prev[2], axis=1).max())
            far = max(far, jump)
        prev = (hands, r[1], np.asarray(r[0]['spine']))
        reach = max(reach, (max(rep), t))
        for i, q in enumerate(rep):
            arms[i] = max(arms[i], (round(float(q), 2), round(t, 2)))
        n, d = creature.wall_report(b, room)
        if n:
            wall[round(t, 2)] = (n, round(d, 3))
        deep = 0
        for i, (a, h) in enumerate(zip(b.hand_at, r[0]['hands'])):           # hands against blanket, mattress and pillow
            for p in v[a:a + 104]:
                if p[2] < 1.0 and p[0] < 2.05 and .03 < p[1] < .98:
                    g = still.ground(p[0], p[1], 'Bed', 'Blanket', 'Pillow')
                    deep = max(deep, g[0] - p[2] if g else 0)
        for name, p, q, rad in b.caps:                                      # arms and body against the bed
            if 'hand' not in name:
                for s in p + (q - p) * np.linspace(0, 1, 14)[:, None]:
                    if .12 < s[0] < 2.04 and .09 < s[1] < .97 and s[2] < .41:
                        deep = max(deep, min(.41 - s[2], 2.05 - s[0], .98 - s[1], s[1] - .08) + rad)
        if deep > .012:
            soft[round(t, 2)] = round(float(deep), 3)
        for a_, b_, d_ in creature.clip_report(b):
            clips.setdefault((a_, b_), []).append((round(t, 2), d_))
    print('%.1f-%.1fs | planted hands move %.6f m | max reach %.2f at %.2fs | fastest spine point %.2f m/frame' % (t0, t1, slide, reach[0], reach[1], far))
    print('   furthest stretch of each arm (reach, time):', arms)
    print('   in walls {time: (vertices, metres)}:', wall)
    print('   into the bed deeper than 12 mm:', soft)
    print('   self-clipping:', {k: '%d fr from %.2fs max %.3f' % (len(v), v[0][0], max(d for _, d in v)) for k, v in clips.items()})


# ---------------------------------------------------------------- render
def hand_object(b, name='Hand', mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in b.v], [], b.f)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
    c = np.ones((len(b.v), 4), np.float32)
    c[:, :3] = b.c
    me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    me.materials.append(mat or ps1.material('skin', ps1.image('skin', creature.T.skin()), (.53, .56, .58)))
    me.polygons.foreach_set('use_smooth', [mat is None] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def render(raw, samples, height, frames):
    cam = bpy.data.objects['BedCam']
    s = ps1.setup_render(samples, height * 9 // 16, height)
    s.render.use_persistent_data = True
    body, _, _ = creature.make_object(foot_pose(5, CAM)[0])
    hand = hand_object(closehand.build(hook_hand(0)))
    for o in (body, hand):
        still.shade_it(o, 'foot')
    grip = hand_object(grip_hand(3), 'Grip', ps1.material('pale', ps1.image('pale', creature.T.skin()), (.92, .90, .87)))
    d = creature.Builder()
    d.v, d.f = [np.zeros(3)] * (4 * len(DUST)), [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(DUST))]
    d.uv, d.c = [(0, 0)] * len(d.v), [(1, 1, 1)] * len(d.v)
    motes = hand_object(d, 'Dust', ps1.material('dust', color=(.115, .12, .135), emit=1.0))
    motes.visible_shadow = False
    light = bpy.data.objects['Rim']

    def move(o, v):
        o.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
        o.data.update()
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    for f in frames:
        t = f / FPS
        loc, yaw, pitch = camera(t)
        room2.aim(cam, yaw, pitch, loc=loc)
        r = thing(t, loc)
        hand.hide_render, body.hide_render, grip.hide_render = not pillow_view(t), r is None, not HOOK_END <= t < 6.15
        if r:
            creature.update_object(body, r[0])
        if pillow_view(t):
            move(hand, closehand.build(hook_hand(t)).v)
        if not grip.hide_render:
            move(grip, grip_hand(t).v)
        P, Z = dust(t)
        motes.hide_render = not Z.any()
        if Z.any():                                                         # little squares that face the camera
            m = np.array(cam.rotation_euler.to_matrix())
            q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) / 2
            move(motes, (P[:, None] + Z[:, None, None] * (q[:, :1] * m[:, 0] + q[:, 1:] * m[:, 1])[None]).reshape(-1, 3))
        at, to, light.data.energy, light.data.size = rim(t)
        light.location, light.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    room2.build_scene()
    if sys.argv[1] == 'check':
        check(*(map(float, sys.argv[2:4]) if len(sys.argv) > 3 else (2.5, 29)))
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

"""Part 3 as one timeline (seconds): you, the lights, and everything the creature does. Later steps read their timing here.

  check [scream|chase]                        every creature frame: sliding hands, reach, clipping, walls, distance to you
  render RAWDIR SAMPLES HEIGHT FRAME ...      raw frames (HEIGHT 640 = full style size, 480 = quick preview)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from scipy.interpolate import CubicSpline
import chase, closehand, creature, film2, house as h, ps1, room, room2
import p2_step2_creature as bed
import p3_step2_creature as still
from chase import U0, ceil, floor, wall
from crawl import ease, rot
from creature import ortho, unit
from film2 import SEG, keys, k_

FPS, LEN, START = 30, 40.0, 0.0
A = lambda *v: np.array(v, float)
X, HY0, HY1 = room.DOOR_X, h.HY0, h.HY1
SCREAM, LUNGE, OUTBED, RUN0, AFTER, ASK = 2.0, 3.50, 3.78, 7.0, 24.2, 31.05   # you scream | it comes at you | you are on the floor | in the hallway | the chase is over | the question
SILENT = [(3.14, 3.50), (19.15, 24.15)]
LOOK1, LOOK2, TURN = (9.70, 12.13), (14.10, 16.05), 19.15                    # looks back over the shoulder | turns round in the living room
# quick fades through black at the scene changes: (starts to fade, black, still black, picture is back)
FADES = [(3.60, 3.70, 3.84, 4.12), (30.84, 31.00, 31.06, 31.32), (39.74, 39.95, 41, 42)]
# the whispered narration: (voice/NAME.wav, time). It is silent from the scream until the creature is gone
SAY = [('p3_chose', .03), ('p3_mom', 25.50), ('p3_asleep', 27.62), ('4_next', 31.40), ('p3_out', 33.40), ('p3_wake', 35.62)]
# (from, to, lines, centre height, size of one letter pixel at 1080 wide)
TEXTS = [(0, SCREAM, 'You chose|to scream|for help.', .185, 13), (SCREAM + .03, 3.14, 'HELP!', .660, 25), (25.54, 27.12, 'Mom is', .115, 14), (27.66, 30.84, 'still asleep|upstairs.', .115, 11),
         (31.40, LEN, 'What would|you do|next?', .165, 13), (33.42, LEN, 'Get out of|the house', .600, 9), (35.64, LEN, 'or', .678, 9), (36.14, LEN, 'Wake up|mom', .755, 9)]

# ---------------------------------------------------------------- you: where you run, how fast, where you look
_pts = A((X, HY0 - .10), (X + .02, HY0 + 2), (X - .04, HY0 + 5), (X + .10, HY0 + 8.6), (X + .24, HY0 + 11), (X + .05, HY0 + 14.5), (X - .03, HY0 + 18), (X + .06, HY0 + 21.5), (X + .10, HY0 + 25),
         (X - .02, HY1 - 2.6), (X + .02, HY1 - 1.70), (X + .28, HY1 - 1.16), (X + .80, HY1 - .96), (h.LX0 + .7, HY1 - .98), (h.LX0 + 1.75, HY1 - 1.05))
_s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_pts, axis=0), axis=1))]
_cs = CubicSpline(_s, _pts)
# (time, metres per second). You slow down while you look back, and stumble to a stop in the living room; then you step back to the corner
SPEED = [(7.0, 2.2), (7.6, 3.2), (9.4, 3.3), (9.95, .95), (11.6, .85), (12.1, 3.1), (12.6, 4.2), (14.0, 4.2), (14.5, 2.6), (15.8, 2.7), (16.2, 4.0), (16.8, 3.7), (17.2, 2.5), (17.7, 1.9), (18.3, 1.2), (18.95, 0),
         (19.95, 0), (20.3, -1.40), (21.45, -1.40), (21.9, 0), (40, 0)]
DT = 1 / 240
_t = np.arange(RUN0 - 1, 26, DT)
_v = np.array([keys(max(t, RUN0), SPEED)[0] for t in _t])
_d = np.cumsum(_v) * DT
_d -= np.interp(RUN0, _t, _d)
_step = np.cumsum(np.where(abs(_v) > .05, 1.15 + .47 * abs(_v), 0)) * DT       # footsteps so far: about 3 a second at full speed
_step -= np.interp(RUN0, _t, _step)
assert _d.max() < _s[-1], (_d.max(), _s[-1])                                # never past the end of the way
STEPS = [float(np.interp(n, _step, _t)) for n in range(1, int(_step[-1]) + 1)]  # when a foot lands (for the sound)

# (time, degrees left of the way you run, degrees up). A look back is one quick turn; then the view holds still and the creature moves through it
GAZE = [(9.70, 0, -4), (9.98, 173, -1), (11.86, 173, -1), (12.13, 0, -3), (14.10, 0, -3), (14.37, -177, 11), (15.80, -177, 11), (16.08, 0, -4)]
# after the stop, degrees left of "down the hallway": over the right shoulder to the opening, then round the corner into the hallway
BACK = [(TURN, -90, -2), (19.72, -262, -1), (20.75, -262, -1), (21.65, -180, -2.5), (30, -180, -2.5)]


def you(t):
    """-> metres run, speed, position on the floor, direction you run in (degrees left of +y)"""
    d, v = float(np.interp(t, _t, _d)), float(np.interp(t, _t, _v))
    p, q = _cs(d), _cs(min(d + .55, _s[-1])) - _cs(max(d - .10, 0))
    return d, v, p, math.degrees(math.atan2(-q[0], q[1]))


def in_bed(t):
    """Where part 2 ended, seen from the pillow. The head never turns; when you scream it presses back into the pillow and shakes."""
    loc, yaw, pitch = film2.camera(FT(min(t, 2.0)))
    k = k_(t, SCREAM, SCREAM + .10) * (1 - k_(t, 2.95, 3.14))
    j = A(math.sin(t * 83), math.sin(t * 97 + 1), math.sin(t * 71 + 2))
    away = k_(t, LUNGE + .04, 3.72)
    return A(*loc) + A(-.022 * k_(t, SCREAM, SCREAM + .12), 0, -.006 * k) + .0022 * k * j + A(0, .10, -.03) * away, yaw - 90 + .35 * k * j[0] + 26 * away, pitch + .35 * k * j[1] - 7 * away, .8 + 5 * away


_up = CubicSpline((3.6, 4.05, 4.50, 4.95, 5.40, 5.80, 6.20, 6.60, 7.0), A((1.70, 1.28), (1.72, 1.29), (1.80, 1.31), (2.22, 1.36), (2.88, 1.39), (3.55, 1.40), (4.10, 1.55), (4.40, 1.99), (X, HY0 - .10)),
                  bc_type=((1, (0, 0)), (1, (0, 2.2))))
STAND = [(4.05, .36), (4.45, .50), (4.95, 1.18), (5.35, h.EYE - .03), (7, h.EYE - .03)]
TURN_UP = [(4.05, -58, -7, 24), (4.45, -62, -3, 16), (4.95, -60, 1, 3), (5.40, -50, 0, 0), (5.80, -37, -1, 0), (6.20, -17, -2, 0), (6.62, -2, -3, 0), (7, 0, -4, 0)]
FEET = [RUN0 - .35 * n for n in range(6, 0, -1)]                            # bare feet on the way to the door


def get_up(t):
    """You land on the floor beside the bed, scramble up and run for the door."""
    p, v = _up(t), float(np.linalg.norm(_up(t, 1)))
    ph, k = math.pi * (t - RUN0) / .35, min(1, v / 3.0) * k_(t, 4.7, 5.2)
    yaw, pitch, roll = keys(t, TURN_UP)
    jolt = math.exp(-max(0, t - 3.86) / .16) * math.sin(38 * (t - 3.86)) if t > 3.86 else 0
    r = math.radians(yaw)
    side = .030 * k * math.sin(ph)
    return (A(p[0] + side * math.cos(r), p[1] + side * math.sin(r), keys(t, STAND)[0] + .050 * k * (abs(math.sin(ph)) - .5) + .03 * jolt),
            yaw + .5 * k * math.sin(ph + .4), pitch + .9 * k * math.cos(2 * ph) + 3 * jolt, roll + 1.3 * k * math.sin(ph) + .4)


# ---- after the chase: (time, x, y, degrees left of +y, degrees up). The portrait, then up to her door, then both ways out in one picture
_e = _cs(min(_d[np.searchsorted(_t, 23)], _s[-1]))
VIEW = [(AFTER, *_e, -180, -2.5), (24.36, *_e, -180, -2.5), (24.92, _e[0], _e[1], 13.5, .5), (27.0, _e[0], _e[1], 13.5, .5), (27.45, _e[0] + .10, _e[1] + .02, -76, 4), (28.35, h.LX0 + .80, HY1 - 1.18, -87, 17), (40, h.LX0 + .80, HY1 - 1.18, -87, 17)]
WALK = (27.10, 28.40)
LAST = [float(q) for q in (27.42, 27.88, 28.30)]                            # three slow steps into the living room


def after(t):
    br = math.sin(2 * math.pi * .30 * t)
    if t >= 31.03:
        return A(h.LX0 + 1.90, HY1 - 1.78, h.EYE + .004 * br), -90.5 + .10 * math.sin(t * 1.1), 12 + .22 * br, .4
    x, y, yaw, pitch = keys(t, VIEW)
    k = k_(t, *WALK) * (1 - k_(t, WALK[1], WALK[1] + .3)) if t > WALK[0] else 0
    ph = math.pi * (t - LAST[0]) / .44
    return A(x, y, h.EYE + .004 * br - .022 * k * abs(math.cos(ph))), yaw + .10 * math.sin(t * 1.1), pitch + .22 * br, .4 + .5 * k * math.sin(ph)


def camera(t):
    """-> position, degrees left of "down the hallway", degrees up, tilt"""
    t = round(t, 6)
    if t < OUTBED:
        return in_bed(t)
    if t >= AFTER:
        return after(t)
    if t >= RUN0:
        return run(t)
    a, k = get_up(t), k_(t, 6.6, RUN0)
    b = run(t) if k > 0 else a
    return tuple(p * (1 - k) + q * k for p, q in zip(a, b))


def run(t):
    d, v, p, way = you(t)
    if t < RUN0:                                                            # the path begins here: before it, its direction would flip backwards
        way = you(RUN0)[3]
    ph, k = float(np.interp(t, _t, _step)) * math.pi, min(1, abs(v) / 3.6)
    if t < TURN:
        y, pitch = keys(t, GAZE)
        yaw = way + y
    else:
        yaw, pitch = keys(t, BACK)
        w = math.degrees(math.atan2(-(_cs(_s[-1]) - _cs(_s[-1] - .4))[0], (_cs(_s[-1]) - _cs(_s[-1] - .4))[1]))
        yaw += (w + 90) * (1 - k_(t, TURN, 19.6))
    back = abs(math.sin(math.radians((yaw - way) / 2)))                      # looking back: the eyes steady the picture
    r = math.radians(way)
    side = .030 * k * math.sin(ph)                                          # weight from foot to foot
    up = .050 * k * (abs(math.sin(ph)) - .5) + .004 * math.sin(2 * math.pi * .55 * t)
    loc = A(p[0] + side * math.cos(r), p[1] + side * math.sin(r), h.EYE - .05 * k + up)
    calm = 1 - .6 * back
    return loc, yaw + .5 * k * calm * math.sin(ph + .4), pitch + .9 * k * calm * math.cos(2 * ph) + .25 * math.sin(2 * math.pi * .5 * t), 1.3 * k * calm * math.sin(ph) + .4


def fade(t):
    for a, b, c, e in FADES:
        if a <= t <= e:
            return 1 - ease((t - a) / (b - a)) if t < b else (0.0 if t < c else ease((t - c) / (e - c)))
    return 1.0


LOOK = [(0, 1.08, .55), (SCREAM, 1.08, .55), (SCREAM + .12, 1.15, .50), (3.72, 1.15, .50), (3.84, 1.30, .46), (5.72, 1.30, .46), (5.86, 1.62, .40), (6.20, 1.50, .40), (7.0, 1.08, .42), (30.9, 1.08, .42), (31.05, 1.08, .40)]     # exposure (your eyes adjust as the light floods in), darker edges


def grade(t):
    return tuple(keys(t, LOOK))


def eyes_open(t):
    return .86 + .12 * k_(t, SCREAM, SCREAM + .08) if t < OUTBED else 1.0


# ---------------------------------------------------------------- the lights: they die as it passes under them, and come back when it is gone
OUT = [10.62, 11.24, 11.80, 12.30, 12.72, 13.55, 14.72, 15.22, 15.62, 16.50, 17.45]
ON = [23.95 - .17 * i for i in range(11)]                                   # from your end to the far end


def lamp(i, t):
    if t >= ON[i]:
        a = t - ON[i]
        return .85 if a < .034 else (.15 if a < .10 else 1.0)
    a = t - OUT[i]
    return 1.0 if a < 0 else (.25 if a < .034 else (.9 if a < .067 else (.12 if a < .10 else (.5 if a < .134 else 0.0))))


# ---------------------------------------------------------------- the creature
class Fast(chase.Chase):
    STRIDE, SWING = .80, .078


def _at(c, u):
    """Path position where it is u metres from the bedroom door."""
    return float(c.s[np.argmax(c.uv[:, 0] >= u + U0)])


def make(way, stops, times, seed):
    """Runs from stop to stop (metres from the bedroom door), one burst each."""
    narrow = lambda q: .56 if q > chase.W + chase.H else 1.0                # hands close together to fit through the door
    probe = Fast(way, 2.0, [(0, 1, .1)], seed)
    s = [_at(probe, u) for u in stops]
    c = Fast(way, s[0], [(a, b, q - p) for (a, b), p, q in zip(times, s, s[1:])], seed, width=narrow)
    c.stops = s
    return c


# 1. out of the black bedroom along the floor, up the left wall, stops and stares, comes on
FIRST = make([floor(-2.75, .80), floor(-1.9, .80), floor(-1.0, .80), floor(-.35, .80), floor(.35, .80), wall(1.10, .30), wall(1.85, 1.00), wall(2.75, 1.42), wall(4.4, 1.30), wall(5.8, 1.48), wall(7.4, 1.35), wall(9, 1.4), wall(10.5, 1.4)],
             (-.75, 3.55, 7.7), [(10.22, 10.92), (11.24, 11.98)], 8)
# 2. right behind you: along the left wall, over onto the ceiling, stops and stares, and lunges
u2 = [float(you(t)[2][1] - HY0) for t in (14.95, 15.95)]
SECOND = make([wall(u2[0] - 8.6, 1.40), wall(u2[0] - 7.0, 1.36), wall(u2[0] - 5.6, 1.45), wall(u2[0] - 4.4, 1.66), wall(u2[0] - 3.5, 2.18), ceil(u2[0] - 2.75, 1.10), ceil(u2[0] - 1.9, .80), ceil(u2[0] - .4, .84), ceil(u2[1] - .6, .78), ceil(u2[1] + 1.5, .8)],
              (u2[0] - 6.0, u2[0] - 2.25, u2[1] - 1.22), [(14.16, 14.92), (15.30, 15.95)], 3)
SHOTS = [(10.2, 12.10, FIRST), (14.1, 16.1, SECOND)]
FT = lambda t: t + 35.6                                                     # part 2's clock: it goes on exactly where that film ended


def startled(t, eye):
    """Its face is inches from yours. You scream: the head snaps back, one hand lets go of the wall. It stares, tilts its head, and comes at you."""
    p, on = film2.wall_pose(FT(min(t, 2.0)), eye)
    s = k_(t, SCREAM + .07, SCREAM + .20)
    if s <= 0:
        return p, on
    P, U = [A(*q) for q in p['spine']], p['ups']
    go = ease((t - LUNGE) / .20)
    kick = math.exp(-max(0, t - 2.20) / .10) * math.sin(34 * max(0, t - 2.20))      # it overshoots and settles
    d = (A(1.20, .28, 1.38) - P[0]) * (s + .10 * kick) * (1 - .9 * go)
    Q = list(P)
    for k in range(6, -1, -1):
        want = P[k] + d * ease(1 - k / 7)
        Q[k] = Q[k + 1] + unit(want - Q[k + 1]) * SEG
    shiver = .0035 * k_(t, 2.2, 2.3) * (1 - k_(t, 2.9, 3.1)) * A(math.sin(t * 91), math.sin(t * 103), math.sin(t * 77))      # your scream shakes it
    hp = A(*p['head_pos']) * (1 - s) + A(1.09, .46, 1.225) * s + A(.02, 0, .012) * kick + shiver
    hp = hp * (1 - go) + A(.67, .535, 1.05) * go
    hf = unit(np.asarray(eye, float) - hp)
    hu = ortho(A(*p['head_up']) * (1 - s) + A(.30, -.62, -.80) * s, hf)
    hu = rot(hu, hf, math.radians(-34 * k_(t, 3.06, 3.44) + 60 * go))        # in the silence it slowly tilts its head
    hands = [dict(q) for q in p['hands']]
    a, b = hands[FREE], dict(at=A(1.10, .645, .955), fwd=A(-.12, .16, 1), nrm=unit(A(1, .10, .1)), curl=(-6, -20, -26), spread=1.5)
    if go > 0:
        b = film2.swing(b, dict(at=A(.80, .74, 1.02), fwd=A(-1, -.1, .12), nrm=unit(A(.1, -.3, -1)), curl=(8, -30, -40), spread=1.5), min(1, go), .02)
    hands[FREE] = film2.swing(a, b, s, .16) if s < 1 else b
    on = list(on)
    on[FREE] = False
    return dict(p, spine=Q, ups=U, head_pos=hp, head_fwd=hf, head_up=hu, hands=hands), on


FREE = 0                                                                    # the hand that lets go


def thing(t, eye):
    """(pose, which hands are planted, the crawl) or None when you can't see it."""
    if t < OUTBED:
        return *startled(t, eye), None
    for a, b, c in SHOTS:
        if a - 1e-6 <= t < b:
            return c.pose(t, eye), list(c.planted), c
    return None


def rim(t):
    """The one weak light that only touches the creature: position, target, energy, size. It goes along with it."""
    if t < OUTBED:
        k = k_(t, SCREAM + .05, SCREAM + .22) * (1 - .7 * ease((t - LUNGE) / .2))
        return tuple(np.array(p, float) * (1 - k) + np.array(q, float) * k for p, q in zip(bed.RIM['face'], ((.42, .02, 1.30), (1.12, .46, 1.22), 3.0, .10)))
    c = FIRST if t < 13 else SECOND
    S = c.S(t)
    p, q = chase.world(c.at(c.c, S)), chase.world(c.at(c.c, S - .5))
    top = c.at(c.uv, S - .2)[1]
    k = ease((chase.W + .35 - top) / .7)                                    # 0 on the wall, 1 on the ceiling
    out = ease((p[1] - HY0 + .15) / 1.3)                                    # nothing of it shows while it is still in the dark room
    return A(h.HX1 - .13, p[1] + 1.55, 2.40 * (1 - k) + 1.20 * k), (p + q) / 2, (15.0 * (1 - k) + 9.0 * k) * out, .10


# ---------------------------------------------------------------- paintings its hands hit fly off the wall
def _hits():
    out = {}
    for start, _, c in SHOTS:
        for o in PICS:
            y, z, w, hh = PICS[o]
            t = [t1 if t1 > 0 else start - .25 for st in c.steps for _, t1, q in st if q[2][1] < -.9 and abs(q[0][0] + q[1][0] * .10 - U0 - y) < w / 2 + .10 and abs(q[0][2] + q[1][2] * .10 - z) < hh / 2 + .10]
            if t:
                out[o] = min(t + [out.get(o, 99)])
    return out


PICS = {'PicL%.1f' % d: (d, 1.55, *((.97, .71) if k in ('sea', 'hills', 'birches', 'pears') else (.69, .85))) for d, k in h.PICTURES_L}
HIT = _hits()


def picture(name, t):
    """Location and rotation (degrees) of a painting: thrown off, tumbles, lands face up, slides a little."""
    y, z, w, hh = PICS[name]
    rnd = np.random.default_rng(int(y * 10))
    home = A(h.HX0, HY0 + y, z)
    a = t - HIT.get(name, 99)
    if a <= 0:
        return home, (0, 0, 0)
    vx, vy, vz, sp = rnd.uniform(1.0, 1.35), rnd.uniform(.3, .9), rnd.uniform(.5, 1.0), rnd.uniform(-14, 14)
    fall = (vz + math.sqrt(vz * vz + 2 * 9.8 * (z - .30))) / 9.8
    e = min(a, fall)
    p = home + A(vx * e + .02, vy * e, vz * e - 4.9 * e * e)
    r = A(sp * 2.2 * e, -58 * e / fall, sp * 1.4 * e)                        # the top tips out into the room, the picture stays in sight
    if a > fall:
        b = a - fall
        f, hop = ease(b / .20), .05 * abs(math.sin(math.pi * min(1, b / .30))) * (b < .30)
        p = p + A(.16 * ease(b / .5), .10 * ease(b / .5), 0)
        p[2] = .30 * (1 - f) + .02 * f + hop
        r = r * (1 - f) + A(0, -90, r[2] * 1.5) * f
    p[0] = min(p[0], h.HX1 - .40)
    return p, r


# ---------------------------------------------------------------- the door, the vent cover you kick aside, mom's door and the fingers
SLAM = 5.72                                                                 # you throw the bedroom door open
KICK = 5.62


def leaf(t):
    """Degrees the bedroom door is open: flung open, hits the wall, comes back a little."""
    a = t - SLAM
    return 0.0 if a <= 0 else (112 * (a / .24) ** .8 if a < .24 else 100 + 12 * math.exp(-(a - .24) / .12) * math.cos(16 * (a - .24)))


def cover(t):
    """The vent cover from part 1 still lies in front of the door. Your foot sends it across the floor."""
    k = 1 - (1 - min(1, max(0, (t - KICK) / .75))) ** 2.6
    return A(*room2.COVER_AT) + A(-1.02, -.30, 0) * k, (90, 0, 24 + 150 * k)


AJAR, WIDE = 16.0, 27.0                                                     # mom's door
CREEP = (38.20, 38.48, .36)                                                 # the two hands come round the edge: start times, how long
MOVES_DOOR = (38.72, 39.40)


def mom_deg(t):
    return AJAR + (WIDE - AJAR) * k_(t, *MOVES_DOOR)


def fingers(t):
    """Two hands from the dark: the fingers come round the edge of her door first, then lie down on it."""
    out, deg = [], mom_deg(t)
    for (z, tilt), t0 in zip(((1.30, .10), (1.66, .34)), CREEP):
        k = k_(t, t0, t0 + CREEP[2])
        e, a = h.mom_edge(deg, z), math.radians(deg)
        along, n = A(-math.sin(a), math.cos(a), 0), A(-math.cos(a), -math.sin(a), 0)
        g = ease((k - .35) / .65)                                           # 0 = still pointing out of the gap, 1 = flat on the door
        q = dict(at=(e + n * .018 - along * .030) * g + (e - along * .062 - n * (.17 - .13 * min(1, k / .5))) * (1 - g), fwd=unit(along * g + n * (1.02 - g)) + A(0, 0, tilt), nrm=unit(n * g - along * (1.02 - g)), side=1,
                 curl=np.array([(8, -14, -30)] * 5, float) * g + np.array([(2, -6, -10)] * 5, float) * (1 - g), spread=1.7, elbow=e - n * .42 - along * .12 - A(0, 0, .22), scale=1.6)
        out.append(closehand.build(q))
    return out


def mom_light(t):
    """The little lamp over her door flickers: that is where you look."""
    a = t - 37.84
    return 1.0 if a < 0 or a > .42 else (.12 if (a * 30) % 5 < 2.4 else .8)


# ---------------------------------------------------------------- checks
def check(what):
    print('steps %d, %.1f a second at the fastest | metres run at 10/12/14/16/17/19/21.6 s:' % (len(STEPS), 1 / np.diff(STEPS).min()), [round(you(t)[0], 1) for t in (10, 12, 14, 16, 17, 19, 21.6)])
    print('paintings hit:', {k: round(v, 2) for k, v in HIT.items()})
    for a, b, c in ([(0, LUNGE + .2, None)] if what == 'scream' else SHOTS):
        prev, slide, reach, walls, clips, gap, far, moved, still_ = None, 0, (0, 0), {}, {}, [], 0, 0, 0
        for f in range(round(a * FPS), round(b * FPS)):
            t = f / FPS
            eye = camera(t)[0]
            p, planted, _ = thing(t, eye)
            m, rep = creature.build(p)
            v = np.asarray(m.v)
            hands = [v[q:q + 104] for q in m.hand_at]
            sp = np.asarray(p['spine'])
            if prev:
                for i in range(6):
                    if planted[i] and prev[1][i]:
                        slide = max(slide, float(np.abs(hands[i] - prev[0][i]).max()))
                step = float(np.linalg.norm(sp - prev[2], axis=1).max())
                far = max(far, step)
                frozen = c and any(e + .001 < t - 1 / FPS and t < s for e, s in zip([q[1] for q in c.bursts], [q[0] for q in c.bursts][1:]))
                if frozen:
                    moved, still_ = max(moved, step), still_ + 1
            prev = (hands, planted, sp)
            reach = max(reach, (round(float(max(rep)), 2), round(t, 2)))
            n, d = chase.in_walls(m) if c else creature.wall_report(m, room)
            if n:
                walls[round(t, 2)] = (n, round(d, 3))
            for q in creature.clip_report(m):
                clips.setdefault(q[:2], []).append((round(t, 2), q[2]))
            gap.append((round(float(np.linalg.norm(v - eye, axis=1).min()), 2), round(float(np.linalg.norm(p['head_pos'] - eye)), 2), round(t, 2)))
        print('%.1f-%.1f s | planted hands move %.6f m | frozen %d frames, body moves %.6f m | max reach %s | fastest %.1f m/s' % (a, b, slide, still_, moved, reach, far * FPS))
        print('   nearest point to your eye %s | head distance every 6th frame %s' % (min(gap), [(g[2], g[1]) for g in gap[::6]]))
        print('   in walls {time: (points, metres)}:', walls)
        print('   self-clipping:', {k: '%d fr from %.2f s, max %.3f' % (len(q), q[0][0], max(e for _, e in q)) for k, q in clips.items()})


# ---------------------------------------------------------------- render
def house_and_bedroom():
    """The bedroom of parts 1 and 2 with a real doorway, and the hallway behind it, in one scene."""
    room.DOORWAY = True
    room2.build_scene()
    night, old = bpy.context.scene.world, set(bpy.data.objects)
    M = h.materials()
    h.build_hall(M)
    bpy.data.objects.remove(bpy.data.objects['Dark'])
    h.lights()
    bpy.context.scene.world = night
    only = bpy.data.collections.new('HallOnly')
    for o in [o for o in bpy.data.objects if o not in old]:
        if o.type == 'MESH':
            only.objects.link(o)
        elif o.name.startswith(('Bar', 'Under', 'Mom')):
            bpy.data.objects.remove(o)
    for q in only.collection_objects:
        q.light_linking.link_state = 'INCLUDE'
    for i in range(len(h.PANELS)):                                          # light off the hall floor has no shadows: it must not come through the wall
        bpy.data.objects['Bounce%d' % i].light_linking.receiver_collection = only
    bpy.data.lights['Hall'].color = (.93, .97, 1.0)                         # the strip of light under the door is the white hall light
    cam = h.camera()
    g = ps1.snap_group(cam, h.VFOV)
    for o in bpy.data.objects:
        if 'PS1' in o.modifiers:
            o.modifiers.remove(o.modifiers['PS1'])
    ps1.add_snap(g)
    return cam


def act(t):
    """Which set a frame is filmed in."""
    return 'bed' if t < OUTBED else ('out' if t < RUN0 - 1e-6 else 'house')


def render(raw, samples, height, frames):
    for name in ('bed', 'out', 'house'):
        part = [f for f in frames if act(f / FPS) == name]
        if part:
            globals()['film_' + name](raw, samples, height, part)


def shoot(s, raw, f):
    s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)


def setup(samples, height):
    s = ps1.setup_render(samples, height * 9 // 16, height)
    s.render.use_persistent_data = True
    return s


def shine(t):
    o = bpy.data.objects['Rim']
    at, to, o.data.energy, o.data.size = rim(t)
    o.location, o.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()


def film_bed(raw, samples, height, frames):
    room.DOORWAY = False
    cam = room2.build_scene()
    s = setup(samples, height)
    body, _, _ = creature.make_object(startled(0, A(*room.CAM))[0])
    bed.shade_it(body, 'face')
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    for f in frames:
        t = f / FPS
        h.aim(cam, *camera(t))
        creature.update_object(body, startled(t, camera(t)[0])[0])
        shine(t)
        shoot(s, raw, f)


def film_out(raw, samples, height, frames):
    cam = house_and_bedroom()
    s = setup(samples, height)
    for f in frames:
        t = f / FPS
        h.aim(cam, *camera(t))
        bpy.data.objects['DoorLeaf'].rotation_euler = (0, 0, -math.radians(leaf(t)))
        bpy.data.objects['Hall'].hide_render = t > SLAM
        at, deg = cover(t)
        bpy.data.objects['VentCover'].location, bpy.data.objects['VentCover'].rotation_euler = at, [math.radians(q) for q in deg]
        for i in range(len(h.PANELS)):
            h.hall_light(i, float(t > SLAM))
        shoot(s, raw, f)


def film_house(raw, samples, height, frames):
    cam = h.build_scene()
    s = setup(samples, height)
    body, _, _ = creature.make_object(FIRST.pose(11, A(X, HY0 + 9, 1.5)))
    still.RIM['film'] = rim(11)
    still.link(body, 'film', ('Hall', 'Bounce'))
    pale = ps1.material('pale', ps1.image('pale', creature.T.skin()), (1, .99, .97))
    nails = [film2.hand_object(b, 'Fingers%d' % i, pale) for i, b in enumerate(fingers(39))]
    only = bpy.data.collections.new('OnlyFingers')
    for o in nails:
        only.objects.link(o)
    for q in only.collection_objects:
        q.light_linking.link_state = 'INCLUDE'
    h.area('FingerLight', (h.LX1 - 1.3, h.MOM[0] - .5, h.GZ + 2.1), h.mom_edge(20, 1.45), 14, .25).light_linking.receiver_collection = only
    light = bpy.data.objects['Rim']
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    now = [None] * len(h.PANELS)
    for f in frames:
        t = f / FPS
        loc, yaw, pitch, roll = camera(t)
        h.aim(cam, loc, yaw, pitch, roll)
        for i in range(len(now)):
            if lamp(i, t) != now[i]:
                now[i] = lamp(i, t)
                h.hall_light(i, now[i])
        r = thing(t, loc)
        body.hide_render = light.hide_render = r is None
        if r:
            creature.update_object(body, r[0])
            shine(t)
        for n in HIT:
            o = bpy.data.objects[n]
            p, q = picture(n, t)
            o.location, o.rotation_euler = p, [math.radians(k) for k in q]
        h.mom_door(mom_deg(t))
        bpy.data.lights['MomLight'].energy = 9 * mom_light(t)
        for o, b, t0 in zip(nails, fingers(t), CREEP):
            o.hide_render = t < t0
            o.data.vertices.foreach_set('co', np.asarray(b.v, np.float32).ravel())
            o.data.update()
        shoot(s, raw, f)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        for w in sys.argv[2:] or ('scream', 'chase'):
            check(w)
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

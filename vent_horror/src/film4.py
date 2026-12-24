"""Part 4 as one timeline (seconds): you, mom, the lights, and everything the creature does. Later steps read their timing here.

  check [vent|chase]                          every creature frame: sliding hands, reach, clipping, what it cuts through
  render RAWDIR SAMPLES HEIGHT FRAME ...      raw frames (HEIGHT 640 = full style size, 480 = quick preview)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline, PchipInterpolator
import closehand, creature, house as h, house4 as h4, mother, ps1
import p4_step2 as still
from climb import Climb
from crawl import FORE, WIDTH, ease
from creature import PAIRS, TORSO, unit
from film2 import keys, k_
from p4_step2 import DN, GRIP, OUT, UP, A, R

FPS, LEN = 30, 42.0
OUTOF, WAKE, SEES, SHOUT, GO = 15.30, 21.30, 22.05, 23.00, 23.40            # first fingers | mom's eyes open | she sees it | "RUN!" | you run
BACK, ON = 28.20, 30.05                                                     # you look back up | you run on
UPSTAIRS, PUSH, KNEELS, PORCH, WHO, PUSHES, CUT = 2.04, 6.32, 13.25, 32.18, 37.02, 39.10, 41.75      # foot of the stairs | you push her door open | at her bed | outside | mom turns to you | the porch vent | cut to black
SLAM = 32.16                                                                # the front door, in the black of the fade
SILENT = [(7.62, 9.02), (20.60, 23.00), (39.02, LEN)]
# quick fades through black at the scene changes: (starts to fade, black, still black, picture is back)
FADES = [(1.84, 1.97, 2.03, 2.27), (31.98, 32.12, 32.22, 32.48)]
# (voice/NAME.wav, when, how loud in dB, where): ear = the whisper as always, close and dry | you | mom | vent = the whisper, and this time you hear from where
SAY = [('p4_chose', .02, -3.0, 'ear'), ('p4_went', 9.72, -3.0, 'ear'), ('p4_mom', 13.30, -4.0, 'you'), ('p4_run', 22.98, -1.5, 'mom'), ('p4_out', 34.98, -3.5, 'vent'), ('p4_who', 37.95, -3.0, 'mom')]
# (from, to, lines, centre height, size of one letter pixel at 1080 wide, who). whisper = the voice of all four parts; you and mom look different, so that the ending works without sound
TEXTS = [(0, 1.97, 'You chose to|wake up mom.', .125, 11, 'whisper'), (9.70, 11.95, "That's where|it went.", .170, 11, 'whisper'), (13.33, 14.72, 'Mom.|Wake up.', .230, 10, 'you'), (SHOUT, 23.72, 'RUN!', .300, 25, 'shout'),
         (34.95, 36.75, 'You made|it out.', .400, 13, 'whisper'), (37.95, 38.98, 'Who said|that?', .400, 10, 'mom')]
GX, GZ, HY1 = h.GX, h.GZ, h.HY1

# ---------------------------------------------------------------- out of her vent
VY = (h4.VENT[0] + h4.VENT[1]) / 2
WALL_X, SILL, TOP = h4.LEN, h4.VENT[2], 1.12                                # the wall behind her bed, lower edge of the vent, top of the headboard
lip = lambda y, **k: dict(at=R(WALL_X + .062, y, SILL), fwd=(-1, 0, 0), nrm=UP, curl=GRIP + (0, 8, 6), spread=1.45, pole=(0, 0, -1), mix=1.0, **k)
deep = lambda y: dict(at=R(WALL_X + .55, y, SILL), fwd=(-1, 0, 0), nrm=UP, curl=(4, -6, -12), spread=.8, pole=(0, 0, -1), mix=1.0)
wall = lambda y, z, fy, fz=-1: dict(at=R(WALL_X, y, z), fwd=(0, fy, fz), nrm=OUT)
board = lambda y, fy: dict(at=R(3.968, y, TOP), fwd=(-1, fy, 0), nrm=UP, curl=GRIP, spread=1.35)
ceiling = lambda x, y: dict(at=R(x, y, h4.HIGH), fwd=(-.8, .5, 0), nrm=DN)


def tucked(i):
    """An arm still in the duct is dragged along, stretched out behind its shoulder."""
    side = -1 if i % 2 == 0 else 1

    def at(t):
        s = vent.S(t) - PAIRS[i // 2] * TORSO + .74
        c = vent.at(vent.c, vent.S(t) - PAIRS[i // 2] * TORSO)
        return dict(at=A(c[0] + .74, h4.R(0, VY + side * .17)[1], h4.R(0, 0, SILL)[2]), fwd=(1, 0, 0), nrm=UP, pole=(-1, 0, 0), mix=1.0)
    return at


free = lambda y, z, x=3.78: R(x, y, z)                                      # a point in front of the vent that a hand passes on its way out
VENT_STEPS = [
    [(-9, -8, deep(-1.00), None), (15.35, 16.00, lip(-1.02), None), (16.86, 17.02, wall(-1.32, 1.66, -.35), free(-1.10, 1.98)), (18.02, 18.14, wall(-1.30, 1.42, -.35), None), (19.38, 19.52, board(-1.12, -.15), None)],
    [(-9, -8, deep(-.70), None), (16.08, 16.52, lip(-.69), None), (17.00, 17.15, dict(wall(-.665, 1.55, .12), pole=(-.8, .75, -.35), mix=.95), free(-.70, 1.94)), (18.29, 18.42, board(-.50, .10), None), (20.32, 20.46, board(-.36, .15), None)],
    [(-9, -8, tucked(2), None), (18.16, 18.36, dict(wall(-1.42, 2.18, -1, .2), pole=(-1, 0, .2), mix=.6), free(-1.05, 2.16)), (20.38, 20.52, wall(-1.38, 1.88, -1, -.3), None)],
    [(-9, -8, tucked(3), None), (18.24, 18.44, ceiling(3.52, -.42), free(-.72, 2.22))],
    [(-9, -8, tucked(4), None)], [(-9, -8, tucked(5), None)]]
VENT_WAY = [R(6.6, VY, 2.15), R(5.4, VY, 2.15), R(4.6, VY, 2.15), R(4.06, VY, 2.17), R(3.80, -.84, 2.03), R(3.70, -.81, 1.74), R(3.70, -.77, 1.42), R(3.70, -.75, 1.10)]
VENT_UPS = [UP, UP, UP, UP, unit(UP * .8 + OUT), OUT, OUT, OUT]
vent = Climb(VENT_WAY, VENT_UPS, R(WALL_X, VY, 2.17), -.74, [(16.75, 17.15, .80), (17.95, 18.45, .62), (19.35, 19.60, .11), (20.30, 20.55, .11)], VENT_STEPS, sway_from=.02,
             roll=lambda s: 1 - ease((s - .12) / .50))
MOM_EYES = R(h4.HEAD[0] - .02, h4.HEAD[1] + .09, h4.HEAD[2] + .02)


def vent_gaze(t, eye):
    """Only the head moves while it is frozen: it finds you, and then it looks down at her."""
    you_ = k_(t, 17.22, 17.52) * (1 - k_(t, 17.95, 18.10)) + k_(t, 18.52, 18.80)
    return [(eye, min(1, you_), (.10, .16, -1)), (MOM_EYES, k_(t, 20.45, 20.95), (-.55, .10, -.80))]        # upside down to you, as in the stills


# ---------------------------------------------------------------- over the railing
Y0 = HY1 - .50
P = lambda dx, dy, dz: A(GX + dx, Y0 + dy, GZ + dz)
RAIL_WAY = [R(1.15, -2.05, .19), R(1.32, -1.60, .19), R(1.10, -1.10, .19), R(.55, -.74, .19), R(.06, -.65, .19), P(1.45, -.145, .20), P(1.22, -.17, .27), P(.90, -.18, .52), P(.60, -.15, .88), P(.30, -.08, 1.15), P(-.02, 0, 1.24), P(-.24, .05, 1.02), P(-.31, .10, .68), P(-.32, .15, .38), P(-.34, .22, 0), P(-.40, .30, -.45)]
RAIL_UPS = [UP, UP, UP, UP, UP, UP, unit(UP + OUT * .1), unit(UP + OUT * .3), unit(UP + OUT * .4), unit(UP + OUT * .5), unit(UP + OUT * .7), unit(UP * .3 + OUT), OUT, OUT, OUT, OUT]


def rail_hold(c, pair, side, m, dw, j):
    p, tg = c.at(c.c, m), unit(c.at(c.tan, m))
    if m < -1.0:                                                            # the floor of her room and of the gallery; close together in the doorway
        x = p[0] - h.LX1
        door = float(np.clip(min((x + .42) / .25, (1.05 - x) / .30), 0, 1))
        w = (WIDTH[pair] + dw) * (1 - door) + (.235 + .3 * dw) * door
        rt = unit(A(tg[1], -tg[0], 0)) * side
        q = p + rt * w
        return dict(at=A(q[0], q[1], GZ + .003), fwd=unit(A(tg[0], tg[1], 0)) * .8 + rt * (.50 + .2 * j) * (1 - .8 * door), nrm=UP, pole=(0, 0, 1), mix=.9 * door)
    if m < .40 or pair > 0:                                                 # the top of the railing, fingers folded over it
        return dict(at=A(GX + .066, p[1] + side * (.42 + .16 * pair + dw), GZ + 1.02), fwd=(-1, side * .2, 0), nrm=UP, curl=GRIP, spread=1.4)
    return dict(at=A(GX, p[1] + side * (.46 + dw), GZ - .02), fwd=(0, side * .4, -1), nrm=OUT)


class Fast(Climb):
    STRIDE, SWING = .66, .085


rail = Fast(RAIL_WAY, RAIL_UPS, P(-.02, 0, 1.24), -2.50, [(28.40, 28.86, 2.00), (29.26, 29.60, 1.45), (30.02, 30.34, .30)], hold=rail_hold, seed=8, crane=lambda s: 1.4 - 1.5 * ease((s + .3) / .6))


def rail_gaze(t, eye):
    return [(eye, k_(t, 28.86, 28.97) * (1 - k_(t, 29.26, 29.36)), (.2, .1, 1)), (eye, k_(t, 29.60, 29.78), (.35, .25, -1))]


# ---------------------------------------------------------------- you
KNEEL = R(3.22, .56, .99)
_way = A(*[q[:2] for q in (KNEEL, R(2.75, .50), R(2.10, .16), R(1.45, -.34), R(.85, -.60), R(.05, -.63))], (GX + 1.05, HY1 - .85), (GX + .80, HY1 - 1.55), (GX + .74, h.SY1 + .05), (GX + .40, h.SY1 - .46), (GX - .22, h.SY1 - .56),
         (h.SX0 + .50, h.SY1 - .10), (h.SX0 + .49, h.SY1 + 1.0), (h.SX0 + .49, h.SY1 + 2.2), (h.SX0 + .48, h.SY0 - .05), (h.SX0 + .32, h.SY0 + .52), (h.SX0 - .12, h.SY0 + .88), (h.SX0 - .46, h.SY0 + .70), (h.SX0 - .50, h.SY0 - .2),
         (h.SX0 - .42, HY1 - 1.2), (h.SX0 - .36, HY1 - 2.5), (h.SX0 + .1, HY1 - 3.15), (h.SX0 + 1.0, HY1 - 3.28), (h.LX1 - .5, HY1 - 3.28), (h4.OX + .6, HY1 - 3.28), (h4.OX + 2.2, HY1 - 3.24), (h4.OX + 4.5, HY1 - 3.2))
SPEED = [(23.42, 0), (23.95, 2.7), (24.8, 3.0), (25.6, 2.6), (26.2, 2.7), (27.4, 3.1), (27.85, 2.6), (28.25, .16), (30.00, .10), (30.38, 3.6), (30.9, 4.9), (31.6, 4.6), (32.2, 3.6)]
DT = 1 / 240


class Walk:
    """A way over the floor. dist(times) -> metres walked so far and speed; STEPS = when a foot lands (for the sound)."""
    def __init__(self, way, t0, t1, dist):
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        self.cs = CubicSpline(self.s, way)
        self.t = np.arange(t0, t1, DT)
        self.d, self.v = dist(self)
        self.step = np.cumsum(np.where(self.v > .05, 1.15 + .47 * self.v, 0)) * DT
        self.STEPS = [float(np.interp(n, self.step, self.t)) for n in range(1, int(self.step[-1]) + 1)]
        assert self.d.max() < self.s[-1] + 1e-6, (self.d.max(), self.s[-1])                 # never past the end of the way

    def at(self, t):
        """-> position, speed, direction (degrees left of +y), phase of the steps, how much the body sways"""
        d, v = float(np.interp(t, self.t, self.d)), float(np.interp(t, self.t, self.v))
        q = self.cs(min(d + .50, self.s[-1])) - self.cs(max(d - .10, 0))
        return self.cs(d), v, math.degrees(math.atan2(-q[0], q[1])), float(np.interp(t, self.t, self.step)) * math.pi, min(1, v / 3.0)


def by_speed(table, t0):
    def dist(w):
        v = np.array([keys(max(t, t0), table)[0] for t in w.t])
        return np.cumsum(v) * DT, v
    return dist


def by_marks(marks):
    """marks: (time, number of the point on the way, 2.5 = half way between 2 and 3): soft between them, and standing still where two are the same."""
    def dist(w):
        f = PchipInterpolator([m[0] for m in marks], np.interp([m[1] for m in marks], range(len(w.s)), w.s))
        c = np.clip(w.t, marks[0][0], marks[-1][0])
        return f(c), f(c, 1)
    return dist


RUN = Walk(_way, 23, 33, by_speed(SPEED, 23.42))
# up the stairs, along the gallery, through her door, and later on to her bed
IN = R(.55, -.60)                                                           # here you stop: mom is asleep, and nobody else is there
_up = A((h.SX0 + .49, h.SY0 + .22), (h.SX0 + .49, h.SY0 - .8), (h.SX0 + .49, h.SY1 + 1.1), (h.SX0 + .50, h.SY1 - .06), (GX - .20, h.SY1 - .54), (GX + .42, h.SY1 - .44), (GX + .76, h.SY1 + .10), (GX + .84, HY1 - 1.50), (GX + .92, HY1 - .98), (h.LX1 - .30, HY1 - .66), IN[:2],
        R(1.15, -.32)[:2], R(1.75, .10)[:2], R(2.55, .50)[:2], KNEEL[:2])
UP_ = Walk(_up, 2, 15, by_marks([(2.30, 0), (2.75, .45), (4.70, 3), (5.35, 5.2), (6.15, 8.0), (6.42, 8.55), (6.72, 8.75), (7.55, 10), (10.25, 10), (11.75, 12), (11.95, 12), (13.25, 14)]))
# where you look on the way: (time, degrees left of "down the hallway", degrees up)
LOOK_UP = [(2.0, 190, 23), (2.65, 190, 21), (3.15, 222, 20), (3.60, 264, 15), (4.10, 290, 5), (4.60, 309, 0), (5.10, 322, -2), (5.50, 327, -3), (5.90, 318, -4), (6.30, 280, -4), (6.72, 268, -5), (9.06, 266, -6), (9.42, 265.5, 11), (10.3, 265.5, 11), (11.75, 247, 16), (12.0, 247, 16), (12.75, 215, -4), (13.20, 198, -8), (14.74, 198, -8), (15.12, 207.5, 23)]
# (time, degrees left of "down the hallway", degrees up). Kneeling by her bed the head stays still; it only follows once, down to her face
BED = [(15.12, 207.5, 23), (17.98, 207.5, 23), (18.30, 204, 14), (20.95, 204, 14), (21.35, 201, 11), (23.18, 201, 11), (23.42, 197, 4), (23.80, 112, -6), (24.05, 103, -5)]
# while you run: (time, how much you look somewhere else than where you go, where to, degrees up)
LOOKS = [(23.4, 0, 0, -5), (25.35, 0, 0, -6), (25.95, 0, 0, -20), (26.55, 0, 100, -18), (27.05, .72, 100, -9), (27.45, .85, 118, -4), (27.70, .90, 160, 2), (28.24, 1, 217, 34), (30.04, 1, 217, 34), (30.36, .8, 217, 4), (30.70, .95, 231, -2), (31.05, .9, 246, -3), (31.42, 0, 266, -3), (33, 0, 266, -3)]          # ... and at the front door


def ground(x, y, low):
    """Floor under your feet: her room and the gallery, the stairs, the living room (low = you are down there)."""
    if low or x < h.SX0 - .05:
        return 0.0
    if x > GX - .02 or y < h.SY1:
        return GZ
    return GZ * float(np.clip((h.SY0 - y) / (h.SY0 - h.SY1), 0, 1))


def upstairs(t):
    """Foot of the stairs -> her room -> down on your knees beside her."""
    p, v, way, ph, k = UP_.at(t)
    br = math.sin(2 * math.pi * .30 * t)
    yaw, pitch = keys(t, LOOK_UP)
    r, e = math.radians(way), k_(t, 12.35, KNEELS)
    z = (ground(*p, False) + h.EYE - .05 * k + .055 * k * (abs(math.sin(ph)) - .5)) * (1 - e) + KNEEL[2] * e
    side = .026 * k * math.sin(ph)
    return A(p[0] + side * math.cos(r), p[1] + side * math.sin(r), z + .004 * br), yaw + .5 * k * math.sin(ph + .4), pitch + .9 * k * math.cos(2 * ph) + .18 * br, 1.2 * k * math.sin(ph) + .5, way


def outside(t):
    """The porch. You have turned round to the closed door; mom stands beside you."""
    br = math.sin(2 * math.pi * (.62 * (t - PORCH) if t < 35 else .62 * (35 - PORCH) + .30 * (t - 35)))
    k = 1 - .75 * k_(t, 33.2, 35.4)                                         # out of breath at first
    j = .35 * k_(t, 41.02, 41.1)                                            # you see them
    return (A(h4.OX + 3.02, C + .05, 1.52 + (.004 + .012 * k) * br), 91 + .25 * math.sin(t * .9) + j * math.sin(t * 70), 12 + (.2 + .5 * k) * br + 3.0 * k_(t, 39.45, 40.05) + j * math.sin(t * 61), .4, 90)


C = (h.FRONT[0] + h.FRONT[1]) / 2
HOOK = (A(GX + .45, HY1 - 1.75, GZ + 1.50), -45, 5)                         # the opening: close to her door


def camera(t):
    """-> position, degrees left of "down the hallway", degrees up, tilt"""
    return view(t)[:4]


def view(t):
    """camera(t), and the way your body points while the head may look somewhere else."""
    t = round(t, 6)
    if t < UPSTAIRS:
        br = math.sin(2 * math.pi * .30 * t)
        return HOOK[0] + A(0, 0, .004 * br), HOOK[1] + .15 * math.sin(t * 1.3), HOOK[2] + .2 * br, .4, HOOK[1]
    if t < 15.12:
        return upstairs(t)
    if t >= PORCH:
        return outside(t)
    br = math.sin(2 * math.pi * .28 * t) * (1 - .8 * k_(t, 20.6, 21.0)) * k_(t, 15.12, 15.4)     # you hold your breath when it looks at her
    if t < GO:
        yaw, pitch = keys(t, BED)
        j = .25 * k_(t, SHOUT, SHOUT + .06) * (1 - k_(t, SHOUT + .1, SHOUT + .4))
        return KNEEL + A(0, 0, .004 * br + .02 * k_(t, SHOUT + .1, GO)), yaw + j * math.sin(t * 80), pitch + .18 * br + j * math.sin(t * 67), .5, yaw
    p, v, way, ph, k = RUN.at(t)
    w, to, pitch = keys(t, LOOKS)
    body = turn_of(t, way)
    yaw = body + (to - body) * w
    r = math.radians(way)
    side, up = .030 * k * math.sin(ph), .050 * k * (abs(math.sin(ph)) - .5)
    z = ground(*p, t > 27.9) + h.EYE - .05 * k + up
    e = k_(t, GO, GO + .65)
    z = (R(0, 0, .99)[2] + .02) * (1 - e) + z * e                           # up from your knees
    if t < 24.05:                                                           # away from the bed: the head goes first
        a, b = keys(t, BED)
        c = k_(t, 23.75, 24.05)
        yaw, pitch = a * (1 - c) + yaw * c, b * (1 - c) + pitch * c
        body = yaw
    calm = 1 - .6 * w
    return A(p[0] + side * math.cos(r), p[1] + side * math.sin(r), z), yaw + .5 * k * calm * math.sin(ph + .4), pitch + .9 * k * calm * math.cos(2 * ph), 1.3 * k * calm * math.sin(ph) + .4, body


def turn_of(t, way):
    """Direction without jumps of 360 degrees."""
    return way % 360 if t < 25.0 or t > 27.9 else (way + 180) % 360 - 180


def grade(t):
    return tuple(keys(t, [(0, 1.08, .40), (6.35, 1.08, .40), (7.0, 1.30, .42), (24.2, 1.30, .42), (24.7, 1.12, .42), (28.0, 1.10, .42), (28.3, 1.18, .45), (31.5, 1.18, .45), (31.8, 1.25, .45), (42, 1.25, .45)]))


def fade(t):
    if t >= CUT:
        return 0.0
    for a, b, c, e in FADES:
        if a <= t <= e:
            return 1 - ease((t - a) / (b - a)) if t < b else (0.0 if t < c else ease((t - c) / (e - c)))
    return 1.0


# ---------------------------------------------------------------- mom, the vent cover, the lights
def mom_face(t):
    for t0, n in ((SHOUT, 'fear'), (SEES + .10, 'sees'), (SEES, 'glance'), (WAKE + .16, 'awake'), (WAKE, 'half')):
        if t >= t0:
            return n
    return 'sleep'


def cover_deg(t):
    """It hangs by one screw and swings whenever the thing pushes past it."""
    a = 1.2 * math.sin(t * 2.4)
    if t < 14.9:                                                            # something pushed past it only a moment ago
        a += 9 * math.exp(-max(0, t - 6.4) / 3.4) * math.sin(t * 4.3) * (1 - k_(t, 13.6, 14.8))
    for t0, k in ((17.02, 9), (18.10, 7), (19.40, 3), (20.36, 3)):
        if t > t0:
            a += k * math.exp(-(t - t0) / .55) * math.sin((t - t0) * 9.5)
    return 78 + a


DIE = [27.05, 27.45, 27.80, 28.02]                                          # the lamps downstairs flicker, then most of the light is gone


def power(t):
    """0..1, what is left of the light in the living room."""
    if t < DIE[0]:
        return 1.0
    for a, b in zip(DIE, DIE[1:]):
        if a <= t < b:
            u = (t - a) / (b - a)
            return .30 if u < .18 else (1.0 if u < .34 else (.35 if u < .5 else .9))
    return 0.0


# ---------------------------------------------------------------- mom's door, the hands on it, the front door
LETS_GO, SLOW = (1.02, .74), .50
RIPPLE = [(.16 + .062 * f + .20 * i, i, f) for i in (0, 1) for f in (3, 2, 1, 0)]                 # first the fingers rise and fall once: (when each comes down, hand, finger)
# ^ when the lower and the upper hand leave the edge of the door, and how long that takes


def door_hands(t):
    """Where part 3 ended, backwards: they lift off her door and slide back into the dark."""
    lift = np.zeros((2, 5))
    for t0, i, f in RIPPLE:
        lift[i, f] = 24 * k_(t, t0 - .13, t0 - .05) * (1 - k_(t, t0 - .05, t0))
    return closehand.round_door([1 - k_(t, a, a + SLOW) for a in LETS_GO], mom_deg(t), lift)


def mom_deg(t):
    a = max(0, t - 6.90)
    return 27 - 4 * k_(t, 1.15, 1.75) + 61 * k_(t, PUSH, 6.94) - 1.6 * math.exp(-a / .16) * math.sin(15 * a) if t < 9 else 84


def mom_lamp(t):
    """The little lamp over her door flickers when it lets go."""
    a = t - 1.18
    return 1.0 if a < 0 or a > .40 else (.15 if (a * 30) % 5 < 2.4 else .8)


OPENS = 31.02                                                               # mom throws the front door open


def front_deg(t):
    a = t - OPENS
    return 0.0 if a <= 0 or t >= 32.1 else (100 * (a / .30) ** .8 if a < .30 else 92 + 8 * math.exp(-(a - .30) / .12) * math.cos(15 * (a - .30)))


# ---------------------------------------------------------------- her hand round yours while you run
GRAB = (23.92, 24.22)


def clasp(t):
    """-> matrix that puts the two hands in front of you, or None. They follow your body, not your eyes."""
    if not GRAB[0] <= t < PORCH:
        return None
    loc, _, pitch, _, body = view(t)
    _, v, _, ph, k = RUN.at(t)
    g = 1 - k_(t, *GRAB)
    off = Vector((.012 * k * math.sin(ph + .6) + .10 * g, .02 * math.sin(2 * ph) * k, .014 * k * math.cos(2 * ph + .5) - .22 * g))
    m = Matrix.Rotation(math.radians(body), 4, 'Z') @ Matrix.Rotation(math.radians(.55 * min(0, pitch)), 4, 'X') @ Matrix.Translation(off)
    return Matrix.Translation(Vector(loc)) @ m @ Matrix.Scale(.42, 4)       # small and close to your eye, so that it never cuts into a wall


# ---------------------------------------------------------------- the porch
MOM_AT = (h4.OX + 1.66, C - .17, 1.50)


def mom_outside(t):
    """-> face, direction of her face, of her shoulders, tilt, chin down, breath"""
    ph = 2 * math.pi * .74 * (t - PORCH)
    calm = 1 - .85 * k_(t, 34.2, 35.0)
    held = 1 - k_(t, 35.5, 36.0)                                            # she hears it, and stops breathing
    turn, body, tilt, nod = keys(t, [(PORCH, 112, 66, 0, 4), (33.6, 112, 66, 0, 4), (34.4, 88, 60, 2, 12), (36.10, 88, 60, 2, 12), (36.45, 84, 60, 1, 3), (WHO, 84, 60, 1, 3), (38.02, 7, 51, 5, 0), (42, 7, 51, 5, 0)])
    face = 'rest'
    if t > WHO + .25:
        face = 'talk' if any(a <= t < b for a, b in ((38.00, 38.16), (38.27, 38.40), (38.48, 38.70))) else 'asks'      # who | said | that
    return face, turn, body, tilt, nod + 1.5 * calm * held * math.sin(ph), (.5 + .5 * math.sin(ph)) * calm * held


def porch_push(t):
    """How far the two hands are through the slats of the porch vent."""
    out = []
    for a, b in ((PUSHES, 40.55), (39.72, 40.72)):
        out.append(-.30 + .72 * k_(t, a, a + .55) + .42 * k_(t, b, b + .30) + .22 * k_(t, 41.30, 41.44) + .012 * math.sin(t * 9 + a) * k_(t, a + .5, a + .7))
    return out


# ---------------------------------------------------------------- the creature
SHOTS = {'vent': (OUTOF, GO + .5, vent, vent_gaze), 'chase': (28.05, 30.60, rail, rail_gaze)}


def thing(t, eye):
    for a, b, c, g in SHOTS.values():
        if a - 1e-6 <= t < b:
            return c.pose(t, g(t, eye)), list(c.planted), c
    return None


NEAR = {'vent': ('MomRoom', 'MomCover', 'MomBed', 'MomAsleep', 'MomBody', 'MomPillows', 'MomQuilt'), 'chase': ('Gallery', 'Stairs', 'LivingDoors', 'Living', 'MomDoor', 'MomRoom', 'MomBed')}


def check(what):
    h4.build_scene()
    h.mom_door(84)
    a, b, c, g = SHOTS[what]
    trees = {}
    bpy.context.view_layer.update()
    for n in NEAR[what]:
        o = bpy.data.objects[n]
        trees[n] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    prev, slide, reach, cuts, clips, far, moved, still_ = None, 0, [], {}, {}, 0, 0, 0
    for f in range(math.ceil(a * FPS), round(b * FPS)):
        t = f / FPS
        eye = camera(t)[0]
        p, on, _ = thing(t, eye)
        m, rep = creature.build(p)
        v = np.asarray(m.v)
        hands = [v[q:q + 104] for q in m.hand_at]
        sp = np.asarray(p['spine'])
        if prev:
            for i in range(6):
                if on[i] and prev[1][i]:
                    slide = max(slide, float(np.abs(hands[i] - prev[0][i]).max()))
            step = float(np.linalg.norm(sp - prev[2], axis=1).max())
            far = max(far, step)
            if c.frozen(t) and c.frozen(t - 1 / FPS):
                moved, still_ = max(moved, step), still_ + 1
        prev = (hands, on, sp)
        reach += [(round(float(r), 2), i, round(t, 2)) for i, r in enumerate(rep) if r > .97 and not (what == 'vent' and i > 3)]
        ends = [('torso', 0), ('head', 272)] + [q for i in range(6) for q in (('arm%d' % i, m.arm_at[i]), ('hand%d' % i, m.hand_at[i]))]
        tree = BVHTree.FromPolygons([Vector(q) for q in m.v], [tuple(q) for q in m.f])
        for n, k in trees.items():
            for x, _ in tree.overlap(k):
                mid = v[list(m.f[x])].mean(0)
                if what == 'vent' and mid[0] > h4.OX + h4.LEN + .01:        # behind the wall: nobody can see it
                    continue
                part = [q for q, s in ends if s <= min(m.f[x])][-1]
                if part.startswith('hand') and on[int(part[-1])]:           # a planted hand touches what it holds
                    continue
                cuts.setdefault((part, n), set()).add(round(t, 2))
        for q in creature.clip_report(m):
            clips.setdefault(q[:2], []).append((round(t, 2), q[2]))
    print('%s %.1f-%.1f s | planted hands move %.6f m | frozen %d frames, body moves %.6f m | fastest %.1f m/s' % (what, a, b, slide, still_, moved, far * FPS))
    print('   out of reach (value, arm, time):', reach[:14], len(reach))
    print('   cuts through:', {k: '%d fr %.2f-%.2f' % (len(q), min(q), max(q)) for k, q in cuts.items()})
    print('   self-clipping:', {k: '%d fr from %.2f s, max %.3f' % (len(q), q[0][0], max(e for _, e in q)) for k, q in clips.items()})


# ---------------------------------------------------------------- render
def reshape(o, b):
    o.data.vertices.foreach_set('co', np.asarray(b.v, np.float32).ravel())
    o.data.update()


def render(raw, samples, height, frames):
    cam, M = h4.build_scene()
    os.makedirs(raw, exist_ok=True)
    s = ps1.setup_render(samples, height * 9 // 16, height)
    s.render.use_persistent_data = True
    for i in range(len(h.PANELS)):
        h.hall_light(i, 0)
    body, _, _ = creature.make_object(vent.pose(18.6, vent_gaze(18.6, KNEEL)))
    rims = {}
    for n, k in (('vent', 'vent'), ('chase', 'railing')):
        rims[n] = h.area('Rim_' + n, *still.RIM[k], None, h4.MOON if n == 'vent' else (.86, .93, 1.0))
        still.only(rims[n], body)
    rims['chase'].data.energy *= .8
    still.only(bpy.data.objects['Moon'], body, state='EXCLUDE')
    lamp = [n for n in bpy.data.materials['lamp'].node_tree.nodes if n.type == 'EMISSION'][0].inputs['Strength']
    full = dict(lamp=lamp.default_value, **{n: bpy.data.lights[n].energy for n in ('Bar', 'BarUp', 'MomLight')})
    strip = [n for n in bpy.data.materials['strip'].node_tree.nodes if n.type == 'EMISSION'][0].inputs['Strength']
    glass = strip.default_value
    mom = bpy.data.objects['MomAsleep']
    skin = ps1.material('pale', ps1.image('pale', creature.T.skin()), (1, .99, .97))
    at_door = [still.mesh_of(b, 'DoorHand%d' % i, skin) for i, b in enumerate(door_hands(0))]
    still.only(h.area('FingerLight', (h.LX1 - 1.3, h.MOM[0] - .5, h.GZ + 2.1), h.mom_edge(20, 1.45), 14, .25), *at_door)
    at_vent = [still.mesh_of(b, 'PorchHand%d' % i, skin) for i, b in enumerate(still.slat_fingers((0, 0)))]
    still.only(h.area('HandKey', (h4.OX + 2.6, C - .8, 1.9), (h4.OX + 1.45, C, 2.45), 14, .3, None, (.80, .86, 1.0)), *at_vent)
    she = h4.standing(M, MOM_AT, 'rest')
    still.only(h.area('MomKey', (h4.OX + 3.3, C + 1.5, 1.75), (h4.OX + 1.6, C, 1.45), 16, .5, None, (.62, .74, 1.0)), *she)
    held = mother.clasp(M).build()
    held.visible_shadow = False
    hand_light = h.area('ClaspLight', (0, 0, 0), (0, 0, -1), .34, .10, None, (.86, .92, 1.0))
    still.only(hand_light, held)
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    for f in frames:
        t = f / FPS
        loc, yaw, pitch, roll = camera(t)
        h.aim(cam, loc, yaw, pitch, roll)
        r = thing(t, loc)
        body.hide_render = r is None
        for n, l in rims.items():
            l.hide_render = r is None or r[2] is not SHOTS[n][2]
        if r:
            creature.update_object(body, r[0])
        a, b = k_(t, 20.30, 20.55), still.RIM
        rims['vent'].location = [x * (1 - a) + y * a for x, y in zip(b['vent'][0], b['awake'][0])]
        rims['vent'].data.energy = (b['vent'][2] * (1 - a) + b['awake'][2] * a) * (1.5 + 3.0 * (1 - k_(t, 16.80, 17.10)))
        h.mom_door(mom_deg(t))
        h4.front_door(front_deg(t))
        strip.default_value = glass * (.38 if front_deg(t) < 1 else .06)    # the last light of the living room behind the glass
        h4.hang(cover_deg(t))
        mom.data.materials[0] = M['mom_' + mom_face(t)]
        for n in ('MomAsleep', 'MomBody', 'MomHair'):                       # she is running beside you
            bpy.data.objects[n].hide_render = t > 24.0
        for o, b, a in zip(at_door, door_hands(t), LETS_GO):
            o.hide_render = t > a + SLOW
            reshape(o, b)
        for o, b, a in zip(at_vent, still.slat_fingers(porch_push(t)), (PUSHES, 39.72)):
            o.hide_render = t < a
            reshape(o, b)
        face, turn, trunk, tilt, nod, breath = mom_outside(max(t, PORCH))
        for o in she:
            o.hide_render = t < PORCH
        she[0].data.materials[0] = M['mom_' + face]
        h4.stand(*she, MOM_AT, turn, trunk, tilt, nod, breath)
        m = clasp(t)
        held.hide_render = hand_light.hide_render = m is None
        if m:
            held.matrix_world = m
            hand_light.data.energy = .34 * (1 - .75 * k_(t, 31.35, 31.75))  # the porch lamp lights them well enough
            hand_light.matrix_world = m @ Matrix.Translation((-.25, .05, .30)) @ Matrix.Rotation(math.radians(38), 4, 'X')
        k = power(t)
        bpy.data.lights['Bar'].energy, bpy.data.lights['BarUp'].energy = full['Bar'] * (.10 + .90 * k), full['BarUp'] * (.22 + .78 * k)
        bpy.data.lights['MomLight'].energy, lamp.default_value = full['MomLight'] * (1.6 - .6 * k) * mom_lamp(t), full['lamp'] * (.35 + .65 * k)
        s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        for w in sys.argv[2:] or SHOTS:
            check(w)
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

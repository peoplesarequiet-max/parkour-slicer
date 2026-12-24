"""Part 4 as one timeline (seconds): you, mom, the lights, and everything the creature does. Later steps read their timing here.

  check [vent|chase]                          every creature frame: sliding hands, reach, clipping, what it cuts through
  render RAWDIR SAMPLES HEIGHT FRAME ...      raw frames (HEIGHT 640 = full style size, 480 = quick preview)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline
import creature, house as h, house4 as h4, ps1
import p4_step2 as still
from climb import Climb
from crawl import FORE, WIDTH, ease
from creature import PAIRS, TORSO, unit
from film2 import keys, k_
from p4_step2 import DN, GRIP, OUT, UP, A, R

FPS, LEN = 30, 42.0
OUTOF, WAKE, SEES, SHOUT, GO = 15.30, 21.30, 22.05, 23.00, 23.40            # first fingers | mom's eyes open | she sees it | "RUN!" | you run
BACK, ON = 28.20, 30.05                                                     # you look back up | you run on
SILENT = [(20.60, 23.00)]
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
         (h.SX0 - .42, HY1 - 1.2), (h.SX0 - .36, HY1 - 2.5), (h.SX0 + .1, HY1 - 3.15), (h.SX0 + 1.0, HY1 - 3.28), (h.LX1 - .5, HY1 - 3.28))
_s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_way, axis=0), axis=1))]
_cs = CubicSpline(_s, _way)
SPEED = [(23.42, 0), (23.95, 2.7), (24.8, 3.0), (25.6, 2.6), (26.2, 2.7), (27.4, 3.1), (27.85, 2.6), (28.25, .16), (30.00, .10), (30.38, 2.8), (31, 3.4)]
DT = 1 / 240
_t = np.arange(23, 32, DT)
_v = np.array([keys(max(t, 23.42), SPEED)[0] for t in _t])
_d = np.cumsum(_v) * DT
_step = np.cumsum(np.where(_v > .05, 1.15 + .47 * _v, 0)) * DT
STEPS = [float(np.interp(n, _step, _t)) for n in range(1, int(_step[-1]) + 1)]
# (time, degrees left of "down the hallway", degrees up). Kneeling by her bed the head stays still; it only follows once, down to her face
BED = [(0, 204, 14), (15.10, 204, 14), (15.38, 207.5, 23), (17.98, 207.5, 23), (18.30, 204, 14), (20.95, 204, 14), (21.35, 201, 11), (23.18, 201, 11), (23.42, 197, 4), (23.80, 112, -6), (24.05, 103, -5)]
# while you run: (time, how much you look somewhere else than where you go, where to, degrees up)
LOOKS = [(23.4, 0, 0, -5), (25.35, 0, 0, -6), (25.95, 0, 0, -20), (26.55, 0, 100, -18), (27.05, .72, 100, -9), (27.45, .85, 118, -4), (27.70, .90, 160, 2), (28.24, 1, 217, 34), (30.04, 1, 217, 34), (30.36, 0, 217, 0), (30.5, 0, 217, -4), (32, 0, 217, -4)]


def ground(x, y, low):
    """Floor under your feet: her room and the gallery, the stairs, the living room (low = you are down there)."""
    if low or x < h.SX0 - .05:
        return 0.0
    if x > GX - .02 or y < h.SY1:
        return GZ
    return GZ * float(np.clip((h.SY0 - y) / (h.SY0 - h.SY1), 0, 1))


def camera(t):
    """-> position, degrees left of "down the hallway", degrees up, tilt"""
    t = round(t, 6)
    br = math.sin(2 * math.pi * .28 * t) * (1 - .8 * k_(t, 20.6, 21.0))     # you hold your breath when it looks at her
    if t < GO:
        yaw, pitch = keys(t, BED)
        j = .25 * k_(t, SHOUT, SHOUT + .06) * (1 - k_(t, SHOUT + .1, SHOUT + .4))
        return KNEEL + A(0, 0, .004 * br + .02 * k_(t, SHOUT + .1, GO)), yaw + j * math.sin(t * 80), pitch + .18 * br + j * math.sin(t * 67), .5
    d, v = float(np.interp(t, _t, _d)), float(np.interp(t, _t, _v))
    p = _cs(d)
    q = _cs(min(d + .50, _s[-1])) - _cs(max(d - .10, 0))
    way = math.degrees(math.atan2(-q[0], q[1]))
    w, to, pitch = keys(t, LOOKS)
    yaw = turn_of(t, way)
    yaw += (to - yaw) * w
    k = min(1, v / 3.0)
    ph = float(np.interp(t, _t, _step)) * math.pi
    r = math.radians(way)
    side, up = .030 * k * math.sin(ph), .050 * k * (abs(math.sin(ph)) - .5)
    z = ground(*p, t > 27.9) + h.EYE - .05 * k + up
    e = k_(t, GO, GO + .65)
    z = (R(0, 0, .99)[2] + .02) * (1 - e) + z * e                           # up from your knees
    if t < 24.05:                                                           # away from the bed: the head goes first
        a, b = keys(t, BED)
        c = k_(t, 23.75, 24.05)
        yaw, pitch = a * (1 - c) + yaw * c, b * (1 - c) + pitch * c
    calm = 1 - .6 * w
    return A(p[0] + side * math.cos(r), p[1] + side * math.sin(r), z), yaw + .5 * k * calm * math.sin(ph + .4), pitch + .9 * k * calm * math.cos(2 * ph), 1.3 * k * calm * math.sin(ph) + .4


def turn_of(t, way):
    """Direction without jumps of 360 degrees."""
    return way % 360 if t < 25.0 or t > 27.9 else (way + 180) % 360 - 180


def grade(t):
    return tuple(keys(t, [(0, 1.30, .42), (24.2, 1.30, .42), (24.7, 1.12, .42), (28.0, 1.10, .42), (28.3, 1.18, .45), (40, 1.18, .45)]))


# ---------------------------------------------------------------- mom, the vent cover, the lights
def mom_face(t):
    for t0, n in ((SHOUT, 'fear'), (SEES + .10, 'sees'), (SEES, 'glance'), (WAKE + .16, 'awake'), (WAKE, 'half')):
        if t >= t0:
            return n
    return 'sleep'


def cover_deg(t):
    """It hangs by one screw and swings whenever the thing pushes past it."""
    a = 1.2 * math.sin(t * 2.4)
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
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    lamp = [n for n in bpy.data.materials['lamp'].node_tree.nodes if n.type == 'EMISSION'][0].inputs['Strength']
    full = dict(lamp=lamp.default_value, **{n: bpy.data.lights[n].energy for n in ('Bar', 'BarUp', 'MomLight')})
    mom = bpy.data.objects['MomAsleep']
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
        h.mom_door(84)
        h4.hang(cover_deg(t))
        mom.data.materials[0] = M['mom_' + mom_face(t)]
        k = power(t)
        bpy.data.lights['Bar'].energy, bpy.data.lights['BarUp'].energy = full['Bar'] * (.10 + .90 * k), full['BarUp'] * (.22 + .78 * k)
        bpy.data.lights['MomLight'].energy, lamp.default_value = full['MomLight'] * (1.6 - .6 * k), full['lamp'] * (.35 + .65 * k)
        s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        for w in sys.argv[2:] or SHOTS:
            check(w)
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

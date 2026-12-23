"""Part 3 as one timeline (seconds): you, the lights, and everything the creature does. Later steps read their timing here.

  check                                       every creature frame: sliding hands, reach, clipping, walls, distance to you
  render RAWDIR SAMPLES HEIGHT FRAME ...      raw frames (HEIGHT 640 = full style size, 480 = quick preview)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
from scipy.interpolate import CubicSpline
import chase, creature, house as h, ps1, room
from chase import U0, ceil, floor, wall
from crawl import ease
from creature import unit
from film2 import keys, k_

FPS = 30
A = lambda *v: np.array(v, float)
X, HY0, HY1 = room.DOOR_X, h.HY0, h.HY1
RUN0, RUN1 = 7.0, 24.6                                                       # the part of the film made so far: the chase
LOOK1, LOOK2, TURN = (9.70, 12.13), (14.10, 16.05), 19.15                    # looks back over the shoulder | turns round in the living room
FADES = [(6.80, 6.99, 7.0, 7.30), (24.28, 24.55, 30, 31)]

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


def camera(t):
    """-> position, yaw, pitch, roll"""
    d, v, p, way = you(t)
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


def grade(t):
    return 1.08, .42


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


def thing(t, eye):
    """(pose, which hands are planted, the crawl) or None when you can't see it."""
    for a, b, c in SHOTS:
        if a - 1e-6 <= t < b:
            return c.pose(t, eye), list(c.planted), c
    return None


def rim(t):
    """The one weak light that only touches the creature: position, target, energy, size. It goes along with it."""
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


# ---------------------------------------------------------------- checks
def check():
    print('steps %d, %.1f a second at the fastest | metres run at 10/12/14/16/17/19/21.6 s:' % (len(STEPS), 1 / np.diff(STEPS).min()), [round(you(t)[0], 1) for t in (10, 12, 14, 16, 17, 19, 21.6)])
    print('paintings hit:', {k: round(v, 2) for k, v in HIT.items()})
    for a, b, c in SHOTS:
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
                frozen = any(e + .001 < t - 1 / FPS and t < s for e, s in zip([q[1] for q in c.bursts], [q[0] for q in c.bursts][1:]))
                if frozen:
                    moved, still_ = max(moved, step), still_ + 1
            prev = (hands, planted, sp)
            reach = max(reach, (round(float(max(rep)), 2), round(t, 2)))
            n, d = chase.in_walls(m)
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
def render(raw, samples, height, frames):
    cam = h.build_scene()
    s = ps1.setup_render(samples, height * 9 // 16, height)
    s.render.use_persistent_data = True
    body, _, _ = creature.make_object(FIRST.pose(11, A(X, HY0 + 9, 1.5)))
    import p3_step2_creature as still
    still.RIM['film'] = rim(11)
    still.link(body, 'film', ('Hall', 'Bounce'))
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
            at, to, light.data.energy, light.data.size = rim(t)
            light.location, light.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        for n in HIT:
            o = bpy.data.objects[n]
            p, q = picture(n, t)
            o.location, o.rotation_euler = p, [math.radians(k) for k in q]
        s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check()
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

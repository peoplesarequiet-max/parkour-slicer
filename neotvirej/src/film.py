"""Part 1, the whole film as a function of time. Seconds of film time everywhere, 30 frames per second.

  film.py render RAWDIR SAMPLES HEIGHT A:B [A:B ...]      frames as they come out of Blender
  film.py check [okno|dvere|zrcadlo ...]                  sliding feet, reach, clipping, frozen or not
Scenes: zvonek (it rings), pokoj (he sleeps), zvedas (you pick up), boty (his empty place), visi (the handset hangs), okno (Kuba under the lamp), dvere (the lift, through the
peephole), klika (somebody presses the handle), nebo (his room again), zrcadlo (the arm)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Matrix, Vector
import flat as F
import house as h, postavy as P, ps1
import step2

FPS = 30
LEN = 33.8
SHOTS = {'zvonek': (0, 2.75), 'pokoj': (2.75, 5.05), 'zvedas': (5.05, 8.0), 'boty': (8.0, 10.35), 'visi': (10.35, 11.75), 'okno': (11.75, 16.4), 'dvere': (16.4, 25.2),
         'klika': (25.2, 26.95), 'nebo': (26.95, 30.0), 'zrcadlo': (30.0, LEN)}
#        voice, when, how loud
SAY = (('p1_zvoni', .78, 1.0), ('p1_spi', 3.20, 1.0), ('p1_ja', 5.96, 1.0), ('p1_zima', 8.50, 1.0), ('p1_okno', 13.34, 1.0), ('p1_volba', 26.42, 1.0), ('p1_co', 28.75, 1.0))
#        from, to, words, middle (0 = top), size, who
TEXTS = ((0, 2.75, 'Dole zvoní|brácha.', .160, 12, 'ty'), (3.15, 4.75, 'Jenže|brácha spí.', .160, 12, 'ty'), (5.92, 7.97, 'To jsem já.|Otevři mi.', .160, 12, 'kuba'),
         (8.45, 10.0, 'Je mi zima,|prosím.', .160, 12, 'kuba'), (13.30, 15.00, 'Vidím tě|v okně.', .160, 14, 'kuba'), (26.30, 26.95, 'Otevřít,', .160, 14, 'ty'),
         (26.95, 28.68, 'Otevřít,|nebo vzbudit|bráchu?', .190, 11, 'ty'), (28.70, 30.0, 'Co uděláš?', .160, 14, 'ty'))
FADE = .16                                                                  # quick, the user's wish: down, up


def shot(t):
    for n, (a, b) in SHOTS.items():
        if a <= t < b - 1e-6:
            return n


def smooth(t, a, b):
    k = np.clip((t - a) / (b - a), 0, 1)
    return float(k * k * (3 - 2 * k))


def burst(t, a, b):
    """Fast start, hard stop."""
    k = np.clip((t - a) / (b - a), 0, 1)
    return float(1 - (1 - k) ** 2.4)


def marks(t, table):
    """Value at t of a table (time, value), eased between the marks."""
    if t <= table[0][0]:
        return table[0][1]
    for (a, p), (b, q) in zip(table, table[1:]):
        if t < b:
            return p + (q - p) * smooth(t, a, b)
    return table[-1][1]


def sway(t, k=1.0):
    """You breathe and cannot stand quite still."""
    return np.array((.006 * math.sin(t * 1.9) + .003 * math.sin(t * 3.7 + 1), .004 * math.sin(t * 1.3 + 2), .007 * math.sin(t * 2 * math.pi / 2.7))) * k


def fade(t):
    a, b = SHOTS[shot(t)]
    down = 1.0 if shot(t) == 'zrcadlo' else np.clip((b - 1 / FPS - t) / FADE, 0, 1)      # the last picture is cut off, not faded
    return float(min(1 if a == 0 else np.clip((t - a + 1 / FPS) / FADE, 0, 1), down))      # never a black opening


def grade(t):
    if shot(t) == 'dvere':                                                  # your eye gets used to the dark, and is dazzled by the cabin
        return marks(t, ((OPEN[0], 2.1), (OPEN[1], 1.45), (CLOSE[0], 1.45), (CLOSE[1] + .3, 2.1))), .10
    return {'okno': (1.40, .32), 'zrcadlo': (1.55, .36), 'zvonek': (1.30, .35), 'zvedas': (1.30, .35), 'visi': (1.35, .35), 'pokoj': (1.55, .36), 'nebo': (1.60, .36), 'boty': (1.45, .36), 'klika': (1.50, .34)}[shot(t)]


# ---------------------------------------------------------------- the intercom
RINGS = ((0, .72), (4.55, 5.62))
REACH, LIFT_, DROP = (5.12, 5.48), (5.62, 6.12), 10.35
CORD = .40                                                                  # so long is the cord with the handset hanging on it


def ringing(t):
    return any(a <= t < b for a, b in RINGS)


def handset(t):
    """-> matrix of the handset, how far your hand still is from it (0 = holds it, None = not there)"""
    T, R = Matrix.Translation, lambda a, x: Matrix.Rotation(math.radians(a), 4, x)
    c = Vector(F.CRADLE)
    if t >= DROP:                                                           # falls the length of the cord, jerks, swings, hits the wall
        s = t - DROP + .10
        z = min(.5 * 9.81 * s * s, CORD) - .055 * math.sin(min(max(0, s - .286) * 13, 9)) * math.exp(-max(0, s - .286) * 5) * (s > .286)
        a = 27 * math.exp(-s / 1.5) * math.sin(2 * math.pi * s / 1.32 + .5)
        out = .020 + .055 * abs(math.cos(s * 6.5)) * math.exp(-s * 1.5)
        spin = 70 * math.exp(-s / .9) * math.sin(s * 5)
        return T(Vector(F.SOCKET) + Vector((out, 0, 0))) @ R(a, 'X') @ T((0, 0, -z)) @ R(spin, 'Z') @ R(180, 'X') @ T(-Vector(F.PLUG)), None
    if t < LIFT_[0]:
        k = 1 - smooth(t, *REACH)
        if ringing(t):
            f = round(t * FPS)
            return T(c + Vector((0, 0, (0, .0016)[f % 2]))) @ R((-.7, .8, -.3)[f % 3], 'X'), k
        return T(c), k
    k = smooth(t, *LIFT_)
    pull = min(1, 2.2 * k)
    return T(c + Vector((.07 * pull + .36 * k, .34 * k ** 1.5, .03 * math.sin(math.pi * k) - .03 * k))) @ R(-16 * k, 'X') @ R(34 * k, 'Z'), 0.0


PRESS = ((25.52, 0), (25.86, 34))                                           # slowly down, and it stays down
BACK = 28.44                                                                # you hear it snap back when you no longer look


def hall_lamp(t):
    """1 on the first day. When the handle moves it gives way, at the end it is nearly dead."""
    for a, b, k in ((0, 25.90, 1), (25.90, 25.97, .30), (25.97, 26.03, .8), (26.03, 26.10, .35), (26.10, 28.55, .72), (28.55, 28.62, .25), (28.62, 28.72, .6)):
        if a <= t < b:
            return k
    return .40


# ---------------------------------------------------------------- the yard, from the kitchen window
LOOK_UP, LAMP_OUT, RUN = 13.35, 14.75, 15.30
RUNS = (.150, 9, 4.5)                                                       # one step in seconds, steps, metres


def lamp(t):
    """It dies in two flickers."""
    for a, b, k in ((0, LAMP_OUT, 1), (LAMP_OUT, LAMP_OUT + .067, .15), (LAMP_OUT + .067, LAMP_OUT + .20, .8), (LAMP_OUT + .20, 99, 0)):
        if a <= t < b:
            return k


def kuba_yard(t):
    """Speaks into the bell panel. His head turns to you, nothing else. The lamp dies. He runs for the house."""
    x, y, z = step2.KUBA
    look = marks(t, ((LOOK_UP, 0), (LOOK_UP + .40, -78)))
    up = marks(t, ((LOOK_UP + .05, 6), (LOOK_UP + .45, 36)))
    turn = marks(t, ((RUN - .16, 172), (RUN + .04, 90)))
    if t < RUN:
        return dict(x=x, y=y, z=z, turn=172, look=look, up=up, feet=P.STAND, arms=(0, 34), lean=0)
    s, feet, arms = P.gait(t, RUN, *RUNS, lift=.13, over=1.45)
    k = smooth(t, RUN, RUN + .25)
    return dict(x=x - s, y=y, z=z, turn=90, look=0, up=12 * (1 - k), feet=feet, arms=tuple(1.9 * a + 18 for a in arms), lean=14 * k)


# ---------------------------------------------------------------- the landing, through the peephole
ARRIVE, OPEN, STEP_OUT, CLOSE, KNOCK = (17.2, 19.0), (19.75, 20.75), 21.35, (22.5, 23.7), 24.15
WALK = (.265, 7, 2.20)
FROM = (.55, F.LY0 - .62)


def cabin(t):
    a, b = ARRIVE
    k = np.clip((t - a) / (b - a), 0, 1)
    z = -2.45 * (1 - k) ** 1.5
    return z + (.012 * math.sin((t - b) * 38) * math.exp(-(t - b) * 9) if t > b else 0)


def lift_door(t):
    return 84 * smooth(t, *OPEN) * (1 - smooth(t, *CLOSE) ** 1.0)


def kuba_landing(t):
    s, feet, arms = P.gait(t, STEP_OUT, *WALK, lift=.045)
    up = marks(t, ((19.0, -14), (23.35, -10), (23.95, 38)))                 # he looks at the floor all the way, then up, straight at you
    k = marks(t, ((KNOCK - .25, 0), (KNOCK - .05, 1), (KNOCK + .62, 1), (KNOCK + .85, 0)))
    tap = sum(max(0, 1 - abs(t - KNOCK - i * .24) / .07) for i in range(3))
    return dict(x=FROM[0], y=FROM[1] + s, z=cabin(t), turn=0, look=0, up=up, feet=feet, arms=(arms[0], arms[1] + k * (74 + 12 * tap)), lean=1.5)


# ---------------------------------------------------------------- the mirror
LIFTS = ((30.35, 0), (30.95, .45), (31.10, 1))                              # first the blanket rises, slowly
BURSTS = ((31.00, 31.30, P.REST, P.OVER_DOOR), (31.78, 32.02, P.OVER_DOOR, P.CEILING), (32.48, 32.72, P.CEILING, P.CLOSED), (32.80, 33.25, P.CLOSED, P.BESIDE))
EYES = 32.92                                                                # you notice


def arm(t):
    p = P.REST
    for i, (a, b, u, v) in enumerate(BURSTS):
        if t >= a:
            k = smooth(t, a, b) if i == 3 else burst(t, a, b)
            p = P.between(u, v, k, ((0, 0, 0), (0, 0, -.14), (0, 0, -.05), (0, 0, 0))[i]) if i else P.between(u, P.THROUGH, k / .55) if k < .55 else P.between(P.THROUGH, v, (k - .55) / .45, (0, -.26, 0))
    return p


# ---------------------------------------------------------------- the camera
#        from, to, yaw, pitch, field of view
VIEWS = {'zvonek': ((.66, .76, 1.38), (.54, .72, 1.38), 104, 4, (60, 58)),
         'pokoj': ((.60, .92, 1.52), (.60, 1.32, 1.50), -4.5, -6, (54, 54)),
         'zvedas': ((.66, .76, 1.37), (.62, .74, 1.36), 104, 0, (62, 60)),
         'boty': ((1.32, 1.72, 1.45), (1.20, 1.80, 1.36), 66, -20, (66, 60)),
         'visi': ((.80, .82, 1.32), (.76, .80, 1.30), 104, -8, (66, 66)),
         'klika': ((.56, 2.02, 1.44), (.55, 1.72, 1.42), 181, -8, (62, 60)),
         'nebo': ((.64, 1.30, 1.50), (.62, 1.95, 1.47), -5.5, -6, (54, 54))}


def camera(t):
    """at, yaw, pitch, field of view"""
    n = shot(t)
    a, b = SHOTS[n]
    k = (t - a) / (b - a)
    if n in VIEWS:                                                          # you come a little closer, straight ahead. You never turn your head
        p, q, yaw, pitch, (f0, f1) = VIEWS[n]
        return np.array(p, float) * (1 - k) + np.array(q, float) * k + sway(t), yaw, pitch, f0 + (f1 - f0) * k
    at, yaw, pitch, fov = step2.VIEWS[{'okno': 'kuba', 'dvere': 'dvere', 'zrcadlo': 'zrcadlo'}[n]][:4]
    at = np.array(at, float)
    if n == 'okno':
        at += sway(t, .8)
        fov -= marks(t, ((LOOK_UP - .9, 0), (LAMP_OUT + .1, 13)))           # you lean closer to the glass
        pitch += marks(t, ((RUN + .10, 0), (RUN + .75, -5.0)))              # your eyes go after him
    elif n == 'dvere':
        at += sway(t, .25)
    else:
        at += sway(t)
    return at, yaw, pitch, fov


def setup(t, cam):
    """Puts everything where it is at the time t."""
    n = shot(t)
    at, yaw, pitch, fov = camera(t)
    F.lens(cam, fov), F.show(n == 'dvere')
    for o in bpy.data.objects:                                              # what cannot be seen only costs time (checked: not one pixel changes)
        if n == 'okno' and o.name[:2] != 'X_' and o.type in ('MESH', 'LIGHT') or n == 'zrcadlo' and o.name[:2] == 'X_' and o.type == 'MESH':
            o.hide_render = True
    h.aim(cam, at, yaw, pitch)
    O = bpy.data.objects
    O['KitchenWindow'].hide_render = n == 'okno'
    out = n == 'zrcadlo' and t >= BURSTS[0][0]
    O['Ruka'].hide_render = O['V_Ruka'].hide_render = not out
    O['MojeRuka'].hide_render = O['V_MojeRuka'].hide_render = True
    if n in VIEWS:
        F.dead(hall_lamp(t)), F.lift_quilt(0)
        m, away = handset(t) if t < SHOTS['okno'][0] else (F.HANGS, None)
        F.handset(m)
        F.glow('red', 2.6 if ringing(t) and int(t * 10) % 2 == 0 else 1.6 if t > LIFT_[0] else .35)
        if n == 'zvedas' and away is not None:
            O['MojeRuka'].hide_render = False
            O['MojeRuka'].matrix_world = m @ Matrix.Translation(Vector((.10, .20, -.30)) * away)
        F.front_handle(marks(t, PRESS))
        for o in bpy.data.objects:                                          # the mirror world is only needed where the mirror is seen
            if n != 'klika' and o.name[:2] == 'V_':
                o.hide_render = True
        if n == 'klika':
            P.place_you(at[0], at[1], 180)
            F.sync_mirror('You', 'YouHead')
    elif n == 'okno':
        F.street_lamp(lamp(t))
        P.pose_kuba('X_Kuba', **kuba_yard(t))
    elif n == 'dvere':
        F.dark_landing()
        F.lift(cabin(t), lift_door(t))
        P.pose_kuba('L_Kuba', **kuba_landing(t))
    else:
        F.dead(.40), F.handset(F.HANGS), F.front_handle(0)
        O['V_HandLight'].data.energy, O['V_FaceLight'].data.energy = 3.6, .75
        O['V_ArmLight'].data.energy = 3.8
        F.lift_quilt(marks(t, LIFTS))
        if out:
            P.pose_arm(arm(t))
        P.place_you(at[0], at[1], 180)
        for q in ('You', 'YouHead'):
            O[q].matrix_world.translation.z += (at[2] - P.EYES) * (1 if q == 'YouHead' else .7)
        F.sync_mirror('You', 'YouHead')
        O['YouHead'].data.materials[0] = bpy.data.materials['you_side' if t >= EYES else 'you_fear']


def finish(img, t):
    """The picture as it comes out of Blender -> as it is shown, still small."""
    from step1 import peephole
    if shot(t) == 'dvere':
        img = peephole(img)
    ex, vig = grade(t)
    return (ps1.ps1_post(img, exposure=ex, vignette=vig, scale=1) * fade(t)).astype(np.uint8)


def render(raw, samples, height, frames):
    os.makedirs(raw, exist_ok=True)
    cam, M = step2.build()
    s = ps1.setup_render(samples, round(height * 9 / 16), height)
    for f in frames:
        p = os.path.join(raw, 'f%04d.png' % f)
        if os.path.exists(p) or not shot(f / FPS):
            continue
        setup(f / FPS, cam)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)


def verts(n):
    o = bpy.data.objects[n]
    m, v = np.array(o.matrix_world), np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('co', v)
    return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def tree(n):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([tuple(p) for p in verts(n)], [tuple(p.vertices) for p in bpy.data.objects[n].data.polygons])


def check(what):
    a, b = SHOTS[what]
    T = np.arange(round(a * FPS), round(b * FPS)) / FPS
    if what in ('okno', 'dvere'):
        name, pose = ('X_Kuba', kuba_yard) if what == 'okno' else ('L_Kuba', kuba_landing)
        parts, slide, worst, last, hits, legs = P.KUBAS[name][0], 0, 0, None, {}, 0
        for t in T:
            q = pose(t)
            worst = max(worst, P.pose_kuba(name, **q))
            bpy.context.view_layer.update()
            v = verts(name) - np.array((0, 0, q['z']))
            now = [(v[slice(*parts[('boot', i)])], q['feet'][i]) for i in (0, 1)]
            if last:
                for i in (0, 1):
                    if now[i][1][2] == 0 and last[i][1][2] == 0 and abs(q['turn'] - lastturn) < 1:
                        slide = max(slide, float(np.abs(now[i][0] - last[i][0]).max()))
            last, lastturn = now, q['turn']
            legs = min(legs, float(v[:, 2].min()))
            if what == 'dvere':
                F.lift(cabin(t), lift_door(t))
                bpy.context.view_layer.update()
                me = tree(name)
                for n in ('L_LiftDoor', 'L_Cab', 'L_Landing'):
                    x = len(me.overlap(tree(n)))
                    if x:
                        hits.setdefault(n, []).append((round(float(t), 2), x))
        print('%s: a planted boot moves at most %.6f m | legs stretched at most %.3f of their length | deepest point under the floor %.3f m | touches: %s' % (what, slide, worst, legs, {k: (v[0], v[-1], len(v)) for k, v in hits.items()} or 'nothing'))
    else:
        frozen, last, hits, near = [], None, {}, {}
        fixed = {n: tree(n) for n in ('Hall', 'KidRoom', 'KidDoor', 'You', 'YouHead')}
        for t in T:
            if t < BURSTS[0][0]:
                continue
            P.pose_arm(arm(t))
            v = verts('Ruka')
            if last is not None and any(q[1] <= t - 1 / FPS and t <= r[0] for q, r in zip(BURSTS, BURSTS[1:])):
                frozen.append(float(np.abs(v - last).max()))
            last = v
            me = tree('Ruka')
            for n, k in fixed.items():
                x = me.overlap(k)
                if x:
                    c = np.mean([v[list(bpy.data.objects['Ruka'].data.polygons[i].vertices)].mean(0) for i, _ in x], 0)
                    hits.setdefault(n, []).append((round(float(t), 2), len(x), *np.round(c, 2).tolist()))
        print('zrcadlo: in the freezes the arm moves %.6f m (%d frames) | goes through: %s' % (max(frozen), len(frozen), {k: v for k, v in hits.items()} or 'nothing'))


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        step2.build()
        for w in sys.argv[2:] or SHOTS:
            check(w)
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

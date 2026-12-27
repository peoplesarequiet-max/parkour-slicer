"""Part 2, "Kontrolní otázka", as a function of time. Seconds of film time, 30 frames per second.

  film2.py render RAWDIR SAMPLES HEIGHT A:B [A:B ...]     frames as they come out of Blender (0-2.8 s: zrcadlo2.py, the mirror is in part 1's scene)
  film2.py check                                          planted feet and hands, bones, what goes through what
Scenes: zrcadlo (he still sits there), retizek (Kuba behind the chain), postel, otazka, alik, dvere2 (your question, two answers), usmev, vstava (she unfolds), utek (you run), vyber (lift or
stairs), zavira (your door closes)."""
import math, os, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector
import flat as F
import house as h, klekanice as K, postavy as P, ps1
import scena2 as Z
from film import burst, marks, smooth, sway

FPS = 30
LEN = 36.6
SHOTS = {'zrcadlo': (0, 2.8), 'retizek': (2.8, 6.7), 'postel': (6.7, 9.6), 'otazka': (9.6, 11.9), 'alik': (11.9, 14.85), 'dvere2': (14.85, 18.0), 'usmev': (18.0, 20.2), 'vstava': (20.2, 27.0), 'utek': (27.0, 28.3),
         'vyber': (28.3, 31.2), 'zavira': (31.2, LEN)}
#        voice, when, how loud
SAY = (('p2_rozhodli', .62, 1.0), ('p2_kdo', 4.40, 1.0), ('p2_nepoustej', 6.98, 1.0), ('p2_pes', 9.95, 1.0), ('p2_alik', 12.30, 1.0), ('p2_nemame', 15.30, 1.0), ('p2_volba', 29.25, 1.0), ('p2_ja', 34.25, 1.0))
#        from, to, words, middle (0 = top), size, who. What the two of them say has one colour: you cannot tell them apart. The last line is as white as your own whisper
TEXTS = ((0, 2.8, 'Rozhodli|jste:|otevřít.', .190, 12, 'ty'), (4.36, 6.60, 'Kdo to spí|v mojí|posteli?', .190, 12, 'kuba'), (6.94, 8.20, 'Nepouštěj|ho.', .160, 13, 'kuba'), (8.20, 9.55, 'To nejsem|já.', .160, 13, 'kuba'),
         (9.90, 11.80, 'Jak se|jmenuje|náš pes?', .190, 12, 'ty'), (12.26, 13.05, 'Alík.', .160, 14, 'kuba'), (13.05, 14.75, 'Jmenuje se|Alík.', .160, 14, 'kuba'),
         (15.26, 17.85, 'My přece|žádnýho psa|nemáme.', .190, 12, 'kuba'), (29.20, 31.15, 'Výtah,|nebo|schody?', .200, 13, 'ty'), (34.20, LEN, 'To jsem já.|Otevři mi.', .160, 14, 'ty'))
FADE = .16
HARD = ('usmev', 'vstava', 'utek')                                          # these begin with a cut: nothing may give you time to breathe


def shot(t):
    for n, (a, b) in SHOTS.items():
        if a <= t < b - 1e-6:
            return n


_said = {}


def says(*names):
    """-> f(t): is the mouth open? It follows the loudness of the recorded line, ten times a second, as in an old game."""
    def f(t):
        t = math.floor(t * 10 + 1e-6) / 10
        for n, a, _ in SAY:
            if n in names and a <= t + .05:
                if n not in _said:
                    with wave.open(os.path.join(HERE, '..', 'voice', n + '.wav')) as w:
                        y = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768
                        k = w.getframerate() // 10
                    _said[n] = np.sqrt((y[:len(y) // k * k].reshape(-1, k) ** 2).mean(1))
                e, i = _said[n], round((t - a) * 10)
                if 0 <= i < len(e) and e[i] > .55 * np.median(e[e > .2 * e.max()]):
                    return True
        return False
    return f


# ---------------------------------------------------------------- she
GRIN = (18.95, 19.35)                                                       # a small smile, a big one
NECK = ((20.75, 21.00, .38), (21.65, 22.00, 1.00))                          # the neck: from, to, how long then
DARK = (22.60, 22.73)                                                       # the lamp gives up for four frames. When it is back she is out of the bed
ALL = lambda a, b: {n: (a, b) for n in K.PARTS}
STEPS = ((ALL(23.05, 23.62) | {'arm0': (23.05, 23.42), 'arm1': (23.20, 23.62), 'leg0': (23.05, 23.32), 'leg1': (23.27, 23.55)}, 'STOJI'),
         (ALL(24.12, 24.26), 'KOUKA'),                                      # only the head: it tilts, like a bird's
         (ALL(24.55, 25.10) | {'arm0': (24.55, 24.85), 'arm1': (24.70, 25.02), 'leg0': (24.62, 24.86), 'leg1': (24.86, 25.10)}, 'PRUCHOD'),
         (ALL(25.42, 25.98) | {'arm0': (25.42, 25.72), 'arm1': (25.58, 25.90), 'leg0': (25.45, 25.70), 'leg1': (25.70, 25.95)}, 'DVERE'),
         (ALL(26.38, 26.60), 'OBLICEJ'))
K.KOUKA = K.solve(K.STOJI) | {'head': np.array((0, 0, -24.0))}
CLOSE, SLIP, SLAM = (31.55, 32.55), (32.95, 33.12), (33.14, 33.26)           # your door: slowly almost shut, the fingers let go, bang
WIDE, AJAR = 62, 24
FLICKER = (1.72, 1.88)                                                      # the light in the mirror gives way for five frames
LOOKS = 33.95                                                               # the light in the peephole goes out: somebody stands behind it


def neck(t):
    l = 0
    for a, b, to in NECK:
        l += (to - l) * burst(t, a, b)
    return l


def klek(t):
    p = K.LEZE
    for w, n in STEPS:
        k = {q: burst(t, *v) for q, v in w.items()}
        if max(k.values()) > 0:
            p = K.mix(p, getattr(K, n), k, lift=.40 if n == 'STOJI' else .10)
    return p


def door(t):
    if t < SHOTS['zavira'][0]:
        return 88
    return AJAR * (1 - smooth(t, *SLAM) ** 2) if t >= CLOSE[1] else WIDE + (AJAR - WIDE) * smooth(t, *CLOSE)


def behind_door(t):
    """The hand goes with the door, then slides away inside."""
    p = K.solve(Z.zavira(max(door(t), AJAR)))
    k = burst(t, *SLIP)
    if k > 0:
        a = p['arms'][1]
        a['curl'] = a['curl'] * (1 - k)
        a['at'] = a['at'] - a['fwd'] * .42 * k + a['nrm'] * .10 * k
    return p


# ---------------------------------------------------------------- Kuba
SPRING = (2.80, 2.98)                                                       # you open: the door flies up to the length of the chain


def kuba_door(t):
    """Behind the chain. He looks up at you, then past you into the flat, and after your question at you again."""
    look = marks(t, ((3.90, 5), (4.12, -8), (9.0, -8), (9.6, 5), (14.85, -8), (15.05, -8), (15.30, 5)))
    up = marks(t, ((3.90, 25), (4.12, 10), (9.0, 10), (9.6, 25), (14.85, 10), (15.05, 10), (15.30, 25)))
    cold = .5 * math.sin(t * 2 * math.pi * 8.2) * (.5 + .5 * math.sin(t * 2.1))       # he shivers
    b = .5 + .5 * math.sin(t * 2 * math.pi / 1.9)
    return dict(x=.37, y=-.62, z=0, turn=6 + .5 * cold, look=look + .5 * cold, up=up, feet=P.STAND, arms=(2 * b, 2 * b + cold), lean=1.2 * b)


RUN = dict(t0=27.0 - .35, step=.17, n=9, dist=1.95)


def kuba(t):
    if shot(t) == 'utek':
        s, feet, arms = P.gait(t, RUN['t0'], RUN['step'], RUN['n'], RUN['dist'], lift=.12, over=1.35)
        return dict(x=.60, y=.20 - s, z=0, turn=180, look=0, up=8, feet=feet, arms=tuple(1.8 * a + 16 for a in arms), lean=12)
    look = marks(t, ((28.55, -62), (28.80, -62), (29.35, 40), (29.95, 40), (30.20, 0)))                                              # the lift, the stairs, you
    up = marks(t, ((28.3, 6), (29.95, 4), (30.20, 20)))
    b = .5 + .5 * math.sin(t * 2 * math.pi / .62)                           # out of breath
    return dict(x=.62, y=-1.62, z=0, turn=40, look=look, up=up, feet=P.STAND, arms=(4 * b, 4 * b), lean=5 + 2.5 * b)


# ---------------------------------------------------------------- light
def hall(t):
    """The lamp in the hall, dying."""
    for a, b, k in ((0, 20.95, .40), (20.95, 21.02, .16), (21.02, 21.62, .34), (21.62, 21.69, .10), (21.69, 22.40, .30), (22.40, 22.47, .08), (22.47, 22.53, .28), (22.53, DARK[1], 0), (DARK[1], 22.80, .30), (22.80, 22.87, .10)):
        if a <= t < b:
            return k
    return .14


def grade(t):
    n = shot(t)
    if n == 'vstava':
        return marks(t, ((21.5, 1.85), (22.8, 2.15), (25.4, 2.05), (26.0, 1.95))), .30
    return {'zrcadlo': (1.55, .36), 'retizek': (1.40, .30), 'otazka': (1.40, .30), 'postel': (1.75, .34), 'alik': (1.75, .34), 'dvere2': (1.40, .30), 'usmev': (1.75, .34), 'utek': (1.50, .30), 'vyber': (1.40, .28), 'zavira': (1.65, .32)}[n]


def fade(t):
    n = shot(t)
    if DARK[0] <= t + 1e-6 < DARK[1]:
        return .05
    if FLICKER[0] <= t + 1e-6 < FLICKER[1]:
        return (.35, .10, .06, .06, .45)[min(4, int((t - FLICKER[0]) * FPS + 1e-3))]
    a, b = SHOTS[n]
    after = shot(b + .01)
    up = 1 if a == 0 or n in HARD else np.clip((t - a + 1 / FPS) / FADE, 0, 1)
    down = 1 if after is None or after in HARD else np.clip((b - 1 / FPS - t) / FADE, 0, 1)
    return float(min(up, down))


# ---------------------------------------------------------------- the camera
def camera(t):
    """at, yaw, pitch, field of view. You step back from her; you never turn your head, only your eyes go up a little."""
    n = shot(t)
    a, b = SHOTS[n]
    k = (t - a) / (b - a)
    V = lambda m: (np.array(Z.VIEWS[m][0], float), *Z.VIEWS[m][1:4])
    if n in ('postel', 'alik', 'usmev'):
        at, yaw, pitch, fov = V('usmev')
        return at + sway(t, .5), yaw, pitch, fov - marks(t, ((18.0, 0), (20.2, 5)))
    if n in ('retizek', 'otazka', 'dvere2'):
        at, yaw, pitch, fov = V('retizek')
        return at + sway(t, .6), yaw, pitch, fov - marks(t, ((9.6, 0), (9.7, 5), (14.8, 5), (17.6, 11)))
    if n == 'vstava':
        back = marks(t, ((21.1, 0), (22.5, .28), (24.4, .28), (25.5, .62), (25.9, .62), (26.3, .92)))                                 # step by step, until the front door is at your back
        at = np.array((.62 - .02 * back, 1.30 - .92 * back, 1.36 + .03 * back)) + sway(t, 1.5)
        shake = .010 * math.exp(-max(0, t - STEPS[-1][0]['head'][1]) * 7) * (t > STEPS[-1][0]['head'][1])
        return at + np.array((shake * math.sin(t * 90), 0, shake * math.cos(t * 77))), marks(t, ((20.2, 3.2), (22.5, 3.0), (22.7, .8))), marks(t, ((20.2, -1), (21.5, 0), (22.7, 1), (23.7, 3), (25.4, 4), (25.9, 9), (26.35, 9), (26.6, 2))), marks(t, ((20.2, 38), (22.0, 41), (22.6, 47), (22.7, 52), (24.4, 58), (26.0, 70)))
    if n == 'utek':                                                         # out through the front door behind Kuba
        s = k ** .85
        step = t * 2 * math.pi / .34
        return np.array((.56 + .025 * math.sin(step / 2), 1.75 - 2.35 * s, 1.40 + .030 * abs(math.sin(step / 2)))), 180 - 3 * math.sin(step / 2), -9 + 1.2 * math.sin(step), 72
    if n == 'vyber':
        at, yaw, pitch, fov = V('vyber')
        return at + sway(t, 2.2), yaw, pitch, fov - 3 * k
    at, yaw, pitch, fov = V('zavira')
    return at + sway(t, 1.6), marks(t, ((33.40, yaw), (34.30, -12.5))), pitch, fov - marks(t, ((33.40, 0), (34.60, 17), (35.80, 22)))      # your eyes go to the peephole


def door_chain(t):
    """How far the door is open while the chain holds it: it flies open, jerks at the chain, stays."""
    k = np.clip((t + 1 / FPS - SPRING[0]) / (SPRING[1] - SPRING[0]), 0, 1)
    return 31 * k - (3.5 * math.exp(-(t - SPRING[1]) * 9) * abs(math.sin((t - SPRING[1]) * 24)) if t > SPRING[1] else 0)


def kuba_face(n):
    m = bpy.data.objects['L_KubaHead'].data.materials
    for i, q in enumerate(m):
        if q.name[:5] == 'kuba_':
            m[i] = bpy.data.materials[n]


NOLIGHT = ('KlekFace', 'KlekLight', 'KubaFace', 'Schody', 'SpacFace', 'KlekPrsty', 'SpacLight')


def on_face(name, head, cam, energy, dist=.90):
    """A weak lamp that goes with her face, from your side."""
    o, q, c = bpy.data.objects[name], np.array(head), np.array(cam)
    d = q - c
    l = np.linalg.norm(d)
    p = q - d / l * min(dist, l * .8) - np.array((0, 0, .22))
    o.location = p
    o.rotation_euler = Vector(q - p).to_track_quat('-Z', 'Y').to_euler()
    o.data.energy = energy * (np.linalg.norm(q - p) / dist) ** 2


def setup(t, cam):
    n, O = shot(t), bpy.data.objects
    at, yaw, pitch, fov = camera(t)
    F.lens(cam, fov)
    h.aim(cam, at, yaw, pitch)
    F.handset(F.HANGS), F.lift(0, 0), Z.landing(1), F.dead(hall(t)), F.glow('spyout', .9), F.glow('bulb', .012 if n in ('vstava', 'zavira') else .6 if n in ('utek', 'vyber') else .3)
    for q in NOLIGHT:
        Z.light(q, 0)
    if n in ('retizek', 'otazka', 'dvere2'):
        Z.who(True, kuba=True), F.lift_quilt(0, 1), P.pose_sleeper(1, 1), F.front_door(door_chain(t), chain=1), Z.light('KubaFace', 2.0)
        P.pose_kuba('L_Kuba', **kuba_door(t))
        kuba_face('kuba_talk' if says('p2_kdo', 'p2_nemame')(t) else 'kuba_up')
    elif n in ('postel', 'alik', 'usmev'):
        Z.who(True), F.lift_quilt(0, 1), P.pose_sleeper(1, 1), F.front_door(31, chain=1)
        Z.light('SpacLight', 3.0), Z.light('SpacFace', 26)
        K.face('SpacHead', 'spac_mluvi' if says('p2_nepoustej', 'p2_alik')(t) else 'spac' if t < GRIN[0] else 'spac_usmev' if t < GRIN[1] else 'klek_usmev')
    elif n == 'vstava':
        F.front_door(0, chain=0), F.lift_quilt(0, 1)
        O['KidHair'].hide_render = True
        if t < DARK[0]:
            Z.who(True), P.pose_sleeper(1, 1), K.face('SpacHead', 'klek_usmev')
            l = neck(t)
            if l > 0:
                O['KlekKrk'].hide_render = False
                top = K.pose_neck(l)
                m = O['SpacHead'].matrix_world.copy()
                m.translation = Vector(top) + Vector((0, 0, -.02))
                O['SpacHead'].matrix_world = m
            Z.light('SpacLight', 3.0), Z.light('KlekLight', 14)
            head = np.array(O['SpacHead'].matrix_world.translation) + np.array((0, 0, .12))
            on_face('SpacFace', head, at, 1.5)
        else:
            Z.who(klek=True)
            K.pose(klek(t))
            head = np.array(O['KlekHead'].matrix_world.translation) + np.array((0, 0, .12))
            on_face('KlekFace', head, at, marks(t, ((22.7, 1.3), (25.3, 1.3), (25.9, .30), (26.38, .30), (26.6, .9))))
            Z.light('KlekLight', marks(t, ((25.0, 7), (26.0, 4.4))))
    elif n == 'utek':
        Z.who(kuba=True), F.front_door(90, chain=0), F.lift(0, 102), kuba_face('kuba_talk')
        P.pose_kuba('L_Kuba', **kuba(t))
    elif n == 'vyber':
        Z.who(kuba=True), F.front_door(90, chain=0), F.lift(0, 102), Z.landing(.55), Z.light('Schody', 22), kuba_face('kuba_talk')
        P.pose_kuba('L_Kuba', **kuba(t))
    else:
        d = door(t)
        Z.who(klek=d > 0), F.front_door(d, chain=0), Z.landing(.45), Z.light('KlekPrsty', 8), Z.light('KlekLight', 3)
        if d > 0:
            K.pose(behind_door(t))
            on_face('KlekFace', np.array(O['KlekHead'].matrix_world.translation) + np.array((0, 0, .12)), at, .35)
        if t >= LOOKS:
            F.glow('spyout', .03)


def finish(img, t):
    """The picture as it comes out of Blender -> as it is shown, still small."""
    ex, vig = grade(t)
    return (ps1.ps1_post(img, exposure=ex, vignette=vig, scale=1) * fade(t)).astype(np.uint8)


def render(raw, samples, height, frames):
    os.makedirs(raw, exist_ok=True)
    cam, M = Z.build()
    s = ps1.setup_render(samples, round(height * 9 / 16), height)
    for f in frames:
        p = os.path.join(raw, 'f%04d.png' % f)
        if os.path.exists(p) or not shot(f / FPS) or shot(f / FPS) == 'zrcadlo':
            continue
        setup(f / FPS, cam)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)


def check():
    cam, M = Z.build()
    T = np.arange(round(DARK[1] * FPS), round(SHOTS['vstava'][1] * FPS)) / FPS
    last, still, feet, hands, stretch, hits = None, 0, 0, 0, 1, {}
    moving = lambda t: any(a < t and t - 1 / FPS < b for w, _ in STEPS for a, b in w.values())
    for t in T:
        p = K.solve(klek(t))
        c, fu, _ = p['c'], None, None
        if last is not None:
            for i in range(2):                                              # a foot on the floor, a hand on a wall: if it has not left, it has not moved
                a, b = last['legs'][i], p['legs'][i]
                if not any(w['leg%d' % i][0] < t and t - 1 / FPS < w['leg%d' % i][1] for w, _ in STEPS):
                    feet = max(feet, np.abs(a['ankle'] - b['ankle']).max())
                if not any(w['arm%d' % i][0] < t and t - 1 / FPS < w['arm%d' % i][1] for w, _ in STEPS):
                    hands = max(hands, np.abs(last['arms'][i]['at'] - p['arms'][i]['at']).max())
            if not moving(t):
                still = max(still, np.abs(last['c'] - p['c']).max())
        last = p
        i = K.SHOULDER * (K.RINGS - 1)
        for k, a in enumerate(p['arms']):
            stretch = max(stretch, np.linalg.norm(a['at'] - c[int(i)]) / (sum(K.ARM) + .15))
        setup(t, cam)
        if round(t * FPS) % 2 == 0:
            for q, v in Z.touches(K.NAMES).items():
                hits.setdefault(q, []).append((round(float(t), 2), v))
    length = [np.linalg.norm(np.diff(K.solve(klek(t))['c'], axis=0), axis=1).sum() for t in (23.7, 25.2, 26.1, 26.8)]
    print('CHECK planted feet move %.6f m, planted hands %.6f m, frozen body %.6f m | arm reach at most %.2f of its length | body length %s m' % (feet, hands, still, stretch, np.round(length, 2)))
    for q, v in hits.items():
        print('CHECK', q, 'from %.2f to %.2f s, %d frames, at most %d faces' % (v[0][0], v[-1][0], len(v), max(x for _, x in v)))
    for t in np.arange(SHOTS['zavira'][0], SLAM[1], .1):
        setup(t, cam)
        q = Z.touches(K.NAMES)
        if any('Hall' in k or 'KlekHead' in k for k in q):
            print('CHECK zavira %.2f' % t, q)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check()
    else:
        fr = [range(*map(int, a.split(':'))) if ':' in a else (int(a),) for a in sys.argv[5:]]
        render(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [f for r in fr for f in r])

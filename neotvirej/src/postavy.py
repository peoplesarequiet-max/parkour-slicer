"""The people of the story: Kuba (outside and at the door), you (only ever in a mirror or a window) who lies in Kuba's bed, and the arm of Klekánice (for part 2).

People are made in their own axes: x = their left, y = the way they face, z = up from the floor under their feet."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vent_horror', 'src'))
import bpy
import numpy as np
from mathutils import Matrix, Vector
import creature as C, mother, ps1
import textures as T
import tex as X
from room import Mesh
from flat import BED

YOU, KUBA = 1.655, 1.20                                                     # heights
EYES = 1.50                                                                 # your eyes: also the height of the camera


def materials(M):
    you = dict(hair=(.17, .11, .07), fringe=.30)
    for n, a in dict(you_calm=dict(eyes=.95, worry=.5, **you), you_fear=dict(eyes=1.35, mouth=.25, worry=1.0, **you), you_side=dict(eyes=1.6, mouth=.35, worry=1.2, look=(1.0, -.5), **you)).items():
        M[n] = ps1.material(n, ps1.image(n, X.face(**a)))
    for n, a in dict(kuba_up=dict(eyes=1.4, worry=.9, cold=1), kuba_talk=dict(eyes=1.4, mouth=.5, worry=1.0, cold=1)).items():
        M[n] = ps1.material(n, ps1.image(n, X.face(skin=(.84, .65, .55), hair=(.21, .125, .07), fringe=.30, kid=True, **a)))
    for n, c, s in (('hoodie', (.90, .66, .10), 250), ('string', (.86, .84, .78), 251), ('trousers', (.15, .17, .23), 252), ('sock', (.52, .50, .47), 253), ('jacket', (.72, .13, .10), 254), ('beanie', (.13, .26, .55), 255),
                    ('scarf', (.82, .72, .30), 256), ('snowpants', (.12, .13, .17), 257), ('boot', (.24, .16, .11), 258)):
        M[n] = ps1.material(n, ps1.image(n, T.cloth(c, s) * .5 + np.array(c) * .48))
    M['pyzamo'] = ps1.material('pyzamo', ps1.image('pyzamo', T.cloth((.46, .54, .66), 260) * .5 + np.array((.46, .54, .66)) * .48))
    M['spac'] = ps1.material('spac', ps1.image('spac', X.face(eyes=1.5, worry=0, skin=(.84, .70, .62), hair=(.10, .06, .04), fringe=.34, kid=True)))
    M['yskin'] = ps1.material('yskin', ps1.image('yskin', T.cloth((.78, .58, .47), 259) * .35 + np.array((.78, .58, .47)) * .62))
    M['old'] = ps1.material('old', ps1.image('old', X.oldskin()), (.86, .86, .83))
    M['snowy'] = ps1.material('snowy', color=(.80, .84, .92))
    M['nail'] = ps1.material('nail', color=(.10, .09, .08))
    M['rag'] = ps1.material('rag', ps1.image('rag', X.rag()))
    return M


def ring(z, w, d, x=0.0, y=0.0, n=12, sq=.8):
    """One level of a body: half width, half depth, middle."""
    f = lambda q: math.copysign(abs(q) ** sq, q)
    return [(x + w * f(math.sin(a)), y + d * f(math.cos(a)), z) for a in (2 * math.pi * i / n for i in range(n))]


UV = lambda k, l: (lambda p, i, j: (i / k, j * l))


def skull(m, mat, c, k=1.0, short=1.0):
    """The head of vent_horror/mother.py, middle at c, k = size. short < 1: a small chin, so somebody young."""
    n, R = mother.N, []
    for z, w, f, b in mother.RINGS:
        r = []
        for i in range(n):
            a = 2 * math.pi * i / n
            q, s = math.cos(a), math.sin(a)
            y = (f if q > 0 else b) * math.copysign(abs(q) ** .80, q) + ({-.028: .020, .004: .009, -.112: .005}.get(z, 0) if i == 0 else 0)
            r.append((c[0] + k * w * math.copysign(abs(s) ** .85, s), c[1] + k * y, c[2] + k * z * (short if z < 0 else 1)))
        R.append(r)
    mother.loft(m, R, mat, lambda p, i, j: (.5 + (p[0] - c[0]) / k / .165, ((p[2] - c[2]) / k / (short if p[2] < c[2] else 1) + .125) / .250))


def hand(m, mat, wrist, d, up, side, k=1.0):
    """A relaxed hand: d = where the fingers point, up = the back of the hand, side = +1 if the thumb is on +(d x up)."""
    w, d, up = Vector(wrist), Vector(d).normalized(), Vector(up).normalized()
    s = d.cross(up).normalized() * side
    pal = lambda q, a, t: [tuple(w + d * q * k + s * a * k * math.cos(o) + up * t * k * math.sin(o)) for o in (2 * math.pi * i / 8 for i in range(8))]
    mother.loft(m, [pal(-.01, .024, .020), pal(.03, .036, .017), pal(.075, .040, .014), pal(.092, .034, .010)], mat, UV(5, .4), lambda p: .92)
    for i in range(4):
        b = w + (d * .085 + s * (.027 - .018 * i)) * k
        l = (.066, .076, .072, .056)[i] * k
        mother.tube(m, [b, b + d * l * .55 - up * .006 * k, b + d * l - up * .020 * k], (.0115 * k, .0108 * k, .0080 * k), mat, 5, lambda p: .86)
    b = w + (d * .028 + s * .030) * k
    mother.tube(m, [b, b + (d * .035 + s * .020) * k, b + (d * .065 + s * .018) * k], (.0115 * k, .0105 * k, .0070 * k), mat, 5, lambda p: .86)


def build_you(M, face='you_calm', name='You'):
    """Yellow hoodie, hood up. Two objects: the body, and head + hood ('YouHead', origin in the middle of the head)."""
    m, lit = Mesh(name), lambda p: .74 + .26 * min(1, max(0, (p[2] - .7) / .6))
    for s in (-1, 1):                                                       # legs and feet
        mother.loft(m, [ring(.055, .044, .046, s * .088, .0), ring(.12, .058, .062, s * .088, -.005), ring(.42, .062, .068, s * .088, .0), ring(.62, .078, .082, s * .086, .0), ring(.80, .090, .098, s * .080, -.005)], M['trousers'], UV(4, .8), lit)
        foot = lambda y, w, h_: [(s * (.090 + w), y, .002), (s * (.090 + w), y, h_ * .6), (s * (.090 + w * .5), y, h_), (s * (.090 - w * .5), y, h_), (s * (.090 - w), y, h_ * .6), (s * (.090 - w), y, .002)]
        mother.loft(m, [foot(-.060, .024, .07), foot(-.02, .036, .085), foot(.07, .040, .062), foot(.15, .040, .042), foot(.185, .020, .026)], M['sock'], UV(6, .4), lambda p: .8)
    mother.loft(m, [ring(.735, .160, .118), ring(.76, .182, .134), ring(.80, .186, .138), ring(1.00, .176, .128), ring(1.18, .190, .128), ring(1.285, .196, .112, 0, -.01), ring(1.335, .150, .088, 0, -.014), ring(1.375, .080, .068, 0, -.012)], M['hoodie'], UV(4, .6), lit)
    mother.loft(m, [[(x, y, z) for x, y, z in ((-.115, .118, .83), (.115, .118, .83), (.115, .135, .845), (-.115, .135, .845))], [(-.115, .118, .90), (.115, .118, .90), (.115, .137, .90), (-.115, .137, .90)],
                    [(-.072, .112, 1.00), (.072, .112, 1.00), (.072, .131, 1.00), (-.072, .131, 1.00)]], M['hoodie'], UV(3, .5), lambda p: .80)                                     # the pocket
    for s in (-1, 1):
        mother.tube(m, [(s * .030, .100, 1.335), (s * .036, .126, 1.25), (s * .034, .134, 1.13 + .02 * s)], (.0046, .0046, .0060), M['string'], 4)
        a = [Vector(q) for q in ((s * .150, -.01, 1.305), (s * .196, -.012, 1.262), (s * .222, -.02, 1.16), (s * .240, -.01, 1.02), (s * .236, .035, .87), (s * .226, .070, .765))]
        mother.tube(m, a, (.030, .056, .058, .052, .046, .044), M['hoodie'], 9, lit)
        d = (a[-1] - a[-2]).normalized()
        mother.tube(m, [a[-1] - d * .008, a[-1] + d * .034], (.038, .036), M['hoodie'], 9, lambda p: .62)                                                            # cuff
        hand(m, M['yskin'], a[-1] + d * .038, d + Vector((0, .10, 0)), Vector((s, .25, 0)), 1 if s < 0 else -1, .98)
    o = m.build()
    h_ = Mesh(name + 'Head')
    skull(h_, M[face], (0, .004, 0), 1.0, .86)
    mother.loft(h_, [ring(-.17, .050, .050, 0, -.015), ring(-.09, .046, .048, 0, .0)], M['yskin'], UV(6, .5), lambda p: .5)
    # the hood: rings standing up, from inside its opening round the edge to the back of the head
    up = lambda y, w, z0, z1: [(w * math.sin(a) * (1 - .10 * max(0, math.cos(a))), y - .020 * (1 - math.cos(a)) * .5, (z0 + z1) / 2 + (z1 - z0) / 2 * math.cos(a)) for a in (2 * math.pi * i / 14 for i in range(14))]
    mother.loft(h_, [up(.012, .088, -.130, .135), up(.060, .094, -.142, .142), up(.092, .102, -.152, .150), up(.088, .112, -.164, .162), up(.030, .121, -.178, .172), up(-.045, .120, -.185, .166), up(-.105, .098, -.180, .128), up(-.138, .056, -.150, .066), up(-.146, .004, -.05, -.02)],
                M['hoodie'], UV(4, .35), lambda p: 1.0 if p[1] > .075 or abs(p[0]) > .1 or p[1] < .0 else .30)
    q = h_.build()
    return o, q


def place_you(x, y, turn=0.0, look=0.0, nod=0.0, name='You'):
    """Feet at x, y. turn: 0 = facing the brother's room (+y), 180 = facing the front door and the mirror. look, nod: the head on top of that."""
    b, q = bpy.data.objects[name], bpy.data.objects[name + 'Head']
    Z = lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
    b.matrix_world = Matrix.Translation((x, y, 0)) @ Z(turn)
    q.matrix_world = Matrix.Translation((x, y, EYES)) @ Z(turn + look) @ Matrix.Rotation(math.radians(-nod), 4, 'X')


def blob(m, mat, c, rx, ry, rz, seed=0):
    """A small heap of snow."""
    g = np.random.default_rng(seed)
    w = g.uniform(.80, 1.15, 9)
    mother.loft(m, [[(c[0] + rx * w[i] * math.sin(q) * math.cos(a), c[1] + ry * w[i] * math.sin(q) * math.sin(a), c[2] + rz * math.cos(q)) for i, a in enumerate(2 * math.pi * i / 9 for i in range(9))] for q in np.linspace(.05, 2.2, 5)], mat, UV(3, .4), lambda p: 1.0)


def build_kuba(M, face='kuba_up', name='X_Kuba', snow=False):
    """Seven years old, dressed for the snow. Body with its origin at the feet, head with its origin in the neck. pose_kuba() moves him."""
    m, lit, parts = Mesh(name), lambda p: .70 + .30 * min(1, max(0, p[2] / .8)), {}

    def part(key, make):
        a = len(m.v)
        make()
        parts[key] = (a, len(m.v))
    for i, s in enumerate((-1, 1)):
        part(('leg', i), lambda: mother.loft(m, [ring(.10, .050, .055, s * .070), ring(.30, .058, .064, s * .070), ring(.50, .072, .080, s * .066)], M['snowpants'], UV(4, .7), lit))
        foot = lambda y, w, h_: [(s * (.072 + w), y, .0), (s * (.072 + w), y, h_ * .7), (s * (.072 + w * .5), y, h_), (s * (.072 - w * .5), y, h_), (s * (.072 - w), y, h_ * .7), (s * (.072 - w), y, .0)]
        part(('boot', i), lambda: mother.loft(m, [foot(-.065, .036, .14), foot(-.03, .046, .16), foot(.04, .046, .14), foot(.07, .046, .080), foot(.135, .038, .056), foot(.150, .022, .030)], M['boot'], UV(6, .4), lambda p: .8))
    a0 = len(m.v)
    mother.loft(m, [ring(.455, .120, .100), ring(.48, .152, .124), ring(.55, .158, .130), ring(.565, .146, .118), ring(.66, .160, .130), ring(.675, .146, .116), ring(.77, .158, .122), ring(.785, .146, .110), ring(.865, .140, .096), ring(.905, .070, .062)], M['jacket'], UV(4, .4), lit)   # puffy: it swells between the seams
    m.box((-.004, .118, .49), (.004, .134, .86), M['string'], .2)           # zip
    mother.loft(m, [ring(.862, .098, .088, 0, .006), ring(.890, .106, .098, 0, .010), ring(.930, .092, .088, 0, .010), ring(.955, .070, .070, 0, .006)], M['scarf'], UV(3, .5), lambda p: .9)
    mother.loft(m, [[(-.075, .100, .885), (-.030, .110, .885), (-.030, .130, .88), (-.075, .122, .88)], [(-.082, .128, .72), (-.034, .134, .72), (-.034, .150, .72), (-.082, .144, .72)]], M['scarf'], UV(3, .8), lambda p: .85)
    if snow:
        for i, (c, r) in enumerate((((-.095, .0, .880), (.060, .058, .022)), ((.100, -.005, .876), (.055, .060, .020)), ((.0, .098, .905), (.050, .026, .014)), ((-.060, -.030, .895), (.050, .050, .018)), ((.070, .126, .672), (.036, .014, .012)), ((-.095, .108, .568), (.040, .018, .012)))):
            blob(m, M['snowy'], c, *r, seed=i)
    parts['trunk'] = (a0, len(m.v))
    for i, s in enumerate((-1, 1)):
        def arm():
            a = [Vector(q) for q in ((s * .110, 0, .850), (s * .152, 0, .822), (s * .190, -.005, .74), (s * .205, .015, .62), (s * .190, .060, .50))]
            mother.tube(m, a, (.026, .046, .054, .050, .042), M['jacket'], 9, lit)
            d = (a[-1] - a[-2]).normalized()
            mother.tube(m, [a[-1] - d * .005, a[-1] + d * .03, a[-1] + d * .085, a[-1] + d * .105], (.032, .040, .036, .012), M['beanie'], 7, lambda p: .85)       # mittens
            mother.tube(m, [a[-1] + d * .02 + Vector((0, .02, 0)), a[-1] + d * .055 + Vector((-s * .012, .048, 0))], (.017, .011), M['beanie'], 5, lambda p: .85)
        part(('arm', i), arm)
    o = m.build()
    KUBAS[name] = parts, np.array([tuple(p) for p in m.v], float)
    h_, k = Mesh(name + 'Head'), 1.0
    c = (0, .012, .108)
    skull(h_, M[face], c, k, .74)
    cap = lambda z, w, f, b: [(c[0] + k * w * math.sin(a), c[1] + k * (f if math.cos(a) > 0 else b) * math.cos(a), c[2] + k * z) for a in (2 * math.pi * i / 14 for i in range(14))]
    mother.loft(h_, [cap(.034, .083, .093, .104), cap(.030, .091, .101, .112), cap(.072, .091, .100, .112), cap(.076, .084, .093, .104), cap(.110, .070, .076, .088), cap(.138, .040, .042, .052), cap(.146, .004, .004, .004)], M['beanie'], UV(4, .4), lambda p: 1.0)
    p = Vector((0, c[1] - .006, c[2] + k * .165))
    mother.loft(h_, [[tuple(p + Vector((.034 * math.sin(q) * math.cos(a), .034 * math.sin(q) * math.sin(a), .034 * math.cos(q)))) for a in (2 * math.pi * i / 7 for i in range(7))] for q in np.linspace(.05, 3.09, 5)], M['scarf'], UV(3, .4))
    if snow:                                                                # part 2 sees him from behind: hair, or his face would be on both sides
        mother.loft(h_, [cap(z, w, -.022, b) for z, w, b in ((-.078, .066, .082), (-.040, .084, .099), (.0, .0905, .108), (.040, .0905, .110))], M['hair'], UV(5, .3), lambda p: .85)
        for i, (q, r) in enumerate((((0, -.010, .136), (.062, .066, .016)), ((.052, .040, .112), (.036, .036, .012)), ((-.060, .020, .100), (.030, .036, .014)), ((-.030, .100, .078), (.030, .012, .010)), ((.040, .098, .080), (.024, .012, .009)), ((0, -.006, .196), (.028, .028, .010)))):
            blob(h_, M['snowy'], (q[0], c[1] + q[1], c[2] + q[2]), *r, seed=10 + i)
    return o, h_.build()


KUBAS = {}
HIP, KNEE, ANKLE = .50, .30, .10
STAND = ((-.070, 0, 0, 0), (.070, 0, 0, 0))                                 # both feet: x, y, height, pitch (toe down = +)


def turnx(a):
    """Rotation about x, degrees: something that hangs down swings forward (+y)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array(((1, 0, 0), (0, c, -s), (0, s, c)))


def pose_kuba(name, x, y, z, turn=0.0, look=0.0, up=0.0, feet=STAND, arms=(0, 0), lean=0.0):
    """Feet are given on the ground in his own axes, the legs follow (two bones). lean: forward, degrees. Returns how far the worst leg is stretched (1 = straight)."""
    parts, base = KUBAS[name]
    v = base.copy()
    leg = HIP - ANKLE
    need, boots, up_ = [], [], []
    for i, (fx, fy, fz, pitch) in enumerate(feet):
        s = -1 if i == 0 else 1
        a, b = parts[('boot', i)]
        q = (base[a:b] - np.array((s * .070, 0, ANKLE))) @ turnx(-pitch).T
        fz = max(fz, -ANKLE - q[:, 2].min()) if pitch else fz               # he rolls over the toe or the heel, they do not sink in
        boots.append(q), up_.append(fz)
        dx = math.hypot(fx - s * .070, fy)
        need.append(HIP - (fz + ANKLE + math.sqrt(max(0, (leg * .995) ** 2 - dx * dx))))
    drop = max(0, *need)                                                    # the hips sink until both feet can stay where they are
    worst = 0
    for i, (fx, fy, fz, pitch) in enumerate(feet):
        s = -1 if i == 0 else 1
        A, H_ = np.array((fx, fy, up_[i] + ANKLE)), np.array((s * .070, 0, HIP - drop))
        d = A - H_
        l = np.linalg.norm(d)
        worst = max(worst, l / leg)
        e = d / l
        p = np.array((0, 1, 0)) - e * e[1]
        K = (A + H_) / 2 + p / np.linalg.norm(p) * math.sqrt(max(0, (leg / 2) ** 2 - (l / 2) ** 2))
        a, b = parts[('leg', i)]
        q = base[a:b].reshape(3, 12, 3)
        tilt = lambda u: turnx(math.degrees(math.atan2(u[1], -u[2])))
        for r, c, u in ((0, A, A - K), (1, K, A - H_), (2, H_, K - H_)):
            c0 = np.array((s * (.070 if r < 2 else .066), 0, (ANKLE, KNEE, HIP)[r]))
            v[a + 12 * r:a + 12 * r + 12] = (q[r] - c0) @ tilt(u).T + c
        a, b = parts[('boot', i)]
        v[a:b] = boots[i] + A
    R, hip = turnx(-lean), np.array((0, 0, HIP))
    for i, s in enumerate((-1, 1)):
        a, b = parts[('arm', i)]
        sh = np.array((s * .130, 0, .830))
        v[a:b] = (v[a:b] - sh) @ turnx(arms[i]).T + sh
    for key in ('trunk', ('arm', 0), ('arm', 1)):
        a, b = parts[key]
        v[a:b] = (v[a:b] - hip) @ R.T + hip - np.array((0, 0, drop))
    o, q = bpy.data.objects[name], bpy.data.objects[name + 'Head']
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
    o.data.update()
    Z = lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
    o.matrix_world = Matrix.Translation((x, y, z)) @ Z(turn)
    n = (np.array((0, 0, .925)) - hip) @ R.T + hip - np.array((0, 0, drop))
    q.matrix_world = Matrix.Translation((x, y, z)) @ Z(turn) @ Matrix.Translation(tuple(n)) @ Z(look) @ Matrix.Rotation(math.radians(up), 4, 'X')
    return worst


def gait(t, t0, step, n, dist, lift=.05, over=1.0):
    """Walks straight ahead: n steps of `step` seconds over `dist` metres, from t0 on. Returns how far he is, and both feet relative to him.
    A foot is either planted (it does not move at all) or in the air. over > 1: he runs, both feet can be up."""
    q, r = (t - t0) / step, 1.2                                             # r: steps it takes to get going, and to stop

    def body(q):
        q = min(max(q, 0), n)
        v = dist / (n - r)
        return v * q * q / 2 / r if q < r else dist - v * (n - q) ** 2 / 2 / r if q > n - r else v * (q - r / 2)
    k, s = min(max(q, 0), n), body(q)
    feet = []
    for i in range(2):
        at, h_, pitch = 0.0, 0.0, 0.0
        for j in range(i, n + 1, 2):                                        # step j is made by foot j % 2 
            a, land = t0 + (j - (over - 1)) * step, body(j + 2 - over / 2) if j < n - 1 else dist      # it comes down where he will be halfway through this step
            b = t0 + (j + 1) * step
            if t >= b:
                at = land
            elif t > a:
                u = (t - a) / (b - a)
                w = u * u * (3 - 2 * u)
                h_, pitch = lift * math.sin(math.pi * u), 28 * math.sin(2 * math.pi * u) * (1 if u < .5 else .5)
                at = at + (land - at) * w
        feet.append(((-.070, .070)[i], at - s, h_, pitch))
    swing = 24 * math.sin(math.pi * (k + .5)) * min(1, k, n - k) if 0 < k < n else 0
    return s, feet, (swing, -swing)


def build_grip(M, name='MojeRuka'):
    """Your right hand round the handset, in the axes of the handset (x = away from the wall, y = right, z = up), and the yellow sleeve."""
    m, V = Mesh(name), Vector
    lit = lambda p: .90
    pal = lambda c, a, b, tilt: [(c[0] + b * math.cos(o), c[1] + a * math.sin(o) * tilt, c[2] + a * math.sin(o)) for o in (2 * math.pi * i / 10 for i in range(10))]
    mother.loft(m, [pal((.074, .150, -.062), .025, .021, .5), pal((.068, .118, -.040), .031, .021, .4), pal((.064, .078, -.014), .041, .019, .3), pal((.063, .046, .004), .040, .014, .2)], M['yskin'], UV(5, .4), lit)
    for i, z in enumerate((.031, .012, -.007, -.026)):
        k = (1, 1.06, 1, .86)[i]
        mother.tube(m, [V((.063, .052, z)), V((.071, .016, z + .008)), V((.062, -.020 * k, z + .012)), V((.040, -.030 * k, z + .010))], (.0115 * k, .0112 * k, .0100 * k, .0070 * k), M['yskin'], 6, lit)
    mother.tube(m, [V((.060, .092, -.004)), V((.052, .060, .034)), V((.050, .040, .062)), V((.052, .030, .084))], (.015, .0135, .0115, .0075), M['yskin'], 6, lit)
    mother.tube(m, [V((.076, .150, -.062)), V((.080, .164, -.074)), V((.105, .200, -.108)), V((.190, .290, -.200)), V((.330, .420, -.360))], (.032, .040, .042, .050, .058), M['hoodie'], 10, lit)
    return m.build()


SEAT = (.24, BED[2] + .47, BED[4] + .10)                                # his hips on the mattress
NECK = .40


def build_sleeper(M):
    """Who lies in Kuba's bed, from the waist up, in his pyjamas: 'Spac' with its origin in the hips, 'SpacHead' in the neck. Both face +y."""
    m, lit = Mesh('Spac'), lambda p: .80 + .20 * min(1, max(0, p[2] / .4))
    mother.loft(m, [ring(-.05, .098, .078), ring(.08, .104, .080), ring(.22, .112, .082), ring(.32, .122, .078), ring(.375, .088, .062), ring(.41, .036, .036)], M['pyzamo'], UV(4, .4), lit)
    for s in (-1, 1):
        mother.tube(m, [Vector(q) for q in ((s * .085, 0, .352), (s * .135, 0, .315), (s * .158, .012, .20), (s * .145, .070, .075), (s * .090, .150, .040))], (.022, .036, .034, .028, .024), M['pyzamo'], 8, lit)
        hand(m, M['yskin'], (s * .090, .150, .040), (-s * .5, .85, -.15), (0, .15, 1), -s, .62)
    mother.tube(m, [Vector((0, 0, .39)), Vector((0, .004, .45))], (.034, .034), M['yskin'], 8, lit)
    q = Mesh('SpacHead')
    c = (0, .012, .108)
    skull(q, M['spac'], c, 1.0, .74)
    cap = lambda z, w, f, b: [(c[0] + w * math.sin(a), c[1] + (f if math.cos(a) > 0 else b) * math.cos(a), c[2] + z) for a in (2 * math.pi * i / 14 for i in range(14))]
    mother.loft(q, [cap(-.055, .080, -.030, .092), cap(-.010, .092, -.012, .106), cap(.040, .096, .070, .110), cap(.052, .095, .101, .110), cap(.090, .084, .088, .098), cap(.120, .054, .056, .064), cap(.132, .004, .004, .004)], M['hair'], UV(5, .3), lambda p: .85)
    return m.build(), q.build()


def pose_sleeper(up, turn):
    """up: 0 = lies on his side with his back to the hall, 1 = sits. turn: 1 = his head has turned to you."""
    Rm = lambda a, x: Matrix.Rotation(math.radians(a), 4, x)
    # he lies facing the window (+y) and ends up facing the foot of the bed (-x)
    b = Matrix.Translation(SEAT) @ Rm(90 * (1 - up), 'Y') @ Rm(90 * up, 'Z')
    bpy.data.objects['Spac'].matrix_world = b
    bpy.data.objects['SpacHead'].matrix_world = b @ Matrix.Translation((0, 0, NECK)) @ Rm(84 * turn, 'Z') @ Rm(-6 * turn, 'X')


HAND = 1.42                                                                 # her hands are nearly half as big again as yours
FINGER = 1.30                                                               # and the fingers longer still


def arm_verts(P, at, fwd, nrm, side=1, curl=C.FLAT, spread=1.15, size=HAND, finger=FINGER):
    """P: shoulder and every elbow in between (she has too many), the wrist follows from the hand. Returns a creature.Builder: material 0 = skin, 1 = rag."""
    b, V = C.Builder(), lambda q: np.asarray(q, float)
    at, nrm = V(at), C.unit(V(nrm))
    fwd = C.ortho(V(fwd), nrm)
    wr = at - fwd * .016 * size + nrm * .030 * size
    J = [V(q) for q in P] + [wr]
    ctr, rad, col = [], [], []
    for i in range(len(J) - 1):                                             # thin bones, thick joints, a little flesh below each joint
        d = J[i + 1] - J[i]
        w = 1.0 - .10 * i
        for t, r, s in ((.0, .062, .62), (.045, .046, .60), (.11, .031, .85), (.30, .041, 1), (.60, .028, .95), (.93, .034, .75)):
            ctr.append(J[i] + d * t), rad.append(r * w), col.append((s, s, s))
    ctr.append(wr), rad.append(.026), col.append((.70, .67, .67))
    ctr = np.array(ctr)
    tn = np.gradient(ctr, axis=0)
    fa = [C.ortho(V((1, .1, .05)), C.unit(tn[0]))]
    for q in tn[1:]:                                                        # carried along, so that the skin does not twist at the elbows
        fa.append(C.ortho(fa[-1], C.unit(q)))
    fb = [np.cross(C.unit(q), a) for q, a in zip(tn, fa)]
    b.tube(ctr, fa, fb, rad, rad, 0, 8, col, 0, 9)
    k0 = len(b.v)
    C.hand(b, at, fwd, nrm, side, curl, spread)
    for k in range(k0, len(b.v)):                                           # bigger, and stretched along the fingers
        q = b.v[k] - at
        f, h_ = np.dot(q, fwd), np.dot(q, nrm)
        b.v[k] = at + (q - fwd * f) * size + fwd * f * size * (finger if f > .09 else 1) + fwd * (.09 * size * (1 - finger) if f > .09 else 0)
    # a rag of a sleeve, torn at the end
    d, e = J[1] - J[0], []
    for q in (-.05, .22, .50, .74):
        e.append(J[0] + d * q)
    u = C.unit(d)
    sa = C.ortho(V((1, .1, .05)), u)
    sb = np.cross(u, sa)
    k0 = len(b.v)
    b.tube(e, [sa] * 4, [sb] * 4, (.056, .058, .062, .070), (.050, .054, .060, .072), 1, 9, [(.9, .9, .9)] * 3 + [(.6, .6, .6)], 0, 2, caps=(False, False))
    for i in range(9):
        b.v[k0 + 27 + i] = b.v[k0 + 27 + i] + d * (.13 * math.sin(i * 2.7) + .04 * math.sin(i * 5.1)) - V((0, 0, .02 * (i % 2)))
    return b


def build_arm(M, *pose, name='Ruka', **kw):
    b = arm_verts(*pose, **kw)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in b.v], [], b.f)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
    c = np.ones((len(b.v), 4), np.float32)
    c[:, :3] = b.c
    me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    for n in ('old', 'rag'):
        me.materials.append(M[n])
    me.polygons.foreach_set('material_index', b.m)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


# ---- how the arm comes: it is folded away under the blanket, then three bursts. Between them it does not move at all.
REST = dict(joints=((.50, 5.50, .50), (.50, 5.47, .50), (.51, 5.45, .50), (.51, 5.43, .50)), at=(.52, 5.42, .485), fwd=(0, -1, 0), nrm=(0, 0, -1), curl=(-30, -50, -60), spread=.4)
THROUGH = dict(joints=((.50, 5.50, .50), (.56, 4.90, .74), (.44, 4.35, .98), (.52, 3.80, 1.18)), at=(.54, 2.98, 1.30), fwd=(.05, -1, .25), nrm=(0, -.25, -1), curl=(-10, -20, -25), spread=.6)      # out through the open door, palm up, so that it can grab the wall above it
OVER_DOOR = dict(joints=((.50, 5.50, .50), (.60, 4.80, .78), (.38, 4.05, 1.12), (.50, 3.02, 1.66)), at=(.55, 3.372, 2.085), fwd=(.10, 0, 1), nrm=(0, -1, 0), curl=C.FLAT, spread=1.5)      # the hand slaps on the wall above his door
CEILING = dict(joints=((.50, 5.50, .50), (.61, 4.66, .73), (.36, 3.78, 1.36), (.50, 2.92, 2.06)), at=(.40, 2.12, 2.532), fwd=(.12, -1, 0), nrm=(0, 0, -1), curl=C.FLAT, spread=1.5)
BESIDE = dict(joints=((.50, 5.50, .50), (.62, 4.62, .72), (.33, 3.72, 1.40), (.60, 2.50, 2.24)), at=(1.10, 1.16, 1.83), fwd=(.12, -.22, -1), nrm=(-.10, .95, -.25), curl=(8, -14, -24), spread=1.7)
CLOSED = dict(BESIDE, curl=(-8, -42, -58), spread=.7)


def between(a, b, k, away=(0, 0, 0)):
    """One pose of the arm on its way to another. away: how far it swings clear of the walls halfway."""
    mix = lambda p, q: tuple(np.asarray(p, float) * (1 - k) + np.asarray(q, float) * k)
    out = {n: mix(a[n], b[n]) for n in ('at', 'fwd', 'nrm', 'curl')}
    out['at'] = tuple(np.add(out['at'], np.multiply(away, math.sin(math.pi * k))))
    out['spread'] = a['spread'] * (1 - k) + b['spread'] * k
    out['joints'] = [mix(p, q) for p, q in zip(a['joints'], b['joints'])]
    if np.linalg.norm(out['nrm']) < .2:
        out['nrm'] = b['nrm']
    return out


def arm_pose(p):
    return arm_verts(p['joints'], p['at'], p['fwd'], p['nrm'], side=-1, curl=p['curl'], spread=p['spread'])


def pose_arm(p, name='Ruka'):
    b = arm_pose(p)
    o = bpy.data.objects[name]
    o.data.vertices.foreach_set('co', np.array(b.v, np.float32).ravel())
    o.data.update()
    return b

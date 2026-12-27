"""Who dances: eight townspeople, the clerk who cannot dance, and the monster."""
import importlib.util, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'vent_horror', 'src')]
import numpy as np
from mathutils import Vector
import mother, ps1
import textures as T
from figure import Figure
sys.path.append(os.path.join(HERE, '..', '..', 'neotvirej', 'src'))
import tex as X

FACE = 1.62                                                                 # big heads, hands and feet: this is watched on a phone
UV = lambda k, l: (lambda p, i, j: (i / k, j * l))


def ring(z, w, d, x=0.0, y=0.0, n=12, sq=.8):
    f = lambda q: math.copysign(abs(q) ** sq, q)
    return [(x + w * f(math.sin(a)), y + d * f(math.cos(a)), z) for a in (2 * math.pi * i / n for i in range(n))]


def cloth(M, name, c, seed=1, stripes=None):
    if name not in M:
        a = T.cloth(c, seed) * .45 + np.array(c) * .55
        if stripes:
            stripes(a)
        M[name] = ps1.material(name, ps1.image(name, a))
    return M[name]


def face(M, name, moustache=None, beard=None, glasses=False, wrinkles=False, **k):
    """X.face with something drawn on it. 64 x 64, row 0 = top of the head."""
    a = np.array(X.face(**k))
    y, x = np.mgrid[0:64, 0:64]
    if wrinkles:
        for r in (21, 24):
            a[r, 22:42] *= .82
    if beard is not None:
        a[(y > 44) & ((x - 31.5) ** 2 / 440 + (y - 45) ** 2 / 330 < 1) & ~((abs(x - 31.5) < 5) & (y > 45) & (y < 49))] = beard
    if moustache is not None:
        a[(y > 41 + abs(x - 31.5) * .16) & (y < 45.5 + abs(x - 31.5) * .22) & (abs(x - 31.5) < 11)] = moustache
    if glasses:
        for c in (22.5, 40.5):
            r = np.hypot(x - c, (y - 32) * 1.1)
            a[(r > 6.4) & (r < 8.2)] = (.08, .08, .10)
        a[31:33, 30:34] = (.08, .08, .10)
    M[name] = ps1.material(name, ps1.image(name, a))
    return M[name]


def skull(m, mat, c, k):
    n, R = mother.N, []
    for z, w, f, b in mother.RINGS:
        r = []
        for i in range(n):
            a = 2 * math.pi * i / n
            q, s = math.cos(a), math.sin(a)
            y = (f if q > 0 else b) * math.copysign(abs(q) ** .80, q) + ({-.028: .020, .004: .009, -.112: .005}.get(z, 0) if i == 0 else 0)
            r.append((c[0] + k * w * math.copysign(abs(s) ** .85, s), c[1] + k * y, c[2] + k * z * (.86 if z < 0 else 1)))
        R.append(r)
    mother.loft(m, R, mat, lambda p, i, j: (.5 + (p[0] - c[0]) / k / .165, ((p[2] - c[2]) / k / (.86 if p[2] < c[2] else 1) + .125) / .250))


def person(M, name, tall, skin, face_, top, legs, shoes, wide=1.0, extra=None, sleeves=True, trouser=1.0):
    """tall: in metres. skin, top, legs, shoes: materials. extra(figure, k, head) adds what makes them them."""
    k = tall / 1.75
    d = dict(ankle=.085 * k, leg=.76 * k, hip=.098 * k, waist=1.02 * k, shoulder=1.355 * k, sw=.205 * k * wide ** .5, arm=.56 * k, neck=1.43 * k, foot=.27 * k, toe=.212 * k, body=(.225 * k * wide ** .7, .185 * k * wide), eye=(.045 * FACE, .165 * FACE, .115 * FACE))
    f = Figure(name, d)
    lit = lambda p: .72 + .28 * min(1, max(0, p[2] / (1.1 * k)))
    z = d['ankle'] + d['leg']
    spine = lambda p: (lambda w: [('chest', w), ('pelvis', 1 - w)])(float(np.clip((p[2] - z - .06 * k) / (.18 * k), 0, 1)))
    w = wide
    f.part(spine, lambda m: mother.loft(m, [ring(z - .10 * k, .10 * k * w, .09 * k * w), ring(z - .05 * k, .168 * k * w, .125 * k * w), ring(z + .06 * k, .168 * k * w, .128 * k * w)], legs, UV(4, .5), lit))
    f.part(spine, lambda m: mother.loft(m, [ring(z + .01 * k, .172 * k * w, .134 * k * w), ring(z + .05 * k, .180 * k * w, .140 * k * w), ring(z + .18 * k, .172 * k * w, .134 * k * w), ring(z + .34 * k, .192 * k * w ** .7, .130 * k),
                                            ring(z + .47 * k, .205 * k * w ** .5, .112 * k), ring(z + .53 * k, .150 * k, .092 * k), ring(z + .575 * k, .070 * k, .064 * k)], top, UV(4, .5), lit))
    for s, q in (('L', -1), ('R', 1)):
        f.limb('leg', s, [(-.06, .070 * k, .080 * k), (.04, .092 * k * trouser, .100 * k * trouser), (.25, .086 * k * trouser, .092 * k * trouser), (.43, .074 * k * trouser, .080 * k * trouser), (.5, .072 * k * trouser, .080 * k * trouser), (.57, .070 * k * trouser, .076 * k * trouser), (.80, .066 * k * trouser, .070 * k * trouser), (.97, .068 * k * trouser, .072 * k * trouser), (1.0, .045 * k, .05 * k)], legs, (4, 1.6), lit)
        x = q * d['hip']
        foot = lambda y, a, h: [(x + e, y * k, u) for e, u in ((a * k, 0), (a * k, h * .6 * k), (a * .5 * k, h * k), (-a * .5 * k, h * k), (-a * k, h * .6 * k), (-a * k, 0))]
        f.part('foot' + s, lambda m: mother.loft(m, [foot(-.095, .036, .085), foot(-.06, .054, .115), foot(.03, .058, .100), foot(.12, .064, .070), foot(.19, .052, .050), foot(.215, .026, .030)], shoes, UV(6, .4), lambda p: .85))
        a = top if sleeves else skin
        f.limb('arm', s, [(-.09, .030 * k, .034 * k), (-.03, .062 * k, .066 * k), (.10, .068 * k, .070 * k), (.42, .055 * k, .058 * k), (.52, .053 * k, .056 * k), (.62, .052 * k, .054 * k), (.93, .046 * k, .048 * k), (.96, .034 * k, .036 * k)], a, (4, 1.6), lit)
        hx, hz, hk = q * d['sw'], d['shoulder'] - d['arm'], 1.38 * k
        pal = lambda u, a, t: [(hx + t * hk * math.sin(o), a * hk * math.cos(o), hz - u * hk) for o in (2 * math.pi * i / 8 for i in range(8))]

        def hand(m):
            mother.loft(m, [pal(-.02, .024, .020), pal(.03, .038, .020), pal(.075, .042, .018), pal(.10, .036, .014)], skin, UV(5, .4), lambda p: .95)
            for i in range(4):
                b = Vector((hx, (.028 - .019 * i) * hk, hz - .090 * hk))
                a0 = len(m.v)
                mother.tube(m, [b, b + Vector((-q * .006, 0, -.032)) * hk, b + Vector((-q * .020, 0, -(.064, .072, .068, .054)[i])) * hk], (.0125 * hk, .0118 * hk, .0088 * hk), skin, 5, lambda p: .9)
                f.finger(s, i, b, a0)
            b = Vector((hx, .032 * hk, hz - .028 * hk))
            mother.tube(m, [b, b + Vector((0, .022, -.030)) * hk, b + Vector((0, .026, -.060)) * hk], (.013 * hk, .012 * hk, .008 * hk), skin, 5, lambda p: .9)
        f.part('hand' + s, hand)
    h = FACE * k ** .35
    c = Vector((0, .012, d['neck'] + .125 * h))
    f.part('head', lambda m: (mother.loft(m, [ring(d['neck'] - .07 * k, .056 * k, .054 * k), ring(d['neck'] + .07 * h, .050 * h, .050 * h)], skin, UV(6, .5), lambda p: .7), skull(m, face_, c, h)))
    f.d['eye'] = (.055 * h, .150 * h, .125 * h)
    if extra:
        extra(f, k, h, c, lit, z)
    return f.build()


# ---------------------------------------------------------------- what they wear
def cap(f, mat, c, h, rows, n=14):
    """rows: (height, half width, front, back) round the middle of the head, for a head of size 1"""
    f.part('head', lambda m: mother.loft(m, [[(c[0] + h * w * math.sin(a), c[1] + h * (fr if math.cos(a) > 0 else bk) * math.cos(a), c[2] + h * z) for a in (2 * math.pi * i / n for i in range(n))] for z, w, fr, bk in rows], mat, UV(5, .3), lambda p: .92))


HAIR = [(-.030, .086, -.030, .100), (.020, .092, .020, .108), (.045, .093, .092, .110), (.085, .084, .090, .098), (.118, .056, .062, .068), (.134, .004, .004, .004)]
LONG = [(-.165, .098, -.045, .110), (-.090, .104, -.035, .116), (-.010, .098, -.018, .112), (.040, .097, .094, .112), (.088, .086, .092, .100), (.120, .058, .064, .070), (.137, .004, .004, .004)]


def crowd(M):
    """-> {name: Figure}"""
    sk = lambda n, c: cloth(M, n, c, 31)
    A, C, D = sk('sk1', (.86, .64, .52)), sk('sk2', (.80, .58, .46)), sk('sk3', (.90, .72, .62))
    scared = dict(eyes=1.45, worry=1.1, mouth=.30)
    F = {}

    def stripes(a):
        a[:, 14:16] = a[:, 18:20] = (.92, .92, .92)
    blue = cloth(M, 'teplaky', (.10, .22, .62), 5, stripes)

    # the man in the blue tracksuit, with socks in slippers
    def tepl(f, k, h, c, lit, z):
        cap(f, cloth(M, 'hneda', (.24, .14, .08), 7), c, h, [(q - .004, a, b, e) for q, a, b, e in HAIR])
        f.part('chest', lambda m: m.box((-.007 * k, .118 * k, z + .20 * k), (.007 * k, .146 * k, z + .52 * k), M['bila'], 9))
        f.part('head', lambda m: mother.loft(m, [ring(f.d['neck'] - .01 * k, .098 * k, .092 * k), ring(f.d['neck'] + .035 * k, .088 * k, .086 * k)], blue, UV(4, .5)))
    M['bila'] = cloth(M, 'bila', (.90, .90, .88), 8)
    F['teplak'] = person(M, 'Teplak', 1.80, C, face(M, 'f_tepl', moustache=(.22, .13, .07), skin=(.80, .58, .46), hair=(.24, .14, .08), fringe=.10, **scared), blue, blue, M['bila'], 1.18, tepl)

    # grandma: a red scarf with dots, an apron
    dots = lambda a: a.__setitem__((slice(2, None, 8), slice(2, None, 8)), (.95, .93, .88))

    def dots2(a):
        for dy in (0, 1):
            for dx in (0, 1):
                a[2 + dy::8, 2 + dx::8] = (.95, .93, .88)

    def flowers(a):
        r = np.random.default_rng(4)
        for y, x in r.integers(0, 31, (26, 2)):
            a[y:y + 2, x:x + 2] = ((.95, .85, .30), (.90, .35, .45), (.92, .92, .90))[int(r.integers(3))]
    red, dress = cloth(M, 'satek', (.80, .10, .12), 9, dots2), cloth(M, 'zastera', (.16, .36, .52), 10, flowers)

    def bab(f, k, h, c, lit, z):
        cap(f, red, c, h, [(-.150, .070, .040, .100), (-.110, .100, .050, .118), (-.030, .106, .030, .122), (.035, .106, .070, .122), (.062, .102, .106, .120), (.100, .086, .092, .100), (.130, .052, .056, .062), (.146, .004, .004, .004)])
        skirt(f, k, z, dress, lit, .34, 1.30)
    F['babicka'] = person(M, 'Babicka', 1.52, D, face(M, 'f_bab', glasses=True, wrinkles=True, skin=(.88, .70, .60), hair=(.75, .74, .72), fringe=.0, **scared), dress, cloth(M, 'puncochy', (.52, .40, .32), 11), cloth(M, 'backory', (.36, .18, .30), 12), 1.18, bab)

    # the girl with pink hair and a green hoodie
    def holka(f, k, h, c, lit, z):
        cap(f, cloth(M, 'ruzova', (.95, .30, .58), 13), c, h, LONG)
    F['holka'] = person(M, 'Holka', 1.66, D, face(M, 'f_hol', skin=(.90, .72, .62), hair=(.95, .30, .58), fringe=.26, **scared), cloth(M, 'zelena', (.16, .70, .42), 14), cloth(M, 'cerna', (.13, .13, .18), 15), cloth(M, 'bila2', (.92, .92, .92), 16), .92, holka, trouser=.95)

    # the policeman
    def pol(f, k, h, c, lit, z):
        n = cloth(M, 'policie', (.10, .14, .30), 17)
        cap(f, n, c, h, [(.050, .098, .106, .114), (.090, .100, .108, .114), (.105, .124, .134, .130), (.135, .118, .126, .122), (.150, .004, .004, .004)])
        cap(f, cloth(M, 'cerna', (.13, .13, .18), 15), c, h, [(.046, .092, .150, -.02), (.060, .092, .152, -.02)])
        f.part('head', lambda m: m.box((c[0] - .022 * h, c[1] + .118 * h, c[2] + .085 * h), (c[0] + .022 * h, c[1] + .136 * h, c[2] + .125 * h), M['zlata'], 9))
        y = cloth(M, 'vesta', (.86, .95, .10), 18)
        f.part(lambda p: (lambda w: [('chest', w), ('pelvis', 1 - w)])(float(np.clip((p[2] - z - .06 * k) / (.18 * k), 0, 1))),
               lambda m: mother.loft(m, [ring(z + .06 * k, .200 * k, .156 * k), ring(z + .20 * k, .192 * k, .150 * k), ring(z + .36 * k, .206 * k, .144 * k), ring(z + .45 * k, .185 * k, .130 * k)], y, UV(4, .5), lit))
        f.part('chest', lambda m: mother.loft(m, [ring(z + .235 * k, .204 * k, .158 * k), ring(z + .275 * k, .206 * k, .158 * k)], M['bila'], UV(4, .5)))
    M['zlata'] = ps1.material('zlata', color=(.95, .72, .20))
    F['policajt'] = person(M, 'Policajt', 1.84, A, face(M, 'f_pol', skin=(.86, .64, .52), hair=(.14, .10, .08), fringe=.0, **scared), cloth(M, 'policie', (.10, .14, .30), 17), cloth(M, 'policie', (.10, .14, .30), 17), cloth(M, 'cerna', (.13, .13, .18), 15), 1.06, pol)

    # the cook from the pub
    def kuch(f, k, h, c, lit, z):
        cap(f, M['bila'], c, h, [(.045, .096, .104, .112), (.120, .098, .106, .114), (.135, .128, .134, .138), (.195, .138, .142, .146), (.235, .100, .104, .108), (.245, .004, .004, .004)])
        f.part(lambda p: (lambda w: [('chest', w), ('pelvis', 1 - w)])(float(np.clip((p[2] - z - .06 * k) / (.18 * k), 0, 1))),
               lambda m: m.grid((-.14 * k, .200 * k, z - .26 * k), (.28 * k, 0, 0), (0, -.012 * k, .62 * k), M['bila'], .12 * k, (0, 0, 1, 2)))
    F['kuchar'] = person(M, 'Kuchar', 1.76, A, face(M, 'f_kuc', beard=(.42, .20, .08), skin=(.88, .62, .50), hair=(.42, .20, .08), fringe=.0, **scared), cloth(M, 'kosile', (.72, .30, .16), 19), cloth(M, 'kostka', (.24, .24, .27), 20), cloth(M, 'cerna', (.13, .13, .18), 15), 1.30, kuch)

    # the schoolboy: a yellow cap, a big backpack
    def skol(f, k, h, c, lit, z):
        y = cloth(M, 'zluta', (.98, .76, .10), 21)
        cap(f, y, c, h, [(.035, .098, .106, .114), (.080, .092, .100, .106), (.118, .062, .068, .072), (.138, .004, .004, .004)])
        cap(f, y, c, h, [(.034, .084, .180, -.02), (.048, .084, .182, -.02)])
        f.part('chest', lambda m: m.box((-.17 * k, -.36 * k, z + .08 * k), (.17 * k, -.12 * k, z + .56 * k), cloth(M, 'batoh', (.90, .22, .16), 22), 9))
        for q in (-1, 1):
            f.part('chest', lambda m: mother.tube(m, [(q * .12 * k, -.12 * k, z + .52 * k), (q * .125 * k, .02 * k, z + .60 * k), (q * .125 * k, .135 * k, z + .46 * k), (q * .13 * k, .145 * k, z + .20 * k)], [.016 * k] * 4, cloth(M, 'batoh', (.90, .22, .16), 22), 5))
    F['skolak'] = person(M, 'Skolak', 1.30, D, face(M, 'f_sko', skin=(.92, .73, .62), hair=(.55, .36, .14), fringe=.16, kid=True, **scared), cloth(M, 'svetr', (.20, .52, .86), 23), cloth(M, 'dziny', (.20, .28, .46), 24), M['bila'], 1.0, skol)

    # grandpa: a hat, a white beard, a brown cardigan
    def ded(f, k, h, c, lit, z):
        b = cloth(M, 'klobouk', (.30, .24, .18), 25)
        cap(f, b, c, h, [(.044, .150, .162, .164), (.058, .148, .160, .162), (.060, .100, .108, .114), (.140, .090, .098, .102), (.150, .004, .004, .004)])
    F['deda'] = person(M, 'Deda', 1.68, C, face(M, 'f_ded', beard=(.88, .87, .84), wrinkles=True, skin=(.82, .60, .50), hair=(.85, .84, .82), fringe=.0, **scared), cloth(M, 'svetr2', (.52, .30, .14), 26), cloth(M, 'mansestr', (.30, .27, .22), 27), cloth(M, 'hneda2', (.26, .16, .10), 28), 1.05, ded)

    # the lady in a bathrobe, with curlers
    def zup(f, k, h, c, lit, z):
        cap(f, cloth(M, 'blond', (.84, .62, .26), 29), c, h, HAIR)
        for zz, yy, r in ((.105, .055, .085), (.135, -.005, .085), (.110, -.070, .08), (.050, -.110, .08)):
            for x in (-.055, 0, .055):
                f.part('head', lambda m: mother.tube(m, [(c[0] + (x - .024) * h, c[1] + yy * h, c[2] + zz * h), (c[0] + (x + .024) * h, c[1] + yy * h, c[2] + zz * h)], (.022 * h, .022 * h), cloth(M, 'natacky', (.36, .84, .90), 30), 7))
        pink = cloth(M, 'zupan', (.92, .52, .66), 32)
        skirt(f, k, z, pink, lit, .46, 1.22)
        f.part('pelvis', lambda m: mother.loft(m, [ring(z + .045 * k, .200 * k, .160 * k), ring(z + .095 * k, .200 * k, .160 * k)], M['bila'], UV(4, .5)))
    F['zupan'] = person(M, 'Zupan', 1.70, A, face(M, 'f_zup', skin=(.88, .68, .56), hair=(.84, .62, .26), fringe=.12, **scared), cloth(M, 'zupan', (.92, .52, .66), 32), A, cloth(M, 'ruzova', (.95, .30, .58), 13), 1.10, zup)

    # the clerk. He cannot dance
    def ured(f, k, h, c, lit, z):
        cap(f, cloth(M, 'hneda', (.24, .14, .08), 7), c, h, [(-.030, .086, -.040, .098), (.030, .090, -.030, .106), (.070, .080, -.030, .096), (.090, .040, -.040, .070)])
        t = cloth(M, 'kravata', (.78, .10, .12), 33)
        f.part('chest', lambda m: m.grid((-.030 * k, .150 * k, z + .10 * k), (.060 * k, 0, 0), (0, -.022 * k, .44 * k), t, 9))
        f.part('pelvis', lambda m: mother.loft(m, [ring(z + .005 * k, .186 * k, .146 * k), ring(z + .040 * k, .186 * k, .146 * k)], cloth(M, 'cerna', (.13, .13, .18), 15), UV(4, .5)))
    F['urednik'] = person(M, 'Urednik', 1.74, D, face(M, 'f_ure', glasses=True, skin=(.90, .70, .60), hair=(.24, .14, .08), fringe=.0, eyes=1.0, mouth=.0, worry=.2), M['bila'], cloth(M, 'oblek', (.34, .34, .40), 34), cloth(M, 'boty', (.30, .15, .08), 35), .96, ured)
    return F


def skirt(f, k, z, mat, lit, long, wide):
    """It hangs on the hips and gives way to the legs."""
    def bones(p):
        d = float(np.clip((z - p[2]) / (long * k), 0, 1)) * .62
        return [('thigh' + ('R' if p[0] > 0 else 'L'), d * min(1, abs(p[0]) / (.10 * k))), ('pelvis', 1 - d * min(1, abs(p[0]) / (.10 * k)))]
    f.part(bones, lambda m: mother.loft(m, [ring(z + .06 * k, .186 * k * wide ** .4, .146 * k * wide ** .4, n=14), ring(z - .04 * k, .200 * k * wide ** .6, .165 * k * wide ** .6, n=14), ring(z - long * .55 * k, .205 * k * wide, .185 * k * wide, n=14), ring(z - long * k, .215 * k * wide, .200 * k * wide, n=14)], mat, UV(3.5, .5), lit))


# ---------------------------------------------------------------- the monster
def fur(c, seed, dark=.55):
    a = T.flat(64, 64, c) * (.62 + .62 * T.noise(64, 64, 8, seed))[..., None]
    r = np.random.default_rng(seed)
    for _ in range(420):                                                    # single tufts
        y, x = r.integers(0, 64, 2)
        for q in range(int(r.integers(3, 7))):
            a[(y + q) % 64, x] *= (1.30 if _ % 2 else dark ** .5)
    return a


def teeth(m, mat, gum, c, w, d, z, h, n, up, arc=.0):
    """A row of big square teeth along the lip."""
    for i in range(n):
        u = (i + .5) / n * 2 - 1
        x, y, b = c[0] + u * w, c[1] + d * (1 - abs(u) ** 2.4 * .55), w / n * .90
        hh = h * (1 - .30 * abs(u)) * (1.10 if i % 3 == 1 else .92)
        zz = z - arc * (1 - u * u)
        m.box((x - b, y - .10, zz - (hh if up else 0)), (x + b, y + .04, zz + (0 if up else hh)), mat, 9)


def monster(M, name='Monstrum'):
    """Six and a half metres: a pear of dark violet fur, arms down to the ground, horns, a mouth as wide as its head. The jaw and the lids are moved by look()."""
    M['srst'] = ps1.material('srst', ps1.image('srst', fur((.36, .20, .56), 71)))
    M['bricho'] = ps1.material('bricho', ps1.image('bricho', fur((.62, .46, .74), 72)))
    M['drap'] = cloth(M, 'drap', (.24, .16, .30), 73)
    M['roh'] = cloth(M, 'roh', (.86, .78, .58), 74)
    M['zub'] = ps1.material('zub', ps1.image('zub', T.cloth((.95, .90, .72), 75) * .3 + np.array((.95, .90, .72)) * .7))
    M['dasen'] = ps1.material('dasen', color=(.42, .04, .08))
    M['jazyk'] = cloth(M, 'jazyk', (.85, .22, .30), 76)
    M['krk'] = ps1.material('krk', color=(.05, .0, .012))
    M['oko'] = ps1.material('oko', color=(1.0, .92, .42), emit=1.25)
    M['zornicka'] = ps1.material('zornicka', color=(.02, .01, .02))
    d = dict(ankle=.42, leg=2.05, hip=.62, waist=2.85, shoulder=4.05, sw=1.22, arm=2.75, neck=4.10, foot=1.15, toe=1.02, eye=(.62, 1.10, .92), body=(1.62, 1.58))
    f = Figure(name, d)
    z = d['ankle'] + d['leg']
    lit = lambda p: .62 + .38 * min(1, max(0, p[2] / 4.0))
    spine = lambda p: (lambda w: [('chest', w), ('pelvis', 1 - w)])(float(np.clip((p[2] - 2.55) / .75, 0, 1)))
    f.part(spine, lambda m: mother.loft(m, [ring(1.72, .50, .46, n=16), ring(1.90, 1.02, .92, 0, .05, 16), ring(2.35, 1.34, 1.22, 0, .10, 16), ring(2.85, 1.38, 1.24, 0, .10, 16), ring(3.40, 1.26, 1.04, 0, .04, 16), ring(3.90, 1.18, .88, n=16), ring(4.22, .86, .74, n=16), ring(4.40, .40, .40, n=16)], M['srst'], UV(4, .7), lit))
    f.part(spine, lambda m: mother.loft(m, [[(math.sin(a) * w * .80, .10 + y, zz) for a in np.linspace(-1.15, 1.15, 9)] if 0 else [(w * math.sin(a), .10 + y * math.cos(a) ** .5, zz) for a in np.linspace(-1.05, 1.05, 9)] for zz, w, y in ((2.02, .62, 1.16), (2.35, .94, 1.31), (2.85, .98, 1.33), (3.35, .82, 1.12), (3.70, .50, .98))], M['bricho'], UV(4, .7), lit, closed=False))
    for s, q in (('L', -1), ('R', 1)):
        f.limb('leg', s, [(-.14, .40, .44), (.05, .60, .62), (.28, .54, .56), (.45, .44, .46), (.52, .42, .44), (.62, .40, .42), (.86, .42, .44), (1.0, .46, .48), (1.08, .40, .42)], M['srst'], (3, .55), lit, 11)
        x = q * d['hip']
        foot = lambda y, a, h: [(x + e, y, u) for e, u in ((a, 0), (a, h * .55), (a * .55, h), (-a * .55, h), (-a, h * .55), (-a, 0))]
        f.part('foot' + s, lambda m: mother.loft(m, [foot(-.46, .22, .30), foot(-.30, .44, .52), foot(.10, .50, .54), foot(.50, .54, .36), foot(.72, .46, .24), foot(.76, .20, .10)], M['srst'], UV(4, .5), lambda p: .78))
        for i in range(3):
            f.part('foot' + s, lambda m: mother.tube(m, [(x + (i - 1) * .33, .62, .14), (x + (i - 1) * .35, .86, .15), (x + (i - 1) * .36, 1.06, .02)], (.13, .10, .015), M['roh'], 6))
        f.limb('arm', s, [(-.16, .24, .30), (-.06, .42, .46), (.08, .42, .44), (.30, .32, .34), (.45, .28, .30), (.52, .28, .30), (.60, .29, .30), (.85, .34, .36), (.97, .30, .32), (1.02, .22, .24)], M['srst'], (3, .55), lit, 11)
        hx, hz = q * d['sw'], d['shoulder'] - d['arm']
        pal = lambda u, a, t: [(hx + t * math.sin(o), a * math.cos(o), hz - u) for o in (2 * math.pi * i / 9 for i in range(9))]

        def hand(m):
            mother.loft(m, [pal(-.06, .22, .20), pal(.18, .40, .22), pal(.42, .42, .19), pal(.56, .32, .14)], M['drap'], UV(4, .5), lambda p: .95)
            for i in range(3):
                b = Vector((hx, .28 - .28 * i, hz - .50))
                a0 = len(m.v)
                mother.tube(m, [b, b + Vector((-q * .03, 0, -.24)), b + Vector((-q * .12, 0, -.46))], (.125, .115, .095), M['drap'], 6, lambda p: .9)
                mother.tube(m, [b + Vector((-q * .11, 0, -.43)), b + Vector((-q * .17, 0, -.56)), b + Vector((-q * .26, 0, -.68))], (.085, .060, .010), M['roh'], 5)
                f.finger(s, i, b, a0)
            b = Vector((hx, .34, hz - .16))
            mother.tube(m, [b, b + Vector((0, .20, -.18)), b + Vector((-q * .02, .24, -.40))], (.125, .11, .08), M['drap'], 6, lambda p: .9)
        f.part('hand' + s, hand)
    # ---- the head. The mouth is a cut right across it: the upper half carries the eyes, the jaw is a part of its own
    n0 = d['neck']
    W, Df, Db = 1.08, .98, .92
    lip = .52                                                               # height of the mouth above the neck
    hr = lambda zz, w, fr, bk, n=18: [(w * math.sin(a), (fr if math.cos(a) > 0 else bk) * math.copysign(abs(math.cos(a)) ** .85, math.cos(a)), n0 + zz) for a in (2 * math.pi * i / n for i in range(n))]
    f.part('head', lambda m: mother.loft(m, [hr(lip, W, Df, Db), hr(lip + .10, W * 1.03, Df * 1.04, Db * 1.02), hr(1.00, W * 1.02, Df * .97, Db), hr(1.42, W * .92, Df * .88, Db * .92), hr(1.78, W * .70, Df * .66, Db * .72), hr(2.00, W * .36, Df * .34, Db * .38), hr(2.06, .01, .01, .01)], M['srst'], UV(3.6, .6), lambda p: .92))
    f.part('head', lambda m: mother.loft(m, [hr(lip + .02, W * .99, Df * .98, Db * .9), hr(lip + .16, W * .80, Df * .78, Db * .6), hr(lip + .24, .01, .01, .01)], M['krk'], UV(4, 1)))   # the roof of the mouth
    f.part('head', lambda m: teeth(m, M['zub'], M['dasen'], (0, 0), W * .84, Df * .95, n0 + lip + .02, .24, 9, True))
    a0 = len(f.m.v)
    f.part('head', lambda m: mother.loft(m, [hr(-.30, W * .55, Df * .50, Db * .6), hr(-.12, W * .88, Df * .86, Db * .84), hr(.16, W * 1.04, Df * 1.04, Db * .98), hr(lip - .08, W * 1.04, Df * 1.05, Db * 1.0), hr(lip, W, Df * 1.0, Db)], M['srst'], UV(3.6, .6), lambda p: .82))
    f.part('head', lambda m: mother.loft(m, [hr(lip - .02, W * .98, Df * .97, Db * .9), hr(lip - .22, W * .76, Df * .76, Db * .6), hr(lip - .34, .01, .01, .01)], M['krk'], UV(4, 1)))
    f.part('head', lambda m: teeth(m, M['zub'], M['dasen'], (0, 0), W * .80, Df * .93, n0 + lip - .02, .20, 8, False))
    f.part('head', lambda m: mother.loft(m, [[(x_ * w, y, n0 + lip - .20 + (.05 if abs(x_) < .5 else 0) * 1.0) for x_ in (-1, -.5, 0, .5, 1)] for y, w in ((-.30, .30), (.20, .38), (.62, .36), (.84, .20))], M['jazyk'], UV(4, .5), None, closed=False))
    f.jaw = (a0, len(f.m.v))
    for q in (-1, 1):
        e = Vector((q * .45, .80, n0 + 1.26))
        ball = lambda r, c, mat, m, sq=1.0: mother.loft(m, [[(c.x + r * math.sin(b) * math.sin(a), c.y + r * .62 * math.cos(b) * sq, c.z + r * math.sin(b) * math.cos(a)) for a in (2 * math.pi * i / 12 for i in range(12))] for b in np.linspace(math.pi * .62, .02, 6)], mat, UV(4, .3))
        f.part('head', lambda m: ball(.34, e, M['oko'], m))
        a = len(f.m.v)
        f.part('head', lambda m: ball(.125, e + Vector((-q * .05, .165, -.02)), M['zornicka'], m, .6))
        setattr(f, 'pupil' + ('L' if q < 0 else 'R'), (a, len(f.m.v)))
        a = len(f.m.v)                                                      # the brow: a thick bar of fur that comes down over the eye when it does not like something
        f.part('head', lambda m: m.box((e.x - .40, e.y - .30, e.z + .30), (e.x + .40, e.y + .24, e.z + .46), M['srst'], .14, 1.0, shade=lambda p: .62))
        setattr(f, 'brow' + ('L' if q < 0 else 'R'), (a, len(f.m.v)))
        f.part('head', lambda m: mother.tube(m, [(q * .62, -.05, n0 + 1.66), (q * .92, -.05, n0 + 2.02), (q * 1.02, .06, n0 + 2.42), (q * .86, .22, n0 + 2.72)], (.21, .17, .11, .02), M['roh'], 7, lambda p: .9))
    f.build()
    f.rest_loc = f.loc.copy()
    f.top = [i for i in range(len(f.m.v)) if f.bi[i, 0] == 2 and not f.jaw[0] <= i < f.jaw[1]]             # the upper half of the head
    return f


def look(f, jaw=0.0, angry=0.0, eyes=(0, 0), wide=0.0, gape=0.0):
    """jaw 0..1: the mouth opens. angry 0..1: the brows come down. eyes: where the pupils go. wide: eyes torn open."""
    v = f.rest_loc.copy()
    a, b = f.jaw
    jaw = .13 + .87 * jaw                                                   # even shut it shows its teeth
    c, s = math.cos(math.radians(46 * jaw)), math.sin(math.radians(46 * jaw))
    y, z = v[a:b, :, 1] + .55, v[a:b, :, 2] - .45                           # the hinge is behind the ears
    v[a:b, :, 1], v[a:b, :, 2] = y * c + z * s - .55, -y * s + z * c + .45
    for q, n in ((-1, 'L'), (1, 'R')):
        a, b = getattr(f, 'pupil' + n)
        v[a:b, :, 0] += .13 * eyes[0]
        v[a:b, :, 2] += .13 * eyes[1]
        a, b = getattr(f, 'brow' + n)
        x = v[a:b, :, 0] - q * .45
        v[a:b, :, 2] += .10 * wide - angry * (.24 - q * x * .42) - (1 - angry) * (.02 + abs(x + q * .04) ** 2 * 1.1)
    if gape:                                                                # the upper half of the head folds back too
        c, s = math.cos(math.radians(38 * gape)), math.sin(math.radians(38 * gape))
        y, z = v[f.top, :, 1] + .55, v[f.top, :, 2] - .50
        v[f.top, :, 1], v[f.top, :, 2] = y * c - z * s - .55, y * s + z * c + .50
    f.loc = v


def left_over(M):
    """His shoes, still warm, and his glasses."""
    from room import Mesh
    a, b, leather = Mesh('BotyL'), Mesh('BotyR'), M['boty']
    for m, q in ((a, -1), (b, 1)):
        foot = lambda y, w, h: [(e, y, u) for e, u in ((w, 0), (w, h * .6), (w * .5, h), (-w * .5, h), (-w, h * .6), (-w, 0))]
        mother.loft(m, [foot(-.095, .036, .085), foot(-.06, .054, .115), foot(.03, .058, .100), foot(.12, .064, .070), foot(.19, .052, .050), foot(.215, .026, .030)], leather, UV(6, .4), lambda p: .9)
        mother.loft(m, [ring(.085, .050, .056, 0, -.03, 10), ring(.135, .046, .052, 0, -.03, 10), ring(.120, .036, .042, 0, -.03, 10), ring(.09, .004, .004, 0, -.03, 10)], cloth(M, 'cerna', (.13, .13, .18), 15), UV(5, .5))
    g = Mesh('Bryle')
    for q in (-1, 1):
        mother.tube(g, [(q * .075 + .058 * math.cos(o), .058 * math.sin(o), 0) for o in np.linspace(0, 2 * math.pi, 11)], [.010] * 11, M['cerna'], 4)
        mother.tube(g, [(q * .133, 0, 0), (q * .135, -.02, -.10), (q * .130, -.05, -.20)], [.008] * 3, M['cerna'], 4)
    mother.tube(g, [(-.018, .01, 0), (.018, .01, 0)], [.008] * 2, M['cerna'], 4)
    return a.build(), b.build(), g.build()

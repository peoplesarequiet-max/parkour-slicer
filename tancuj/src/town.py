"""The square of Horní Dolní at night. The camera looks along +y; the people stand round y = 0, the monster behind them at y = 6."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'vent_horror', 'src')]
import bpy
import numpy as np
from mathutils import Euler, Vector
import letters
import people as Pe
import mother, ps1
import textures as T
from room import Mesh
import tex as X

UV = Pe.UV
PARTY = ((1.0, .16, .52), (.10, .72, 1.0), (.35, 1.0, .28), (1.0, .66, .08))                                 # the colours of the light bulbs and of the lights on the square


def cobbles():
    a, r = np.zeros((64, 64, 3)), np.random.default_rng(301)
    a[:] = (.10, .10, .13)
    for j in range(8):
        for i in range(8):
            x0, c = i * 8 + (4 if j % 2 else 0), r.uniform(.72, 1.12)
            for x in range(x0 + 1, x0 + 8):
                for y in range(j * 8 + 1, j * 8 + 8):
                    if (x - x0 - 4) ** 2 + (y - j * 8 - 4) ** 2 < 19:
                        a[y, x % 64] = np.array((.42, .41, .46)) * c * (1.12 - .05 * (y - j * 8))
    return a * (.86 + .24 * T.noise(64, 64, 4, 302))[..., None]


def facade(col, top, sign='', shop=False, seed=1, w=96, h=144):
    """A house front, 16 texels to a metre: (what light falls on, what glows). The gable is cut out."""
    r = np.random.default_rng(seed)
    a = T.flat(h, w, col) * (.84 + .24 * T.noise(144, 144, 6, seed)[:h, :w])[..., None]
    g = np.zeros((h, w, 4))
    y, x = np.mgrid[0:h, 0:w]
    u, gh = np.abs(x + .5 - w / 2) / (w / 2), 46
    edge = dict(steps=lambda: gh * np.ceil(np.clip(u - .16, 0, 1) * 6) / 5.2, curl=lambda: gh * (np.clip((u - .22) / .78, 0, 1) ** .7) * (.86 + .14 * np.sign(np.sin(u * 15))), peak=lambda: gh * u, flat=lambda: np.full_like(u, 22.0))[top]()
    alpha = (y > edge).astype(float)
    rim = (y > edge) & (y < edge + 3)
    a[rim] = np.array((.86, .84, .76))
    white = np.array((.84, .82, .75))
    a[gh:gh + 3] = white
    a[92:95] = white * .95
    a[:, :3] = a[:, -3:] = np.array(col) * .72
    lit = [(1.0, .78, .36), (1.0, .66, .28), (.70, .82, 1.0)]

    def window(cx, cy, ww, hh, p=.6):
        a[cy - 2:cy + hh + 2, cx - ww // 2 - 2:cx + ww // 2 + 2] = white
        a[cy:cy + hh, cx - ww // 2:cx + ww // 2] = (.05, .06, .11)
        if r.random() < p:
            c = np.array(lit[int(r.choice(3, p=(.55, .35, .10)))])
            q = np.ones((hh, ww))[..., None] * c * (.78 + .22 * np.linspace(0, 1, hh)[:, None, None])
            q[:, :3] *= .55
            q[:, -3:] *= .55
            g[cy:cy + hh, cx - ww // 2:cx + ww // 2, :3], g[cy:cy + hh, cx - ww // 2:cx + ww // 2, 3] = q, 1
        for b in (a, g):
            b[cy + hh // 3, cx - ww // 2:cx + ww // 2, :3] = white * .5
            b[cy:cy + hh, cx, :3] = white * .5
    n = 3 if w >= 90 else 2
    window(w // 2, 26, 12, 14, .5)
    for i in range(n):
        window(int(w * (i + .5) / n), 56, 12, 22)
    if shop:
        for i in (0, 2):
            window(int(w * (i + .5) / 3), 108, 24, 24, 1.0)
        a[106:h, w // 2 - 8:w // 2 + 8] = (.26, .15, .09)
        a[106:h, w // 2] = (.12, .07, .04)
    else:
        for i in range(n):
            if i != n // 2:
                window(int(w * (i + .5) / n), 106, 12, 20, .5)
        c = int(w * (n // 2 + .5) / n)
        a[(y > 104) & (np.abs(x - c) < 9) & ((y > 113) | (np.hypot(x - c, y - 113) < 9))] = (.24, .14, .09)
    if sign:
        k = letters.line(sign).shape[1]
        a[88:104, w // 2 - k // 2 - 4:w // 2 + k // 2 + 4] = (.10, .07, .06)
        s = np.zeros((h, w, 3))
        for q in (a, s):
            letters.write(q, w // 2, 93, sign, (1.0, .80, .26))
        g[s.sum(2) > 0] = (1.0, .80, .26, 1)
    return np.dstack([a, alpha]), g


def sky():
    h, w = 128, 128
    v = np.linspace(0, 1, h)[:, None, None]
    a = np.array((.030, .030, .110)) * (1 - v) + np.array((.26, .10, .34)) * v
    a = a * np.ones((h, w, 1)) + (np.clip(T.noise(h, w, 6, 303) - .52, 0, 1) * .55 * v[..., 0] ** .6)[..., None] * np.array((.9, .5, .9))
    r = np.random.default_rng(304)
    for _ in range(150):
        y, x = int(r.integers(0, 84)), int(r.integers(0, w))
        a[y, x] = np.array((.9, .9, 1.0)) * r.uniform(.35, 1)
    return a


def moon():
    y, x = np.mgrid[0:64, 0:64]
    d = np.hypot(x - 31.5, y - 31.5)
    a = T.flat(64, 64, (1.0, .93, .74)) * (.80 + .26 * T.noise(64, 64, 5, 305))[..., None]
    for cx, cy, q in ((20, 22, 7), (40, 40, 9), (44, 18, 4), (24, 46, 5)):
        a[np.hypot(x - cx, y - cy) < q] *= .84
    return np.dstack([a, d < 31])


def sign_town():
    a = T.flat(40, 96, (.93, .93, .90))
    a[:3], a[-3:], a[:, :3], a[:, -3:] = (.04,) * 3, (.04,) * 3, (.04,) * 3, (.04,) * 3
    b = np.array(a)
    letters.write(b, 48, 9, 'HORNÍ', (.03, .03, .04))
    letters.write(b, 48, 26, 'DOLNÍ', (.03, .03, .04))
    return b


def lamp(name, kind, at, energy, color, size=.25, to=None, cone=60, blend=.5):
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color, l.shadow_soft_size = energy, color, size
    l.use_shadow = name[:4] in ('Celn', 'Kuze', 'Disk')                      # the others cost half of the time, and nobody sees a difference
    o = bpy.data.objects.new(name, l)
    o.location = at
    if kind == 'SPOT':
        l.spot_size, l.spot_blend = math.radians(cone), blend
        o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


HOUSES = [  # x of the middle, colour, gable, sign, shop
    (-9.2, (.84, .62, .30), 'steps', '', False), (-3.1, (.80, .42, .40), 'curl', 'HOSPODA', True), (3.0, (.46, .66, .62), 'peak', 'POTRAVINY', True), (9.1, (.86, .78, .52), 'curl', '', False)]


def build(M):
    m = lambda n, a, **k: M.setdefault(n, ps1.material(n, ps1.image(n, a), **k))
    g = Mesh('Dlazba')
    g.grid((-15, -14, 0), (30, 0, 0), (0, 33, 0), m('dlazba', cobbles()), 1.0, (0, 0, 30 / 2.2, 33 / 2.2))
    g.build()
    # ---- houses: the row at the end of the square, and three on either side
    row = [((x - 3.05, 15.0, 0), (6.1, 0, 0), c, t, s, sh) for x, c, t, s, sh in HOUSES]
    side = [((.52, .60, .78), 'peak', 'PEKAŘ', True), ((.88, .70, .56), 'steps', '', False), ((.66, .74, .44), 'curl', '', False), ((.80, .50, .30), 'peak', '', False)]
    for i, (c, t, s, sh) in enumerate(side):
        row.append(((-9.6, -9 + 6.1 * i, 0), (0, 6.1, 0), c, t, s, sh))
        c2, t2, s2, sh2 = side[(i + 2) % 4]
        row.append(((9.6, -2.9 + 6.1 * i, 0), (0, -6.1, 0), tuple(np.array(c2)[[1, 0, 2]]), t2, 'LÉKÁRNA' if i == 1 else '', i == 1))
    for i, (x_, c, t, s, sh) in enumerate(((9.1, (.70, .52, .66), 'curl', '', False), (3.0, (.84, .74, .46), 'steps', 'RADNICE', True), (-3.1, (.50, .62, .74), 'peak', '', False), (-9.2, (.80, .46, .34), 'curl', '', False))):
        row.append(((x_ + 3.05, -13.6, 0), (-6.1, 0, 0), c, t, s, sh))                                  # behind the camera: seen only from inside the mouth
    for i, (o, u, c, t, s, sh) in enumerate(row):
        a, gl = facade(c, t, s, sh, 310 + i)
        n = Vector(u).normalized().cross(Vector((0, 0, 1)))
        q = Mesh('Dum%d' % i)
        q.grid(o, u, (0, 0, 9.15), m('dum%d' % i, a, cutout=True), 1.55)
        q.build()
        q = Mesh('Okna%d' % i)
        q.grid(Vector(o) + n * .03, u, (0, 0, 9.15), m('okna%d' % i, gl, emit=1.05, cutout=True), 1.55)
        q.build()
    # ---- behind them: a tower with an onion on top, a block of flats, the moon
    q, wall, cop = Mesh('Vez'), m('vez', T.cloth((.74, .70, .60), 330)), m('med', T.cloth((.22, .50, .42), 331))
    tx, ty = -5.6, 21.0
    q.box((tx - 1.7, ty - 1.7, 0), (tx + 1.7, ty + 1.7, 13.2), wall, 2.2, .3)
    R = lambda z, r: [(tx + r * math.sin(a), ty + r * math.cos(a), z) for a in (2 * math.pi * i / 10 + .3 for i in range(10))]
    mother.loft(q, [R(13.2, 2.3), R(13.6, 2.2), R(14.3, 1.3), R(15.0, 1.75), R(15.7, 1.7), R(16.6, .75), R(17.4, .28), R(19.0, .03)], cop, UV(3, .4))
    q.build()
    y, x = np.mgrid[0:32, 0:32]
    cl = np.dstack([T.flat(32, 32, (1.0, .93, .70)), np.hypot(x - 15.5, y - 15.5) < 15])
    cl[(np.abs(x - 15) < 1.2) & (y < 16) & (y > 5)] = cl[(np.abs(y - 16) < 1.2) & (x > 14) & (x < 24)] = (.05, .05, .05, 1)
    q = Mesh('Hodiny')
    q.grid((tx - 1.1, ty - 1.76, 10.4), (2.2, 0, 0), (0, 0, 2.2), m('hodiny', cl, emit=1.1, cutout=True), 9)
    q.build()
    q = Mesh('Panelak')
    q.grid((4.6, 24, 0), (13, 0, 0), (0, 0, 15.5), m('panelak', X.facade(False)), 3)
    q.build()
    q = Mesh('PanelakOkna')
    f = X.facade(True)
    q.grid((4.6, 23.95, 0), (13, 0, 0), (0, 0, 15.5), m('panelak_okna', np.dstack([f, f.sum(2) > .15]) if f.shape[2] == 3 else f, emit=.8, cutout=True), 3)
    q.build()
    q = Mesh('Nebe')
    q.grid((-60, 60, -8), (120, 0, 0), (0, 0, 80), m('nebe', sky(), emit=1.0), 12, (0, 0, 2, 1))
    q.grid((-60, 60, 72), (120, 0, 0), (0, -70, 60), M['nebe'], 12, (0, .62, 2, 1.0))
    q.grid((60, -50, -8), (-120, 0, 0), (0, 0, 80), M['nebe'], 12, (0, 0, 2, 1))
    q.build()
    q = Mesh('Mesic')
    q.grid((-7.0, 58, 21), (17, 0, 0), (0, 0, 17), m('mesic', moon(), emit=.98, cutout=True), 5)
    q.build()
    # ---- street lamps
    iron = cloth = m('litina', T.cloth((.10, .12, .12), 332))
    M['zarovka'] = ps1.material('zarovka', color=(1.0, .80, .42), emit=2.0)
    q = Mesh('Lampy')
    for x_, y_ in ((-5.0, 2.6), (5.0, 2.6), (-5.6, 10.5), (5.6, 10.5)):
        mother.tube(q, [(x_, y_, 0), (x_, y_, .5), (x_, y_, .55), (x_, y_, 3.9)], (.17, .14, .07, .05), iron, 7)
        mother.tube(q, [(x_, y_, 3.88), (x_, y_, 3.98), (x_, y_, 4.42)], (.10, .17, .24), M['zarovka'], 7)
        mother.tube(q, [(x_, y_, 4.40), (x_, y_, 4.50), (x_, y_, 4.78)], (.34, .30, .02), iron, 7)
    q.build()
    # ---- strings of coloured bulbs across the square
    for i, c in enumerate(PARTY):
        M['party%d' % i] = ps1.material('party%d' % i, color=c, emit=1.6)
    q = Mesh('Zarovky')
    for (a, b, sag) in (((-9.4, 4, 7.6), (9.4, 7, 7.2), 1.5), ((-9.4, 9.5, 8.0), (9.4, 5.5, 7.8), 1.3), ((-9.4, 12, 8.2), (9.4, 12, 8.2), 1.6)):
        a, b = Vector(a), Vector(b)
        p = lambda k: a.lerp(b, k) - Vector((0, 0, sag * 4 * k * (1 - k)))
        mother.tube(q, [p(k / 12) for k in range(13)], [.018] * 13, iron, 4)
        for k in range(1, 26):
            v = p(k / 26)
            q.box((v.x - .11, v.y - .11, v.z - .30), (v.x + .11, v.y + .11, v.z - .04), M['party%d' % (k % 4)], 9)
    q.build()
    # ---- the sign at the edge of the town, only in the first shot
    q = Mesh('Cedule')
    q.grid((-.95, 0, 1.30), (1.9, 0, 0), (0, 0, .80), m('cedule', sign_town()), .5)
    for x_ in (-.62, .62):
        mother.tube(q, [(x_, .05, 0), (x_, .05, 2.05)], (.035, .035), iron, 6)
    q.build()
    # ---- light
    w = bpy.data.worlds.new('Noc')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (.20, .20, .42, 1)
    bg.inputs[1].default_value = .42
    bpy.context.scene.world = w
    lamp('Mesicek', 'POINT', (3, 26, 24), 9000, (.55, .62, 1.0), 2.0)
    for i, (x_, y_) in enumerate(((-5.0, 2.6), (5.0, 2.6))):
        lamp('Lampa%d' % i, 'POINT', (x_ * .96, y_ - .1, 4.2), 520, (1.0, .72, .38), .2)
    lamp('LampaV', 'POINT', (0, 12, 6.0), 700, (1.0, .70, .40), .4)
    lamp('Celni', 'SPOT', (-1.5, -12, 9.0), 5200, (1.0, .92, .84), .5, (0, 1.5, 1.6), 46, .7)                        # what makes the dancers readable
    lamp('Kuzel', 'SPOT', (0, 1.6, 7.5), 0, (1.0, .84, .55), .15, (0, 0, 0), 34, .35)                                # the cone the clerk stands in
    for i, (x_, tx_) in enumerate(((-8, -1), (8, 1))):
        lamp('Disko%d' % i, 'SPOT', (x_, -5.0, 8.5), 0, PARTY[i], .3, (tx_ * .4, 4.0, 3.2), 62, .8)
        lamp('Zada%d' % i, 'SPOT', (x_, 11.5, 8.0), 0, PARTY[i + 2], .3, (0, 1.5, 1.6), 60, .8)

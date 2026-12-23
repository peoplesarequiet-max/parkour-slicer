"""All textures are generated here with numpy; nothing is downloaded."""
import numpy as np


def rng(seed):
    return np.random.default_rng(seed)


def noise(h, w, cells, seed, octaves=3):
    """Tileable value noise 0..1."""
    r, out, amp, tot = rng(seed), np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = r.random((c, c))
        y, x = np.arange(h) / h * c, np.arange(w) / w * c
        y0, x0 = y.astype(int), x.astype(int)
        fy, fx = y - y0, x - x0
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
        y1, x1 = (y0 + 1) % c, (x0 + 1) % c
        out += amp * ((g[np.ix_(y0, x0)] * (1 - fx) + g[np.ix_(y0, x1)] * fx) * (1 - fy)
                      + (g[np.ix_(y1, x0)] * (1 - fx) + g[np.ix_(y1, x1)] * fx) * fy)
        tot += amp
        amp /= 2
    return out / tot


def flat(h, w, c):
    return np.ones((h, w, 3)) * np.array(c)


def wallpaper():
    h, w = 64, 64
    a = flat(h, w, (.52, .53, .45))
    x = np.arange(w)
    a[:, (x % 16) < 7] *= .84
    a[:, (x % 16) == 7] *= .70
    a[:, (x % 16) == 15] *= .70
    y, xx = np.mgrid[0:h, 0:w]                      # little faded diamonds
    d = np.abs((xx % 16) - 11) + np.abs((y % 32) - (8 + 16 * ((xx // 16) % 2))) * .7
    a[d < 3.2] = a[d < 3.2] * np.array((1.0, .80, .74))
    a *= (.80 + .34 * noise(h, w, 4, 1))[..., None]
    return a * (1 + rng(2).normal(0, .03, (h, w, 1)))


def ceiling():
    h, w = 192, 128                                  # row 0 = door wall
    a = flat(h, w, (.50, .50, .475)) * (.86 + .22 * noise(h, w, 16, 3))[..., None]
    a *= 1 + rng(4).normal(0, .07, (h, w, 1))
    y, x = np.mgrid[0:h, 0:w]
    n = noise(h, w, 5, 5)
    r = np.hypot((x - 70) / 1.15, y + 2) + (n - .5) * 18     # damp stain leaking from the vent
    s = np.clip((23 - r) / 8, 0, 1)
    a = a * (1 - s[..., None] * np.array((.20, .30, .44)))
    ring = np.exp(-((r - 23) / 1.6) ** 2)
    return a * (1 - ring[..., None] * np.array((.22, .32, .42)))


def ceiling_plain():
    h, w = 128, 128
    a = flat(h, w, (.50, .50, .475)) * (.86 + .22 * noise(h, w, 16, 3))[..., None]
    return a * (1 + rng(4).normal(0, .07, (h, w, 1)))


def planks():
    h, w = 128, 128
    a = np.zeros((h, w, 3))
    r = rng(6)
    for i in range(8):
        off = r.integers(0, 128)
        g = noise(h, 16, 4, 20 + i, 2)
        g = np.roll(np.repeat(g[::4], 4, 0), off, 0)
        tone = r.uniform(.72, 1.1)
        a[:, i * 16:i * 16 + 16] = np.array((.36, .235, .15)) * tone * (.72 + .5 * g)[..., None]
        a[off:off + 1, i * 16:i * 16 + 16] *= .35
    a[:, ::16] *= .32
    return a


def door():
    h, w = 128, 56
    a = flat(h, w, (.50, .44, .36)) * (.86 + .24 * noise(h, w, 4, 7))[..., None]
    a *= (.95 + .1 * noise(h, w, 28, 8, 1)[:1].repeat(h, 0))[..., None]

    def panel(x0, y0, x1, y1):
        a[y0:y1, x0:x1] *= .86
        a[y0:y0 + 2, x0:x1] *= .50
        a[y0:y1, x0:x0 + 2] *= .58
        a[y1 - 1:y1, x0:x1] *= 1.55
        a[y0:y1, x1 - 1:x1] *= 1.40
    for x0, x1 in ((6, 25), (31, 50)):
        panel(x0, 7, x1, 27)
        panel(x0, 34, x1, 73)
        panel(x0, 82, x1, 121)
    a[100:] *= np.linspace(1, .72, 28)[:, None, None]
    a[58:80, 44:] *= .90                               # grubby around the knob
    return a


def metal():
    a = flat(32, 32, (.64, .64, .60)) * (.78 + .34 * noise(32, 32, 4, 9))[..., None]
    rust = np.clip((noise(32, 32, 5, 10) - .60) * 6, 0, 1)[..., None]
    return a * (1 - rust) + rust * np.array((.33, .20, .12))


def duct():
    a = flat(32, 32, (.30, .31, .32)) * (.6 + .6 * noise(32, 32, 4, 11))[..., None]
    a[:, ::16] *= .4
    return a


def plaid():
    h = w = 64
    a = flat(h, w, (.235, .27, .37))
    x = np.arange(64)
    band = ((x % 32) < 10) * .30 + ((x % 32) == 20) * .55
    a += band[None, :, None] * np.array((.26, .10, .10))
    a += band[:, None, None] * np.array((.20, .10, .12))
    a *= (.86 + .1 * ((np.add.outer(x, x) % 2)))[..., None]
    return a * (.82 + .3 * noise(h, w, 4, 12))[..., None]


def sheet():
    a = flat(64, 64, (.62, .60, .56)) * (.78 + .34 * noise(64, 64, 4, 13))[..., None]
    a[::16] *= .82
    return a


def drawers():
    a = flat(64, 64, (.33, .225, .15)) * (.78 + .36 * noise(64, 64, 4, 14))[..., None]
    for i in range(3):
        y = i * 21 + 1
        a[y:y + 1, 2:62] *= .35
        a[y + 19:y + 20, 2:62] *= .35
        a[y:y + 20, 2:3] *= .4
        a[y:y + 20, 61:62] *= .4
        for x in (16, 45):
            a[y + 8:y + 11, x:x + 4] = (.62, .55, .38)
            a[y + 11, x:x + 4] = (.1, .07, .05)
    return a


def wood():
    return flat(32, 32, (.33, .225, .15)) * (.74 + .4 * noise(32, 32, 4, 15))[..., None]


def tv():
    h, w = 48, 64
    a = flat(h, w, (.17, .165, .16)) * (.9 + .2 * noise(h, w, 8, 16))[..., None]
    y, x = np.mgrid[0:h, 0:w]
    inside = (np.abs(x - 25) ** 4 / 21 ** 4 + np.abs(y - 23) ** 4 / 18 ** 4) < 1
    a[inside] = (np.array((.13, .19, .185)) * (1.25 - .7 * (y / h))[..., None])[inside]
    gl = inside & (np.abs((x - 14) + (y - 14) * .6) < 3) & (y < 22)
    a[gl] = (.36, .44, .45)
    a[8:13, 52:58] = (.36, .35, .33)
    a[17:22, 52:58] = (.36, .35, .33)
    a[28:42:2, 51:60] = (.06, .06, .06)
    return a


DIG = {'0': ['111', '101', '101', '101', '111'], '3': ['111', '001', '111', '001', '111'],
       '7': ['111', '001', '001', '001', '001'], '1': ['010', '110', '010', '010', '111'],
       ':': ['0', '1', '0', '1', '0']}


def clock():
    a = np.zeros((9, 21, 3)) + np.array((.05, .0, .0))
    x = 3
    for ch in '3:07':
        for j, row in enumerate(DIG[ch]):
            for i, c in enumerate(row):
                if c == '1':
                    a[2 + j, x + i] = (1, .10, .06)
        x += len(DIG[ch][0]) + 1
    return a


def poster():
    h, w = 96, 64
    y, x = np.mgrid[0:h, 0:w]
    a = np.zeros((h, w, 3))
    t = (y / h)[..., None]
    a[:] = np.array((.30, .13, .17)) * (1 - t) + np.array((.62, .32, .18)) * t
    a[np.hypot(x - 32, y - 34) < 15] = (.83, .74, .55)                     # low moon
    hill = 62 + 5 * np.sin(x / 9.0) + 3 * np.sin(x / 3.7 + 1)
    a[y > hill] = (.09, .07, .10)
    for cx, s in ((14, 1.0), (47, 1.3), (55, .8)):                          # dead trees
        a[(np.abs(x - cx) < 1.2 * s) & (y > 62 - 26 * s) & (y < 70)] = (.09, .07, .10)
        for k in range(4):
            yb = 62 - 24 * s + k * 6
            br = (np.abs((yb - y) - np.abs(x - cx) * .9) < 1) & (np.abs(x - cx) < 8 * s)
            a[br] = (.09, .07, .10)
    a[84:88, 12:52:1] = (.66, .55, .40)
    a[84:88, 20::9] = (.09, .07, .10)
    a[:3], a[-3:], a[:, :3], a[:, -3:] = [(.68, .63, .52)] * 4
    return a * (.84 + .26 * noise(h, w, 4, 17))[..., None]


def cloth(c, seed):
    return flat(32, 32, c) * (.68 + .55 * noise(32, 32, 4, seed))[..., None]


def skin(seed=40):
    h = w = 64
    a = flat(h, w, (.80, .76, .70)) * (.80 + .28 * noise(h, w, 4, seed))[..., None]
    n = noise(h, w, 3, seed + 1)
    vein = np.exp(-((n - .5) / .012) ** 2)[..., None]                       # thin bluish veins
    a = a * (1 - .42 * vein) + .42 * vein * np.array((.36, .38, .46))
    blot = np.clip((noise(h, w, 5, seed + 2) - .62) * 5, 0, 1)[..., None]
    return a * (1 - blot * np.array((.22, .34, .36)))


def torso_skin():
    """One body segment per tile: v = along the segment, u = around (0.5 = spine)."""
    a = skin(50)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    v, u = y / h, x / w
    side = np.abs(u - .5) * 2                                               # 0 spine .. 1 belly
    crease = np.exp(-(np.minimum(v, 1 - v) / .07) ** 2)
    a *= (1 - .72 * crease)[..., None]
    for k in (.34, .66):                                                    # ribs, slanting off the spine
        rib = np.exp(-((v - k - .10 * side) / .035) ** 2) * ((side > .16) & (side < .80))
        a *= (1 - .45 * rib)[..., None]
        hi = np.exp(-((v - k + .07 - .10 * side) / .035) ** 2) * ((side > .16) & (side < .80))
        a *= (1 + .14 * hi)[..., None]
    a *= (1 - .40 * np.exp(-((side - .13) / .05) ** 2))[..., None]          # grooves beside the spine
    return a


def face():
    """Cylindrical head map: u = .5 is straight ahead, row 0 = crown."""
    a = skin(60) * .96
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    u, v = (x + .5) / w - .5, 1 - (y + .5) / h                              # v: 0 chin .. 1 crown

    def spot(cu, cv, ru, rv, c, k=1.0, soft=.55):
        nonlocal a
        d = np.sqrt(((u - cu) / ru) ** 2 + ((v - cv) / rv) ** 2)
        m = (np.clip((1 - d) / soft, 0, 1) * k)[..., None]
        a = a * (1 - m) + np.array(c) * m
    for s in (-1, 1):
        spot(s * .080, .575, .088, .125, (.20, .13, .13), .85, .5)          # bruised rim
        spot(s * .080, .575, .058, .082, (.0, .0, .0), 1, .25)              # hollow
        spot(s * .078, .43, .012, .13, (.12, .07, .07), .75, .8)            # streak under the eye
        spot(s * .014, .405, .012, .022, (.05, .03, .03), 1, .4)            # nostril
        spot(s * .125, .33, .05, .13, (.34, .29, .28), .65, .9)             # sunken cheek
        spot(s * .055, .74, .05, .012, (.45, .39, .37), .6, .8)             # brow crease
    spot(0, .245, .105, .036, (.02, .0, .0), 1, .3)                         # mouth, slightly open
    for k in range(-4, 5):
        spot(k * .0185, .262, .008, .013, (.62, .56, .42), .9, .3)          # teeth
    return a

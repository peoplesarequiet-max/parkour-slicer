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


# ---------------------------------------------------------------- part 3: the hallway and the living room
def plaster():
    """Clean white wall: only a little roller texture and a few faint marks."""
    h, w = 64, 64
    a = flat(h, w, (.83, .83, .81)) * (.94 + .08 * noise(h, w, 4, 50))[..., None]
    return a * (1 + rng(51).normal(0, .016, (h, w, 1)))


def oak():
    """Modern light wooden floor, boards along v."""
    h, w = 128, 128
    a, r = np.zeros((h, w, 3)), rng(52)
    for i in range(8):
        off = r.integers(0, 128)
        g = np.roll(np.repeat(noise(h, 16, 4, 60 + i, 2)[::4], 4, 0), off, 0)
        a[:, i * 16:i * 16 + 16] = np.array((.56, .385, .235)) * r.uniform(.84, 1.10) * (.80 + .36 * g)[..., None]
        a[off:off + 1, i * 16:i * 16 + 16] *= .5
    a[:, ::16] *= .52
    return a


def night():
    """What the windows show: a street-lit garden at three in the morning."""
    h, w = 128, 64
    y, x = np.mgrid[0:h, 0:w]
    a = flat(h, w, (.045, .065, .125)) * (1.25 - .5 * y / h)[..., None]
    edge = 70 + 9 * np.sin(x / 7.0) + 5 * np.sin(x / 2.9 + 1) + 3 * np.sin(x / 1.3)
    a[y > edge] = (.016, .024, .034)
    a[np.hypot(x - 45, y - 24) < 5] = (.62, .68, .74)
    return a * (.85 + .3 * noise(h, w, 4, 53))[..., None]


def painting(kind):
    """Six framed pictures, 64 x 64 texels, row 0 = top."""
    n = 64
    y, x = np.mgrid[0:n, 0:n].astype(float)
    v, u = y / n, x / n
    a = np.zeros((n, n, 3))
    mix = lambda c, d, t: np.array(c) * (1 - t[..., None]) + np.array(d) * t[..., None]
    if kind == 'sea':
        a = mix((.50, .62, .70), (.86, .80, .66), np.clip(v / .55, 0, 1))
        s = v > .55
        a[s] = (np.array((.13, .31, .42)) * (.8 + .5 * noise(n, n, 8, 71))[..., None])[s]
        a[(np.abs(u - .5) < .17) & (v > .60) & (v < .66 - np.abs(u - .5) * .1)] = (.24, .12, .08)
        a[(u > .51) & (u < .51 + (v - .18) * .42) & (v > .18) & (v < .57)] = (.93, .91, .84)
        a[(u < .48) & (u > .48 - (v - .26) * .34) & (v > .26) & (v < .57)] = (.80, .32, .22)
    elif kind == 'hills':
        a = mix((.82, .55, .34), (.93, .80, .55), np.clip(v / .5, 0, 1))
        a[np.hypot(u - .68, v - .30) < .10] = (.97, .92, .74)
        for k, c in enumerate(((.50, .42, .50), (.32, .32, .42), (.16, .22, .22))):
            a[v > .46 + .15 * k + .07 * np.sin(u * (7 + 3 * k) + k * 2) + .03 * np.sin(u * 23 + k)] = c
    elif kind == 'blocks':
        a[:] = (.88, .86, .80)
        for x0, y0, x1, y1, c in ((.08, .10, .52, .46, (.72, .20, .14)), (.58, .10, .92, .30, (.10, .12, .15)), (.58, .36, .92, .62, (.86, .62, .16)), (.08, .52, .30, .92, (.12, .27, .44)), (.36, .68, .92, .92, (.62, .60, .56))):
            a[(u > x0) & (u < x1) & (v > y0) & (v < y1)] = c
    elif kind == 'flowers':
        a = mix((.23, .28, .27), (.36, .38, .32), v)
        a[v > .80] = (.34, .22, .14)
        for i, (px, py) in enumerate(((.34, .30), (.52, .20), (.68, .32), (.44, .42), (.60, .46), (.26, .46))):
            a[np.abs((u - .5) - (px - .5) * np.clip((.62 - v) / (.62 - py), 0, 1)) + (v < py) + (v > .62) < .014] = (.20, .36, .18)
            d = np.hypot(u - px, v - py)
            a[d < .078 + .018 * np.sin(6 * np.arctan2(v - py, u - px))] = ((.84, .30, .28), (.92, .78, .42), (.88, .86, .82))[i % 3]
            a[d < .024] = (.30, .18, .08)
        a[(np.abs(u - .5) < .10 + .07 * np.sin((v - .58) / .28 * np.pi)) & (v > .58) & (v < .86)] = (.70, .74, .76)
    elif kind == 'birches':
        a = mix((.20, .30, .30), (.44, .52, .42), v)
        a[v > .80] = (.40, .34, .16)
        for i, cx in enumerate((.10, .24, .43, .58, .77, .91)):
            t = np.abs(u - cx - .02 * np.sin(v * 5 + i)) < (.022, .035, .028, .040, .026, .034)[i]
            a[t & (v < .84)] = (.88, .87, .82)
            for k in range(4):                                               # a few dark scars in the bark
                a[t & (np.abs(v - (.10 + .19 * k + .043 * ((i * 3 + k) % 4))) < .012)] = (.16, .15, .15)
    elif kind == 'tower':                                                    # lighthouse
        a = mix((.10, .16, .27), (.42, .46, .52), np.clip(v / .7, 0, 1))
        a[(np.abs(v - .245 - (u - .62) * .16) < .012 + np.abs(u - .62) * .10) & (u < .60)] = (.80, .76, .52)
        a[v > .74] = (.08, .17, .24)
        a[v > .70 + .16 * np.abs(u - .64) ** .7 + .02 * np.sin(u * 40)] = (.10, .10, .11)
        t = np.abs(u - .64) < .045 + .05 * (v - .30)
        a[t & (v > .30) & (v < .74)] = (.88, .86, .82)
        a[t & (((v > .38) & (v < .48)) | ((v > .58) & (v < .68)))] = (.66, .17, .13)
        a[(np.abs(u - .64) < .040) & (v > .20) & (v < .29)] = (.98, .92, .62)
        a[(np.abs(u - .64) < .055) & (v > .16) & (v < .205)] = (.14, .12, .13)
    elif kind == 'cat':
        a = mix((.58, .36, .24), (.44, .25, .18), v)
        a[v > .84] = (.22, .13, .10)
        c = (.075, .075, .085)
        a[(np.hypot((u - .5) / .20, (v - .70) / .22) < 1) & (v < .88)] = c
        a[np.hypot((u - .5) / .145, (v - .40) / .125) < 1] = c
        for s in (-1, 1):
            a[(np.abs(u - .5 - s * .095) < (v - .20) * .42) & (v > .20) & (v < .36)] = c
            a[np.hypot((u - .5 - s * .062) / .026, (v - .39) / .024) < 1] = (.86, .78, .24)
            a[(np.abs(u - .5 - s * .062) < .008) & (np.abs(v - .39) < .022)] = (.02, .02, .02)
    elif kind == 'pears':
        a = mix((.30, .33, .40), (.40, .42, .46), v)
        a[v > .68] = (.74, .70, .62)
        for px, c in ((.30, (.62, .66, .22)), (.55, (.78, .60, .20)), (.77, (.56, .60, .20))):
            d = np.minimum(np.hypot((u - px) / .115, (v - .66) / .13), np.hypot((u - px) / .065, (v - .50) / .11))
            a[d < 1] = c
            a[(d < 1) & (u > px + .045)] = np.array(c) * .68
            a[(np.abs(u - px - (.40 - v) * .2) < .010) & (v > .33) & (v < .41)] = (.20, .12, .06)
    elif kind == 'mom':                                                      # who sleeps upstairs
        a = mix((.30, .36, .37), (.18, .22, .24), v) * (.85 + .3 * noise(n, n, 4, 73))[..., None]
        hair, skin_, coat = (.26, .15, .09), (.80, .61, .49), (.50, .17, .16)
        a[(np.hypot((u - .5) / .235, (v - .39) / .29) < 1) | ((np.abs(u - .5) < .225) & (v > .39) & (v < .70))] = hair
        a[(v > .74 + .9 * (np.abs(u - .5) - .10) ** 2 * 3) & (np.abs(u - .5) < .42)] = coat
        a[(np.abs(u - .5) < .065) & (v > .54) & (v < .77)] = np.array(skin_) * .80
        a[np.hypot((u - .5) / .145, (v - .41) / .195) < 1] = skin_
        a[(np.hypot((u - .5) / .145, (v - .41) / .195) < 1) & (u > .56)] = np.array(skin_) * .82
        a[(v < .31 + .20 * np.abs(u - .43)) & (np.hypot((u - .5) / .17, (v - .39) / .235) < 1)] = hair
        for ex in (.438, .562):
            a[(np.abs(u - ex) < .031) & (np.abs(v - .410) < .012)] = (.86, .82, .78)
            a[(np.abs(u - ex) < .013) & (np.abs(v - .410) < .012)] = (.16, .12, .10)
            a[(np.abs(u - ex) < .034) & (np.abs(v - .378) < .007)] = np.array(skin_) * .55
        a[(np.abs(u - .505) < .012) & (v > .42) & (v < .475)] = np.array(skin_) * .72
        a[(np.abs(u - .5) < .046) & (np.abs(v - .522 + 2.2 * (u - .5) ** 2) < .009)] = (.58, .24, .21)
    return a * (.92 + .14 * noise(n, n, 8, 74))[..., None]


# ---------------------------------------------------------------- part 4: mom, her room, and outside
def rose():
    """Mom's wallpaper: warm, plain, with thin light stripes."""
    h, w = 64, 64
    a = flat(h, w, (.60, .47, .43)) * (.90 + .16 * noise(h, w, 4, 90))[..., None]
    for x in range(0, w, 16):
        a[:, x:x + 2] = np.array((.72, .62, .55)) * (.92 + .12 * noise(h, w, 4, 91))[:, x:x + 2, None]
    return a


def quilt():
    """Patchwork bedspread, 8 x 8 patches."""
    n, r = 64, rng(92)
    a = np.zeros((n, n, 3))
    C = ((.62, .56, .46), (.50, .20, .18), (.24, .32, .40), (.60, .43, .22), (.36, .42, .32), (.70, .66, .58))
    for j in range(8):
        for i in range(8):
            a[j * 8:j * 8 + 8, i * 8:i * 8 + 8] = np.array(C[int(r.integers(0, 6))]) * r.uniform(.85, 1.08)
            if (i + j) % 3 == 0:
                a[j * 8 + 2:j * 8 + 6, i * 8 + 2:i * 8 + 6] *= .72
    a[::8], a[:, ::8] = a[::8] * .55, a[:, ::8] * .55
    return a * (.86 + .24 * noise(n, n, 8, 93))[..., None]


def concrete():
    h, w = 64, 64
    a = flat(h, w, (.34, .34, .35)) * (.74 + .44 * noise(h, w, 6, 94))[..., None]
    a[0], a[:, 0] = a[0] * .5, a[:, 0] * .5
    return a


def soffit():
    """Narrow wooden boards under the upper floor, running along u."""
    h, w = 64, 64
    a = flat(h, w, (.42, .28, .17)) * (.70 + .5 * np.repeat(noise(h, 8, 16, 103, 2)[:, :1], w, 1))[..., None]
    a *= (.88 + .2 * noise(h, w, 4, 104))[..., None]
    a[::8] *= .32
    return a


def grass():
    h, w = 64, 64
    return flat(h, w, (.10, .15, .08)) * (.35 + 1.1 * noise(h, w, 16, 95, 2))[..., None]


SKIN, HAIR, PYJAMA = (.80, .61, .49), (.26, .15, .09), (.50, .17, .16)      # the colours of her portrait


def mom_face(eyes=0.0, mouth=0.0, look=(0, 0), worry=0.0):
    """Mom's face from the front, 64 x 64, row 0 = top of the head. eyes, mouth: 0 = closed, 1 = wide open.
    look: where the pupils go (-1..1; + = picture right, down). worry: inner ends of the brows go up."""
    n = 64
    y, x = np.mgrid[0:n, 0:n].astype(float)
    v, u = (y + .5) / n, (x + .5) / n
    a = flat(n, n, SKIN) * (.93 + .12 * noise(n, n, 8, 96))[..., None]
    a *= (1 - .22 * np.clip((np.abs(u - .5) - .20) / .3, 0, 1))[..., None]
    red = np.maximum(0, 1 - np.hypot((np.abs(u - .5) - .20) / .10, (v - .62) / .07))[..., None]
    a = a * (1 - .30 * red) + np.array((.76, .36, .30)) * .30 * red
    for s in (-1, 1):
        q = np.abs(u - .5 - s * .165)
        d = s * (u - .5) - .165
        a[(q < .105) & (np.abs(v - .425 + .022 * (1 - (q / .105) ** 2) + worry * (.004 - .22 * d)) < .013)] = np.array(HAIR) * 1.1                      # brow
        a[(q < .10) & (np.abs(v - .505) < .055)] *= .90                                                                      # socket
        lid = .036 * eyes * np.sqrt(np.clip(1 - (q / .088) ** 2, 0, 1))
        ball = (q < .088) & (np.abs(v - .505) < lid)
        a[ball] = (.88, .86, .82)
        g = np.hypot(u - .5 - s * .165 - .040 * look[0], v - .505 - .020 * look[1])
        a[ball & (g < .036)] = (.24, .16, .10)
        a[ball & (g < .018)] = (.02, .02, .02)
        low = .505 + (.036 * eyes if eyes > .15 else .012) * np.sqrt(np.clip(1 - (q / .092) ** 2, 0, 1))
        a[(q < .092) & (np.abs(v - (low if eyes <= .15 else 1.01 - low)) < .011)] = np.array(HAIR) * .55                      # lashes
    a[(np.abs(u - .5) < .040) & (np.abs(v - .655) < .012)] *= .68           # under the nose
    w, o = .115 - .03 * mouth, .012 + .062 * mouth
    m = np.hypot((u - .5) / w, (v - .765) / (o + .012)) < 1
    a[m] = (.60, .27, .24)
    if mouth > .1:
        a[np.hypot((u - .5) / (w * .72), (v - .765) / o) < 1] = (.10, .02, .02)
    else:
        a[(np.abs(u - .5) < w * .95) & (np.abs(v - .765) < .008)] = (.36, .14, .13)
    return a


def hair():
    h, w = 64, 64
    a = flat(h, w, HAIR) * (.60 + .55 * np.repeat(noise(4, w, 16, 97, 2)[:1], h, 0))[..., None]
    return a * (.85 + .3 * noise(h, w, 8, 98))[..., None]

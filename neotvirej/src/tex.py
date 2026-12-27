"""Textures of the flat, the landing and the yard: made with numpy, nothing is downloaded."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vent_horror', 'src'))
import numpy as np
from textures import cloth, flat, noise, rng

FONT = {'K': '101 101 110 101 101', 'U': '101 101 101 101 111', 'B': '110 101 110 101 110', 'A': '010 101 111 101 101', 'O': '111 101 101 101 111', 'D': '110 101 101 101 110',
        'M': '10001 11011 10101 10001 10001', 'V': '101 101 101 101 010', '6': '111 100 111 101 111', '3': '111 001 011 001 111', '!': '1 1 1 0 1', ',': '00 00 00 01 10', ' ': '0 0 0 0 0'}


def write(a, x, y, text, c, k=1):
    """Pixel letters with the top left corner at x, y. 'Á' = A with an accent."""
    for ch in text:
        g = FONT['A' if ch == 'Á' else ch].split()
        for j, row in enumerate(g):
            for i, q in enumerate(row):
                if q == '1':
                    a[y + j * k:y + (j + 1) * k, x + i * k:x + (i + 1) * k] = c
        if ch == 'Á':
            a[y - 2 * k:y - k, x + 2 * k:x + 3 * k] = c
        x += (len(g[0]) + 1) * k
    return a


def tapeta():
    """The brown and ochre wallpaper of the seventies: rings in rows."""
    h, w = 64, 64
    a = flat(h, w, (.63, .56, .43))
    y, x = np.mgrid[0:h, 0:w]
    for oy, ox in ((0, 0), (16, 16)):
        d = np.hypot((x + ox) % 32 - 15.5, ((y + oy) % 32 - 15.5) * .82)
        a[np.abs(d - 11) < 1.7] = (.50, .37, .22)
        a[np.abs(d - 6) < 1.5] = (.66, .43, .20)
        a[d < 2.6] = (.45, .32, .20)
    a *= (.82 + .30 * noise(h, w, 4, 201))[..., None]
    return a * (1 + rng(202).normal(0, .025, (h, w, 1)))


def lino():
    """Linoleum that pretends to be parquet."""
    a, r = np.zeros((64, 64, 3)), rng(203)
    for by in range(4):
        for bx in range(4):
            for s in range(4):
                c = np.array((.40, .27, .155)) * r.uniform(.78, 1.12)
                q = a[by * 16:by * 16 + 16, bx * 16:bx * 16 + 16]
                if (bx + by) % 2:
                    q[s * 4:s * 4 + 4] = c
                    q[s * 4] *= .55
                else:
                    q[:, s * 4:s * 4 + 4] = c
                    q[:, s * 4] *= .55
    return a * (.80 + .36 * noise(64, 64, 4, 204))[..., None]


def carpet():
    return cloth((.23, .28, .36), 205) * (1 + rng(206).normal(0, .09, (32, 32, 1)))


def kidwall():
    h, w = 64, 64
    a = flat(h, w, (.55, .60, .62)) * (.86 + .24 * noise(h, w, 4, 207))[..., None]
    y, x = np.mgrid[0:h, 0:w]
    for cx, cy in ((10, 12), (42, 28), (22, 48), (56, 58)):                   # small faded stars
        a[(np.abs(x - cx) + np.abs(y - cy) < 4) & ((x == cx) | (y == cy) | (np.abs(x - cx) + np.abs(y - cy) < 2))] = (.80, .74, .48)
    return a


def frontdoor():
    h, w = 128, 56
    g = noise(h, w, 4, 208)
    a = flat(h, w, (.36, .215, .125)) * (.72 + .5 * np.repeat(g[:1], h, 0) + .14 * noise(h, w, 8, 209))[..., None]
    a[:, 27:29] *= .72
    a[104:] *= np.linspace(1, .72, 24)[:, None, None]
    return a


def whitedoor():
    a = flat(128, 56, (.70, .68, .61)) * (.88 + .18 * noise(128, 56, 4, 210))[..., None]
    a[100:] *= np.linspace(1, .78, 28)[:, None, None]
    a[56:76, 44:] *= .88
    return a


def sign():
    """The paper on his door."""
    a = flat(24, 48, (.90, .88, .80))
    for i, (ch, c) in enumerate(zip('KUBA', ((.80, .16, .12), (.12, .35, .75), (.12, .55, .22), (.88, .50, .08)))):
        write(a, 5 + i * 10, 6 + (i % 2) * 2, ch, c, 2)
    return a


def note():
    """Mum's note by the intercom: the rule, before anyone knows it is one."""
    a = flat(40, 44, (.90, .82, .40)) * (.92 + .12 * noise(40, 44, 3, 211))[..., None]
    ink = (.10, .12, .32)
    write(a, 5, 5, 'KUBO,', ink, 2)
    write(a, 4, 19, 'DOMA V 6!', ink)
    write(a, 16, 31, 'MÁMA', ink)
    a[27, 4:36] = (.72, .14, .10)
    return a


def quilt():
    """His blanket: night blue with stars and rockets."""
    a = flat(64, 64, (.13, .20, .42)) * (.80 + .35 * noise(64, 64, 4, 212))[..., None]
    for cx, cy in ((8, 9), (40, 6), (24, 26), (56, 30), (8, 44), (40, 56)):
        for d in range(-3, 4):
            k = 3 - abs(d)
            a[(cy + d) % 64, max(0, cx - k):cx + k + 1] = (.90, .76, .28)
    for cx, cy in ((24, 8), (52, 14), (10, 24), (40, 34), (24, 50), (56, 48)):
        a[cy - 5:cy + 4, cx - 1:cx + 2] = (.80, .80, .78)
        a[cy - 6, cx], a[cy + 2:cy + 5, cx - 2], a[cy + 2:cy + 5, cx + 2] = (.80, .18, .12), (.80, .18, .12), (.80, .18, .12)
        a[cy - 2, cx] = (.20, .45, .70)
    return a


def football():
    h, w = 64, 44
    a = flat(h, w, (.20, .48, .26)) * (.85 + .2 * noise(h, w, 4, 213))[..., None]
    y, x = np.mgrid[0:h, 0:w]
    d = np.hypot(x - 22, y - 34)
    a[d < 14] = (.88, .88, .84)
    for cx, cy in ((22, 34), (12, 28), (32, 28), (16, 44), (28, 44), (22, 21)):
        a[(np.hypot(x - cx, y - cy) < 3.6) & (d < 14)] = (.08, .08, .10)
    a[4:12, 6:38] = (.86, .80, .20)
    a[0:1], a[-1:], a[:, 0:1], a[:, -1:] = .8, .8, .8, .8
    return a


def terrazzo():
    a, r = flat(64, 64, (.40, .39, .36)), rng(214)
    for c, n in (((.62, .60, .55), 260), ((.20, .19, .18), 200), ((.46, .32, .24), 110)):
        a[r.integers(0, 64, n), r.integers(0, 64, n)] = c
    a[0], a[:, 0] = a[0] * .5, a[:, 0] * .5
    return a * (.84 + .26 * noise(64, 64, 4, 215))[..., None]


def oilpaint():
    """The shiny lower half of every staircase."""
    return flat(64, 64, (.36, .44, .33)) * (.80 + .34 * noise(64, 64, 4, 216))[..., None]


def plaster():
    return flat(64, 64, (.66, .64, .57)) * (.80 + .30 * noise(64, 64, 5, 217))[..., None]


def liftdoor():
    a = flat(96, 48, (.42, .46, .47)) * (.80 + .30 * noise(96, 48, 4, 218))[..., None]
    r = rng(219)
    for _ in range(26):                                                      # scratches
        y, x, n = r.integers(30, 90), r.integers(4, 36), r.integers(2, 9)
        a[y, x:x + n] *= 1.35
    return a


def wired():
    """Wired glass: you look through it, only the wire is solid."""
    a = np.dstack([flat(48, 16, (.30, .29, .24)), np.zeros((48, 16))])
    a[::6, :, 3], a[:, ::5, 3] = 1, 1
    return a


def glass():
    """A mirror nobody stands in front of."""
    a = flat(64, 24, (.20, .17, .13)) * np.linspace(1.15, .7, 64)[:, None, None]
    y, x = np.mgrid[0:64, 0:24]
    a[((x * 1.6 + y) % 40) < 7] *= 1.35
    return a


def number():
    a = flat(24, 20, (.66, .64, .57))
    a[:] = (.66, .64, .57)
    return write(a, 5, 4, '3', (.12, .13, .13), 3)


def facade(lit=True):
    """The panelák across the yard: 12 windows wide, 8 floors. Row 0 = top. lit: only what glows."""
    a = np.zeros((128, 192, 3)) if lit else flat(128, 192, (.40, .39, .40)) * (.84 + .24 * noise(192, 192, 6, 220)[:128])[..., None]
    r = rng(221)
    for f in range(8):
        for k in range(12):
            y, x = f * 16 + 4, k * 16 + 3
            on = r.random() < .13
            if lit:
                if on:
                    a[y:y + 8, x:x + 10] = np.array(((1.0, .72, .32), (1.0, .82, .50), (.45, .62, 1.0))[r.integers(0, 3)]) * r.uniform(.6, 1)
                    a[y:y + 8, x + 5] = 0
            else:
                a[y:y + 8, x:x + 10] = (.05, .06, .08)
                a[y:y + 8, x + 5] = (.45, .44, .44)
                a[y + 8, x - 1:x + 11] = (.62, .62, .64)                       # snow on the sill
        if not lit:
            a[f * 16] = (.22, .21, .22)
    if not lit:
        a[:, ::48] = (.22, .21, .22)
    return a


def snow():
    return flat(64, 64, (.74, .78, .86)) * (.86 + .20 * noise(64, 64, 6, 222))[..., None]


def path():
    a = flat(64, 64, (.40, .41, .45)) * (.72 + .5 * noise(64, 64, 6, 223))[..., None]
    a[noise(64, 64, 8, 224) > .60] = (.68, .72, .80)
    return a


def sky():
    """A snowy night over a town: orange from below."""
    h, w = 64, 128
    t = (np.arange(h) / h)[:, None, None]
    return ((1 - t) * np.array((.07, .07, .12)) + t * np.array((.30, .19, .15))) * (.8 + .4 * noise(128, 128, 5, 225)[:h, :w])[..., None]


def unit_front():
    """Kitchen cupboards: cream laminate with a brown edge."""
    a = flat(32, 32, (.70, .63, .44)) * (.88 + .2 * noise(32, 32, 4, 226))[..., None]
    a[:2], a[-2:], a[:, :2], a[:, -2:] = (.30, .19, .11), (.30, .19, .11), (.30, .19, .11), (.30, .19, .11)
    a[5:7, 11:21] = (.50, .50, .48)
    return a


def tiles():
    a = flat(32, 32, (.74, .72, .62)) * (.90 + .16 * noise(32, 32, 4, 227))[..., None]
    a[::8], a[:, ::8] = (.44, .42, .36), (.44, .42, .36)
    return a


def face(eyes=1.0, mouth=0.0, look=(0, 0), worry=0.5, skin=(.78, .58, .47), hair=(.19, .11, .06), fringe=0.0, cold=0.0, kid=False, grin=0.0, pin=1.0):
    """A face from the front, 64 x 64, row 0 = top of the head. It could be a boy or a girl. eyes, mouth: 0 = closed, 1 = wide. fringe: how far the hair hangs down. cold: red nose and cheeks.
    grin: 1 = from ear to ear, more teeth than a child has. pin: size of the pupils."""
    n = 64
    y, x = np.mgrid[0:n, 0:n].astype(float)
    v, u = (y + .5) / n, (x + .5) / n
    a = flat(n, n, skin) * (.92 + .13 * noise(n, n, 8, 246))[..., None]
    a *= (1 - .26 * np.clip((np.abs(u - .5) - .20) / .3, 0, 1))[..., None]
    red = np.maximum(0, 1 - np.minimum(np.hypot((np.abs(u - .5) - .20) / .10, (v - .62) / .07), np.hypot((u - .5) / .06, (v - .61) / .06)))[..., None] * (.18 + .5 * cold)
    a = a * (1 - red) + np.array((.76, .26, .22)) * red
    for s in (-1, 1):
        q = np.abs(u - .5 - s * .165)
        d = s * (u - .5) - .165
        a[(q < .10) & (np.abs(v - .415 + .015 * (1 - (q / .10) ** 2) + worry * (.004 - .22 * d)) < (.009 if kid else .016))] = np.array(hair) * (1.9 if kid else 1.1)
        a[(q < .10) & (np.abs(v - .505) < .060)] *= .80
        e = .100 if kid else .085
        lid = .038 * eyes * np.sqrt(np.clip(1 - (q / e) ** 2, 0, 1))
        ball = (q < e) & (np.abs(v - .505) < lid)
        a[ball] = (.86, .85, .82)
        g = np.hypot(u - .5 - s * .165 - .040 * look[0], v - .505 - .020 * look[1])
        a[ball & (g < (.052 if kid else .040) * pin)] = (.20, .15, .10)
        a[ball & (g < (.030 if kid else .020) * pin)] = (.02, .02, .02)
        if eyes <= .15:
            a[(q < .088) & (np.abs(v - .517) < .010)] = np.array(hair) * .6
    a[(np.abs(u - .5) < .036) & (np.abs(v - .655) < .011)] *= .66
    w, o = (.055 if kid else .085) - .02 * mouth, .055 * mouth
    if grin:
        wd = .06 + .20 * grin
        du = np.clip(np.abs(u - .5) / wd, 0, 1)
        mid, half = .800 - .115 * grin * du ** 2, (.012 + .040 * grin) * np.sqrt(1 - du ** 2)
        on = np.abs(u - .5) < wd
        a[on & (np.abs(v - mid) < half + .014)] = np.array(skin) * (.50, .30, .30)
        a[on & (np.abs(v - mid) < half)] = (.80, .77, .64)
        a[on & (np.abs(v - mid) < half) & ((x % 4 == 1) | (np.abs(v - mid) < .008))] = (.13, .05, .04)
    elif mouth > .1:
        a[np.hypot((u - .5) / w, (v - .765) / (o + .010)) < 1] = np.array(skin) * (.72, .56, .56)
        a[np.hypot((u - .5) / (w * .76), (v - .765) / o) < 1] = (.09, .02, .02)
    else:
        a[(np.abs(u - .5) < w) & (np.abs(v - .765) < .009)] = np.array(skin) * (.52, .38, .38)
    if fringe:
        a[v < fringe + .045 * np.sin(u * 23) + .03 * np.sin(u * 51 + 1)] = hair
    return a


def oldskin():
    """Klekánice: grey and thin as paper, dark in the folds."""
    h = w = 64
    a = flat(h, w, (.74, .72, .66)) * (.70 + .42 * noise(h, w, 4, 247))[..., None]
    n = noise(h, w, 4, 248)
    vein = np.exp(-((n - .5) / .014) ** 2)[..., None]
    a = a * (1 - .5 * vein) + .5 * vein * np.array((.24, .25, .31))
    a[::7] *= .82                                                            # folds across
    return a


def rag():
    a = flat(64, 64, (.26, .24, .22)) * (.6 + .7 * noise(64, 64, 6, 249))[..., None]
    a[:, ::3] *= .8
    return a

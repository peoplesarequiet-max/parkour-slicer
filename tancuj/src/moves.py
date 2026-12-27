"""The choreography. Everything is counted in beats, so it fits a song of any tempo.

A move is a list of (beat, pose). K(...) = the resting pose with some numbers changed; flip() = the same with left and right swapped. All of them last 8 beats."""
import math
import numpy as np
from figure import I, P, REST

N = len(P)
_rest = np.zeros(N)
for _n, _v in REST.items():
    _rest[I[_n]] = _v
SWAP = np.array([I[n[:-1] + dict(L='R', R='L')[n[-1]]] if n[-1] in 'LR' else i for i, n in enumerate(P)])
SIGN = np.array([-1.0 if n in ('px', 'pyaw', 'proll', 'cyaw', 'croll', 'hyaw', 'hroll', 'spin') or n[:2] == 'fx' or n[:4] == 'fyaw' else 1.0 for n in P])


def K(base=None, **k):
    """hands='LR' values as tuples: hL=(out, forward, up), fL=(x, forward, up[, yaw, pitch])"""
    x = (_rest if base is None else base).copy()
    for n, v in k.items():
        if n in ('hL', 'hR'):
            for a, q in zip(('ho', 'hf', 'hu', 'meet', 'eye', 'elb'), v):
                x[I[a + n[1]]] = q
        elif n in ('fL', 'fR'):
            for a, q in zip(('fx', 'fy', 'fz', 'fyaw', 'fpitch'), v):
                x[I[a + n[1]]] = q
        else:
            x[I[n]] = v
    return x


FIST = dict(curlL=.9, curlR=.9, idxL=.9, idxR=.9)


def flip(x):
    return (x * SIGN)[SWAP]


def both(keys, beats=None):
    """The same again on the other side."""
    n = beats or keys[-1][0] + (keys[-1][0] - keys[-2][0])
    return list(keys) + [(b + n, flip(x)) for b, x in keys]


def rep(keys, n, times):
    return [(b + n * i, x) for i in range(times) for b, x in keys]


# ---------------------------------------------------------------- the moves
def sturdy():
    """Low, on one leg, the other one kicks across in front; every half beat a hop. Then the knees go in and out, a spin, a stomp."""
    kick = K(pz=.80, px=-.10, proll=-7, pyaw=14, ppitch=-5, cpitch=9, cyaw=-22, hpitch=-6, fL=(-.10, -.02, 0, 12, 0), fR=(.44, .44, .30, -22, 30), hL=(.12, .55, -.10, .25), hR=(.42, -.38, -.62), **FIST)
    down = K(pz=.74, px=.02, proll=2, pyaw=4, ppitch=2, cpitch=12, cyaw=0, fL=(-.17, -.10, 0, 14, 0), fR=(.13, .10, 0, -12, 0), hL=(.18, .34, -.42, .1), hR=(.20, .28, -.45, .1), **FIST)
    a = both([(0, kick), (.5, down)], 1)                                    # 2 beats: right, left
    out = K(pz=.72, px=.06, ppitch=4, cpitch=10, croll=6, fL=(-.30, .02, 0, 34, 0), fR=(.34, .04, .0, -34, 0), hL=(.62, .30, .02, 0, 0, .3), hR=(.62, .30, .02, 0, 0, .3))
    in_ = K(pz=.86, px=-.03, ppitch=0, cpitch=6, croll=-4, fL=(-.12, .02, 0, -18, 0), fR=(.12, .04, 0, 18, 0), hL=(.0, .52, -.16, .55), hR=(.0, .50, -.05, .55))
    spin = lambda q: K(pz=.92, fL=(-.02, 0, 0, 0, -14), fR=(.16, .22, .42, 10, -10), hL=(.05, .42, -.10, .5), hR=(.05, .40, .02, .5), spin=q)
    end = K(pz=.74, ppitch=6, cpitch=8, hpitch=-14, fL=(-.34, 0, 0, 24, 0), fR=(.34, .06, 0, -24, 0), hL=(.50, .22, -.52, 0, 0, .3), hR=(.30, .62, .30), spin=360, croll=-8, cyaw=10)
    return rep(a, 2, 2) + [(4, out), (4.5, in_), (5, flip(out)), (5.5, flip(in_)), (6, spin(95)), (6.5, spin(255)), (7, end), (7.5, end)]


def paty():
    """Heel in front, back, the other heel, both arms swing against it. At the end the hands become glasses."""
    tap = K(pz=.86, px=-.06, proll=-5, pyaw=-6, ppitch=-7, cpitch=12, cyaw=8, hroll=5, fL=(-.12, -.04, 0, 6, 0), fR=(.15, .44, .02, -8, 34), hL=(.20, -.42, -.80), hR=(.20, -.42, -.80), **FIST)
    back = K(pz=.93, px=0, ppitch=0, cpitch=0, fL=(-.14, -.02, 0, 6, 0), fR=(.14, .0, 0, -6, 0), hL=(.14, .62, -.42, .1), hR=(.14, .62, -.42, .1), **FIST)
    a = both([(0, tap), (.5, back)], 1)
    g = K(pz=.84, px=.07, proll=6, croll=-9, hroll=-10, cpitch=8, fL=(-.24, 0, 0, 16, 0), fR=(.24, 0, 0, -16, 0), hL=(0, 0, 0, 0, 1, .7), hR=(0, 0, 0, 0, 1, .7), curlL=.3, curlR=.3, idxL=.6, idxR=.6)
    h = K(g, pz=.92, px=0, proll=0, croll=0, hroll=0)
    return rep(a, 2, 3) + [(6, g), (6.5, h), (7, flip(g)), (7.5, h)]


def ruce():
    """The one with the hands: push right, push left, up, down on the hips, roll, look through a V, clap."""
    st = dict(fL=(-.27, 0, 0, 16, 0), fR=(.27, 0, 0, -16, 0))
    push = K(pz=.88, px=.13, proll=11, croll=-8, cyaw=-14, hyaw=-22, hroll=6, hR=(.86, .34, .12, 0, 0, .2), hL=(.0, .42, -.12, .75), **st)
    up = K(pz=.95, px=-.09, proll=-8, croll=6, hpitch=-12, hL=(-.05, .16, .96, .4, 0, .6), hR=(-.05, .16, .96, .4, 0, .6), **st)
    hips = K(pz=.84, px=.12, proll=12, croll=-9, hroll=8, hL=(.20, .14, -.66, 0, 0, .9), hR=(.20, .14, -.66, 0, 0, .9), **st)
    roll = lambda q, x: K(pz=.86 - .03 * math.cos(q), px=x, proll=x * 80, cpitch=10, hL=(0, .52 + .12 * math.cos(q), -.22 + .15 * math.sin(q), .85), hR=(0, .52 - .12 * math.cos(q), -.22 - .15 * math.sin(q), .85), **st)
    see = lambda q: K(pz=.88, px=-.10 * q, proll=-8 * q, croll=5 * q, hyaw=12 * q, hR=(-.16 - .20 * q, .38, .30, .4, 0, .8), hL=(.20, .14, -.66, 0, 0, .9), curlL=.9, idxL=.9, **st)
    clap = K(pz=.80, ppitch=5, cpitch=8, hpitch=-8, hL=(0, .62, .12, .97), hR=(0, .62, .12, .97), **st)
    return [(0, push), (1, flip(push)), (2, up), (2.5, flip(up)), (3, hips), (3.5, flip(hips))] + [(4 + .25 * i, roll(i * math.pi / 2, .07 * (-1) ** (i // 2))) for i in range(6)] + [(5.5, see(1)), (6.5, see(-1)), (7, K(clap, pz=.92, hL=(.35, .5, .12, .3), hR=(.35, .5, .12, .3))), (7.5, clap)]


def houpacka():
    """Straight arms from side to side, one in front and one behind, the hips always the other way."""
    st = dict(fL=(-.24, 0, 0, 14, 0), fR=(.24, 0, 0, -14, 0))
    a = K(pz=.87, px=.15, proll=9, croll=-9, hroll=5, cyaw=6, hL=(.48, -.30, -.80), hR=(-.30, .44, -.72, .5), **st)
    b = K(pz=.87, px=.15, proll=9, croll=-9, hroll=5, cyaw=-6, hL=(.48, .30, -.80), hR=(-.30, -.42, -.70, .35), **st)
    m = K(pz=.92, hL=(.30, .45, -.70, .2), hR=(.30, .45, -.70, .2), **st)
    s = [(0, a), (.5, flip(a)), (1, b), (1.5, flip(a)), (2, a), (2.5, flip(b)), (3, a), (3.5, flip(a))]
    return s + [(b_ + 4, flip(x)) for b_, x in s[:6]] + [(7, m), (7.5, K(m, pz=.80, hL=(.40, .30, -.55), hR=(.40, .30, -.55)))]


def beh():
    """Running on the spot: one knee up while the other foot slides back."""
    up = K(pz=.95, ppitch=6, cpitch=6, cyaw=16, fL=(-.12, .02, 0, 4, 0), fR=(.13, .26, .40, -4, -12), hL=(.10, .52, -.02, .1), hR=(.28, -.38, -.60), **FIST)
    land = K(pz=.80, ppitch=4, cpitch=8, cyaw=-8, fL=(-.13, -.36, 0, 4, -26), fR=(.13, .30, 0, -4, 0), hL=(.22, -.10, -.70), hR=(.14, .46, -.40, .1), **FIST)
    return rep(both([(0, up), (.5, land)], 1), 2, 4)


def finale():
    """Two heavy hits, shoulders, a jump, and on the last beat everybody points at you."""
    st = dict(fL=(-.36, 0, 0, 22, 0), fR=(.36, 0, 0, -22, 0))
    dab = K(pz=.78, px=-.10, proll=-6, croll=-14, cyaw=14, hyaw=24, hpitch=26, hR=(.72, .22, .62), hL=(-.10, .44, .26, .85, 0, .9), **st)
    lock = K(pz=.76, px=.06, cpitch=12, croll=8, hL=(.30, .40, -.50, .1, 0, .4), hR=(.10, .60, .26, .1, 0, .3), **FIST, **st)
    shy = lambda q: K(pz=.86, px=.05 * q, croll=12 * q, hroll=-9 * q, hL=(.46, .10, -.74, 0, 0, .3), hR=(.46, .10, -.74, 0, 0, .3), **st)
    low = K(pz=.62, ppitch=14, cpitch=16, hpitch=-16, hL=(.40, -.45, -.55), hR=(.40, -.45, -.55), **st)
    fly = K(pz=.96, jump=.34, cpitch=-8, hpitch=-6, fL=(-.44, -.05, .06, 24, -24), fR=(.44, -.05, .06, -24, -24), hL=(.60, .10, .76), hR=(.60, .10, .76))
    you = K(pz=.74, ppitch=5, cpitch=8, cyaw=12, hpitch=-6, hR=(.10, .95, .16, .25), curlR=1, curlL=.9, idxL=.9, hL=(.24, .12, -.60, 0, 0, .9), fL=(-.38, -.08, 0, 24, 0), fR=(.36, .10, 0, -20, 0))
    return [(0, dab), (1, flip(dab)), (2, lock), (3, flip(lock)), (4, shy(1)), (4.5, shy(-1)), (5, shy(1)), (5.5, shy(-1)), (6, low), (6.75, fly), (7.5, you)]


def spatne():
    """The clerk who cannot dance: stiff, late, never the same twice, one arm forgets what it does."""
    a = K(pz=.97, px=.03, croll=4, hroll=-8, fL=(-.10, 0, 0, 2, 0), fR=(.10, 0, 0, -2, 0), hL=(.62, .20, -.30, 0, 0, 1.0), hR=(.30, .30, -.55, 0, 0, 1.0))
    b = K(a, px=-.05, croll=-5, hroll=12, cyaw=18, hL=(.70, .10, .20, 0, 0, 1.0), hR=(.60, -.10, -.62), fR=(.16, .10, .12, -10, 20))
    c = K(a, px=.04, pyaw=-14, hyaw=20, hL=(.30, .52, -.20), hR=(.74, .10, .10, 0, 0, 1.2), fL=(-.22, .02, .0, 30, 0), hpitch=10)
    e = K(a, pz=.90, ppitch=12, cpitch=-6, hL=(.10, .30, -.80), hR=(.10, .30, -.80), hpitch=-14, fL=(-.10, 0, 0, -20, 0), fR=(.10, 0, 0, 20, 0))
    return [(0, a), (.8, b), (1.7, c), (2.3, e), (3.2, b), (3.9, flip(c)), (4.6, a), (5.5, flip(b)), (6.4, c), (7.1, e)]


MOVES = dict(sturdy=sturdy, paty=paty, ruce=ruce, houpacka=houpacka, beh=beh, finale=finale, spatne=spatne)
_made = {n: f() for n, f in MOVES.items()}
SNAP = dict(sturdy=.62, paty=.66, ruce=.60, houpacka=.80, beh=.74, finale=.45, spatne=.95)                  # how much of the time between two poses the movement takes; the rest is a stop
BOUNCE = dict(sturdy=.02, paty=.03, ruce=.045, houpacka=.02, beh=.0, finale=.02, spatne=.01)


def ease(k):
    """Fast away, a hair too far, back."""
    k = min(1, max(0, k))
    return 1 - (1 - k) ** 3 * (1 + .0 * k) + .10 * math.sin(math.pi * k) * k * (1 - k) * 2


def blend(a, b, k, gap):
    x = a + (b - a) * ease(k)
    for s in 'LR':                                                          # a foot that goes somewhere else is lifted on the way
        i = [I[n + s] for n in ('fx', 'fy', 'fz')]
        far = math.hypot(b[i[0]] - a[i[0]], b[i[1]] - a[i[1]])
        if far > .012 and 0 < k < 1:
            x[i[2]] += min(.12, .01 + far * .30) * math.sin(math.pi * min(1, ease(k)))
        x[i[2]] = max(0, x[i[2]])
    return x


def pose(seq, b, start=None):
    """seq: names of moves, 8 beats each. b: the beat. start: the pose they come from."""
    n = int(b // 8)
    if n >= len(seq):
        x = _made[seq[-1]][-1][1].copy()
        x[I['spin']] = 0
        return x
    q, keys, name = b - 8 * n, _made[seq[n]], seq[n]
    i = max(j for j, (t, _) in enumerate(keys) if t <= q + 1e-9)
    t0, to = keys[i]
    t1 = keys[i + 1][0] if i + 1 < len(keys) else 8
    if i:
        fr = keys[i - 1][1]
    elif n:
        fr = _made[seq[n - 1]][-1][1].copy()
        fr[I['spin']] = 0                                                   # a whole turn is no turn
    else:
        fr = _rest if start is None else start
    x = blend(fr, to, (q - t0) / ((t1 - t0) * SNAP[name]), t1 - t0)
    x[I['pz']] -= BOUNCE[name] * (.5 + .5 * math.cos(2 * math.pi * b)) if x[I['jump']] < .01 else 0
    return x


rest = lambda: _rest.copy()

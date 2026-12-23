"""The whole short as one timeline (seconds). Picture, checks and sound all read their timing from here.

  check                                       every creature frame: sliding, reach, clipping
  render RAWDIR SAMPLES FRAME [FRAME ...]     or FIRST:LAST:STEP
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bpy                                                                  # before mathutils
from mathutils import Euler, Vector
import creature, room
from crawl import Crawl, ease
from creature import unit

FPS, LEN = 30, 37.5
X, W, H, L = room.DOOR_X, room.W, room.H, room.L
VC = np.array(((room.VENT[0] + room.VENT[1]) / 2, W - .012, (room.VENT[2] + room.VENT[3]) / 2))
HOOK_END, POV, BREAK, LAND, SILENCE, GONE, BLACK = 1.80, 2.0, 13.02, 13.60, 14.0, 27.45, 30.0
# whispered narration (voice/NAME.wav): silent from the first bang (6.15 s) until the black at the end
SAY = [('1_vent', .02), ('2_woke', 2.08), ('3_still', 4.38), ('4_next', 30.15), ('5_run', 31.95), ('6_sleep', 34.80)]
# (from, to, lines, centre height, size of one letter pixel at 1080 wide)
TEXTS = [(.10, HOOK_END, 'Something|was in|my vent.', .205, 15), (30.15, LEN - .2, 'What would|you do|next?', .195, 15),
         (31.95, LEN - .2, 'Jump out|of bed and|start running', .435, 10), (34.80, LEN - .2, 'or', .573, 10),
         (34.95, LEN - .2, "Act like|you're asleep", .690, 10)]

# ---------------------------------------------------------------- the thing's route and rhythm
F = lambda x, y: (x, 2 * W + H - y)                                         # floor point -> unfolded plane
WAY = [(X, W + 2.6), (X, W + 1.6), (X, W + .7), (X, W - .05), (X - .06, W - .52), (X - .32, W - .98), (X - .78, W - 1.30),
       (X - 1.28, W - 1.42), (X - 1.68, W - 1.26), (X - 1.76, W - .86), (X - 1.50, W - .44), (X - 1.20, W), (X - 1.08, W + .42),
       (X - 1.05, W + 1.0), (X - 1.06, W + 1.7), (X - 1.12, W + 2.2), F(3.24, W - .05), F(3.14, 2.12), F(2.98, 1.62), F(2.86, 1.14),
       F(2.62, .74), F(2.25, .55), F(1.80, .52), F(1.30, .52), F(.80, .52), F(.42, .52), F(.05, .52)]
BED_X, BED_Y, BED_Z = room.BED_AT[0] + room.BED[2], room.BED_AT[1] + room.BED[1], room.BED[3]
_kw = dict(bed=(BED_X, BED_Y), vent=float(VC[2]), low=(2 * W + H - 1.45, 2 * W + H - .80), width=lambda q: 1.0 if q < W else (.86 if q < W + H + 1.1 else .62))
_p = Crawl(room, WAY, 2.0, [(0, 1, .1), (1, 2, .1)], 2, **_kw)


def s_near(x, q):
    return float(_p.s[np.argmin(((_p.uv - (x, q)) ** 2).sum(1))])


STOPS = [_p.s_vent - .62, _p.s_vent + .19, s_near(X - .74, W - 1.29), s_near(X - 1.70, W - 1.22), s_near(X - 1.05, W + 1.12),
         s_near(*F(3.02, 1.72)), s_near(*F(.42, .52))]
TIMES = [(17.25, 19.35), (20.0, 20.90), (21.35, 22.25), (23.05, 24.25), (24.60, 25.50), (26.10, 27.40)]
MOVES = [(a, b, s1 - s0, *(['slow'] if i == 0 else [])) for i, ((a, b), s0, s1) in enumerate(zip(TIMES, STOPS, STOPS[1:]))]
FREEZES = [(b[1], c[0]) for b, c in zip(TIMES[1:], TIMES[2:])]
crawl = Crawl(room, WAY, STOPS[0], MOVES, 32.0, stares=[(18.35, 20.0, 1.0)], lip=((18.75, 0), (19.15, 1)), **_kw)


# ---------------------------------------------------------------- banging in the duct
def _bangs():
    """(time, strength 0..1): fast metallic gallops, further apart and faint first, then close and frantic."""
    r, t, out = np.random.default_rng(12), 6.15, []
    while t < 12.45:
        k = (t - 6.15) / 6.3
        for _ in range(r.integers(4, 7) + int(5 * k)):
            g = (.05 + .95 * k ** 2.1) * r.uniform(.72, 1.0)
            if t < 12.55:
                out.append((t, g))
            t += r.uniform(.070, .105) * (1.15 - .25 * k)
        t += r.uniform(.24, .50) * (1.15 - .75 * k)
    return out + [(12.70, .95), (12.86, .9), (BREAK, 1.25)]


BANGS = _bangs()
LOOSE = next(t for t, _ in BANGS if t > 11.4)                                # one screw lets go here


def cover(t):
    """Vent cover: shakes on every bang, hangs crooked, breaks off, tumbles, slaps down on the floor."""
    end, rot_end = np.array((X - .12, W - .56, .016)), np.array((90., 0, 24.))
    if t >= LAND + .27:
        return end, rot_end
    d, rt = np.zeros(3), np.zeros(3)
    if t < BREAK:
        for i, (tb, g) in enumerate(BANGS):
            if 0 <= t - tb < .35:
                a = max(0, g - .10) * math.exp(-(t - tb) / .055)
                r = np.random.default_rng(i)
                d += a * r.uniform(-1, 1, 3) * (.007, .006, .010) + a * np.array((0, -.012, 0))
                rt += a * r.uniform(-1, 1, 3) * (3.0, 2.0, 2.4)
        if t > LOOSE:                                                       # drops to one side with a little swing
            k = 1 - math.exp(-(t - LOOSE) / .07) * math.cos((t - LOOSE) * 21)
            d, rt = d + np.array((.006, -.010, -.020)) * k, rt + np.array((2.5, 7.5, 0)) * k
        return VC + d, rt
    base, r0 = VC + (.006, -.010, -.020), np.array((2.5, 7.5, 0))
    if t < LAND:
        k = (t - BREAK) / (LAND - BREAK)
        p = base * (1 - k) + (end + (0, 0, .15)) * k
        p[2] = base[2] + (end[2] + .15 - base[2]) * (k * .12 + .88 * k * k)
        return p, r0 + (np.array((90. - 48 + 360, 14, 24)) - r0) * np.array((k, k, k))
    k = (t - LAND) / .27                                                    # edge hits, slaps flat, one small bounce
    tilt = -48 * (1 - k / .45) if k < .45 else 9 * math.sin((k - .45) / .55 * math.pi)
    return end + (0, 0, abs(math.sin(math.radians(tilt))) * .20), rot_end + (tilt, 14 * max(0, 1 - k / .45), 0)


# ---------------------------------------------------------------- camera: breathing and slow head turns only
LOOKS = [(2.0, 20, 3.5), (6.9, 20, 3.5), (9.6, 23.5, 6.5), (13.1, 23.5, 6.5), (14.1, 23, 4.5), (16.2, 24.5, 7.0), (20.0, 24.5, 7.5),
         (20.9, 21, 9.0), (21.35, 21, 9.0), (22.25, 22.5, 8.5), (23.05, 22.5, 8.5), (24.25, 26.5, 3.0), (24.6, 26.5, 3.0),
         (25.5, 21, -4.5), (26.1, 21, -4.5), (27.9, 12.5, -9.5), (32, 12.5, -9.5)]


def camera(t):
    if t < POV:                                                             # the hook close-up, drifting in
        k = t / HOOK_END
        loc = np.array((VC[0] - .12 + .02 * k, W - .74 + .09 * k, 2.17))
        look = VC + np.array((.004, 0, .070)) - loc
        yaw, pitch = math.degrees(math.atan2(look[1], look[0])), math.degrees(math.atan2(look[2], math.hypot(look[0], look[1])))
        return loc, yaw, pitch + .1 * math.sin(t * 9), -3.0
    for (a, y0, p0), (b, y1, p1) in zip(LOOKS, LOOKS[1:]):
        if a <= t <= b:
            k = ease((t - a) / (b - a))
            yaw, pitch = y0 + (y1 - y0) * k, p0 + (p1 - p0) * k
            break
    amp = 1 - .7 * ease((t - 13.8) / .5) + .7 * ease((t - 17.0) / 1.5)      # breath held through the silence
    br = math.sin(2 * math.pi * .28 * (t - POV) + .9 * ease((t - 17) / 3) * math.sin(t))
    return np.array(room.CAM) + (0, 0, .005 * br * amp), yaw, pitch + .26 * br * amp, .8


# ---------------------------------------------------------------- extra hands
def k_(t, a, b):
    return ease((t - a) / (b - a))


def hook_hands(t):
    """Two hands behind the slats; fingers slide through a gap one after another and curl over the slat."""
    out = []
    for n, (x, gap, t0, side, roll) in enumerate(((-.080, 3, .04, 1, .10), (.095, 2, .55, -1, -.12))):
        zs = -.175 - .015 + .05 + (gap + .5) * (2 * (.175 + .015 - .05) / 6)            # centre of that slat (cover frame)
        z = VC[2] + zs + .0165 - .032
        push = k_(t, t0, t0 + .55)
        tug = .008 * math.sin(max(0, t - t0 - .75) * 26) * k_(t, t0 + .75, t0 + .8)
        curl = []
        for f in range(5):
            c = k_(t, t0 + .32 + .055 * f, t0 + .62 + .055 * f)
            curl.append((1 - 5 * c, -2 - 50 * c, -4 - 74 * c) if f < 4 else (0, 0, 0))
        out.append(dict(at=np.array((VC[0] + x, W + .215 - .150 * push - tug * .5, z)), fwd=np.array((roll, -1., 0)), nrm=np.array((0, 0, 1.)),
                        side=side, curl=np.array(curl), spread=.55))
    return out


def bed_hand(t):
    """One hand rises behind the foot of the mattress, folds over the edge and slowly grips."""
    up, fold, grip = k_(t, 28.05, 28.85), k_(t, 28.75, 29.35), k_(t, 29.35, 29.95)
    a = math.radians(4 + 85 * fold)
    x = 2.165 - .10 * fold - .012 * grip
    z = .08 + .335 * up + .10 * math.sin(math.pi * fold)
    curl = []
    for f in range(5):
        g = k_(t, 29.02 + .07 * f, 29.34 + .07 * f)                         # fingers come down one by one
        q = np.array((12., -10, -14)) * (1 - g) + np.array((14., -20, -50)) * g
        curl.append(q + np.array((10., -26, -26)) * grip)
    return dict(at=np.array((x, .885, z)), fwd=np.array((-math.sin(a), -.24 * math.sin(a), math.cos(a))), nrm=np.array((math.cos(a), 0, math.sin(a))),
                side=1, curl=np.array(curl), spread=1.15 + .1 * grip, scale=1.32)


def hand_builder(h, forearm):
    b = creature.Builder()
    n = unit(h['nrm'])
    fw = creature.ortho(h['fwd'], n)
    creature.hand(b, h['at'], fw, n, h['side'], h['curl'], h['spread'])
    if forearm:
        w = h['at'] - fw * .012 + n * .034
        el = np.array((2.36, .93, -.02))
        d = unit(el - w)
        c = [w + fw * .02, w + (d - fw) * .03, w + d * .16, w + d * .32, el]
        ax = unit(np.cross(d, (0, 1., 0)))
        fa = [np.array((0, 1., 0))] * 5
        fb = [n, unit(n + ax), ax, ax, ax]
        b.tube(c, fa, fb, (.019, .0165, .021, .026, .024), (.015, .015, .020, .025, .024), 0, 6, [(.8, .76, .76)] * 5, 0, 1.4)
    k = h.get('scale', 1.0)
    b.v = [h['at'] + (p - h['at']) * k for p in b.v]
    b.c = [tuple(.45 + .55 * q for q in c) for c in b.c]                    # these two shots need them pale
    return b


# ---------------------------------------------------------------- dust
def _dust():
    r, out = np.random.default_rng(5), []
    for tb, g in BANGS + [(LAND, .7)]:
        for _ in range(int(max(0, g - .16) * 13) + (70 if tb == BREAK else 0)):
            if tb == LAND:
                p, v = np.array((X - .12, W - .56, .03)) + r.uniform(-.25, .25, 3) * (1, 1, 0), np.array((r.normal(0, .25), r.normal(0, .25), .35))
            else:
                p = np.array((VC[0] + r.uniform(-.33, .33), W - r.uniform(.03, .10), r.choice((VC[2] - .17, VC[2] + .16, H - .01))))
                v = np.array((r.normal(0, .06), -abs(r.normal(0, .12)) * (1 + 2.5 * (tb == BREAK)), r.uniform(-.2, .05)))
            out.append((tb, p, v, r.uniform(.30, 1.3), r.choice((.010, .013, .018)), r.uniform(0, 6)))
    return out


DUST = _dust()


def dust(t):
    """(n, 3) positions and sizes; unused grains have size 0."""
    P, Z = np.zeros((len(DUST), 3)) - 5, np.zeros(len(DUST))
    for i, (tb, p, v, term, size, ph) in enumerate(DUST):
        a = t - tb
        if 0 <= a < 4:
            q = p + v * (1 - math.exp(-a * 3)) / 3
            q = q + np.array((.02 * math.sin(a * 2 + ph), .015 * math.cos(a * 1.7 + ph), -term * (a - (1 - math.exp(-a * 5)) / 5)))
            if q[2] > .005 and t < SILENCE + .9:
                P[i], Z[i] = q, size
    return P, Z


# ---------------------------------------------------------------- checks
def bed_report(b):
    """How far any arm or the body shows through the top or the open side of the bed."""
    d = 0.0
    for name, p, q, r in b.caps:
        s = p + (q - p) * np.linspace(0, 1, 40)[:, None]
        inside = (s[:, 0] < BED_X - .01) & (s[:, 1] < BED_Y)
        if (inside & (s[:, 2] > BED_Z)).any():
            d = max(d, float((s[inside][:, 2] - BED_Z).max()))
        cross = np.where(np.diff((s[:, 1] < BED_Y).astype(int)) != 0)[0]
        for c in cross:
            if s[c, 0] < BED_X - .01 and .16 < s[c, 2] < BED_Z:             # below .16 it is under the blanket's hem
                d = max(d, .02 + float(max(s[:, 1].max() - BED_Y, 0)))
    return d


def check(t0=17.0, t1=GONE):
    prev, slide, reach, bad, clips, bed = None, 0, 0, {}, {}, {}
    for f in range(int(t0 * FPS), int(t1 * FPS)):
        t = f / FPS
        b, rep = creature.build(crawl.pose(t, camera(t)[0]))
        v = np.asarray(b.v)
        hands = [v[a:a + 104] for a in b.hand_at]
        if prev:
            slide = max([slide] + [float(np.abs(hands[i] - prev[0][i]).max()) for i in range(6) if prev[1][i] and crawl.planted[i]])
        prev = (hands, list(crawl.planted))
        out = [r for r, sh in zip(rep, b.shoulder) if sh[1] < W]
        reach = max([reach] + out)
        n, d = creature.wall_report(b, room)
        if n:
            bad[round(t, 2)] = (n, round(d, 3))
        q = bed_report(b)
        if q:
            bed[round(t, 2)] = round(q, 3)
        for a_, b_, d_ in creature.clip_report(b):
            if min(b.shoulder[int(q[3])][1] if q.startswith('arm') else 0 for q in (a_, b_)) < W - .02 and t < 26.7:
                clips.setdefault((a_, b_), []).append((round(t, 2), d_))
    print('planted hands: max movement %.6f m | max arm reach %.2f' % (slide, reach))
    print('in walls/ceiling/floor {time: (vertices, metres)}:', bad)
    print('through the bed {time: metres}:', bed)
    print('self-clipping:', {k: '%d frames from %.2fs, max %.3f m' % (len(v), v[0][0], max(d for _, d in v)) for k, v in clips.items()})
    print('speeds m/s:', [round(d / (b - a), 2) for a, b, d, *_ in MOVES], '| freezes s:', [round(b - a, 2) for a, b in FREEZES])


# ---------------------------------------------------------------- render
def render(raw, samples, frames, low=False):
    import ps1
    room.build_scene()
    sc, cam = ps1.setup_render(samples, *((270, 480) if low else ())), bpy.data.objects['BedCam']
    sc.render.use_persistent_data = True
    thing, _, _ = creature.make_object(crawl.pose(17, room.CAM))
    mats = {m.name: m for m in thing.data.materials}

    def obj(name, b, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in b.v], [], b.f)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
        c = np.ones((len(b.v), 4), np.float32)
        c[:, :3] = b.c
        me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    pale = ps1.material('pale', ps1.image('pale', __import__('textures').skin()), color=(.92, .90, .87))
    hooks = [obj('Hook%d' % i, hand_builder(h, False), pale) for i, h in enumerate(hook_hands(1))]
    bh = obj('BedHand', hand_builder(bed_hand(29), True), pale)
    d = creature.Builder()
    d.v = [np.zeros(3)] * (4 * len(DUST))
    d.f = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(DUST))]
    d.uv, d.c = [(0, 0)] * len(d.v), [(1, 1, 1)] * len(d.v)
    du = obj('Dust', d, ps1.material('dust', color=(.17, .18, .20), emit=1.0))
    du.visible_shadow = False
    hl = bpy.data.lights.new('HookLight', 'AREA')
    hl.energy, hl.size, hl.color = 4.2, .25, (.66, .76, 1.0)
    ho = bpy.data.objects.new('HookLight', hl)
    ho.location = VC + np.array((-.42, -.85, .08))
    ho.rotation_euler = (Vector(VC) - ho.location).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(ho)
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    vo = bpy.data.objects['VentCover']

    def verts(o, v):
        o.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
        o.data.update()
    metal = next(n for n in bpy.data.materials['metal'].node_tree.nodes if n.type == 'RGB').outputs[0]
    for f in frames:
        t = f / FPS
        if HOOK_END <= t < POV or t >= BLACK:                               # black: added when encoding
            continue
        loc, yaw, pitch, roll = camera(t)
        cam.location, cam.rotation_euler = loc, Euler((math.radians(90 + pitch), math.radians(roll), math.radians(yaw - 90)))
        p, r = cover(t if t >= POV else 0)
        if t < HOOK_END:                                                    # the fingers rattle the cover
            p = p + np.array((0, -.004, .002)) * math.sin(t * 60) * k_(t, 1.25, 1.4)
        vo.location, vo.rotation_euler = p, [math.radians(q) for q in r]
        thing.hide_render = not 17.0 <= t < GONE
        if not thing.hide_render:
            creature.update_object(thing, crawl.pose(t, loc))
        for i, o in enumerate(hooks):
            o.hide_render = t >= HOOK_END
            if t < HOOK_END:
                verts(o, hand_builder(hook_hands(t)[i], False).v)
        ho.hide_render = t >= HOOK_END
        metal.default_value = (.40, .40, .42, 1) if t < HOOK_END else (1, 1, 1, 1)       # grimy slats, so the fingers stand out
        bh.hide_render = t < 28.0
        if t >= 28.0:
            verts(bh, hand_builder(bed_hand(t), True).v)
        P, Z = dust(t)
        du.hide_render = not Z.any()
        if Z.any():
            m = np.array(cam.rotation_euler.to_matrix())
            q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) / 2
            verts(du, (P[:, None] + Z[:, None, None] * (q[:, :1] * m[:, 0] + q[:, 1:] * m[:, 1])[None]).reshape(-1, 3))
        sc.render.filepath = os.path.join(raw, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'check':
        check()
    else:
        fs = []
        for q in [q for q in a[3:] if q != 'low']:
            fs += range(*map(int, q.split(':'))) if ':' in q else [int(q)]
        render(a[1], int(a[2]), fs, 'low' in a)

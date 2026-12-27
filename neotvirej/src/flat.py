"""The flat in the panelák, the landing with the lift, and the yard. Metres, z = 0 is the floor of the flat.

Hall: x 0..1.70, y 0 (front door) .. 3.40 (door of the brother's room). The brother's room lies behind it, the kitchen to the right (x > 1.70).
Landing: behind the front door, y < 0. The mirror world (everything of the flat once more, turned round at y = 0) is in the same place: never show both.
Yard: under the kitchen window, three floors down."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vent_horror', 'src'))
import bpy
import numpy as np
from mathutils import Matrix, Vector
import house as h, house4 as h4, mother, ps1
import textures as T
import tex as X
from room import Mesh

W, D, H = 1.70, 3.40, 2.55                                                  # the hall
FRONT = (.10, .95, 2.00)                                                    # front door in the wall y = 0
MIRROR = (1.05, 1.62, .32, 1.96)                                            # beside it
KDOOR = (.12, .92, 2.00)                                                    # the brother's doorway in the wall y = D
BX0, BX1, BY0, BY1 = -.85, 1.95, D + .12, D + 2.72                          # his room
BWIN = (-.05, 1.25, .95, 2.10)
BED = (-.80, 1.12, BY1 - .92, BY1 - .06, .46)                               # x0, x1, y0, y1, top of the mattress; the pillow is at x1
KOPEN = (1.50, 2.32, 2.03)                                                  # opening to the kitchen in the wall x = W
KX0, KX1, KY0, KY1 = W + .12, W + 2.72, .35, 2.95                           # kitchen
KWIN = (1.05, 2.60, .92, 2.20)                                              # y0, y1, z0, z1 in the wall x = KX1
PHONE = (.62, 1.44)                                                         # intercom on the wall x = 0: y, z
GROUND = -8.2
LAMP = (KX1 + 10.0, 2.3, 4.6)                                                # street lamp: x, y, height
BELLS = (LAMP[0] - .15, LAMP[1] - 1.18)                                      # the post with the bells, down by the lamp
LY0, LX0, LX1, LH = -2.75, -1.45, 2.55, 2.55                                # landing (y from LY0 to -.14)
LIFT = (.12, .98, 2.02)
VFOV = math.radians(72)
OPEN = False                                                                # part 2 sets this before it builds: the front door is a real door, hall and landing are one place, there is no mirror world


def materials():
    M = {}
    for n in ('tapeta', 'lino', 'carpet', 'kidwall', 'frontdoor', 'whitedoor', 'sign', 'note', 'quilt', 'football', 'terrazzo', 'oilpaint', 'plaster', 'liftdoor', 'number', 'snow', 'path', 'unit_front', 'tiles'):
        M[n] = ps1.material(n, ps1.image(n, getattr(X, n)()))
    for n, c, s in (('trim', (.44, .36, .26), 230), ('cream', (.74, .69, .56), 231), ('sheet', (.78, .78, .74), 232), ('curtain', (.80, .78, .70), 233), ('grey', (.42, .43, .45), 234), ('coat', (.20, .24, .22), 235),
                    ('coat2', (.36, .16, .15), 236), ('shoe', (.17, .16, .17), 237), ('shoe2', (.62, .60, .56), 238), ('mat', (.30, .19, .12), 239), ('wood', (.52, .36, .20), 240), ('car', (.24, .10, .10), 241),
                    ('car2', (.16, .22, .28), 242), ('hair', (.21, .125, .07), 243), ('leaf', (.16, .30, .14), 244), ('bark', (.10, .085, .08), 245)):
        M[n] = ps1.material(n, ps1.image(n, T.cloth(c, s)))
    for n, c, e in (('black', (.022, .022, .025), 0), ('steel', (.46, .47, .48), 0), ('brass', (.50, .38, .16), 0), ('white', (.80, .79, .74), 0), ('plastic', (.71, .66, .53), 0), ('plastic2', (.60, .55, .43), 0), ('cord', (.56, .51, .40), 0),
                    ('void', (.004, .004, .005), 0), ('red', (1, .06, .03), 1.6), ('redoff', (.22, .03, .02), 0), ('bulb', (1.0, .80, .52), 1.0), ('moon', (1.0, .78, .34), 1.1), ('sodium', (1.0, .62, .24), 1.5), ('cabin', (1.0, .90, .62), .95),
                    ('spy', (1.0, .86, .55), 1.0), ('bells', (1.0, .74, .36), .9)):
        M[n] = ps1.material(n, color=c, emit=e)
    M['wired'] = ps1.material('wired', ps1.image('wired', X.wired()), cutout=True)
    M['cab'] = ps1.material('cab', ps1.image('cab', T.cloth((.78, .70, .50), 260) * .5 + np.array((.78, .70, .50)) * .48))
    M['cablamp'] = ps1.material('cablamp', color=(1.0, .92, .70), emit=1.0)
    M['redrail'] = ps1.material('redrail', color=(.52, .10, .07))
    M['spyout'] = ps1.material('spyout', color=(1.0, .86, .55), emit=.9)
    M['glass'] = ps1.material('glass', ps1.image('glass', X.glass()))
    M['facade'] = ps1.material('facade', ps1.image('facade', X.facade(False)))
    M['lit'] = ps1.material('lit', ps1.image('lit', X.facade(True) + X.facade(False) * np.array((.16, .13, .13))), emit=1.0)
    M['sky'] = ps1.material('sky', ps1.image('sky', X.sky()), emit=.8)
    M['kidsky'] = ps1.material('kidsky', ps1.image('kidsky', X.sky()[20:, :64]), emit=1.0)
    return M


def frame(m, M, axis, at, into, u0, u1, top, mat='trim', w=.07, d=.028):
    for q, r, z, t in ((u0 - w, u0, 0, top + w), (u1, u1 + w, 0, top + w), (u0, u1, top, top + w)):
        p, s = [np.array((at + into * e, k, zz) if axis == 'x' else (k, at + into * e, zz)) for e, k, zz in ((0, q, z), (d, r, t))]
        m.box(np.minimum(p, s), np.maximum(p, s), M[mat], .5, 2)


def reveal(m, M, axis, a, b, u0, u1, z0, z1, mat='trim', sill=None):
    """The four sides of a hole through a wall from a to b."""
    P = (lambda e, u, z: (e, u, z)) if axis == 'x' else (lambda e, u, z: (u, e, z))
    V = lambda p, q: Vector(q) - Vector(p)
    for u in (u0, u1):
        m.grid(P(a, u, z0), V(P(a, u, z0), P(b, u, z0)), (0, 0, z1 - z0), M[mat], .4, (0, 0, .2, 3), .72)
    for z, k, s in ((z1, mat, .6), (z0, sill or mat, .9)):
        m.grid(P(a, u0, z), V(P(a, u0, z), P(b, u0, z)), V(P(a, u0, z), P(a, u1, z)), M[k], .4, (0, 0, .2, 2), s)


def handle(m, M, axis, at, into, u, z, to, parts=slice(None)):
    for q, r, d0, d1, dz in ((u - .02, u + .02, 0, .008, .09), (u - .010, u + .010, .008, .055, .010), (min(u, u + .12 * to), max(u, u + .12 * to), .045, .065, .009))[parts]:
        p, s = [np.array((at + into * e, k, zz) if axis == 'x' else (k, at + into * e, zz)) for e, k, zz in ((d0, q, z - dz), (d1, r, z + dz))]
        m.box(np.minimum(p, s), np.maximum(p, s), M['steel'])


def build_hall(M):
    e = .05
    sh = h.shade_box(0, W, 0, D, 0, H, .36, .40)
    r = Mesh('Hall')
    h.holed(r, 'y', 0, -e, W + e, 0, H + e, M['tapeta'], [(MIRROR[0], MIRROR[1], MIRROR[2], MIRROR[3])] + ([(FRONT[0], FRONT[1], -1, FRONT[2])] if OPEN else []), sh, .3)
    h.holed(r, 'y', D, -e, W + e, 0, H + e, M['tapeta'], [(KDOOR[0], KDOOR[1], -1, KDOOR[2])], sh, .3)
    h.holed(r, 'x', 0, -e, D + e, 0, H + e, M['tapeta'], [], sh, .3)
    h.holed(r, 'x', W, -e, D + e, 0, H + e, M['tapeta'], [(KOPEN[0], KOPEN[1], -1, KOPEN[2])], sh, .3)
    r.grid((-e, 0, 0), (W + 2 * e, 0, 0), (0, D + .12, 0), M['lino'], .3, (0, 0, 1.8, 3.6), sh)
    r.grid((-e, -e, H), (W + 2 * e, 0, 0), (0, D + 2 * e, 0), M['plaster'], .3, (0, 0, 1.8, 3.4), sh)
    for a, b in ((-e, KDOOR[0] - .07), (KDOOR[1] + .07, W + e)):
        r.box((a, D - .014, 0), (b, D, .07), M['trim'], .5, 2)
    r.box((0, 0, 0), (.014, D, .07), M['trim'], .5, 2)
    for a, b in ((0, KOPEN[0] - .07), (KOPEN[1] + .07, D)):
        r.box((W - .014, a, 0), (W, b, .07), M['trim'], .5, 2)
    r.box((FRONT[1] + .07, 0, 0), (W, .014, .07), M['trim'], .5, 2)
    frame(r, M, 'y', D, -1, *KDOOR)
    frame(r, M, 'x', W, -1, *KOPEN)
    reveal(r, M, 'y', D, BY0, KDOOR[0], KDOOR[1], 0, KDOOR[2], sill='lino')
    reveal(r, M, 'x', W, KX0, KOPEN[0], KOPEN[1], 0, KOPEN[2], sill='lino')
    # front door from the inside: two locks, a chain, the peephole
    frame(r, M, 'y', 0, 1, *FRONT)
    x0, x1, top = FRONT
    r, hall = Mesh('FrontDoor') if OPEN else r, r
    if OPEN:                                                                # both sides: outside a peephole, a name plate, a handle
        reveal(hall, M, 'y', -.14, 0, x0, x1, 0, top, sill='trim')
        hall.grid((MIRROR[0], -.004, MIRROR[2]), (MIRROR[1] - MIRROR[0], 0, 0), (0, 0, MIRROR[3] - MIRROR[2]), M['glass'], .3)
        r.box((x0 + .005, -.040, .012), (x1 - .005, .0055, top - .006), M['frontdoor'], .2)
        handle(r, M, 'y', -.040, -1, x0 + .075, 1.02, 1)
        c = (x0 + x1) / 2
        r.box((c - .022, -.048, 1.50), (c + .022, -.040, 1.544), M['brass'])
        r.box((c - .011, -.0495, 1.511), (c + .011, -.048, 1.533), M['spyout'])
        r.box((c - .085, -.045, 1.60), (c + .085, -.040, 1.665), M['brass'])
    r.grid((x0, .006, .01), (x1 - x0, 0, 0), (0, 0, top - .01), M['frontdoor'], .2)
    handle(r, M, 'y', .006, 1, x0 + .075, 1.02, 1, slice(1))
    q = Mesh('FrontHandle')
    handle(q, M, 'y', 0, 1, 0, 0, 1, slice(1, None))
    q.build().location = (x0 + .075, .006, 1.02)
    r.box((x0 + .02, .006, 1.20), (x0 + .16, .036, 1.29), M['brass'])
    r.box((x0 + .055, .036, 1.225), (x0 + .085, .050, 1.265), M['steel'])
    (hall if OPEN else r).box((x0 - .045, .028, 1.40), (x0 + .02, .044, 1.43), M['brass'])
    for i in range(0 if OPEN else 17):                                                     # the chain hangs down, unused
        k = i / 16
        z = 1.40 - .085 * math.sin(k * math.pi)
        r.box((x0 + .03 + .16 * k - .007, .012, z - .014), (x0 + .03 + .16 * k + .007, .030, z + .010), M['brass'])
    c = (x0 + x1) / 2
    r.box((c - .022, .006, 1.50), (c + .022, .014, 1.544), M['brass'])
    r.box((c - .009, .014, 1.513), (c + .009, .0155, 1.531), M['spy'])
    if OPEN:
        r.v = [Vector((p[0] - x1, p[1], p[2])) for p in r.v]                # it turns on its hinges
        r.build().location = (x1, 0, 0)
        k = Mesh('Chain')
        mother.tube(k, [(0, 0, .01 * i) for i in range(LINKS)], [.009, .009, .004, .004] * (LINKS // 4), M['brass'], 5)
        k.build()
    r = hall
    # mirror frame
    a, b, z0, z1 = MIRROR
    for q, s, t, u in ((a - .035, a, z0 - .035, z1 + .035), (b, b + .035, z0 - .035, z1 + .035), (a, b, z0 - .035, z0), (a, b, z1, z1 + .035)):
        r.box((q, 0, t), (s, .026, u), M['wood'], .4, 3)
    # ceiling lamp: a milk glass bowl
    mother.loft(r, [[(W / 2 + rr * math.cos(k * math.pi / 4), 1.75 + rr * math.sin(k * math.pi / 4), z) for k in range(8)] for rr, z in ((.15, H - .01), (.15, H - .06), (.09, H - .115), (.001, H - .125))], M['bulb'], lambda p, i, j: (i / 8, j / 3))
    # coats on the left wall, behind them the wooden board. Kuba's hook, the lowest one, is empty.
    r.box((0, 1.30, 1.56), (.02, 2.50, 1.66), M['wood'], .5, 2)
    for y in (1.42, 1.72, 2.02, 2.32):
        r.box((.02, y - .008, 1.60), (.07, y + .008, 1.616), M['steel'])
    r.box((0, 2.40, 1.00), (.02, 2.85, 1.07), M['wood'], .5, 2)
    r.box((.02, 2.61, 1.02), (.06, 2.626, 1.036), M['steel'])
    r.grid((.006, 2.50, 1.10), (0, .26, 0), (0, 0, .13), M['sign'], .13, (0, 0, 1, 1), 1.0)
    r.grid((.292, 2.24, .238), (0, .26, 0), (0, 0, .087), M['sign'], .13, (0, 0, 1, 1), 1.0)            # his place in the rack, empty too
    for y, mat, ln, wd in ((1.42, 'coat', .92, .20), (1.74, 'coat2', .80, .17), (2.04, 'coat', .66, .16)):
        ring = lambda z, s, d: [(max(.004, .075 + d * math.cos(k * math.pi / 4)), y + s * math.sin(k * math.pi / 4), z) for k in range(8)]
        mother.loft(r, [ring(1.60, .02, .02), ring(1.52, wd * .72, .055), ring(1.30, wd * .95, .07), ring(1.60 - ln * .7, wd, .07), ring(1.60 - ln, wd * 1.05, .075)], M[mat], lambda p, i, j: (i / 3, j * .7), lambda p: .62 + .38 * min(1, max(0, (p[2] - .6) / .8)))
    # shoe rack: yours and mum's, and a gap with a small pair missing (the clue)
    r.box((.0, 1.32, .30), (.29, 2.62, .325), M['wood'], .5, 2)
    r.box((.0, 1.32, .06), (.29, 2.62, .085), M['wood'], .5, 2)
    for y in (1.32, 2.60):
        r.box((0, y, 0), (.29, y + .02, .325), M['wood'], .5, 2)
    for y, z, mat, l in ((1.45, .325, 'shoe2', .27), (1.57, .325, 'shoe2', .27), (1.80, .325, 'coat2', .24), (1.91, .325, 'coat2', .24), (1.48, .085, 'shoe', .27), (1.60, .085, 'shoe', .27), (1.86, .085, 'shoe', .25), (1.97, .085, 'shoe', .25)):
        ring = lambda x, w, t: [(x, y - w, z), (x, y - w, z + t * .7), (x, y - w * .5, z + t), (x, y + w * .5, z + t), (x, y + w, z + t * .7), (x, y + w, z)]
        mother.loft(r, [ring(.015, .030, .085), ring(.09, .034, .095), ring(.14, .036, .062), ring(l - .04, .040, .048), ring(l, .022, .030)], M[mat], lambda p, i, j: (i / 6, j * .3), lambda p: .9)
    r.grid((1.03, D - .005, 1.40), (.40, 0, .010), (-.005, 0, .20), M['sign'], .13, (0, 0, 1, 1), 1.0)                      # his name, on the wall beside his door
    r.grid((.16, .10, .004), (.72, 0, 0), (0, .44, 0), M['mat'], .2, (0, 0, 2, 1.2), .9)
    r.build()


def build_phone(M):
    """The intercom: a yellowed box, the handset hangs on its left. 'Handset' is its own object, origin where it hangs."""
    y, z = PHONE
    m = Mesh('Intercom')
    m.box((0, y - .055, z - .115), (.040, y + .055, z + .115), M['plastic'], .06)
    m.box((.040, y - .050, z - .110), (.046, y + .050, z + .110), M['plastic2'], .06)
    for i in range(5):                                                      # the grille
        m.box((.046, y - .034, z + .052 + i * .010), (.0475, y + .004, z + .056 + i * .010), M['black'])
    m.box((.046, y - .030, z - .022), (.054, y + .000, z + .008), M['white'])   # the button that opens the door downstairs
    m.box((.054, y - .018, z - .011), (.0545, y - .012, z - .003), M['black'])
    m.box((.046, y - .021, z - .060), (.050, y - .009, z - .048), M['red'])
    # the note under it
    m.grid((.006, y - .125, z - .440), (0, .205, .010), (.004, -.010, .186), M['note'], .06, (0, 0, 1, 1), 1.0)
    m.build()
    o = Mesh('Handset')
    prof = ((-.108, .021, .010, .000), (-.104, .026, .020, .000), (-.072, .026, .022, .001), (-.056, .020, .012, .012), (.0, .018, .011, .016), (.056, .020, .012, .012), (.072, .026, .022, .001), (.104, .026, .020, .000), (.108, .021, .010, .000))
    ring = lambda zz, w, d, off: [(off + .024 + d * sx * (1 if sx > 0 else 1.0), w * sy, zz) for sx, sy in ((-1, -.7), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .7))]
    mother.loft(o, [ring(*p) for p in prof], M['plastic'], lambda p, i, j: (i / 8, j / 8), lambda p: 1.0)
    q = o.build()
    q.location = CRADLE
    c = Mesh('Cord')
    mother.tube(c, cord(q.location + Vector(PLUG)), [.0030] * 97, M['cord'], 4)
    c.build()
    return q


CRADLE = (.046, PHONE[0] + .028, PHONE[1] + .002)                           # where the handset hangs
PLUG = (.024, 0, -.108)                                                     # the cord goes into its lower end
SOCKET = (.026, PHONE[0] - .030, PHONE[1] - .115)                           # and out of the box here


HANGS = Matrix.Translation(Vector(SOCKET) + Vector((.022, 0, -.40))) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Translation(-Vector(PLUG))      # dropped: it hangs on its cord, head down


def cord(b):
    """The curly cord from the box to b: it sags in a loop, and is pulled straight when the handset is far away."""
    a, b = Vector(SOCKET), Vector(b)
    d = (b - a).length
    sag, r = .45 * math.sqrt(max(0, .24 ** 2 - d * d)), .0075 * (1 - .45 * min(1, max(0, d - .24) / .4))
    u = (b - a).normalized() if d > .1 else Vector((0, .5, -1)).normalized()
    s = Vector((1, 0, 0)) - u * u.x
    s.normalize()
    w = u.cross(s)
    pts = []
    for k in range(97):
        t = k / 96
        p = a.lerp(b, t) - Vector((0, 0, sag * math.sin(math.pi * t) ** .8))
        pts.append(p + (s * math.cos(k * 1.9) + w * math.sin(k * 1.9)) * r * min(1, 12 * t, 12 * (1 - t)))
    return pts


def handset(m):
    """m: 4x4 matrix of the handset, None = it hangs where it belongs. The cord follows."""
    m = Matrix.Translation(CRADLE) if m is None else m
    bpy.data.objects['Handset'].matrix_world = m
    q = Mesh('tmp')
    mother.tube(q, cord(m @ Vector(PLUG)), [.0030] * 97, None, 4)
    v = bpy.data.objects['Cord'].data
    v.vertices.foreach_set('co', np.array([tuple(p) for p in q.v], np.float32).ravel())
    v.update()


def front_handle(deg):
    bpy.data.objects['FrontHandle'].rotation_euler = (0, math.radians(deg), 0)


LINKS = 48


def front_door(deg, handle=0.0, chain=None):
    """Part 2. 0 = closed, 90 = wide open into the hall. chain: 1 = it holds the door, 0 = it hangs down from the frame."""
    x0, x1, _ = FRONT
    m = Matrix.Translation((x1, 0, 0)) @ Matrix.Rotation(math.radians(-deg), 4, 'Z')
    bpy.data.objects['FrontDoor'].matrix_world = m
    bpy.data.objects['FrontHandle'].matrix_world = m @ Matrix.Translation((x0 + .075 - x1, .006, 1.02)) @ Matrix.Rotation(math.radians(handle), 4, 'Y')
    a, b = Vector((x0 - .014, .044, 1.415)), m @ Vector((x0 + .055 - x1, .046, 1.40))
    k = 0 if chain is None else chain
    b = b.lerp(a + Vector((.004, .012, -.30)), 1 - k)
    sag = .5 * math.sqrt(max(0, .50 ** 2 - (b - a).length ** 2)) if k > .02 else 0
    q = Mesh('tmp')
    mother.tube(q, [a.lerp(b, i / (LINKS - 1)) - Vector((0, 0, sag * math.sin(math.pi * i / (LINKS - 1)))) for i in range(LINKS)], [.0055, .0055, .0022, .0022] * (LINKS // 4), None, 5)
    v = bpy.data.objects['Chain'].data
    v.vertices.foreach_set('co', np.array([tuple(p) for p in q.v], np.float32).ravel())
    v.update()


def build_kid(M):
    e = .05
    sh = h.shade_box(BX0, BX1, BY0, BY1, 0, H, .36, .45)
    r = Mesh('KidRoom')
    h.holed(r, 'y', BY0, BX0 - e, BX1 + e, 0, H + e, M['kidwall'], [(KDOOR[0], KDOOR[1], -1, KDOOR[2])], sh, .3)
    h.holed(r, 'y', BY1, BX0 - e, BX1 + e, 0, H + e, M['kidwall'], [BWIN], sh, .3)
    for x in (BX0, BX1):
        h.holed(r, 'x', x, BY0 - e, BY1 + e, 0, H + e, M['kidwall'], [], sh, .3)
    r.grid((BX0 - e, BY0 - .001, 0), (BX1 - BX0 + 2 * e, 0, 0), (0, BY1 - BY0 + e, 0), M['carpet'], .3, (0, 0, 3, 3), sh)
    r.grid((BX0 - e, BY0 - e, H), (BX1 - BX0 + 2 * e, 0, 0), (0, BY1 - BY0 + 2 * e, 0), M['plaster'], .3, (0, 0, 3, 3), sh)
    a, b, z0, z1 = BWIN
    reveal(r, M, 'y', BY1, BY1 + .16, a, b, z0, z1, 'trim')
    for q, s, t, u in ((a, a + .05, z0, z1), (b - .05, b, z0, z1), ((a + b) / 2 - .035, (a + b) / 2 + .035, z0, z1), (a, b, z0, z0 + .05), (a, b, z1 - .05, z1)):
        r.box((q, BY1 + .08, t), (s, BY1 + .12, u), M['white'], .5)
    for x in (a - .22, b - .02):
        r.grid((x, BY1 - .06, z0 - .25), (.26, 0, 0), (0, 0, z1 - z0 + .40), M['curtain'], .06, (0, 0, 1, 3), .8, lambda p: (p.x, p.y + .02 * math.sin(p.x * 70), p.z))
    # poster, shelf with books, desk
    r.grid((BX0 + .006, BY0 + 1.62, 1.15), (0, -.56, 0), (0, 0, .82), M['football'], .2, (0, 0, 1, 1), .95)
    r.grid((BX1 - .006, BY0 + .55, 1.20), (0, .56, 0), (0, 0, .80), M['football'], .2, (0, 0, 1, 1), .95)
    r.box((BX1 - .62, BY0 + .10, .70), (BX1 - .02, BY0 + 1.15, .74), M['wood'], .4, 2)
    r.box((BX1 - .60, BY0 + .12, 0), (BX1 - .04, BY0 + .16, .70), M['wood'], .4, 2)
    r.box((BX1 - .60, BY0 + 1.09, 0), (BX1 - .04, BY0 + 1.13, .70), M['wood'], .4, 2)
    g = np.random.default_rng(3)
    y = BY0 + .16
    for i in range(9):
        w, t = g.uniform(.025, .05), g.uniform(.17, .25)
        r.box((BX1 - .24, y, .74), (BX1 - .06, y + w, .74 + t), M[('coat2', 'car2', 'leaf', 'cream', 'football')[i % 5]], .3)
        y += w + .004
    # toys on the floor: a ball and bricks
    mother.loft(r, [[(1.28 + .11 * math.sin(p) * math.cos(k * math.pi / 4), BY0 + .85 + .11 * math.sin(p) * math.sin(k * math.pi / 4), .11 - .11 * math.cos(p)) for k in range(8)] for p in np.linspace(.05, 3.09, 6)], M['coat2'], lambda p, i, j: (i / 4, j / 5))
    for x, yy, s, mat in ((.98, BY0 + 1.05, .055, 'wood'), (1.07, BY0 + 1.14, .055, 'football'), (.18, BY0 + .75, .055, 'car2'), (.25, BY0 + .84, .055, 'coat2')):
        r.box((x, yy, 0), (x + s, yy + s, s), M[mat])
    # night light: a yellow moon on the window sill side of the wall
    c = Vector((BX0 + .55, BY1 - .012, 1.46))
    arc = [(math.cos(k), math.sin(k)) for k in np.linspace(math.radians(50), math.radians(310), 11)]
    for (p, q), (s, t) in zip(arc, arc[1:]):
        inner = lambda u, v: (c.x + .075 * u + .045, c.y, c.z + .092 * v)
        o1, o2, i1, i2 = Vector((c.x + .115 * p, c.y, c.z + .115 * q)), Vector((c.x + .115 * s, c.y, c.z + .115 * t)), Vector(inner(p, q)), Vector(inner(s, t))
        k, n = r._mat(M['moon']), len(r.v)
        r.v += [o1, o2, i2, i1]
        r.sh += [1.0] * 4
        r.f.append((n, n + 1, n + 2, n + 3))
        r.uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
        r.mi.append(k)
    r.build()
    s = Mesh('KidSky')
    s.grid((a - .6, BY1 + .9, z0 - .7), (b - a + 1.2, 0, 0), (0, 0, z1 - z0 + 1.2), M['kidsky'], .5)
    s.build().visible_shadow = False
    # his door stands wide open, to the left
    d = Mesh('KidDoor')
    wd = KDOOR[1] - KDOOR[0] - .01
    d.box((0, -.02, .012), (wd, .02, KDOOR[2] - .005), M['whitedoor'], .25, None)
    handle(d, M, 'y', -.02, -1, wd - .07, 1.02, -1)
    handle(d, M, 'y', .02, 1, wd - .07, 1.02, -1)
    o = d.build()
    o.location = (KDOOR[0] + .005, BY0 + .03, 0)
    kid_door(100)
    build_bed(M)


def kid_door(deg):
    """0 = closed, 90 = straight into his room."""
    bpy.data.objects['KidDoor'].rotation_euler = (0, 0, math.radians(deg))


def lump(x):
    """Height of what lies under the blanket, and where its middle is (y): on its side, back to the hall, knees drawn up."""
    xs = (-.62, -.45, -.25, -.05, .18, .42, .58, .72)
    return float(np.interp(x, xs, (0, .10, .16, .20, .19, .235, .22, .13))), float(np.interp(x, xs, (.40, .40, .36, .38, .47, .50, .50, .50))) + BED[2]


def build_bed(M):
    x0, x1, y0, y1, t = BED
    b = Mesh('KidBed')
    b.box((x0 - .04, y0, .0), (x0, y1, .62), M['wood'], .3, 2)
    b.box((x1, y0, .0), (x1 + .04, y1, .80), M['wood'], .3, 2)
    b.box((x0, y0, .14), (x1, y0 + .03, .34), M['wood'], .3, 2)
    b.box((x0, y0 + .03, .20), (x1, y1, t), M['sheet'], .2, 2)
    b.build()
    p = Mesh('KidPillow')

    def puff(k):
        u, v = (k.x - .86) / .23, (k.y - (y0 + .44)) / .34
        return k.x, k.y, t + .13 * max(0, 1 - abs(u) ** 3) ** .5 * max(0, 1 - abs(v) ** 3) ** .5 - .04 * math.exp(-((k.x - .84) / .11) ** 2 - ((k.y - y0 - .46) / .11) ** 2)
    p.grid((.63, y0 + .10, t), (.46, 0, 0), (0, .68, 0), M['sheet'], .05, (0, 0, 1, 1.4), .95, puff)
    p.build(smooth=True)
    # all you ever see of who lies there: some hair
    hd = Mesh('KidHair')
    c = Vector((.845, y0 + .47, t + .155))
    mother.loft(hd, [[(c.x + (.100 + .012 * math.sin(k * 2.4 + j)) * math.sin(q) * math.cos(k * math.pi / 5), c.y + .088 * math.sin(q) * math.sin(k * math.pi / 5), c.z + .088 * math.cos(q)) for k in range(10)] for j, q in enumerate(np.linspace(.02, 3.0, 7))], M['hair'],
                lambda p, i, j: (i / 3, j / 3), lambda p: .75 + .25 * min(1, max(0, (p[2] - t - .1) / .12)))
    hd.build()

    q = Mesh('KidQuilt')
    q.grid((x0 + .02, y0 - .30, t), (1.50, 0, 0), (0, y1 - y0 + .29, 0), M['quilt'], .045, (0, 0, 2.2, 1.7))
    FLAT[:] = [(p.x, p.y) for p in q.v]
    q.build(smooth=False)
    lift_quilt(0)


FLAT = []                                                                   # the blanket before it is laid over anything
ARM_X = .50                                                                 # here her arm comes out from under it


def cover(x, y, k=0.0, sit=0.0):
    """Where a point of the blanket lies. k: 0 = everybody sleeps, 1 = held up at the edge by an arm. sit: 1 = he sits, and it has slid down to his waist."""
    y0, t = BED[2], BED[4]
    top, mid = lump(x)
    if sit:
        top += sit * (top * (1 / (1 + math.exp((x - .30) / .03)) - 1) + .10 * math.exp(-((x - .36) / .07) ** 2))
    z = t + .028 + .009 * math.sin(x * 23 + y * 9) + .007 * math.sin(y * 27 - x * 7)
    q = abs(y - mid) / .27
    z += top * max(0, 1 - q * q) ** .75
    out = max(y0 - .02 - y, 0)                                              # over the front edge it hangs down
    w = (x, max(y0 - .03 - .012 * math.sin(x * 31) * min(1, out * 8), y) if out else y, z - out * 1.15)
    if k:
        a = k * math.exp(-(abs(x - ARM_X - .05) / .16) ** 3)
        up = max(z, t + .300 - .12 * max(0, y - y0 - .08) / .3) if y < y0 + .38 else z
        w = (x, w[1] + (y0 - .02 - out * .62 - w[1]) * a if out else y, w[2] + (up - out * .06 - w[2]) * a)
    return w


def lift_quilt(k, sit=0.0):
    v = bpy.data.objects['KidQuilt'].data
    v.vertices.foreach_set('co', np.array([cover(x, y, k, sit) for x, y in FLAT], np.float32).ravel())
    v.update()


def build_kitchen(M):
    e = .05
    sh = h.shade_box(KX0, KX1, KY0, KY1, 0, H, .36, .45)
    r = Mesh('Kitchen')
    h.holed(r, 'x', KX0, KY0 - e, KY1 + e, 0, H + e, M['cream'], [(KOPEN[0], KOPEN[1], -1, KOPEN[2])], sh, .3)
    h.holed(r, 'x', KX1, KY0 - e, KY1 + e, 0, H + e, M['cream'], [KWIN], sh, .3)
    for y in (KY0, KY1):
        h.holed(r, 'y', y, KX0 - e, KX1 + e, 0, H + e, M['cream'], [], sh, .3)
    r.grid((KX0 - .001, KY0 - e, 0), (KX1 - KX0 + e, 0, 0), (0, KY1 - KY0 + 2 * e, 0), M['lino'], .3, (0, 0, 2.6, 2.6), sh)
    r.grid((KX0 - e, KY0 - e, H), (KX1 - KX0 + 2 * e, 0, 0), (0, KY1 - KY0 + 2 * e, 0), M['plaster'], .3, (0, 0, 2.6, 2.6), sh)
    y0, y1, z0, z1 = KWIN
    reveal(r, M, 'x', KX1, KX1 + .20, y0, y1, z0, z1, 'white')
    for q, s, t, u in ((y0, y0 + .055, z0, z1), (y1 - .055, y1, z0, z1), (1.60, 1.67, z0, z1), (y0, y1, z0, z0 + .055), (y0, y1, z1 - .055, z1)):
        r.box((KX1 + .10, q, t), (KX1 + .15, s, u), M['white'], .5)
    r.box((KX1 - .13, y0 - .08, z0 - .03), (KX1 + .10, y1 + .08, z0), M['white'], .5)                      # sill
    r.box((KX1 - .11, y1 - .34, z0), (KX1 - .01, y1 - .20, z0 + .11), M['mat'], .2)                          # a pot plant
    for i in range(7):
        a = i * 2 * math.pi / 7
        c = Vector((KX1 - .06, y1 - .27, z0 + .10))
        r.grid(c, Vector((math.cos(a) * .02, math.sin(a) * .02, 0)).cross(Vector((0, 0, 1))) * 1.6, Vector((math.cos(a) * .05, math.sin(a) * .05, .22 + .05 * (i % 3))), M['leaf'], .1, (0, 0, 1, 1), .9)
    for i in range(13):                                                      # radiator
        y = 1.25 + i * .085
        r.box((KX1 - .12, y, .16), (KX1 - .04, y + .055, .74), M['white'], .4, None, shade=.85)
    r.box((KX1 - .10, 1.24, .20), (KX1 - .06, 2.34, .24), M['white'], .5)
    for x in np.arange(KX0 + .04, KX1 - .62, .60):                           # cupboards along the wall y = KY0
        r.box((x, KY0, .08), (x + .595, KY0 + .58, .86), M['unit_front'], .3)
        r.box((x, KY0, 1.42), (x + .595, KY0 + .33, 2.06), M['unit_front'], .3)
    r.box((KX0 + .02, KY0, .86), (KX1 - .55, KY0 + .61, .90), M['grey'], .4, 2)
    r.grid((KX1, KY0 + .004, .90), (KX0 - KX1, 0, 0), (0, 0, .52), M['tiles'], .3, (0, 0, 5, 1), .9)
    r.box((KX0 + .35, 2.30, .72), (KX0 + 1.35, KY1 - .03, .75), M['wood'], .4, 2)                            # table
    for x in (KX0 + .38, KX0 + 1.28):
        r.box((x, 2.33, 0), (x + .04, 2.37, .72), M['wood'])
    r.build()


def build_yard(M):
    g, r = GROUND, Mesh('X_Yard')
    lx, ly, lh = LAMP
    glow = lambda p: .60 + .40 * math.exp(-((p[0] - lx) ** 2 + (p[1] - ly) ** 2) / 60)
    r.grid((KX1 + .25, -26, g), (46, 0, 0), (0, 56, 0), M['snow'], 1.6, (0, 0, 22, 28), glow)
    r.grid((KX1 + .3, 1.2, g + .012), (lx - KX1 + 5, 0, 0), (0, 1.5, 0), M['path'], .8, (0, 0, 7, 1), glow)      # the path to the entrance
    r.grid((lx + 1.7, -24, g + .012), (1.9, 0, 0), (0, 52, 0), M['path'], 1.2, (0, 0, 1.4, 40), glow)
    # lamp post
    mother.tube(r, [(lx, ly, g), (lx, ly, g + 2.2), (lx, ly, g + lh)], (.075, .055, .045), M['grey'], 6)
    r.box((lx - .55, ly - .03, g + lh - .02), (lx + .04, ly + .03, g + lh + .04), M['grey'])
    r.box((lx - .68, ly - .09, g + lh - .05), (lx - .22, ly + .09, g + lh + .05), M['grey'])
    r.grid((lx - .66, ly - .075, g + lh - .055), (.42, 0, 0), (0, .15, 0), M['sodium'], .3)
    # the frame for beating carpets: every yard has one
    kx, ky = lx - 1.3, ly - 3.6
    for y in (ky, ky + 2.0):
        mother.tube(r, [(kx, y, g), (kx, y, g + 1.75)], (.035, .035), M['steel'], 6)
    for z in (1.75, 1.10):
        mother.tube(r, [(kx, ky, g + z), (kx, ky + 2.0, g + z)], (.030, .030), M['steel'], 6)
    r.box((kx - .04, ky, g + 1.775), (kx + .04, ky + 2.0, g + 1.82), M['snow'])
    # the bell panel: a post by the path with rows of lit names. He speaks into it.
    px, py = BELLS
    r.box((px - .13, py - .07, g), (px + .13, py + .07, g + 1.42), M['grey'], .4, 2)
    r.box((px - .15, py - .09, g + 1.42), (px + .15, py + .09, g + 1.50), M['snow'], .4)
    r.box((px - .10, py + .07, g + .72), (px + .10, py + .078, g + 1.34), M['steel'], .4)
    for i in range(7):
        for k in (-1, 1):
            r.box((px + k * .048 - .032, py + .078, g + .98 + i * .046), (px + k * .048 + .032, py + .081, g + 1.008 + i * .046), M['bells'])
    for i in range(4):
        r.box((px - .05, py + .078, g + .80 + i * .025), (px + .05, py + .080, g + .81 + i * .025), M['black'])
    # bench, bins, cars under snow
    r.box((lx - .3, ly + 1.7, g + .42), (lx + .1, ly + 3.3, g + .47), M['wood'], .5, 2)
    r.box((lx - .3, ly + 1.7, g + .47), (lx + .1, ly + 3.3, g + .53), M['snow'], .5)
    for y in (ly + 1.9, ly + 3.0):
        r.box((lx - .25, y, g), (lx + .05, y + .08, g + .42), M['grey'])
    for i, y in enumerate((-9.6, -7.0, -4.4, 6.6, 9.4, 12.0)):
        c = lx + 5.2
        r.box((c, y, g + .28), (c + 4.1, y + 1.7, g + .85), M[('car', 'car2')[i % 2]], .8)
        r.box((c + 1.0, y + .12, g + .85), (c + 3.2, y + 1.58, g + 1.36), M['black'], .8)
        r.box((c + .95, y + .08, g + 1.36), (c + 3.25, y + 1.62, g + 1.47), M['snow'], .8)
        r.box((c, y + .02, g + .85), (c + .95, y + 1.68, g + .93), M['snow'], .8)
        r.box((c + 3.25, y + .02, g + .85), (c + 4.1, y + 1.68, g + .93), M['snow'], .8)
    # bare trees
    q = np.random.default_rng(8)
    for x, y in ((lx + 3.0, -3.2), (lx - 2.4, 8.2), (lx + 11.5, 4.2), (lx + 12, -8)):
        mother.tube(r, [(x, y, g), (x + .1, y, g + 2.0), (x, y + .1, g + 4.6)], (.12, .09, .03), M['bark'], 5)
        for k in range(9):
            z, a, l = q.uniform(1.8, 4.2), q.uniform(0, 6.28), q.uniform(.8, 1.7)
            s = Vector((x + .05, y, g + z))
            mother.tube(r, [s, s + Vector((math.cos(a) * l * .6, math.sin(a) * l * .6, l * .5)), s + Vector((math.cos(a) * l, math.sin(a) * l, l * 1.1))], (.035, .022, .006), M['bark'], 4)
    r.build()
    f = Mesh('X_Far')                                                       # the panelák across, and the sky: they glow by themselves
    fx = KX1 + 38
    f.grid((fx, 24, g), (0, -44, 0), (0, 0, 24.5), M['lit'], 2.8, (0, 0, 1.5, 1), 1.0)
    f.grid((fx + 7, -21, g), (0, -40, 0), (0, 0, 24.5), M['lit'], 2.8, (.3, 0, 1.6, 1), .8)
    f.grid((fx + 9, 75, g - 1), (0, -150, 0), (0, 0, 62), M['sky'], 6)
    f.build().visible_shadow = False


def build_landing(M):
    r, y1, e = Mesh('L_Landing'), -.14, .05
    sh = h.shade_box(LX0, LX1, LY0, y1, 0, LH, .36, .45)
    line = 1.38
    doors = {LY0: [(LIFT[0], LIFT[1], -1, LIFT[2])], y1: [(FRONT[0], FRONT[1], -1, FRONT[2])]}
    for z0, z1, mat in ((0, line, 'oilpaint'), (line, LH + e, 'plaster')):
        for y in (LY0, y1):
            h.holed(r, 'y', y, LX0 - e, LX1 + e, z0, z1, M[mat], doors[y] if y == LY0 or OPEN else [], sh, .3)
        h.holed(r, 'x', LX0, LY0 - e, y1 + e, z0, z1, M[mat], [], sh, .3)
        h.holed(r, 'x', LX1, LY0 - e, y1 + e, z0, z1, M[mat], [(-2.60, -1.35, -1, 2.35)], sh, .3)
    r.box((LX0, LY0, line - .012), (LIFT[0] - .08, LY0 + .006, line + .012), M['black'], .5)
    r.box((LIFT[1] + .08, LY0, line - .012), (LX1, LY0 + .006, line + .012), M['black'], .5)
    r.grid((LX0 - e, LY0 - e, 0), (LX1 - LX0 + 2 * e, 0, 0), (0, y1 - LY0 + 2 * e, 0), M['terrazzo'], .3, (0, 0, 6, 4), sh)
    r.grid((LX0 - e, LY0 - e, LH), (LX1 - LX0 + 2 * e, 0, 0), (0, y1 - LY0 + 2 * e, 0), M['plaster'], .3, (0, 0, 4, 2.6), sh)
    # the stairs go down behind the opening on the right
    for i in range(9):
        r.box((LX1 + .05 + i * .28, -2.60, -(i + 1) * .165), (LX1 + .33 + i * .28, -1.35, -i * .165 - .001 if i else 0), M['terrazzo'], .5, 1.5, shade=max(.15, .8 - i * .1))
    r.grid((LX1, -2.60, 2.35), (0, 1.25, 0), (3, 0, -1.6), M['plaster'], .4, (0, 0, 1, 3), .35)
    r.grid((LX1, -2.62, -1.6), (3, 0, 0), (0, 0, 4), M['plaster'], .4, (0, 0, 3, 4), lambda p: max(.05, .6 - (p[0] - LX1) * .3))
    r.grid((LX1 + 3, -2.62, -1.6), (0, 1.3, 0), (0, 0, 4), M['void'], .5)
    frame(r, M, 'x', LX1, -1, -2.60, -1.35, 2.35, 'grey', .05)
    if OPEN:                                                                # part 2 looks down there: a handrail
        mother.tube(r, [(LX1 - .16, -2.54, .98), (LX1 + .02, -2.54, .98), (LX1 + 2.6, -2.54, .98 - 2.58 * .165 / .28)], (.030, .030, .030), M['redrail'], 6)
        for i in range(8):
            r.box((LX1 + .14 + i * .28, -2.555, -(i + 1) * .165), (LX1 + .16 + i * .28, -2.535, .93 - (i + .4) * .165), M['steel'], .5)
    # lift: frame, call button, the floor number
    frame(r, M, 'y', LY0, 1, *LIFT, 'grey', .08, .035)
    x = LIFT[1] + .22
    r.box((x - .04, LY0, 1.05), (x + .04, LY0 + .012, 1.21), M['steel'])
    r.box((x - .016, LY0 + .012, 1.12), (x + .016, LY0 + .020, 1.152), M['red'])
    r.grid((x + .50, LY0 + .004, 1.60), (-.52, 0, 0), (0, 0, .62), M['number'], .2, (0, 0, 1, 1), 1.0)
    r.box((LIFT[0], LY0 - .10, -.02), (LIFT[1], LY0, .002), M['steel'], .3)
    # neighbours: a door on the left wall, mats, a pot plant, the switch with its little lamp
    h.door(r, M | {'hdoor': M['frontdoor'], 'white': M['grey']}, 'x', LX0, -1.75, -.90, 0, 2.0, 1)
    r.grid((LX0 + .10, -1.70, .004), (.42, 0, 0), (0, .72, 0), M['mat'], .2, (0, 0, 1, 2), .9)
    r.box((LX0 + .16, LY0 + .12, 0), (LX0 + .42, LY0 + .38, .26), M['mat'], .2)
    for i in range(9):
        a = i * 2 * math.pi / 9
        c = Vector((LX0 + .29, LY0 + .25, .25))
        r.grid(c, Vector((math.sin(a), -math.cos(a), 0)) * .05, Vector((math.cos(a) * .10, math.sin(a) * .10, .55 + .12 * (i % 3))), M['leaf'], .2, (0, 0, 1, 1), .95)
    r.box((-.42, LY0, 1.06), (-.33, LY0 + .014, 1.15), M['white'])
    r.box((-.385, LY0 + .014, 1.10), (-.365, LY0 + .018, 1.12), M['sodium'])
    mother.loft(r, [[(.55 + q * math.cos(k * math.pi / 4), -1.45 + q * math.sin(k * math.pi / 4), z) for k in range(8)] for q, z in ((.13, LH - .01), (.13, LH - .07), (.001, LH - .11))], M['bulb'], lambda p, i, j: (i / 8, j / 3))
    r.build()
    s, (x0, x1) = Mesh('L_Shaft'), (LIFT[0] - .16, LIFT[1] + .16)             # the black shaft, and in it the cabin: no inner door, as in every old lift
    for o, u, v in (((x0, LY0 - 1.35, -3.2), (x1 - x0, 0, 0), (0, 0, 6.4)), ((x0, LY0 - .001, -3.2), (0, -1.35, 0), (0, 0, 6.4)), ((x1, LY0 - .001, -3.2), (0, -1.35, 0), (0, 0, 6.4))):
        s.grid(o, u, v, M['void'], .8)
    # the frame the door falls into, so that no light comes past its edges
    for a, b in (((LIFT[0] - .03, LY0 - .075, 0), (LIFT[0] + .035, LY0 - .045, 2.06)), ((LIFT[1] - .035, LY0 - .075, 0), (LIFT[1] + .03, LY0 - .045, 2.06)), ((LIFT[0], LY0 - .075, 1.94), (LIFT[1], LY0 - .045, 2.10))):
        s.box(a, b, M['void'], .5)
    s.build()
    c = Mesh('L_Cab')
    x0, x1, y0, yf = LIFT[0] - .06, LIFT[1] + .06, LY0 - 1.20, LY0 - .10
    sh = h.shade_box(x0, x1, y0, yf + .6, 0, 2.15, .30, .30)
    for o, u, v, m, uv in (((x0, y0, 0), (x1 - x0, 0, 0), (0, 0, 2.15), 'cab', (0, 0, 2, 4)), ((x0, y0, 0), (0, yf - y0, 0), (0, 0, 2.15), 'cab', (0, 0, 2, 4)), ((x1, y0, 0), (0, yf - y0, 0), (0, 0, 2.15), 'cab', (0, 0, 2, 4)),
                           ((x0, y0, 0), (x1 - x0, 0, 0), (0, yf - y0, 0), 'lino', (0, 0, 1, 1)), ((x0, y0, 2.15), (x1 - x0, 0, 0), (0, yf - y0, 0), 'grey', (0, 0, 1, 1))):
        c.grid(o, u, v, M[m], .28, uv, sh)
    c.box((x0, yf - .02, -.12), (x1, yf, 0), M['steel'], .4)
    c.box((x0, yf - .02, 2.15), (x1, yf, 2.25), M['steel'], .4)
    c.box((x0 + .02, y0, 1.0), (x1 - .02, y0 + .03, 1.05), M['steel'], .4)
    c.grid((.37, LY0 - .82, 2.145), (.36, 0, 0), (0, .36, 0), M['cablamp'], .3)
    c.build()
    # the lift door is on hinges; the light of the cabin shines through its narrow wired window
    d, wd = Mesh('L_LiftDoor'), LIFT[1] - LIFT[0] - .01
    s0, s1, z0, z1 = wd / 2 - .075, wd / 2 + .075, .95, 1.72
    for a, b, c, f in ((0, s0, .01, 2.01), (s1, wd, .01, 2.01), (s0, s1, .01, z0), (s0, s1, z1, 2.01)):
        d.box((a, -.02, c), (b, .02, f), M['liftdoor'], .3, .9)
    d.box((wd - .10, .02, .92), (wd - .06, .06, 1.16), M['steel'])
    d.build().location = (LIFT[0] + .005, LY0 - .03, 0)
    c = Mesh('L_LiftGlass')
    c.grid((s0, 0, z0), (s1 - s0, 0, 0), (0, 0, z1 - z0), M['wired'], .2, (0, 0, 1, 1), 1.0)
    c.build().location = (LIFT[0] + .005, LY0 - .03, 0)


def lights():
    A = h.area
    A('HallLamp', (W / 2, 1.75, H - .14), (W / 2, 1.75, 0), 27, .26, color=(1.0, .80, .54))
    A('HallUp', (W / 2, 1.75, .4), (W / 2, 1.75, H), 10, 1.4, 2.6, (1.0, .78, .54)).data.use_shadow = False
    A('Moon', (BX0 + .62, BY1 - .16, 1.50), (.35, BY0 + .6, 0.35), 6.0, .16, color=(1.0, .72, .32))
    A('KidWindow', ((BWIN[0] + BWIN[1]) / 2 + .25, BY1 + .85, 2.65), (.35, BY0 + .7, 0), 44, .5, color=(1.0, .60, .30))
    A('KidFill', (.5, BY0 + .4, 1.9), (.4, BY1 - .4, .4), 4.0, .9, color=(.55, .66, 1.0)).data.use_shadow = False
    A('KitchenWindow', (KX1 + .9, 2.4, .9), (KX0 + .2, 1.6, 2.1), 34, .7, color=(1.0, .60, .30))
    A('Spill', (KX0 + .35, 1.75, 1.75), (.75, 1.10, 1.55), 0, .7, color=(1.0, .66, .36))
    A('KitchenFill', (KX0 + .3, 1.9, 1.9), (KX1, 1.8, .6), 3.0, .8, color=(.60, .68, 1.0)).data.use_shadow = False
    lx, ly, lh = LAMP
    A('X_Lamp', (lx - .45, ly, GROUND + lh - .08), (lx - .55, ly, GROUND), 235, .35, color=(1.0, .50, .15))
    A('X_Sky', (lx + 2, ly, GROUND + 16), (lx + 2, ly, GROUND), 1350, 34, color=(.55, .56, .90)).data.use_shadow = False
    A('X_Bounce', (lx - 1.2, ly - .5, GROUND + .05), (lx - 1.2, ly - .5, 9), 34, 3.2, color=(1.0, .68, .40)).data.use_shadow = False      # what the snow gives back
    A('L_Lamp', (.55, -1.45, LH - .13), (.55, -1.45, 0), 40, .24, color=(1.0, .88, .62))
    A('L_CabLamp', (.55, LY0 - .62, 2.10), (.55, LY0 - .50, 0), 46, .34, color=(1.0, .88, .60))
    A('L_Up', (.55, -1.45, .4), (.55, -1.45, LH), 13, 2.4, color=(1.0, .88, .66)).data.use_shadow = False
    w = bpy.data.worlds.new('Night')
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.50, .52, .72, 1), .035
    bpy.context.scene.world = w


def mirror_world():
    """PS1 games had no mirrors, they built the room twice. So do we: a copy of the flat behind a hole in the wall, turned round at y = 0."""
    S = Matrix.Diagonal((1, -1, 1, 1))
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'LIGHT') and o.name[:2] not in ('L_', 'X_', 'V_'):
            c = o.copy()                                                    # shares its mesh, so whatever moves in the flat can move in the mirror too
            c.name = 'V_' + o.name
            bpy.context.scene.collection.objects.link(c)
            c.matrix_world = S @ o.matrix_world


def show(landing=False):
    """Landing: only what the peephole sees. Otherwise the flat, its mirror image and the yard."""
    for o in bpy.data.objects:
        if o.type in ('MESH', 'LIGHT'):
            o.hide_render = (o.name[:2] != 'L_') if landing else (o.name[:2] == 'L_' or o.name[:3] == 'You')      # you are only ever in the mirror ('V_You')


def glow(mat, k):
    for n in bpy.data.materials[mat].node_tree.nodes:
        if n.type == 'EMISSION':
            n.inputs['Strength'].default_value = k


def dead(k):
    """The lamp in the hall: 1 = on, 0 = off."""
    """Below 1 the street light that falls in through the kitchen is seen."""
    for n, e in (('HallLamp', 27), ('HallUp', 10)):
        for q in (n, 'V_' + n)[:1 if OPEN else 2]:
            bpy.data.objects[q].data.energy = e * k
    for q in ('Spill', 'V_Spill')[:1 if OPEN else 2]:
        bpy.data.objects[q].data.energy = 20 * (1 - k)
    glow('bulb', k * (.45 if k < .9 else 1))


def only(name, at, to, energy, size, color, objects):
    """A weak lamp that touches nothing but these objects."""
    o = h.area(name, at, to, energy, size, color=color)
    h4.link(o, [bpy.data.objects[n] for n in objects], name)
    return o


def spare(lamp, objects, name):
    """This lamp does not touch these objects."""
    c = bpy.data.collections.new(name)
    for n in objects:
        c.objects.link(bpy.data.objects[n])
    for q in c.collection_objects:
        q.light_linking.link_state = 'EXCLUDE'
    bpy.data.objects[lamp].light_linking.receiver_collection = c


def dark_landing():
    """The lamp on the landing is off. Only the cabin of the lift shines."""
    bpy.data.objects['L_Lamp'].data.energy, bpy.data.objects['L_Up'].data.energy = .9, 6.5
    glow('bulb', .02)


def lift(z, door=0.0):
    """z = height of the cabin floor (0 = here), door = how far the door on the landing is open, degrees."""
    bpy.data.objects['L_Cab'].location.z = z
    bpy.data.objects['L_CabLamp'].location.z = z + 2.10
    for n in ('L_LiftDoor', 'L_LiftGlass'):
        bpy.data.objects[n].rotation_euler = (0, 0, math.radians(door))


def street_lamp(k):
    """1 = on, 0 = off."""
    bpy.data.objects['X_Lamp'].data.energy, bpy.data.objects['X_Bounce'].data.energy = 235 * k, 34 * k
    glow('sodium', 1.5 * k + .02)


def sync_mirror(*names):
    S = Matrix.Diagonal((1, -1, 1, 1))
    for n in names:
        bpy.data.objects['V_' + n].matrix_world = S @ bpy.data.objects[n].matrix_world


_lens = {}


def lens(cam, deg):
    """Field of view from top to bottom. The snapping grid has to know it."""
    if deg not in _lens:
        _lens[deg] = ps1.snap_group(cam, math.radians(deg))
    cam.data.angle = math.radians(deg)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            (o.modifiers.get('PS1') or o.modifiers.new('PS1', 'NODES')).node_group = _lens[deg]


def build_scene(people=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _lens.clear()
    M = materials()
    build_hall(M), build_phone(M), build_kid(M), build_kitchen(M), build_yard(M), build_landing(M)
    lights()
    if people:
        people(M)                                                           # before the mirror is made, so that they are in it
    if not OPEN:
        mirror_world()
    cam = h.camera()
    lens(cam, 72)
    show()
    return cam, M

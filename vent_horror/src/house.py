"""Part 3: what is behind the bedroom door. Same coordinates as room.py, so both can be in one scene.

The bedroom door opens into the near end of a long white hallway that runs along +y. One door on each side, paintings, light
panels in the ceiling. At the far end the right wall opens into the living room: two storeys high, couch, front door, and open
stairs up to a gallery with mom's bedroom door."""
import math
import bpy
import numpy as np
from mathutils import Euler, Vector
import ps1, room
import textures as T
from room import Mesh

WALL = .12
HX0, HX1, HH = room.DOOR_X - .80, room.DOOR_X + .80, 2.50                    # hallway: 1.60 m wide
HY0 = room.W + WALL
HY1 = HY0 + 30.0                                                            # long enough for two looks back at a real running speed
SIDE_Y = HY0 + 15.4                                                          # the two side doors face each other
OPEN_Y = HY1 - 1.80                                                         # from here on there is no right wall: the living room
PANELS = [HY0 + 1.35 + 2.82 * i for i in range(10)] + [HY1 - 1.30]            # ceiling lights
LX0, LX1, LY1, LH = HX1 + WALL, HX1 + WALL + 7.8, HY1 + 1.9, 5.40           # living room
LY0 = LY1 - 6.8
GX, GZ = LX1 - 1.55, 2.80                                                   # edge and floor height of the gallery
STEPS, RISE, RUN = 14, GZ / 14, .245
SX0, SX1 = GX - 1.02, GX - .02                                              # stairs run along the gallery, seen from the side
SY0 = HY1 + .62                                                             # foot of the stairs; they climb towards -y
SY1 = SY0 - RUN * (STEPS - 1)
FRONT = (HY1 - 3.75, HY1 - 2.80, 2.12)                                      # front door, under the gallery
MOM = (HY1 - 1.05, HY1 - .20, GZ + 2.02)                                    # mom's door, upstairs
BAR = (LX0 + 3.1, HY1 - 2.75, HY1 + .15, 3.42)                               # the hanging light: x, y0, y1, height
EYE = 1.56
PICTURES = ((2.1, 'sea', 'blocks'), (4.5, 'flowers', 'hills'), (6.9, 'tower', 'cat'), (9.3, 'pears', 'birches'), (11.7, 'hills', 'sea'), (17.9, 'cat', 'flowers'),      # metres down the hallway, left wall, right wall
            (20.3, 'birches', 'tower'), (22.7, 'sea', 'hills'), (25.1, 'flowers', 'pears'), (27.4, 'blocks', None))
PICTURES_L = [(d, k) for d, k, _ in PICTURES]
VFOV = math.radians(72)
MOMROOM = False                                                             # part 4: her real bedroom (house4.py) is behind her door instead of a black box


def shade_box(x0, x1, y0, y1, z0, z1, deep=.30, r=.34):
    """Baked darkening towards the edges of a space, lighter than in the bedroom: these rooms are clean and bright."""
    def f(p):
        s = 1.0
        for v in (p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1], p[2] - z0, z1 - p[2]):
            s *= 1 - deep * (1 - min(1.0, max(0.0, v) / r) ** .7)
        return max(.5, s)
    return f


def cuts(marks, cell):
    out = [marks[0]]
    for a, c in zip(marks, marks[1:]):
        n = max(1, round((c - a) / cell))
        out += [a + (c - a) * (i + 1) / n for i in range(n)]
    return out


def holed(m, axis, at, u0, u1, z0, z1, mat, holes, shade, cell=.36, skip=None):
    """Wall across x or y as one grid with holes (u0, u1, z0, z1): no T-junctions, so no cracks when vertices snap."""
    us = cuts(sorted({u0, u1, *(h[i] for h in holes for i in (0, 1) if u0 < h[i] < u1)}), cell)
    zs = cuts(sorted({z0, z1, *(h[i] for h in holes for i in (2, 3) if z0 < h[i] < z1)}), cell)
    for a, b in zip(us, us[1:]):
        for z, w in zip(zs, zs[1:]):
            c, d = (a + b) / 2, (z + w) / 2
            if any(h[0] < c < h[1] and h[2] < d < h[3] for h in holes):
                continue
            o, u = ((at, a, z), (0, b - a, 0)) if axis == 'x' else ((a, at, z), (b - a, 0, 0))
            m.grid(o, u, (0, 0, w - z), mat, 9, (a, z, b, w), shade)


def materials():
    M = {}
    for n, f in dict(plaster=T.plaster, oak=T.oak, hdoor=T.door, night=T.night, hwood=T.wood).items():
        M[n] = ps1.material(n, ps1.image(n, f()))
    for n in ('sea', 'hills', 'blocks', 'flowers', 'birches', 'tower', 'cat', 'pears', 'mom'):
        M[n] = ps1.material(n, ps1.image(n, T.painting(n)))
    M['white'] = ps1.material('white', ps1.image('white', T.cloth((.86, .86, .84), 80) * .25 + .62))
    M['couch'] = ps1.material('couch', ps1.image('couch', T.cloth((.36, .40, .43), 81) * .45 + np.array((.20, .22, .235))))
    M['cushion'] = ps1.material('cushion', ps1.image('cushion', T.cloth((.72, .47, .17), 82)))
    M['lrug'] = ps1.material('lrug', ps1.image('lrug', T.cloth((.62, .60, .55), 83) * .45 + np.array((.33, .32, .29))))
    M['slate'] = ps1.material('slate', ps1.image('slate', T.cloth((.20, .22, .24), 84)))
    M['black'] = ps1.material('black', color=(.022, .022, .025))
    M['steel'] = ps1.material('steel', color=(.42, .43, .45))
    M['void'] = ps1.material('void', color=(.004, .004, .005))
    M['tvglass'] = ps1.material('tvglass', color=(.012, .014, .020))
    M['pane'] = ps1.material('pane', bpy.data.images['night'], emit=.55)
    for i in range(len(PANELS)):
        M['lamp%d' % i] = ps1.material('lamp%d' % i, color=(.95, .98, 1.0), emit=1.0)          # one each: they can go out one by one
    M['lamp'] = ps1.material('lamp', color=(.95, .98, 1.0), emit=1.0)
    return M


def door(m, M, axis, at, u0, u1, z0, top, into, front='hdoor', frame='white', knob=True, leaf=True):
    """Closed door in a wall across `axis`; `into` = +1 or -1, the side it is seen from. leaf=False: only its frame."""
    P = lambda u, d, z: (at + into * d, u, z) if axis == 'x' else (u, at + into * d, z)
    D = lambda u, d, z: (into * d, u, z) if axis == 'x' else (u, into * d, z)
    flip = (axis == 'x') == (into > 0)
    a, b = (u0, u1) if flip else (u1, u0)
    if leaf:
        m.grid(P(a, .004, z0 + .012), D(b - a, 0, 0), D(0, 0, top - z0 - .012), M[front], .2)
    for q, r, z, w in ((u0 - .085, u0, z0, top + .085), (u1, u1 + .085, z0, top + .085), (u0, u1, top, top + .085)):
        p, s = np.array(P(q, 0, z)), np.array(P(r, .030, w))
        m.box(np.minimum(p, s), np.maximum(p, s), M[frame], .5, 2)
    if knob and leaf:
        k = b - .09 if b > a else b + .09
        for q, r, d0, d1, dz in ((k - .012, k + .012, 0, .05, .012), (k - .012, k + (.10 if b < a else -.10), .04, .06, .010)):       # lever handle
            p, s = np.array(P(q, d0, z0 + 1.0 - dz)), np.array(P(r, d1, z0 + 1.0 + dz))
            m.box(np.minimum(p, s), np.maximum(p, s), M['steel'])


def picture(m, M, axis, at, into, u, z, w, h, kind):
    """Framed painting: black frame, canvas a little proud of it."""
    P = lambda q, d, zz: np.array((at + into * d, q, zz) if axis == 'x' else (q, at + into * d, zz))
    p, s = P(u - w / 2 - .035, 0, z - h / 2 - .035), P(u + w / 2 + .035, .028, z + h / 2 + .035)
    m.box(np.minimum(p, s), np.maximum(p, s), M['black'], .5)
    flip = (axis == 'x') == (into > 0)
    a, b = (u - w / 2, u + w / 2) if flip else (u + w / 2, u - w / 2)
    o, e = P(a, .036, z - h / 2), P(b, .036, z - h / 2)
    m.grid(o, e - o, (0, 0, h), M[kind], .3)


def build_hall(M):
    e = .04
    sh = shade_box(HX0, HX1, HY0 - 9, HY1 + 9, 0, HH)
    h = Mesh('Hall')
    holed(h, 'x', HX0, HY0 - e, HY1 + e, -e, HH + e, M['plaster'], [], sh)
    holed(h, 'x', HX1, HY0 - e, HY1 + e, -e, HH + e, M['plaster'], [(OPEN_Y, HY1 + 1, -1, 2.36)], sh)
    holed(h, 'y', HY1, HX0 - e, LX0, -e, HH + e, M['plaster'], [], sh)
    d0, d1, dt = room.DOOR
    holed(h, 'y', HY0, HX0 - e, HX1 + e, -e, HH + e, M['plaster'], [(d0, d1, -1, dt)], sh)
    h.grid((HX0 - e, HY0 - WALL, 0), (LX0 - HX0 + e, 0, 0), (0, HY1 - HY0 + WALL + e, 0), M['oak'], .36, (0, 0, (LX0 - HX0) / 1.3, (HY1 - HY0) / 1.3), sh)
    h.grid((HX0 - e, HY0 - e, HH), (HX1 - HX0 + 2 * e, 0, 0), (0, HY1 - HY0 + 2 * e, 0), M['plaster'], .36, (0, 0, 1.6, 30), sh)
    # thickness of the wall at the opening to the living room, and at the bedroom door
    h.grid((HX1, OPEN_Y, 0), (WALL, 0, 0), (0, 0, 2.36), M['plaster'], .36, (0, 0, .12, 2.4), .9)
    h.grid((HX1, OPEN_Y, 2.36), (WALL, 0, 0), (0, HY1 - OPEN_Y, 0), M['plaster'], .36, (0, 0, .12, 1.8), .8)
    for x in (d0, d1):
        h.grid((x, HY0 - WALL, 0), (0, WALL, 0), (0, 0, dt), M['white'], .4, (0, 0, .12, 2), .8)
    h.grid((d0, HY0 - WALL, dt), (d1 - d0, 0, 0), (0, WALL, 0), M['white'], .4, (0, 0, 1, .12), .7)
    # skirting boards
    b = lambda lo, hi: h.box(lo, hi, M['white'], .7, 2, shade=.92)
    for x, s in ((HX0, 1), (HX1, -1)):
        for y0, y1 in ((HY0, SIDE_Y - .53), (SIDE_Y + .53, HY1 if s > 0 else OPEN_Y)):
            b((min(x, x + s * .016), y0, 0), (max(x, x + s * .016), y1, .09))
    b((HX0, HY1 - .016, 0), (LX0, HY1, .09))
    h.build()
    f = Mesh('HallDoors')
    door(f, M, 'x', HX0, SIDE_Y - .44, SIDE_Y + .44, 0, 2.04, 1)
    door(f, M, 'x', HX1, SIDE_Y - .44, SIDE_Y + .44, 0, 2.04, -1)
    for q, r, z, w in ((d0 - .085, d0, 0, dt + .085), (d1, d1 + .085, 0, dt + .085), (d0, d1, dt, dt + .085)):                     # frame of the bedroom door
        f.box((q, HY0, z), (r, HY0 + .03, w), M['white'], .5, 2)
    f.build()
    k = Mesh('Dark')                                                        # stands in for the unlit bedroom when that is not in the scene
    k.grid((HX0, HY0 - WALL - .9, -.1), (HX1 - HX0, 0, 0), (0, 0, HH + .2), M['void'], 2)
    k.build()
    for d, a, b_ in PICTURES:
        for x, s, k in ((HX0, 1, a), (HX1, -1, b_)):
            if k:                                                           # one object each, origin on the wall: they can be knocked off
                q = Mesh('Pic%s%.1f' % ('L' if s > 0 else 'R', d))
                picture(q, M, 'x', 0, s, 0, 0, *((.90, .64) if k in ('sea', 'hills', 'birches', 'pears') else (.62, .78)), k)
                q.build().location = (x, HY0 + d, 1.55)
    q = Mesh('PicMom')
    picture(q, M, 'y', HY1, -1, room.DOOR_X, 1.56, .72, .88, 'mom')
    q.build()
    for i, y in enumerate(PANELS):
        l = Mesh('Panel%d' % i)
        l.box((room.DOOR_X - .15, y - .62, HH - .022), (room.DOOR_X + .15, y + .62, HH + .01), M['lamp%d' % i], .7)
        l.build()


def build_living(M):
    e = .04
    sh = shade_box(LX0, LX1, LY0, LY1, 0, LH, .26, .5)
    r = Mesh('Living')
    holed(r, 'x', LX0, LY0 - e, LY1 + e, -e, LH + e, M['plaster'], [(OPEN_Y, HY1, -1, 2.36)], sh, .5)
    holed(r, 'x', LX1, LY0 - e, LY1 + e, -e, LH + e, M['plaster'], [(MOM[0], MOM[1], GZ, MOM[2])] + ([(FRONT[0] + .03, FRONT[1] - .03, -1, FRONT[2] - .03)] if MOMROOM else []), sh, .5)
    win = (LX0 + 2.6, LX0 + 5.4, .25, 4.6)
    holed(r, 'y', LY1, LX0 - e, LX1 + e, -e, LH + e, M['plaster'], [win], sh, .5)
    holed(r, 'y', LY0, LX0 - e, LX1 + e, -e, LH + e, M['plaster'], [], sh, .5)
    r.grid((LX0 - .01, LY0 - e, 0), (0, LY1 - LY0 + 2 * e, 0), (LX1 - LX0 + e, 0, 0), M['oak'], .5, (0, 0, (LY1 - LY0) / 1.3, (LX1 - LX0) / 1.3), sh)       # boards run into the room
    r.grid((LX0 - e, LY0 - e, LH), (LX1 - LX0 + 2 * e, 0, 0), (0, LY1 - LY0 + 2 * e, 0), M['plaster'], .5, (0, 0, 7, 6), sh)
    for lo, hi in (((LX1 - .016, LY0, 0), (LX1, FRONT[0] - .085, .09)), ((LX1 - .016, FRONT[1] + .085, 0), (LX1, LY1, .09)), ((LX0, LY0, 0), (LX1, LY0 + .016, .09)),
                   ((LX0, LY1 - .016, 0), (LX1, LY1, .09)), ((LX0, LY0, 0), (LX0 + .016, OPEN_Y, .09)), ((LX1 - .016, LY0, GZ), (LX1, MOM[0] - .085, GZ + .09)), ((LX1 - .016, MOM[1] + .085, GZ), (LX1, LY1, GZ + .09))):
        r.box(lo, hi, M['white'], .7, 2, shade=.92)
    r.build()
    w = Mesh('Window')
    w.grid((win[0], LY1 + .06, win[2]), (win[1] - win[0], 0, 0), (0, 0, win[3] - win[2]), M['pane'], .7)
    for i in range(4):
        x = win[0] + (win[1] - win[0]) * i / 3
        w.box((x - .025, LY1 - .01, win[2]), (x + .025, LY1 + .05, win[3]), M['black'], 1)
    for z in (win[2], 2.5, win[3]):
        w.box((win[0], LY1 - .01, z - .025), (win[1], LY1 + .05, z + .025), M['black'], 1)
    w.build()
    # ---- second floor: gallery along the far wall with a thin black railing
    g = Mesh('Gallery')
    g.box((GX, LY0, GZ - .24), (LX1, LY1, GZ), M['plaster'], .5, 1, shade=.93)
    if MOMROOM:                                                             # you walk over it here: the plaster must not shine through the floorboards
        g.drop(lambda c: min(p.z for p in c) > GZ - .001)
    g.grid((GX, LY0, GZ + .003), (LX1 - GX, 0, 0), (0, LY1 - LY0, 0), M['oak'], .5, (0, 0, 1.2, 5), .7)
    land = (SY1 - .98, SY1)                                                 # landing at the top of the stairs
    g.box((SX0, land[0], GZ - .10), (GX, land[1], GZ), M['hwood'], .4, 2)
    rail = lambda y0, y1, x: (g.box((x - .02, y0, GZ + .98), (x + .02, y1, GZ + 1.02), M['black'], 1), g.box((x - .012, y0, GZ + .09), (x + .012, y1, GZ + .115), M['black'], 1),
                              [g.box((x - .011, y - .011, GZ), (x + .011, y + .011, GZ + 1), M['black'], 1) for y in np.arange(y0 + .02, y1, .15)])
    rail(LY0, land[0], GX + .03)
    rail(land[1], LY1, GX + .03)
    rail(land[0], land[1], SX0 + .02)
    g.box((SX0, land[0], GZ + .98), (GX, land[0] + .04, GZ + 1.02), M['black'], 1)
    for x in np.arange(SX0 + .02, GX, .15):
        g.box((x - .011, land[0] + .01, GZ), (x + .011, land[0] + .032, GZ + 1), M['black'], 1)
    g.build()
    # ---- open stairs: wooden treads on one black beam, nothing between them
    s = Mesh('Stairs')
    for i in range(STEPS - 1):
        y, z = SY0 - RUN * i, RISE * (i + 1)
        s.box((SX0, y - RUN - .035, z - .055), (SX1, y, z), M['hwood'], .5, 2)
        s.box((SX0 + .015, y - RUN * .5 - .011, z), (SX0 + .037, y - RUN * .5 + .011, z + .96), M['black'], 1)
    mid, n = (SX0 + SX1) / 2, STEPS - 1
    for x in (mid - .06,):                                                  # the beam under the treads
        a, b = Vector((x, SY0 - .02, -.02)), Vector((x, SY1 + .02, GZ - RISE - .06))
        s.grid(a - Vector((0, 0, .11)), b - a, (0, 0, .15), M['black'], .5)
        s.grid(a - Vector((0, 0, .11)) + Vector((.12, 0, 0)), b - a, (0, 0, .15), M['black'], .5)
        s.grid(a - Vector((0, 0, .11)), b - a, (.12, 0, 0), M['black'], .5)
    a, b = Vector((SX0 + .008, SY0 - RUN * .5, RISE + .94)), Vector((SX0 + .008, SY1 - .0, GZ + .98))
    s.grid(a, b - a, (0, 0, .045), M['black'], .5)
    s.grid(a + Vector((0, 0, .045)), b - a, (.036, 0, 0), M['black'], .5)
    s.build()
    # ---- doors: out of the house, and to mom
    d = Mesh('LivingDoors')
    door(d, M, 'x', LX1, FRONT[0], FRONT[1], 0, FRONT[2], -1, front='slate', frame='black', leaf=not MOMROOM)                  # in part 4 it is a real door (house4.front_leaf)
    c = (FRONT[0] + FRONT[1]) / 2
    if not MOMROOM:
        d.box((LX1 - .016, c - .10, .55), (LX1 - .006, c + .10, 1.90), M['pane'])                                                   # strip of glass
    d.box((LX1 - .95, FRONT[0] + .06, .002), (LX1 - .30, FRONT[1] - .06, .016), M['slate'], .4, 3)
    y0, y1, z1 = MOM                                                        # mom's door: a real opening into a black room
    for q, r_, z, w_ in ((y0 - .085, y0, GZ, z1 + .085), (y1, y1 + .085, GZ, z1 + .085), (y0, y1, z1, z1 + .085)):
        d.box((LX1 - .030, q, z), (LX1, r_, w_), M['white'], .5, 2)
    for y in (y0, y1):
        d.grid((LX1, y, GZ), (WALL, 0, 0), (0, 0, z1 - GZ), M['white'], .4, (0, 0, .12, 2), .7)
    a, b, c, e_ = LX1 + WALL, LX1 + 2.2, y0 - 1.2, y1 + 1.2                 # her room: black walls, open towards the door
    for o, u, v in () if MOMROOM else (((b, c, GZ), (0, e_ - c, 0), (0, 0, 2.6)), ((a, c, GZ), (b - a, 0, 0), (0, 0, 2.6)), ((a, e_, GZ), (b - a, 0, 0), (0, 0, 2.6)), ((a, c, GZ + 2.6), (b - a, 0, 0), (0, e_ - c, 0)),
                    ((LX1, c, GZ), (b - LX1, 0, 0), (0, e_ - c, 0)), ((LX1, y0, z1), (WALL, 0, 0), (0, y1 - y0, 0)), ((a, c, z1), (0, e_ - c, 0), (0, 0, 2.6 - z1 + GZ)),
                    ((a, c, GZ), (0, y0 - c, 0), (0, 0, z1 - GZ)), ((a, y1, GZ), (0, e_ - y1, 0), (0, 0, z1 - GZ))):
        d.grid(o, u, v, M['void'], 2)
    m_ = (y0 + y1) / 2                                                      # small wall light over her door
    d.box((LX1 - .12, m_ - .16, z1 + .20), (LX1, m_ + .16, z1 + .25), M['steel'])
    d.box((LX1 - .11, m_ - .15, z1 + .185), (LX1 - .01, m_ + .15, z1 + .20), M['lamp'])
    d.build()
    o = Mesh('MomDoor')                                                     # hinged on its left edge, opens into her room
    w_ = y1 - y0 - .01
    o.box((0, -w_, .012), (.036, 0, z1 - GZ - .008), M['hwood'], .3, 2)
    o.grid((-.014, 0, .012), (0, -w_, 0), (0, 0, z1 - GZ - .02), M['hdoor'], .2)
    o.box((-.045, -w_ + .06, .99), (.0, -w_ + .075, 1.01), M['steel'])
    o.box((-.050, -w_ + .06, .99), (-.040, -w_ + .17, 1.01), M['steel'])
    o.build().location = (LX1 + .05, y1 - .005, GZ)
    mom_door(16)
    # ---- couch facing the room, coffee table, rug, television on the wall you came through
    f, cy = Mesh('Couch'), HY1 - 1.75
    x0, x1, y0, y1 = LX0 + 3.55, LX0 + 4.45, cy - 1.05, cy + 1.05
    q = lambda lo, hi, k='couch': f.box(lo, hi, M[k], .3, 2)
    q((x0 + .02, y0 + .04, .10), (x1, y1 - .04, .30))
    for a, b in ((y0 + .19, cy - .008), (cy + .008, y1 - .19)):
        q((x0, a, .30), (x1 - .22, b, .45))
        q((x1 - .36, a, .45), (x1 - .18, b, .80))
    q((x1 - .20, y0 + .04, .30), (x1, y1 - .04, .78))
    q((x0 + .03, y0, .10), (x1, y0 + .19, .61))
    q((x0 + .03, y1 - .19, .10), (x1, y1, .61))
    f.box((x0 + .30, y1 - .60, .455), (x0 + .44, y1 - .22, .80), M['cushion'], .2, 2, xf=lambda p: (p.x + (p.z - .455) * .45, p.y, p.z))
    for x in (x0 + .08, x1 - .12):
        for y in (y0 + .06, y1 - .10):
            f.box((x, y, 0), (x + .04, y + .04, .10), M['black'])
    f.build()
    t = Mesh('CoffeeTable')
    tx0, tx1, ty0, ty1 = LX0 + 2.35, LX0 + 2.90, cy - .55, cy + .55
    t.box((tx0, ty0, .36), (tx1, ty1, .40), M['hwood'], .3, 2)
    for x in (tx0 + .03, tx1 - .06):
        for y in (ty0 + .04, ty1 - .07):
            t.box((x, y, 0), (x + .03, y + .03, .36), M['black'])
    t.box((tx0 + .16, cy + .10, .40), (tx0 + .38, cy + .38, .425), M['slate'], 9)
    t.box((tx0 + .24, cy - .24, .40), (tx0 + .32, cy - .16, .49), M['white'], 9)
    t.build()
    u = Mesh('LivingRug')
    u.grid((LX0 + 1.75, cy - 1.35, .007), (2.35, 0, 0), (0, 2.7, 0), M['lrug'], .4, (0, 0, 4, 4))
    u.build()
    v, vy = Mesh('Television'), HY1 - 3.35
    v.box((LX0 + .02, vy - .62, .95), (LX0 + .06, vy + .62, 1.66), M['tvglass'], 1)
    v.box((LX0 + .02, vy - .85, .18), (LX0 + .42, vy + .85, .52), M['white'], .5, 2)
    v.build()
    l = Mesh('Pendant')                                                     # one long thin light bar hanging over the room
    l.box((BAR[0] - .035, BAR[1], BAR[3]), (BAR[0] + .035, BAR[2], BAR[3] + .07), M['lamp'], 1)
    for y in (BAR[1] + .3, BAR[2] - .3):
        l.box((BAR[0] - .006, y - .006, BAR[3] + .07), (BAR[0] + .006, y + .006, LH), M['black'], 2)
    for y in (LY0 + 1.0, (FRONT[0] + FRONT[1]) / 2, HY1 - .7, LY1 - .8):                # small ones under the gallery
        l.box((LX1 - .95, y - .11, GZ - .252), (LX1 - .73, y + .11, GZ - .235), M['lamp'])
    l.build()


HALL_W = (37, 34)                                                           # watts per hall panel: down, and back up off the floor


def mom_door(deg):
    """0 = closed."""
    bpy.data.objects['MomDoor'].rotation_euler = (0, 0, math.radians(deg))


def mom_edge(deg, z):
    """Point on the free edge of her door, z above the gallery floor."""
    w, a = MOM[1] - MOM[0] - .015, math.radians(deg)
    return np.array((LX1 + .05 + w * math.sin(a), MOM[1] - .005 - w * math.cos(a), GZ + z))


def area(name, at, to, energy, size, size_y=None, color=(.93, .97, 1.0)):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy, l.color, l.size = energy, color, size
    if size_y:
        l.shape, l.size_y = 'RECTANGLE', size_y
    o = bpy.data.objects.new(name, l)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def lights():
    """Modern neutral-white light. Hall panel i = lamp material i + light 'Hall i' (hall_light switches both)."""
    for i, y in enumerate(PANELS):
        area('Hall%d' % i, (room.DOOR_X, y, HH - .05), (room.DOOR_X, y, 0), HALL_W[0], .30, 1.24)
        area('Bounce%d' % i, (room.DOOR_X, y, .06), (room.DOOR_X, y, HH), HALL_W[1], 1.3, 2.7, (1.0, .97, .93)).data.use_shadow = False       # light coming back off the floor
    b = ((BAR[0], (BAR[1] + BAR[2]) / 2))
    area('Bar', (*b, BAR[3] - .03), (*b, 0), 235, .12, BAR[2] - BAR[1])
    area('BarUp', (*b, .5), (*b, LH), 170, 4.5, 4.5, (1.0, .97, .93)).data.use_shadow = False
    for i, y in enumerate((LY0 + 1.0, (FRONT[0] + FRONT[1]) / 2, HY1 - .7, LY1 - .8)):
        area('Under%d' % i, (LX1 - .84, y, GZ - .28), (LX1 - .84, y, 0), 15, .22, .22)
    y = (MOM[0] + MOM[1]) / 2
    area('MomLight', (LX1 - .34, y, MOM[2] + .17), (LX1 - .02, y - .06, GZ + .9), 9, .28, .08)
    w = bpy.data.worlds.new('House')
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.62, .70, .80, 1), .05
    bpy.context.scene.world = w


def hall_light(i, k):
    """0 = off, 1 = on."""
    for n in ('Hall%d', 'Bounce%d'):
        bpy.data.objects[n % i].hide_render = k <= .001                      # a dead lamp costs nothing
    bpy.data.lights['Hall%d' % i].energy, bpy.data.lights['Bounce%d' % i].energy = HALL_W[0] * k, HALL_W[1] * k
    for n in bpy.data.materials['lamp%d' % i].node_tree.nodes:
        if n.type == 'EMISSION':
            n.inputs['Strength'].default_value = .03 + .97 * k


def camera():
    c = bpy.data.cameras.new('WalkCam')
    c.sensor_fit, c.angle, c.clip_start = 'VERTICAL', VFOV, .03
    o = bpy.data.objects.new('WalkCam', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def aim(cam, at, yaw, pitch, roll=0.0):
    """yaw 0 = down the hallway (+y), positive = to the left."""
    cam.location = at
    cam.rotation_euler = Euler((math.radians(90 + pitch), math.radians(roll), math.radians(yaw)))


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = materials()
    build_hall(M)
    build_living(M)
    lights()
    cam = camera()
    ps1.add_snap(ps1.snap_group(cam, VFOV))
    return cam

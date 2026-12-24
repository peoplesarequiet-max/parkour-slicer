"""Part 4: mom's bedroom (behind the door on the gallery) and the porch outside the front door. Both hang on the house of part 3.

Mom's room: x runs from her door to the wall behind her bed, with the vent above it; z = 0 is her floor. R(x, y, z) -> house coordinates.
The porch is right under her room: the upper floor sticks out over the front door. In its ceiling is the vent the air of the house comes out of."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
import house as h, mother, ps1, room
import textures as T
from room import Mesh

OX, OY = h.LX1 + h.WALL, h.HY1
LEN, Y0, Y1, HIGH = 4.00, -2.75, .80, 2.60                                  # her room
VENT = (-1.13, -.57, 2.02, 2.32)                                            # y0, y1, z0, z1 in the wall behind the bed
WIN = (1.65, 2.95, .85, 2.10)                                               # x0, x1, z0, z1 in the wall y = Y1
BED = (1.90, 3.94, -1.75, -.25, .52)                                        # x0, x1, y0, y1, top of the mattress
HEAD = (3.52, -.56, .735)                                                   # middle of mom's head on the pillow
PORCH, PZ = 5.75, h.GZ - .24                                                 # how far the upper floor sticks out, height of the porch ceiling
GRILLE = (1.24, 1.60, -3.565, -2.985)                                         # x0, x1, y0, y1 in the porch ceiling


def R(x, y, z=0.0):
    return OX + x, OY + y, h.GZ + z


def materials():
    M = h.materials()
    for n, f in dict(rose=T.rose, quilt=T.quilt, concrete=T.concrete, grass=T.grass, soffit=T.soffit, metal=T.metal, duct=T.duct, sheet=T.sheet, drawers=T.drawers).items():
        M[n] = ps1.material(n, ps1.image(n, f()))
    M['curtain'] = ps1.material('curtain', ps1.image('curtain', T.cloth((.50, .44, .40), 101)))
    M['mrug'] = ps1.material('mrug', ps1.image('mrug', T.cloth((.50, .24, .20), 102)))
    M['clock'] = ps1.material('clock', ps1.image('clock', T.clock()), emit=1.6)
    M['glass'] = ps1.material('glass', color=(.34, .40, .44))
    M['pills'] = ps1.material('pills', color=(.62, .30, .08))
    M['strip'] = ps1.material('strip', color=(.95, .97, 1.0), emit=.34)                                                     # the lit living room through the glass in the front door
    M['far'] = ps1.material('far', bpy.data.images['night'], emit=.40)
    return mother.materials(M)


def grille(M, name, w, d, slats=6, tilt=1):
    """The same vent cover as in your bedroom: lies in x and z, seen from -y, origin in the middle."""
    v, hw, hh, fr = Mesh(name), w / 2 + .035, d / 2 + .035, .05
    for a, c in (((-hw, -hh), (hw, -hh + fr)), ((-hw, hh - fr), (hw, hh)), ((-hw, -hh + fr), (-hw + fr, hh - fr)), ((hw - fr, -hh + fr), (hw, hh - fr))):
        v.box((a[0], -.012, a[1]), (c[0], .012, c[1]), M['metal'], .3, 3)
    for i in range(slats):
        z = -hh + fr + (i + .5) * (2 * (hh - fr) / slats)
        v.grid((-hw + fr, -.008, z - .016 * tilt), (2 * (hw - fr), 0, 0), (0, .018, .024 * tilt), M['metal'], .16, (0, 0, 3, .3), 1.0)
    for s in (-1, 1):
        v.box((s * (hw - .025) - .008, -.017, -.008), (s * (hw - .025) + .008, -.010, .008), M['black'])
    return v.build()


def hang(deg):
    """Her vent cover hangs by its upper left screw: 0 = closed, about 78 = hanging."""
    o = bpy.data.objects['MomCover']
    rot = Matrix.Rotation(math.radians(-90), 3, 'Z') @ Matrix.Rotation(math.radians(deg), 3, 'Y')
    y0, y1, z0, z1 = VENT
    corner = Vector((-(y1 - y0) / 2 - .012, 0, (z1 - z0) / 2 + .012))
    screw = Vector(R(LEN - .014, (y0 + y1) / 2, (z0 + z1) / 2)) + Matrix.Rotation(math.radians(-90), 3, 'Z') @ corner
    o.matrix_world = Matrix.Translation(screw - rot @ corner) @ rot.to_4x4()


def shade(p):
    x, y, z = p[0] - OX, p[1] - OY, p[2] - h.GZ
    s = 1.0
    for v in (x, LEN - x, y - Y0, Y1 - y, z, HIGH - z):
        s *= .70 + .30 * min(1.0, max(0.0, v) / .45) ** .7
    return max(.42, s)


def build_room(M):
    e = .05
    r = Mesh('MomRoom')
    y0, y1, top = h.MOM[0], h.MOM[1], h.MOM[2]
    X, Y = lambda x: OX + x, lambda y: OY + y
    Z = lambda z: h.GZ + z
    h.holed(r, 'x', X(0), Y(Y0) - e, Y(Y1) + e, Z(0), Z(HIGH) + e, M['rose'], [(y0, y1, -1, top)], shade, .3)
    h.holed(r, 'x', X(LEN), Y(Y0) - e, Y(Y1) + e, Z(0), Z(HIGH) + e, M['rose'], [(Y(VENT[0]), Y(VENT[1]), Z(VENT[2]), Z(VENT[3]))], shade, .3)
    h.holed(r, 'y', Y(Y1), X(0) - e, X(LEN) + e, Z(0), Z(HIGH) + e, M['rose'], [(X(WIN[0]), X(WIN[1]), Z(WIN[2]), Z(WIN[3]))], shade, .3)
    h.holed(r, 'y', Y(Y0), X(0) - e, X(LEN) + e, Z(0), Z(HIGH) + e, M['rose'], [], shade, .3)
    r.grid(R(-h.WALL, Y0 - e), (LEN + h.WALL + e, 0, 0), (0, Y1 - Y0 + 2 * e, 0), M['oak'], .3, (0, 0, 3.1, 2.7), shade)
    r.grid(R(-e, Y0 - e, HIGH), (LEN + 2 * e, 0, 0), (0, Y1 - Y0 + 2 * e, 0), M['plaster'], .3, (0, 0, 4, 3.5), shade)
    r.grid((OX - h.WALL, y0, top), (h.WALL, 0, 0), (0, y1 - y0, 0), M['white'], .4, (0, 0, .12, 1), .7)
    for q, w in ((Y0, h.MOM[0] - OY - .085), (h.MOM[1] - OY + .085, Y1)):
        r.box(R(0, q, 0), R(.016, w, .09), M['white'], .7, 2, shade=.8)
    r.box(R(LEN - .016, Y0, 0), R(LEN, Y1, .09), M['white'], .7, 2, shade=.8)
    r.box(R(0, Y1 - .016, 0), R(LEN, Y1, .09), M['white'], .7, 2, shade=.8)
    for a, b, c, d in ((y0 - .085, y0, 0, top + .085 - h.GZ), (y1, y1 + .085, 0, top + .085 - h.GZ), (y0, y1, top - h.GZ, top + .085 - h.GZ)):               # door frame from the inside
        r.box((OX, a, Z(c)), (OX + .03, b, Z(d)), M['white'], .5, 2, shade=.85)
    # the duct behind the vent, fading to black
    v0, v1, z0, z1 = VENT
    for o, u, v in (((LEN, v0, z0), (0, v1 - v0, 0), (1.6, 0, 0)), ((LEN, v0, z1), (0, v1 - v0, 0), (1.6, 0, 0)), ((LEN, v0, z0), (1.6, 0, 0), (0, 0, z1 - z0)), ((LEN, v1, z0), (1.6, 0, 0), (0, 0, z1 - z0))):
        r.grid(R(*o), u, v, M['duct'], .27, (0, 0, 2, 4), lambda p: max(.0, .55 - (p[0] - OX - LEN) * .9))
    r.grid(R(LEN + 1.6, v0, z0), (0, v1 - v0, 0), (0, 0, z1 - z0), M['void'])
    r.build()
    grille(M, 'MomCover', v1 - v0, z1 - z0)
    hang(78)
    # ---- window with curtains
    w = Mesh('MomWindow')
    a, b, c, d = WIN
    g = Mesh('MomPane')                                                     # the night outside: a picture, so it must not block the moon
    g.grid(R(a, Y1 + .09, c), (b - a, 0, 0), (0, 0, d - c), M['pane'], .5)
    g.build().visible_shadow = False
    for x0, x1, q0, q1 in ((a - .05, a, c - .05, d + .05), (b, b + .05, c - .05, d + .05), (a, b, c - .05, c), (a, b, d, d + .05), ((a + b) / 2 - .02, (a + b) / 2 + .02, c, d), (a, b, 1.55, 1.585)):
        w.box(R(x0, Y1 - .02, q0), R(x1, Y1 + .06, q1), M['white'], .5, 2, shade=.8)
    w.box(R(a - .32, Y1 - .085, d + .10), R(b + .32, Y1 - .065, d + .12), M['black'])
    for x0, x1 in ((a - .28, a + .12), (b - .12, b + .28)):
        w.grid(R(x0, Y1 - .075, .06), (x1 - x0, 0, 0), (0, 0, d + .05), M['curtain'], .05, (0, 0, 1, 3), .85, lambda p: (p.x, p.y + .022 * math.sin((p.x - OX) * 62) - .01, p.z))
    w.build()
    # ---- bed
    f = Mesh('MomBed')
    x0, x1, q0, q1, t = BED
    f.box(R(x1 - .01, q0 - .06, .0), R(LEN - .005, q1 + .06, 1.12), M['hwood'], .3, 2)
    f.box(R(x0, q0, .10), R(x1, q1, .28), M['hwood'], .3, 2)
    f.box(R(x0 + .02, q0 + .01, .28), R(x1, q1 - .01, t), M['sheet'], .2, 2)
    for u in (x0 + .05, x1 - .15):
        for v in (q0 + .05, q1 - .12):
            f.box(R(u, v, 0), R(u + .07, v + .07, .10), M['hwood'])
    f.build()
    p = Mesh('MomPillows')
    for cy, dent in ((-.62, HEAD), (-1.38, None)):
        def puff(k, cy=cy, dent=dent):
            u, v = (k.x - OX - 3.60) / .25, (k.y - OY - cy) / .345
            z = .165 * max(0, 1 - abs(u) ** 3) ** .5 * max(0, 1 - abs(v) ** 3) ** .5
            if dent:
                z -= .062 * math.exp(-((k.x - OX - dent[0]) / .14) ** 2 - ((k.y - OY - dent[1]) / .14) ** 2)
            return k.x, k.y, h.GZ + t + z + .006 * math.sin(k.x * 40 + k.y * 23)
        p.grid(R(3.35, cy - .345, t), (.50, 0, 0), (0, .69, 0), M['sheet'], .05, (0, 0, 1, 1.4), None, puff)
    p.build(smooth=True)
    # ---- the quilt over her body: she sleeps on her back
    XS = (1.86, 1.98, 2.10, 2.45, 2.75, 3.05, 3.18)
    top_, mid = (.0, .17, .13, .155, .20, .225, .200), (-.62, -.62, -.62, -.58, -.60, -.60, -.60)

    def cover(k):
        x, y = k.x - OX, k.y - OY
        z = t + .030 + .010 * math.sin(x * 19 + y * 7) + .008 * math.sin(y * 21 - x * 5)
        d = abs(y - np.interp(x, XS, mid)) / .285
        z += float(np.interp(x, XS, top_)) * max(0, 1 - d * d) ** .8
        out = max(q0 - .03 - y, y - q1 - .03, 0)                            # over the edge it hangs down
        return (k.x, OY + (max(q0 - .035, min(q1 + .035, y)) if out else y), h.GZ + z - out * 1.25)

    def folded(k):                                                          # the sheet lies on the quilt, and hangs in front of it
        x, y, z = cover(k)
        return x, y + (-.016 if k.y - OY < q0 - .03 else (.016 if k.y - OY > q1 + .03 else 0)), z + .016
    q = Mesh('MomQuilt')
    q.grid(R(1.86, q0 - .24, t), (1.30, 0, 0), (0, q1 - q0 + .48, 0), M['quilt'], .055, (0, 0, 1.4, 2.0), None, cover)
    q.grid(R(3.03, q0 - .16, t), (.14, 0, 0), (0, q1 - q0 + .32, 0), M['sheet'], .05, (0, 0, .3, 4), .95, folded)      # the sheet folded over its edge
    q.grid(R(3.17, q0 - .02, t), (0, q1 - q0 + .04, 0), (-.03, 0, 1), M['sheet'], .055, (0, 0, 4, .3), .55, lambda k: (k.x, k.y, h.GZ + t + (cover(Vector((OX + 3.17, k.y, 0)))[2] + .016 - h.GZ - t) * (k.z - h.GZ - t)))
    q.grid(R(1.86, q0 - .03, t + .03), (0, q1 - q0 + .06, 0), (0, 0, -.30), M['quilt'], .1, (0, 0, 1.5, .3), .75)
    q.build(smooth=True)
    # ---- nightstands: the clock, a glass of water, her sleeping pills, a lamp that is off
    n = Mesh('Nightstands')
    for c in (.03, -2.03):
        n.box(R(3.46, c - .21, .06), R(3.94, c + .21, .50), M['hwood'], .3, 2)
        n.box(R(3.452, c - .18, .27), R(3.46, c + .18, .46), M['drawers'], 9)
    n.box(R(3.60, .10, .50), R(3.655, .155, .60), M['glass'])
    n.box(R(3.56, -.02, .50), R(3.60, .02, .565), M['pills'])
    n.box(R(3.557, -.023, .565), R(3.603, .023, .585), M['white'])
    n.box(R(3.72, -2.06, .50), R(3.76, -2.02, .72), M['black'])
    n.box(R(3.64, -2.14, .72), R(3.84, -1.94, .92), M['white'], .1, 2)
    n.build()
    k = Mesh('MomClock')
    k.box((-.10, 0, .003), (.10, .08, .093), M['black'], 9, front=M['clock'])
    room.place(k.build(), Vector(R(3.66, -.08, .50)), -90 + 22)
    # ---- wardrobe, painting, rug, slippers
    g = Mesh('MomWardrobe')
    g.box(R(.75, Y0, .0), R(2.35, Y0 + .58, 2.12), M['white'], .4, 2, shade=.85)
    for i in range(3):
        a = .77 + i * .525
        g.grid(R(a + .505, Y0 + .585, .06), (-.495, 0, 0), (0, 0, 2.02), M['hwood'], .4, (0, 0, .8, 2.6))
        g.box(R(a + .06, Y0 + .585, 1.0), R(a + .075, Y0 + .61, 1.22), M['steel'])
    h.picture(g, M, 'y', OY + Y0, 1, OX + 3.05, h.GZ + 1.55, .62, .78, 'flowers')
    g.build()
    u = Mesh('MomRug')
    u.grid(R(1.75, -.18, .007), (1.55, 0, 0), (0, .84, 0), M['mrug'], .3, (0, 0, 4, 2.2))
    for y in (.02, .15):
        u.box(R(2.92, y, .008), R(3.16, y + .09, .045), M['pyjama'], .1, 3)
    u.build()


def sleeping(M, face='sleep'):
    """Mom in bed: on her back, her face turned to you, one arm on the quilt."""
    P = lambda *q: Vector(R(*q))
    o = mother.head(M, face, 'MomAsleep', .105).build()
    lie = Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0)))                        # crown to the headboard, face to the window
    o.matrix_world = Matrix.Translation(P(*HEAD)) @ (Matrix.Rotation(math.radians(34), 3, 'X') @ Matrix.Rotation(math.radians(7), 3, 'Y') @ lie).to_4x4()
    a = Mesh('MomBody')
    ring = lambda x, w, d, z: [tuple(P(x, HEAD[1] - .04 + w * math.cos(q), z + d * math.sin(q))) for q in (2 * math.pi * i / 12 for i in range(12))]
    mother.loft(a, [ring(2.80, .165, .10, .635), ring(3.05, .180, .115, .645), ring(3.24, .195, .095, .645), ring(3.315, .150, .070, .650), ring(3.355, .060, .050, .665)], M['pyjama'], lambda p, i, j: (i / 4, j * .5))
    mother.tube(a, [P(3.32, -.60, .665), P(3.42, -.57, .705)], (.050, .046), M['skin'], shade=lambda p: .72)
    mother.tube(a, [P(3.24, -.44, .655), P(3.02, -.31, .690), P(2.86, -.40, .795)], (.056, .048, .036), M['pyjama'])
    mother.tube(a, [P(2.87, -.395, .795), P(2.83, -.43, .803), P(2.79, -.48, .803), P(2.755, -.53, .800)], (.024, .034, .031, .012), M['skin'])
    a.build()
    f = Mesh('MomHair')                                                     # her hair, spread over the pillow
    for i in range(7):
        w = math.radians(-64 + 21 * i)
        d = Vector((math.cos(w), -math.sin(w) * .8 - .25, 0)).normalized()
        n = Vector((-d.y, d.x, 0)) * .045
        q = P(HEAD[0] + .02, HEAD[1] - .05, .655) + d * .06
        f.grid(q - n, n * 2, d * (.15 + .02 * (i % 3)), M['hair'], .05, (i * .3, 0, i * .3 + .3, 1), .8,
               lambda p: (p.x, p.y, h.GZ + .690 - 1.15 * max(0, math.hypot(p.x - OX - HEAD[0], p.y - OY - HEAD[1]) - .06) ** 1.3))
    f.build()
    return o


def standing(M, at, face='talk', turn=0.0, body=35.0, tilt=0.0):
    """Mom on her feet. at = middle of her head in the house, turn = where her face points (0 = away from the front door), body = how far her shoulders are turned off it."""
    o, b = mother.head(M, face, 'MomStanding').build(), mother.bust(M, Mesh('MomStandingBody')).build()
    stand(o, b, at, turn, turn + body, tilt)
    return o, b


def stand(o, b, at, turn, body, tilt=0.0, nod=0.0, breath=0.0):
    """turn, body = directions of her face and her shoulders; nod = chin down; breath = 0..1, lungs full."""
    z = lambda a: Matrix.Rotation(math.radians(a - 90), 3, 'Z')
    lift = Vector((0, 0, .012 * breath))
    o.matrix_world = Matrix.Translation(Vector(at) + lift) @ (z(turn) @ Matrix.Rotation(math.radians(tilt), 3, 'Y') @ Matrix.Rotation(math.radians(-nod), 3, 'X')).to_4x4()
    b.matrix_world = Matrix.Translation(Vector(at) + lift * .7) @ (z(body) @ Matrix.Diagonal((1 + .02 * breath, 1 + .05 * breath, 1))).to_4x4()


def build_porch(M):
    X, Y = lambda x: OX + x, lambda y: OY + y
    y0, y1 = h.FRONT[0], h.FRONT[1]
    sh = lambda p: .55 + .45 * min(1.0, max(0.0, min(p[2], PZ - p[2])) / .5) ** .7
    p = Mesh('Porch')
    h.holed(p, 'x', X(0), Y(-8), Y(5), -.05, PZ + .02, M['plaster'], [(y0, y1, -1, h.FRONT[2])], sh, .45)
    p.grid((X(0), Y(-8), .0), (PORCH + .6, 0, 0), (0, 13, 0), M['concrete'], .5, (0, 0, 4, 10))
    p.grid((X(PORCH + .6), Y(-14), -.03), (16, 0, 0), (0, 26, 0), M['grass'], 1.2, (0, 0, 9, 15))
    gx0, gx1, gy0, gy1 = GRILLE
    ys = h.cuts([Y(-8), Y(gy0), Y(gy1), Y(5)], .24)
    for a, b in zip(ys, ys[1:]):                                            # ceiling of narrow wooden boards, with a hole for the vent
        for q0, q1 in ((0, gx0), (gx0, gx1), (gx1, PORCH)):
            if q0 == gx0 and a > Y(gy0) - .01 and b < Y(gy1) + .01:
                continue
            p.grid((X(q0), a, PZ), (q1 - q0, 0, 0), (0, b - a, 0), M['soffit'], .24, (q0 * .5, a * .9, q1 * .5, b * .9), .75)
    p.grid((X(PORCH), Y(-8), PZ), (0, 13, 0), (0, 0, 3.1), M['plaster'], .6, (0, 0, 13, 3), .8)                             # front of the upper floor
    for y in (-6.4, 2.6):
        p.box((X(PORCH - .22), Y(y) - .09, 0), (X(PORCH - .04), Y(y) + .09, PZ), M['black'], .5)
    for o, u, v in (((gx0, gy0), (gx1 - gx0, 0, 0), (0, 0, .5)), ((gx0, gy1), (gx1 - gx0, 0, 0), (0, 0, .5)), ((gx0, gy0), (0, gy1 - gy0, 0), (0, 0, .5)), ((gx1, gy0), (0, gy1 - gy0, 0), (0, 0, .5))):
        p.grid((X(o[0]), Y(o[1]), PZ), u, v, M['duct'], .25, (0, 0, 2, 2), lambda q: max(0, .5 - (q[2] - PZ) * 1.4))
    p.grid((X(gx0), Y(gy0), PZ + .5), (gx1 - gx0, 0, 0), (0, gy1 - gy0, 0), M['void'])
    p.build()
    g = grille(M, 'PorchVent', gy1 - gy0, gx1 - gx0, tilt=-.4)                        # lies wide in the picture when you look back at the door, like the one in part 1
    g.location, g.rotation_euler = (X((gx0 + gx1) / 2), Y((gy0 + gy1) / 2), PZ - .012), Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_euler()
    d = Mesh('PorchDoor')
    h.door(d, M, 'x', X(0), y0, y1, 0, h.FRONT[2], 1, frame='black', leaf=False)
    for a, b in (((h.LX1, y0, 0), (OX, y0 + .03, h.FRONT[2])), ((h.LX1, y1 - .03, 0), (OX, y1, h.FRONT[2])), ((h.LX1, y0, h.FRONT[2] - .03), (OX, y1, h.FRONT[2])), ((h.LX1 - .01, y0, -.02), (OX + .01, y1, .012))):
        d.box(a, b, M['black'], .5)                                         # the thickness of the wall, and the threshold
    d.box((X(.35), y0 + .04, .002), (X(.95), y1 - .04, .016), M['mrug'], .4, 3)
    d.box((X(0), y1 + .30, 1.88), (X(.09), y1 + .42, 2.10), M['black'])
    d.box((X(.09), y1 + .315, 1.90), (X(.10), y1 + .405, 2.08), M['lamp'])
    d.build()
    f = Mesh('Garden')
    for i in range(5):
        f.grid((X(19), Y(-14 + i * 5.2), -.2), (0, 5.2, 0), (0, 0, 9), M['far'], 2)
    f.build()


def front_leaf(M):
    """The front door itself: hinged on the side of the stairs, opens into the house."""
    o, w, t = Mesh('FrontLeaf'), h.FRONT[1] - h.FRONT[0] - .01, h.FRONT[2]
    o.box((0, -w, .014), (.034, 0, t - .006), M['black'], .5)
    o.grid((-.002, 0, .014), (0, -w, 0), (0, 0, t - .02), M['slate'], .2)
    o.grid((.036, -w, .014), (0, w, 0), (0, 0, t - .02), M['slate'], .2)
    o.box((-.012, -w / 2 - .10, .55), (-.001, -w / 2 + .10, 1.90), M['pane'])
    o.box((.035, -w / 2 - .10, .55), (.046, -w / 2 + .10, 1.90), M['strip'])
    for x, d in ((-.002, -1), (.036, 1)):
        for a, b, y0, y1, z in ((0, .05, -.012, .012, .012), (.04, .06, -.012, .10, .010)):
            q, r = sorted((x + d * a, x + d * b))
            o.box((q, -w + .09 + y0, 1.0 - z), (r, -w + .09 + y1, 1.0 + z), M['steel'])
    o.build().location = (h.LX1 - .028, h.FRONT[1] - .005, 0)


def front_door(deg):
    """0 = closed."""
    bpy.data.objects['FrontLeaf'].rotation_euler = (0, 0, -math.radians(deg))


def link(light, objects, name):
    """This light only touches these objects (lights without shadows would shine through walls)."""
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if not c.objects:
        for o in objects:
            c.objects.link(o)
        for q in c.collection_objects:
            q.light_linking.link_state = 'INCLUDE'
    light.light_linking.receiver_collection = c


MOON = (.52, .68, 1.0)


def lights(house):
    """house = objects of part 3's house. Her room is lit by the moon through the window and by the gallery light through the door."""
    h.lights()
    for n in ['BarUp'] + ['Bounce%d' % i for i in range(len(h.PANELS))]:
        link(bpy.data.objects[n], house, 'OnlyHouse')
    wc = Vector(R((WIN[0] + WIN[1]) / 2, Y1, (WIN[2] + WIN[3]) / 2))
    hit = Vector(R(3.35, -.75, .65))                                        # falls across her and the headboard
    s = bpy.data.lights.new('Moon', 'SPOT')
    s.energy, s.color, s.spot_size, s.spot_blend, s.shadow_soft_size = 900, MOON, math.radians(36), .2, .02
    o = bpy.data.objects.new('Moon', s)
    o.location = wc + (wc - hit) * 1.7
    o.rotation_euler = (hit - o.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)
    inside = [o for o in bpy.data.objects if o.name.startswith('Mom') and o.name not in ('MomDoor', 'MomLight') or o.name == 'Nightstands' or o.name == 'MomDoor']
    a = h.area('MomSky', R(2.3, .62, 1.55), R(2.6, -1.4, 1.1), 10, 1.1, 1.0, (.44, .58, 1.0))
    b = h.area('MomFill', R(.5, -.9, 2.2), R(3.6, -1.1, 1.0), 9, 1.6, None, (.50, .58, .92))
    link(a, inside, 'OnlyMom')
    link(b, inside, 'OnlyMom')
    c = (h.FRONT[0] + h.FRONT[1]) / 2
    outside = [o for o in bpy.data.objects if o.name.startswith(('Porch', 'Garden'))]
    h.area('PorchLamp', (OX + .14, h.FRONT[1] + .36, 1.99), (OX + 1.7, c, 1.0), 26, .14, .20, (1.0, .86, .66))
    link(h.area('Street', (OX + 9, c + 5, 5.0), (OX + 1, c, 1.0), 260, 1.4, None, MOON), outside, 'OnlyPorch')


def build_scene(face='sleep'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    h.MOMROOM = True
    M = materials()
    h.build_hall(M)
    h.build_living(M)
    front_leaf(M)
    house = [o for o in bpy.data.objects if o.type == 'MESH']
    build_room(M)
    sleeping(M, face)
    build_porch(M)
    lights(house)
    cam = h.camera()
    ps1.add_snap(ps1.snap_group(cam, h.VFOV))
    return cam, M

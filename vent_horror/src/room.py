"""The bedroom. Metres. The camera lies on the pillow and never leaves the bed."""
import math
import bpy
import numpy as np
from mathutils import Vector, Euler
import ps1
import textures as T

# Layout follows the user's floor plan. X = plan right, Y = plan up, so (0, 0) is the bed corner.
PLAN = 5.30 / 690                           # metres per pixel of the drawing (room = 690 x 337 px)
L, W, H = 690 * PLAN, 337 * PLAN, 2.50      # 5.30 x 2.59 x 2.50 m


def plan(px, py):
    return (px - 61) * PLAN, (683 - py) * PLAN


DOOR_X = plan(639.5, 0)[0]                  # door centre on the long far wall (y = W)
DOOR = (DOOR_X - .43, DOOR_X + .43, 2.00)   # x0, x1, top
VENT = (DOOR_X - .28, DOOR_X + .28, 2.105, 2.405)   # x0, x1, z0, z1
BED_AT = Vector((.10, .53, 0))              # middle of the headboard, bed runs towards +x
BED = (-0.45, 0.45, 1.95, 0.41)             # local: half widths, length, mattress top
CAM = Vector((.42, .53, 1.03))              # on the pillow
VFOV = math.radians(60)
DOORWAY = False                             # part 3: a real doorway, the door leaf is its own object 'DoorLeaf' on hinges
LOOK = (20.0, 3.5)                         # resting gaze: degrees left of the bed axis, degrees up
WIN = (2.30, 3.15, .85, 2.05)              # x0, x1, z0, z1 in the wall y = 0


def corner_shade(p):
    """PS1-style baked vertex darkening towards the room corners."""
    d = [p[0], L - p[0], p[1], W - p[1], p[2], H - p[2]]
    s = 1.0
    for v in d:
        s *= .66 + .34 * min(1.0, max(0.0, v) / .40) ** .7
    return max(.42, s)


class Mesh:
    def __init__(self, name):
        self.name, self.v, self.f, self.uv, self.mi, self.mats, self.sh = name, [], [], [], [], [], []

    def _mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def grid(self, o, u, v, mat, cell=.3, uv=(0, 0, 1, 1), shade=None, fn=None):
        """Quad patch from corner o along vectors u, v. uv = rect (u0,v0,u1,v1)."""
        o, u, v = Vector(o), Vector(u), Vector(v)
        nu, nv = max(1, round(u.length / cell)), max(1, round(v.length / cell))
        b, mi = len(self.v), self._mat(mat)
        for j in range(nv + 1):
            for i in range(nu + 1):
                p = o + u * (i / nu) + v * (j / nv)
                if fn:
                    p = Vector(fn(p))
                self.v.append(p)
                self.sh.append(shade(p) if callable(shade) else (1.0 if shade is None else shade))
        for j in range(nv):
            for i in range(nu):
                a = b + j * (nu + 1) + i
                self.f.append((a, a + 1, a + nu + 2, a + nu + 1))
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                self.uv += [(uv[0] + (uv[2] - uv[0]) * s / nu, uv[1] + (uv[3] - uv[1]) * t / nv) for s, t in q]
                self.mi.append(mi)
        return self

    def box(self, lo, hi, mat, cell=9, tex=None, front=None, xf=None, shade=None):
        """Axis box; tex = texels tiling in 1/m (None = stretch); front = material of the -y face."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        faces = [((x0, y0, z0), (sx, 0, 0), (0, 0, sz), front or mat, front is not None),
                 ((x1, y1, z0), (-sx, 0, 0), (0, 0, sz), mat, 0),
                 ((x1, y0, z0), (0, sy, 0), (0, 0, sz), mat, 0),
                 ((x0, y1, z0), (0, -sy, 0), (0, 0, sz), mat, 0),
                 ((x0, y0, z1), (sx, 0, 0), (0, sy, 0), mat, 0),
                 ((x0, y1, z0), (sx, 0, 0), (0, -sy, 0), mat, 0)]
        for o, u, v, m, full in faces:
            r = (0, 0, 1, 1) if (tex is None or full) else (0, 0, Vector(u).length * tex, Vector(v).length * tex)
            self.grid(o, u, v, m, cell, r, shade, xf)
        return self

    def drop(self, hidden):
        """Take out faces nobody can see: hidden(corner points) -> True."""
        keep = [i for i, f in enumerate(self.f) if not hidden([self.v[k] for k in f])]
        self.uv = [q for i in keep for q in self.uv[4 * i:4 * i + 4]]
        self.f, self.mi = [self.f[i] for i in keep], [self.mi[i] for i in keep]

    def build(self, smooth=False):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', np.array(self.uv, np.float32).ravel())
        c = me.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT')
        s = np.array(self.sh, np.float32)
        c.data.foreach_set('color', np.stack([s, s, s, np.ones_like(s)], 1).ravel())
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        me.polygons.foreach_set('use_smooth', [smooth] * len(self.f))
        me.update()
        o = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def build_room():
    M = {}
    for n, f in dict(wall=T.wallpaper, ceil=T.ceiling, ceil2=T.ceiling_plain, floor=T.planks, door=T.door, metal=T.metal, duct=T.duct,
                     plaid=T.plaid, sheet=T.sheet, drawers=T.drawers, wood=T.wood, tv=T.tv, poster=T.poster).items():
        M[n] = ps1.material(n, ps1.image(n, f()))
    M['trim'] = ps1.material('trim', ps1.image('trim', T.cloth((.50, .47, .41), 30)))
    M['shirt'] = ps1.material('shirt', ps1.image('shirt', T.cloth((.46, .44, .43), 31)))
    M['jeans'] = ps1.material('jeans', ps1.image('jeans', T.cloth((.17, .21, .30), 32)))
    M['rug'] = ps1.material('rug', ps1.image('rug', T.cloth((.36, .19, .17), 33)))
    M['brass'] = ps1.material('brass', color=(.45, .35, .15))
    M['dark'] = ps1.material('dark', color=(.012, .012, .014))
    M['plastic'] = ps1.material('plastic', color=(.10, .095, .09))
    M['led'] = ps1.material('led', color=(1, .05, .02), emit=1.4)
    M['clock'] = ps1.material('clock', ps1.image('clock', T.clock()), emit=1.6)
    M['gap'] = ps1.material('gap', color=(1.0, .62, .28), emit=.55)
    cs = corner_shade

    # ---- shell. The door wall is built around the vent hole, so the duct behind it is real.
    r = Mesh('Room')
    vx0, vx1, vz0, vz1 = VENT
    e = .06                                         # planes overlap past the corners to hide snap cracks

    def cuts(marks, cell):
        out = [marks[0]]
        for a, c in zip(marks, marks[1:]):
            n = max(1, round((c - a) / cell))
            out += [a + (c - a) * (i + 1) / n for i in range(n)]
        return out

    def wall(at, us, vs, mat, hole):
        """One continuous grid with a hole: no T-junctions, so no cracks when vertices snap."""
        for a, a2 in zip(us, us[1:]):
            for z, z2 in zip(vs, vs[1:]):
                if not any(a > q[0] - .01 and a2 < q[1] + .01 and z > q[2] - .01 and z2 < q[3] + .01 for q in ([hole] if np.ndim(hole) == 1 else hole)):
                    r.grid((a, at, z), (a2 - a, 0, 0), (0, 0, z2 - z), mat, 9, (a, z, a2, z2), cs)
    if DOORWAY:
        wall(W, cuts([-e, DOOR[0], vx0, vx1, DOOR[1], L + e], .27), cuts([-e, DOOR[2], vz0, vz1, H + e], .27), M['wall'], [VENT, (DOOR[0], DOOR[1], -e, DOOR[2])])
    else:
        wall(W, cuts([-e, vx0, vx1, L + e], .27), cuts([-e, vz0, vz1, H + e], .27), M['wall'], VENT)
    # window in the wall beside the bed (never in shot; the moon comes through it)
    wall(0, cuts([-e, WIN[0], WIN[1], L + e], .3), cuts([-e, WIN[2], WIN[3], H + e], .3), M['wall'], WIN)
    for x in (0, L):
        r.grid((x, -e, -e), (0, W + 2 * e, 0), (0, 0, H + 2 * e), M['wall'], .27, (0, 0, W, H), cs)
    r.grid((-e, -e, 0), (L + 2 * e, 0, 0), (0, W + 2 * e, 0), M['floor'], .27, (0, 0, L / 2, W / 2), cs)
    # ceiling texture is authored with its top row at the vent, stain in the middle
    r.grid((DOOR_X - 1.5, W + e, H), (L + e - DOOR_X + 1.5, 0, 0), (0, -W - 2 * e, 0), M['ceil'], .27,
           (0, 1, (L + e - DOOR_X + 1.5) / 2.75, .35), cs)
    r.grid((DOOR_X - 1.5, W + e, H), (-(DOOR_X - 1.5) - e, 0, 0), (0, -W - 2 * e, 0), M['ceil2'], .27,
           (0, 0, 2, 1), cs)
    bb = M['trim']
    r.box((0, W - .02, 0), (DOOR[0] - .08, W, .10), bb, .5, 2, shade=.8)
    r.box((DOOR[1] + .08, W - .02, 0), (L, W, .10), bb, .5, 2, shade=.8)
    r.box((L - .02, 0, 0), (L, W, .10), bb, .5, 2, shade=.8)
    r.box((0, 0, 0), (L, .02, .10), bb, .5, 2, shade=.8)
    # duct behind the vent, fading to black
    dl = .10 if DOORWAY else 1.6                                            # the hallway is behind that wall in part 3
    for o, u, v in (((vx0, W, vz0), (vx1 - vx0, 0, 0), (0, dl, 0)), ((vx0, W, vz1), (vx1 - vx0, 0, 0), (0, dl, 0)),
                    ((vx0, W, vz0), (0, dl, 0), (0, 0, vz1 - vz0)), ((vx1, W, vz0), (0, dl, 0), (0, 0, vz1 - vz0))):
        r.grid(o, u, v, M['duct'], .27, (0, 0, 2, 4), lambda p: max(.0, .55 - (p.y - W) * .9))
    r.grid((vx0, W + dl, vz0), (vx1 - vx0, 0, 0), (0, 0, vz1 - vz0), M['dark'])
    r.build()

    # window blinds: the slats cut the moonlight into stripes
    b = Mesh('Blinds')
    for i in range(17):
        z = WIN[2] + .02 + i * .072
        b.grid((WIN[0], -.05, z), (WIN[1] - WIN[0], 0, 0), (0, .028, .034), M['dark'], 9)
    wc = (WIN[0] + WIN[1]) / 2
    b.box((wc - .007, -.06, WIN[2]), (wc + .007, -.02, WIN[3]), M['dark'])
    b.build()

    # ---- door
    d = Mesh('Door')
    x0, x1, top = DOOR
    if DOORWAY:
        q = Mesh('DoorLeaf')                                                # hinged on the left, opens into the room
        q.box((0, -.015, .035), (x1 - x0 - .01, .015, top - .005), M['wood'], .3, 2, front=M['door'])
        q.grid((x1 - x0 - .01, .017, .035), (x0 - x1 + .01, 0, 0), (0, 0, top - .04), M['door'], .3)
        for y_ in (-.055, .055):
            q.box((x1 - x0 - .10, y_ - .028, .94), (x1 - x0 - .044, y_ + .028, 1.0), M['brass'])
        q.build().location = (x0 + .005, W - .02, 0)
        d.box((x0, W - .04, -.004), (x1, W + .13, .010), M['trim'], .3, 2)   # threshold
    else:
        d.box((x0, W - .035, .025), (x1, W - .005, top), M['wood'], .3, 2, front=M['door'])
    for a, c, z0, z1 in ((x0 - .08, x0, 0, top + .08), (x1, x1 + .08, 0, top + .08), (x0, x1, top, top + .08)):
        d.box((a, W - .05, z0), (c, W, z1), M['trim'], .4, 2)
    if not DOORWAY:
        d.grid((x0, W - .012, .0), (x1 - x0, 0, 0), (0, 0, .024), M['gap'], .2)
        k = Vector((x1 - .07, W - .075, .97))
        d.box(k - Vector((.028, .025, .028)), k + Vector((.028, .025, .028)), M['brass'])
        d.box(k - Vector((.012, -.02, .012)), k + Vector((.012, .045, .012)), M['brass'])
    d.build()

    # ---- vent cover: separate object, origin at its centre, so it can shake and break off later
    vc = Vector(((vx0 + vx1) / 2, W - .012, (vz0 + vz1) / 2))
    hw, hh, fr = (vx1 - vx0) / 2 + .035, (vz1 - vz0) / 2 + .035, .05
    v = Mesh('VentCover')
    for a, c in (((-hw, -hh), (hw, -hh + fr)), ((-hw, hh - fr), (hw, hh)),
                 ((-hw, -hh + fr), (-hw + fr, hh - fr)), ((hw - fr, -hh + fr), (hw, hh - fr))):
        v.box((a[0], -.012, a[1]), (c[0], .012, c[1]), M['metal'], .3, 3)
    ns = 6
    for i in range(ns):
        z = -hh + fr + (i + .5) * (2 * (hh - fr) / ns)
        v.grid((-hw + fr, -.008, z - .016), (2 * (hw - fr), 0, 0), (0, .018, .024), M['metal'], .16, (0, 0, 3, .3), 1.0)
    for sx in (-1, 1):
        v.box((sx * (hw - .025) - .008, -.017, -.008), (sx * (hw - .025) + .008, -.010, .008), M['dark'])
    vo = v.build()
    vo.location = vc

    # ---- bed: frame, mattress, blanket with my legs under it
    b = Mesh('Bed')
    bx0, bx1, by, bz = BED
    b.box((bx0, .02, .06), (bx1, by - .02, .20), M['wood'], .4, 2)
    b.box((bx0, .02, .20), (bx1, by, bz), M['sheet'], .22, 2)
    place(b.build(), BED_AT, -90)

    legs = ((-.13, 1.55), (.16, 1.48))                 # x, toe y

    def drape(p):
        x, y = p.x, p.y
        z = bz + .028
        for lx, toe in legs:
            foot = math.exp(-((y - toe) / .13) ** 2)
            rad = .115 + .02 * foot
            q_ = min(1.0, abs(x - lx - .02 * math.sin(y * 3)) / (rad * 1.45))
            prof = (1 - q_ * q_) ** 1.5                                     # round, not peaked
            along = (.075 + .035 * math.exp(-((y - .95) / .22) ** 2)) + .062 * foot
            along /= 1 + math.exp((y - toe - .11) / .028)
            z += along * prof
        z += .012 * math.sin(x * 23 + y * 9) + .010 * math.sin(y * 17 - x * 7)
        if x < bx0 + .01 or x > bx1 - .01:                                  # hanging sides
            return (p.x, y, p.z)
        return (x, y, z)
    q = Mesh('Blanket')
    ye = 1.74

    def edge(x):
        return ye + .035 * math.sin(x * 8 + 1)
    q.grid((bx0, .55, bz), (bx1 - bx0, 0, 0), (0, ye - .55, 0), M['plaid'], .058, (0, 0, 2.2, 2.5), None,
           lambda p: drape(Vector((p.x, .55 + (p.y - .55) * (edge(p.x) - .55) / (ye - .55), bz + .02))))
    q.grid((bx1, .55, .16), (0, edge(bx1) - .55, 0), (0, 0, bz + .02 - .16), M['plaid'], .14, (0, 0, 2.5, .55), .8,
           lambda p: (p.x + .035 * (1 + math.sin(p.y * 14)) * (bz - p.z) * 3, p.y, p.z))
    q.grid((bx0, .55, .16), (0, edge(bx0) - .55, 0), (0, 0, bz + .02 - .16), M['plaid'], .14, (0, 0, 2.5, .55), .8)
    place(q.build(smooth=True), BED_AT, -90)

    # ---- the block on the far wall of the plan: dresser with the old TV and the clock, facing the bed
    x0, y1 = plan(641, 450)
    x1, y0 = plan(740, 667)
    dw, dd, dh = y1 - y0, (x1 - x0) * .80, .80
    at = Vector((L - .04 - dd, (y0 + y1) / 2, 0))
    f = Mesh('Dresser')
    for i in (0, 1):
        a = -dw / 2 + i * dw / 2
        f.box((a, 0, .04), (a + dw / 2, dd, dh - .035), M['wood'], .4, 2, front=M['drawers'])
    f.box((-dw / 2 - .02, -.02, dh - .035), (dw / 2 + .02, dd, dh), M['wood'], .4, 2)
    place(f.build(), at, -90)
    tv = Mesh('TV')
    tv.box((-.24, 0, .01), (.24, .24, .385), M['plastic'], 9, None, front=M['tv'])
    tv.box((-.17, .24, .05), (.17, .38, .30), M['plastic'], 9)
    tv.box((.165, -.006, .035), (.183, 0, .053), M['led'])
    for s in (-1, 1):                                                       # rabbit ears
        tv.grid((0, .15, .385), (.010, 0, 0), (s * .15, 0, .27), M['metal'], 9)
    place(tv.build(), at + Vector((.10, .12, dh)), -90 - 9)
    c = Mesh('Clock')
    c.box((-.10, 0, .003), (.10, .08, .093), M['dark'], 9, front=M['clock'])
    place(c.build(), at + Vector((.03, .56, dh)), -90 + 4)

    # ---- table beside the bed
    x0, y1 = plan(96, 373)
    x1, y0 = plan(218, 548)
    tb = Mesh('Table')
    tb.box((x0, y0, .70), (x1, y1, .74), M['wood'], .25, 2)
    for x in (x0 + .03, x1 - .08):
        for y in (y0 + .03, y1 - .08):
            tb.box((x, y, 0), (x + .05, y + .05, .70), M['wood'], .4, 2)
    tb.box((x0 + .05, y0 + .045, .60), (x1 - .05, y0 + .06, .70), M['wood'], .4, 2)
    tb.build()

    # ---- chair with clothes on it, pulled up to the table
    ch = Mesh('Chair')
    cx0, cx1, cy0, cy1 = -.20, .20, -.21, .21
    for x in (cx0, cx1 - .035):
        ch.box((x, cy0, 0), (x + .035, cy0 + .035, .44), M['wood'])
        ch.box((x, cy1 - .035, 0), (x + .035, cy1, .92), M['wood'], .4)
    ch.box((cx0, cy0, .44), (cx1, cy1, .475), M['wood'], .4, 2)
    for z in (.62, .82):
        ch.box((cx0, cy1 - .03, z), (cx1, cy1 - .01, z + .08), M['wood'], .4, 2)
    cl = Mesh('Clothes')

    def lump(p):
        k_ = math.sin(p.x * 21 + p.z * 13) * .022 + math.sin(p.y * 27) * .016
        return (p.x + k_, p.y - abs(k_), p.z + k_ * .8)
    cl.box((cx0 - .02, cy1 - .06, .54), (cx1 + .02, cy1 + .02, .955), M['shirt'], .11, 3, xf=lump)
    cl.box((cx0 + .02, cy0 - .02, .47), (cx1 - .05, cy1 - .07, .57), M['jeans'], .11, 3, xf=lump)
    for o in (ch.build(), cl.build(smooth=True)):
        place(o, Vector((x1 + .20, y1 - .32, 0)), -90)

    p = Mesh('Poster')
    p.grid((-.24, -.006, 0), (.48, .0, .012), (-.012, 0, .71), M['poster'], .17)
    place(p.build(), Vector((L, at.y + .42, 1.36)), -90)
    g = Mesh('Rug')
    g.grid((2.75, .85, .008), (1.15, 0, 0), (0, .95, 0), M['rug'], .25, (0, 0, 3, 3))
    g.build()
    return M


def place(o, loc, deg):
    o.location = loc
    o.rotation_euler = (0, 0, math.radians(deg))
    return o


def lights():
    def light(name, kind, loc, target, energy, color, **kw):
        l = bpy.data.lights.new(name, kind)
        l.energy, l.color = energy, color
        for k, v in kw.items():
            setattr(l, k, v)
        o = bpy.data.objects.new(name, l)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.collection.objects.link(o)
        return o
    # moon through the blinds, landing on the door and the wall beside it
    wc = Vector(((WIN[0] + WIN[1]) / 2, 0, (WIN[2] + WIN[3]) / 2))
    hit = Vector((DOOR_X - .28, W, 1.02))
    light('Moon', 'SPOT', wc + (wc - hit) * 1.25, hit, 2100, (.55, .72, 1.0),
          spot_size=math.radians(34), spot_blend=.2, shadow_soft_size=.012)
    # weak sky glow from the window side, so shapes read on a phone
    light('Sky', 'AREA', (2.2, .25, 1.75), (4.6, 1.7, 1.2), 27, (.44, .58, 1.0), size=1.0)
    light('Fill', 'AREA', (.8, 1.0, 2.2), (4.4, 1.5, 1.2), 10, (.46, .56, .95), size=1.6)
    # hall light leaking under the door
    light('Hall', 'AREA', (DOOR_X, W - .06, .03), (DOOR_X, W - 1.2, 0), 1.1, (1.0, .58, .25),
          shape='RECTANGLE', size=.78, size_y=.03)
    w = bpy.data.worlds.new('Night')
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (.10, .15, .30, 1)
    bg.inputs[1].default_value = .27
    bpy.context.scene.world = w


def camera():
    c = bpy.data.cameras.new('BedCam')
    c.sensor_fit, c.angle = 'VERTICAL', VFOV
    c.clip_start = .03
    o = bpy.data.objects.new('BedCam', c)
    o.location = CAM
    o.rotation_euler = Euler((math.radians(90 + LOOK[1]), math.radians(.8), math.radians(-90 + LOOK[0])))
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_room()
    lights()
    cam = camera()
    ps1.add_snap(ps1.snap_group(cam, VFOV))
    return cam

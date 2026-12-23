"""The bedroom. Metres. Bed head at y=0, door wall at y=D, camera lies on the pillow."""
import math
import bpy
import numpy as np
from mathutils import Vector, Euler
import ps1
import textures as T

W2, D, H = 1.42, 4.30, 2.50                 # half width, depth, height
DOOR = (-0.40, 0.40, 2.00)                  # x0, x1, top
VENT = (-0.27, 0.27, 2.10, 2.37)            # x0, x1, z0, z1
BED = (-0.86, 0.24, 2.02, 0.41)             # x0, x1, foot y, mattress top
CAM = Vector((-0.31, 0.30, 1.03))
VFOV = math.radians(70)


def corner_shade(p):
    """PS1-style baked vertex darkening towards the room corners."""
    d = [p[0] + W2, W2 - p[0], D - p[1], p[2], H - p[2]]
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
    for n, f in dict(wall=T.wallpaper, ceil=T.ceiling, floor=T.planks, door=T.door, metal=T.metal, duct=T.duct,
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
    t = 1.0                                         # wallpaper tile = 1 m (64 texels/m)
    vx0, vx1, vz0, vz1 = VENT

    def cuts(marks, cell):
        out = [marks[0]]
        for a, c in zip(marks, marks[1:]):
            n = max(1, round((c - a) / cell))
            out += [a + (c - a) * (i + 1) / n for i in range(n)]
        return out
    e = .06                                         # planes overlap past the corners to hide snap cracks
    xs, zs = cuts([-W2 - e, vx0, vx1, W2 + e], .27), cuts([-e, vz0, vz1, H + e], .27)
    for xa, xb in zip(xs, xs[1:]):
        for za, zb in zip(zs, zs[1:]):
            if not (xa > vx0 - .01 and xb < vx1 + .01 and za > vz0 - .01 and zb < vz1 + .01):
                r.grid((xa, D, za), (xb - xa, 0, 0), (0, 0, zb - za), M['wall'], 9, (xa * t, za * t, xb * t, zb * t), cs)
    r.grid((-W2, 0, 0), (2 * W2, 0, 0), (0, 0, H), M['wall'], .5, (0, 0, 2 * W2, H), cs)
    r.grid((W2, 0, -e), (0, D + e, 0), (0, 0, H + 2 * e), M['wall'], .3, (0, 0, D, H), cs)
    # left wall with a window opening (never in shot; the moon comes through it)
    wy0, wy1, wz0, wz1 = 1.20, 2.25, .85, 2.05
    for y0, y1, z0, z1 in ((0, wy0, -e, H + e), (wy1, D + e, -e, H + e), (wy0, wy1, 0, wz0), (wy0, wy1, wz1, H)):
        r.grid((-W2, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), M['wall'], .3, (y0, z0, y1, z1), cs)
    r.grid((-W2 - e, 0, 0), (2 * W2 + 2 * e, 0, 0), (0, D + e, 0), M['floor'], .3, (0, 0, W2, D / 2), cs)
    r.grid((-W2 - e, 0, H), (2 * W2 + 2 * e, 0, 0), (0, D + e, 0), M['ceil'], .3, (0, 0, 1, 1), cs)
    # baseboards
    for x0, x1 in ((-W2, DOOR[0] - .08), (DOOR[1] + .08, W2)):
        r.box((x0, D - .02, 0), (x1, D, .10), M['trim'], .5, 2, shade=.8)
    r.box((-W2, 0, 0), (-W2 + .02, D, .10), M['trim'], .5, 2, shade=.8)
    r.box((W2 - .02, 0, 0), (W2, D, .10), M['trim'], .5, 2, shade=.8)
    # duct behind the vent, bending up into black
    dl = 1.6
    for o, u, v in (((vx0, D, vz0), (vx1 - vx0, 0, 0), (0, dl, 0)), ((vx0, D, vz1), (vx1 - vx0, 0, 0), (0, dl, 0)),
                    ((vx0, D, vz0), (0, dl, 0), (0, 0, vz1 - vz0)), ((vx1, D, vz0), (0, dl, 0), (0, 0, vz1 - vz0))):
        r.grid(o, u, v, M['duct'], .27, (0, 0, 2, 4), lambda p: max(.0, .55 - (p.y - D) * .9))
    r.grid((vx0, D + dl, vz0), (vx1 - vx0, 0, 0), (0, 0, vz1 - vz0), M['dark'])
    r.build()

    # window blinds: the slats cut the moonlight into stripes
    b = Mesh('Blinds')
    for i in range(17):
        z = wz0 + .02 + i * .072
        b.grid((-W2 - .05, wy0, z), (0, wy1 - wy0, 0), (.028, 0, .034), M['dark'], 9)
    b.box((-W2 - .06, (wy0 + wy1) / 2 - .007, wz0), (-W2 - .02, (wy0 + wy1) / 2 + .007, wz1), M['dark'])
    b.build()

    # ---- door
    d = Mesh('Door')
    x0, x1, top = DOOR
    d.box((x0, D - .035, .025), (x1, D - .005, top), M['wood'], .3, 2, front=M['door'])
    for a, c, z0, z1 in ((x0 - .08, x0, 0, top + .08), (x1, x1 + .08, 0, top + .08), (x0, x1, top, top + .08)):
        d.box((a, D - .05, z0), (c, D, z1), M['trim'], .4, 2)
    d.grid((x0, D - .012, .0), (x1 - x0, 0, 0), (0, 0, .024), M['gap'], .2)
    k = Vector((x1 - .07, D - .075, .97))
    d.box(k - Vector((.028, .025, .028)), k + Vector((.028, .025, .028)), M['brass'])
    d.box(k - Vector((.012, -.02, .012)), k + Vector((.012, .045, .012)), M['brass'])
    d.build()

    # ---- vent cover: separate object, origin at its centre, so it can shake and break off later
    vc = Vector(((vx0 + vx1) / 2, D - .012, (vz0 + vz1) / 2))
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
    b.build()

    legs = ((-.47, 1.60), (-.17, 1.53))                 # x, toe y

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
    ye = 1.80

    def edge(x):
        return ye + .035 * math.sin(x * 8 + 1)
    q.grid((bx0, .55, bz), (bx1 - bx0, 0, 0), (0, ye - .55, 0), M['plaid'], .058, (0, 0, 2.2, 2.5), None,
           lambda p: drape(Vector((p.x, .55 + (p.y - .55) * (edge(p.x) - .55) / (ye - .55), bz + .02))))
    q.grid((bx1, .55, .16), (0, edge(bx1) - .55, 0), (0, 0, bz + .02 - .16), M['plaid'], .14, (0, 0, 2.5, .55), .8,
           lambda p: (p.x + .035 * (1 + math.sin(p.y * 14)) * (bz - p.z) * 3, p.y, p.z))
    q.grid((bx0, .55, .16), (0, edge(bx0) - .55, 0), (0, 0, bz + .02 - .16), M['plaid'], .14, (0, 0, 2.5, .55), .8)
    q.build(smooth=True)

    # ---- dresser with an old TV and the clock (right of the door)
    f = Mesh('Dresser')
    f.box((.62, D - .47, .04), (1.36, D - .04, .74), M['wood'], .4, 2, front=M['drawers'])
    f.box((.60, D - .49, .74), (1.38, D - .03, .775), M['wood'], .4, 2)
    f.build()
    a = -.22
    ctr = Vector((1.05, D - .26, 0))

    def rot(p):
        q_ = p - ctr
        return (ctr.x + q_.x * math.cos(a) - q_.y * math.sin(a), ctr.y + q_.x * math.sin(a) + q_.y * math.cos(a), p.z)
    tv = Mesh('TV')
    tv.box((.83, D - .45, .785), (1.27, D - .24, 1.13), M['plastic'], 9, None, front=M['tv'], xf=rot)
    tv.box((.90, D - .24, .82), (1.20, D - .10, 1.06), M['plastic'], 9, xf=rot)
    tv.box((1.205, D - .455, .815), (1.222, D - .449, .832), M['led'], xf=rot)
    for s in (-1, 1):                                                       # rabbit ears
        tv.grid((1.05, D - .28, 1.13), (.010, 0, 0), (s * .15, 0, .27), M['metal'], 9)
    tv.build()
    c = Mesh('Clock')
    c.box((.635, D - .47, .778), (.815, D - .39, .858), M['dark'], 9, front=M['clock'])
    c.build()

    # ---- chair with clothes on it (left of the door), poster above
    ch = Mesh('Chair')
    cx0, cx1, cy0, cy1 = -1.28, -.88, D - .56, D - .14
    for x in (cx0, cx1 - .035):
        ch.box((x, cy0, 0), (x + .035, cy0 + .035, .44), M['wood'])
        ch.box((x, cy1 - .035, 0), (x + .035, cy1, .92), M['wood'], .4)
    ch.box((cx0, cy0, .44), (cx1, cy1, .475), M['wood'], .4, 2)
    for z in (.62, .82):
        ch.box((cx0, cy1 - .03, z), (cx1, cy1 - .01, z + .08), M['wood'], .4, 2)
    ch.build()
    cl = Mesh('Clothes')

    def lump(p):
        k_ = math.sin(p.x * 21 + p.z * 13) * .022 + math.sin(p.y * 27) * .016
        return (p.x + k_, p.y - abs(k_), p.z + k_ * .8)
    cl.box((cx0 - .02, cy1 - .06, .54), (cx1 + .02, cy1 + .02, .955), M['shirt'], .11, 3, xf=lump)
    cl.box((cx0 + .02, cy0 - .02, .47), (cx1 - .05, cy1 - .07, .57), M['jeans'], .11, 3, xf=lump)
    cl.box((cx0 + .06, cy0 - .035, .22), (cx0 + .20, cy0 - .005, .50), M['jeans'], .11, 3, xf=lump)
    cl.build(smooth=True)
    p = Mesh('Poster')
    p.grid((-1.24, D - .006, 1.18), (.46, .0, .012), (-.012, 0, .68), M['poster'], .17)
    p.build()
    # rug in the open floor area
    g = Mesh('Rug')
    g.grid((-.52, 2.75, .008), (1.04, 0, 0), (0, .95, 0), M['rug'], .25, (0, 0, 3, 3))
    g.build()
    return M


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
    # moon through the blinds, landing on the door and the wall right of it
    light('Moon', 'SPOT', (-3.55, -1.55, 2.02), (.10, D, 1.02), 2100, (.55, .72, 1.0),
          spot_size=math.radians(34), spot_blend=.2, shadow_soft_size=.012)
    # weak sky glow from the window side, so shapes read on a phone
    light('Sky', 'AREA', (-1.2, 1.5, 1.75), (.7, D, 1.2), 27, (.44, .58, 1.0), size=1.0)
    light('Fill', 'AREA', (.3, .5, 2.2), (.1, D, 1.3), 10, (.46, .56, .95), size=1.6)
    # hall light leaking under the door
    light('Hall', 'AREA', (0, D - .06, .03), (0, D - 1.2, .0), 1.1, (1.0, .58, .25),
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
    o.rotation_euler = Euler((math.radians(90 + 4.5), math.radians(.8), math.radians(-4.2)))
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

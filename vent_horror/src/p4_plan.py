"""Part 4: upstairs and downstairs, drawn from the real measurements, with the air ducts it moves through -> out/part4/step1_plan.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont
import house as h, house4 as h4

K, M = 66, 40                                                               # pixels per metre, margin
X0, X1, YA, YB = h.LX0 - 2.1, h4.OX + h4.PORCH + .3, h.LY0 - .2, h.LY1 + .2
WD, HT = int((X1 - X0) * K) + 2 * M, int((YB - YA) * K)
im = Image.new('RGB', (WD, 2 * HT + 250), (250, 249, 246))
d = ImageDraw.Draw(im)
font = lambda s: ImageFont.load_default(s)
INK, RED, DUCT = (35, 38, 44), (205, 48, 40), (40, 110, 190)


class Floor:
    def __init__(self, top):
        self.top = top

    def P(self, x, y):
        return M + (x - X0) * K, self.top + (YB - y) * K

    def rect(self, x0, y0, x1, y1, fill, line=None, w=2):
        d.rectangle((*self.P(x0, y1), *self.P(x1, y0)), fill=fill, outline=line, width=w)

    def label(self, x, y, s, size=20, fill=INK, anchor='mm'):
        d.multiline_text(self.P(x, y), s, font=font(size), fill=fill, anchor=anchor, align='center')

    def path(self, pts, col=RED, w=5):
        for a, b in zip(pts, pts[1:]):
            d.line((*self.P(*a), *self.P(*b)), fill=col, width=w)
        (ax, ay), (bx, by) = self.P(*pts[-2]), self.P(*pts[-1])
        n = max(1, ((bx - ax) ** 2 + (by - ay) ** 2) ** .5)
        ux, uy = (bx - ax) / n, (by - ay) / n
        d.polygon([(bx + ux * 16, by + uy * 16), (bx - uy * 10, by + ux * 10), (bx + uy * 10, by - ux * 10)], fill=col)

    def dots(self, pts):
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) / .22))
            for i in range(n + 1):
                x, y = self.P(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=DUCT)

    def vent(self, x, y):
        a, b = self.P(x, y)
        d.rectangle((a - 13, b - 13, a + 13, b + 13), fill=(20, 22, 26), outline=DUCT, width=4)


O, Y = h4.OX, h4.OY
up, down = Floor(70), Floor(HT + 150)
d.text((M, 22), 'UPSTAIRS', font=font(30), fill=INK)
d.text((M, HT + 100), 'DOWNSTAIRS', font=font(30), fill=INK)
for f in (up, down):
    f.rect(h.LX0, h.LY0, h.LX1, h.LY1, (243, 232, 214), INK, 5)
# ---- upstairs: gallery and mom's room
up.rect(h.LX0 + .05, h.LY0 + .05, h.GX, h.LY1 - .05, (232, 230, 226))
up.label((h.LX0 + h.GX) / 2 - .4, h.HY1 - .3, 'open down to\nthe living room', 20, (120, 122, 126))
up.rect(h.GX, h.LY0 + .06, h.LX1 - .05, h.LY1 - .06, (226, 208, 180))
up.rect(h.SX0, h.SY1 - .98, h.SX1, h.SY0, (176, 128, 84), INK)
for i in range(h.STEPS):
    d.line((*up.P(h.SX0, h.SY0 - h.RUN * i), *up.P(h.SX1, h.SY0 - h.RUN * i)), fill=INK, width=1)
up.label(h.SX0 - .12, h.SY0 - 1.7, 'stairs', 19, anchor='rm')
up.rect(O, Y + h4.Y0, O + h4.LEN, Y + h4.Y1, (236, 214, 206), INK, 5)
up.rect(h.LX1 - .10, h.MOM[0], O + .10, h.MOM[1], (150, 40, 40), INK)
x0, x1, q0, q1, _ = h4.BED
up.rect(O + x0, Y + q0, O + x1, Y + q1, (120, 134, 170), INK)
up.rect(O + 3.38, Y - .95, O + 3.82, Y - .30, (245, 245, 245), INK)
up.label(O + 2.65, Y - 1.0, "mom's bed", 19, (255, 255, 255))
up.label(O + 2.0, Y - 2.2, "mom's room", 22)
up.rect(O + h4.WIN[0], Y + h4.Y1 - .06, O + h4.WIN[1], Y + h4.Y1 + .06, (150, 190, 225), INK)
up.label(O + 2.3, Y + h4.Y1 + .32, 'window, moon', 18)
up.dots([(O + h4.PORCH - .2, Y - .85), (O + h4.LEN + .1, Y - .85)])
up.vent(O + h4.LEN, Y - .85)
up.label(O + h4.LEN + .30, Y - .30, 'her vent', 19, DUCT, 'lm')
up.path([(h.SX0 + .5, h.SY0 + .2), (h.SX0 + .5, h.SY1 - .5), (h.GX + .75, h.SY1 - .5), (h.GX + .75, Y - .62), (O + 1.0, Y - .62), (O + 1.5, Y + .25), (O + 2.9, Y + .30)])
# ---- downstairs: living room, front door, porch right under her room
cy = Y - 1.75
down.rect(O, h.LY0, O + h4.PORCH, h.LY1, (222, 224, 226), (150, 152, 156), 3)
down.rect(h.SX0, h.SY1 - .98, h.SX1, h.SY0, (176, 128, 84), INK)
for i in range(h.STEPS):
    d.line((*down.P(h.SX0, h.SY0 - h.RUN * i), *down.P(h.SX1, h.SY0 - h.RUN * i)), fill=INK, width=1)
down.rect(h.LX0 + 3.55, cy - 1.05, h.LX0 + 4.45, cy + 1.05, (120, 134, 150), INK)
down.label(h.LX0 + 4.0, cy, 'couch', 17, (255, 255, 255))
down.label(h.LX0 + 1.75, h.LY0 + .8, 'living room', 22)
down.rect(h.LX1 - .10, h.FRONT[0], O + .10, h.FRONT[1], (60, 70, 80), INK)
down.label(h.LX1 - .2, h.FRONT[0] - .3, 'front door', 19, RED, 'rm')
down.label(O + 3.1, Y + .6, "porch: outside,\nright under mom's room", 21)
g = h4.GRILLE
vx, vy = O + (g[0] + g[1]) / 2, Y + (g[2] + g[3]) / 2
down.dots([(O + h4.PORCH - .2, Y - .85), (vx, Y - .85), (vx, vy)])
down.vent(vx, vy)
down.label(vx + .32, vy + .62, 'vent in the porch ceiling', 18, DUCT, 'lm')
down.path([(h.SX0 + .5, h.SY1 - .4), (h.SX0 + .5, h.SY0 + .35), (h.SX0 - .45, h.SY0 + .35), (h.SX0 - .45, (h.FRONT[0] + h.FRONT[1]) / 2), (O + 2.7, (h.FRONT[0] + h.FRONT[1]) / 2)])
y = 2 * HT + 190
d.line((M, y, M + 50, y), fill=RED, width=5)
d.text((M + 62, y - 13), 'your way: up to mom, then out', font=font(21), fill=INK)
for i in range(4):
    d.ellipse((M + 455 + i * 15, y - 4, M + 463 + i * 15, y + 4), fill=DUCT)
d.text((M + 525, y - 13), 'the air ducts: its way', font=font(21), fill=INK)
im.save(os.path.join(HERE, '..', 'out', 'part4', 'step1_plan.png'))
print(im.size)

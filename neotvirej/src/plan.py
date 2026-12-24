"""Floor plan with the six places the camera stands in -> out/part1/step1_plan.png"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont
import flat as F
import step1

K, OX, OY = 118, 2.05, 6.55                                                 # pixels per metre, left edge, top edge
P = lambda x, y: ((x + OX) * K, (OY - y) * K)
im = Image.new('RGB', (int(7.35 * K), int(10.35 * K)), (246, 243, 234))
d = ImageDraw.Draw(im)
f = lambda s, b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), s)
INK = (40, 40, 48)


def room(x0, y0, x1, y1, c):
    d.rectangle([*P(x0, y1), *P(x1, y0)], fill=c, outline=INK, width=7)


def gap(x0, y0, x1, y1, c, w=9):
    d.line([*P(x0, y0), *P(x1, y1)], fill=c, width=w)


def label(x, y, s, size=24, c=INK, b=False):
    d.text(P(x, y), s, font=f(size, b), fill=c, anchor='mm', align='center')


room(F.LX0, F.LY0, F.LX1, -.07, (214, 222, 208))
room(0, -.07, F.W, F.D + .06, (236, 214, 170))
room(F.BX0, F.D + .06, F.BX1, F.BY1, (196, 208, 226))
room(F.W, F.KY0, F.KX1, F.KY1, (240, 232, 202))
gap(F.KDOOR[0], F.D + .06, F.KDOOR[1], F.D + .06, (250, 250, 250))
gap(F.W, F.KOPEN[0], F.W, F.KOPEN[1], (250, 250, 250))
gap(F.FRONT[0], -.07, F.FRONT[1], -.07, (150, 84, 44), 14)
gap(F.MIRROR[0], -.02, F.MIRROR[1], -.02, (90, 170, 210), 12)
gap(F.BWIN[0], F.BY1, F.BWIN[1], F.BY1, (90, 170, 210))
gap(F.KX1, F.KWIN[0], F.KX1, F.KWIN[1], (90, 170, 210))
d.rectangle([*P(F.BED[0], F.BED[3]), *P(F.BED[1], F.BED[2])], fill=(60, 82, 150), outline=INK, width=3)
d.rectangle([*P(.63, F.BED[3] - .1), *P(1.09, F.BED[2] + .1)], fill=(240, 240, 236), outline=INK, width=2)
d.rectangle([*P(0, 2.62), *P(.29, 1.32)], fill=(190, 140, 84), outline=INK, width=2)
d.rectangle([*P(0, F.PHONE[0] + .07), *P(.07, F.PHONE[0] - .07)], fill=(210, 60, 40))
d.rectangle([*P(F.KX0, F.KY0 + .58), *P(F.KX1 - .5, F.KY0)], fill=(214, 194, 136), outline=INK, width=2)
d.rectangle([*P(F.LIFT[0] - .1, F.LY0), *P(F.LIFT[1] + .1, F.LY0 - .75)], fill=(150, 160, 164), outline=INK, width=5)
for i in range(6):
    gap(1.75 + i * .14, F.LY0 + .1, 1.75 + i * .14, F.LY0 + 1.35, (130, 138, 128), 3)
label(-.25, 5.9, 'WINDOW', 15), label(-.32, 5.42, "KUBA'S BED", 18, (240, 240, 240), True), label(1.35, 4.75, "KUBA'S\nROOM", 24, b=True)
label(1.28, 2.75, 'HALL', 24, b=True), label(3.2, 2.62, 'KITCHEN', 24, b=True), label(-.55, -1.25, 'LANDING', 24, b=True)
label(.55, F.LY0 - .40, 'LIFT', 22, b=True), label(2.1, -2.95, 'STAIRS', 15), label(.52, -.28, 'FRONT DOOR', 15), label(1.33, -.28, 'MIRROR', 15)
label(-.62, F.PHONE[0], 'INTERCOM', 16), label(-.52, 1.97, 'COATS,\nSHOES', 16), label(4.86, 1.2, 'YARD,\nLAMP', 16)
for i, n in enumerate(('zvonek', 'pokoj', 'okno', 'kukatko', 'boty', 'zrcadlo')):
    (x, y, _), yaw = step1.VIEWS[n][:2]
    y = min(y, -.42) if n == 'kukatko' else y
    q, (px, py) = math.radians(yaw), P(x, y)
    d.line([px, py, px - math.sin(q) * 46, py - math.cos(q) * 46], fill=(200, 40, 40), width=6)
    d.ellipse([px - 15, py - 15, px + 15, py + 15], fill=(200, 40, 40))
    d.text((px, py), str(i + 1), font=f(19, True), fill='white', anchor='mm')
label(1.42, 6.42, 'NEOTVÍREJ: the flat, 3rd floor. Red = where you stand in pictures 1 to 6', 19)
im.save(os.path.join(HERE, '..', 'out', 'part1', 'step1_plan.png'))

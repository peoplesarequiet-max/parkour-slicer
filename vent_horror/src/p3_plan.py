"""Part 3: floor plan of the house, drawn from the real measurements -> out/part3/step1_plan.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont
import house as h, room

K, M = 42, 50                                                               # pixels per metre, margin
X0, Y0, X1, Y1 = 0, 0, h.LX1, h.LY1
im = Image.new('RGB', (int((X1 - X0) * K) + 2 * M, int((Y1 - Y0) * K) + 2 * M), (250, 249, 246))
d = ImageDraw.Draw(im)
P = lambda x, y: (M + (x - X0) * K, M + (Y1 - y) * K)
font = lambda s: ImageFont.load_default(s)
INK, RED = (35, 38, 44), (205, 48, 40)


def rect(x0, y0, x1, y1, fill, line=None, w=2):
    a, b = P(x0, y1), P(x1, y0)
    d.rectangle((*a, *b), fill=fill, outline=line, width=w)


def label(x, y, s, size=22, fill=INK, anchor='mm'):
    d.multiline_text(P(x, y), s, font=font(size), fill=fill, anchor=anchor, align='center')


rect(0, 0, room.L, room.W, (214, 219, 226), INK, 5)
rect(h.LX0, h.LY0, h.LX1, h.LY1, (243, 232, 214), INK, 5)
rect(h.HX0, h.HY0, h.HX1, h.HY1, (243, 232, 214), INK, 5)
rect(h.HX1 - .05, h.OPEN_Y, h.LX0 + .05, h.HY1 - .06, (243, 232, 214))
rect(room.DOOR[0], room.W - .06, room.DOOR[1], h.HY0 + .06, (243, 232, 214))
rect(.10, .08, 2.05, .98, (120, 134, 170), INK)
label(1.05, .53, 'bed', 20, (255, 255, 255))
label(2.0, 1.75, 'your bedroom', 22)
for y in (h.SIDE_Y,):
    for x in (h.HX0, h.HX1):
        rect(x - .09, y - .44, x + .09, y + .44, (150, 108, 70), INK)
label(h.HX0 - .25, h.SIDE_Y, 'closed door', 20, anchor='rm')
label(h.HX1 + .25, h.SIDE_Y, 'closed door', 20, anchor='lm')
for y in h.PANELS:
    rect(room.DOOR_X - .15, y - .6, room.DOOR_X + .15, y + .6, (255, 255, 255), (170, 175, 180), 1)
label(h.HX0 - .25, h.HY0 + 21, 'hallway, 30 m\nwhite walls,\npaintings,\nwhite lights', 22, anchor='rm')
rect(room.DOOR_X - .4, h.HY1 - .12, room.DOOR_X + .4, h.HY1 + .02, (150, 40, 40), INK)
label(h.HX0 - .25, h.HY1 - .05, "mom's portrait", 20, anchor='rm')
rect(h.GX, h.LY0 + .06, h.LX1 - .06, h.LY1 - .06, (226, 208, 180))
rect(h.SX0, h.SY1 - .98, h.SX1, h.SY0, (176, 128, 84), INK)
for i in range(h.STEPS):
    d.line((*P(h.SX0, h.SY0 - h.RUN * i), *P(h.SX1, h.SY0 - h.RUN * i)), fill=INK, width=1)
label(h.SX0 - .12, h.SY0 - .1, 'open\nstairs', 19, anchor='rm')
label((h.GX + h.LX1) / 2, h.LY0 - .55, 'upstairs\ngallery', 18)
rect(h.LX1 - .09, h.MOM[0], h.LX1 + .09, h.MOM[1], (150, 40, 40), INK)
label(h.LX1 - .16, (h.MOM[0] + h.MOM[1]) / 2, "mom's\ndoor", 19, RED, 'rm')
rect(h.LX1 - .09, h.FRONT[0], h.LX1 + .09, h.FRONT[1], (60, 70, 80), INK)
label(h.LX1 - .16, (h.FRONT[0] + h.FRONT[1]) / 2, 'front\ndoor', 19, RED, 'rm')
cy = h.HY1 - 1.75
rect(h.LX0 + 3.55, cy - 1.05, h.LX0 + 4.45, cy + 1.05, (120, 134, 150), INK)
label(h.LX0 + 4.0, cy, 'couch', 17, (255, 255, 255))
label(h.LX0 + 2.9, h.LY0 + .8, 'living room,\ntwo floors high', 22)
path = [(1.5, .53), (2.6, 1.2), (room.DOOR_X, 1.5), (room.DOOR_X, h.HY1 - .95), (h.LX0 + 1.5, h.HY1 - .95)]
for a, b in zip(path, path[1:]):
    d.line((*P(*a), *P(*b)), fill=RED, width=5)
e = P(*path[-1])
d.polygon([(e[0] + 20, e[1]), (e[0] - 4, e[1] - 12), (e[0] - 4, e[1] + 12)], fill=RED)
label(room.DOOR_X + 1.0, h.HY0 + 3.0, 'you run', 22, RED, 'lm')
im.save(os.path.join(HERE, '..', 'out', 'part3', 'step1_plan.png'))
print(im.size)

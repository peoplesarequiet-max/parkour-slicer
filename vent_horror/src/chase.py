"""Part 3: the creature in the hallway. Part 1's crawl, turned so that "along the wall" is along the hallway.

Crawl space (u, v, z): u = metres from the bedroom door, v = 0 at the right wall .. 1.60 at the left wall. Left and right as you run."""
from types import SimpleNamespace
import numpy as np
import house as h
from crawl import Crawl

HALL = SimpleNamespace(W=h.HX1 - h.HX0, H=h.HH, L=h.HY1 - h.HY0, VENT=(0, 0, 0, 0))
W, H = HALL.W, HALL.H


def world(p):
    return np.array((h.HX1 - p[1], h.HY0 + p[0], p[2]))


def turn(d):
    return np.array((-d[1], d[0], d[2]))


def local(p):
    return np.array((p[1] - h.HY0, h.HX1 - p[0], p[2]))


wall = lambda u, z: (u, W + H - z)                                          # on the left wall
ceil = lambda u, v: (u, v)                                                  # on the ceiling, v from the right wall


class Chase(Crawl):
    def __init__(self, way, s0, bursts, seed=3, **kw):
        super().__init__(HALL, way, s0, bursts, bursts[-1][1], seed, **kw)

    def pose(self, t, eye):
        p = super().pose(t, local(eye))
        p['spine'], p['ups'] = [world(q) for q in p['spine']], [turn(q) for q in p['ups']]
        p['head_pos'], p['head_fwd'], p['head_up'] = world(p['head_pos']), turn(p['head_fwd']), turn(p['head_up'])
        for q in p['hands']:
            q['at'], q['fwd'], q['nrm'] = world(q['at']), turn(q['fwd']), turn(q['nrm'])
            if 'pole' in q:
                q['pole'] = turn(np.asarray(q['pole'], float))
        return p


def in_walls(b):
    """(points, metres) of the creature inside walls, ceiling or floor of the hallway."""
    v = np.asarray(b.v)
    d = np.max([h.HX0 - v[:, 0], v[:, 0] - h.HX1, v[:, 2] - h.HH, -v[:, 2]], 0)
    return int((d > .008).sum()), float(d.max())

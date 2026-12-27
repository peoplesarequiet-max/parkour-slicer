"""Part 2, 0-2.8 s: the mirror again, where part 1 stopped. Needs part 1's scene (with the mirror world), so it runs on its own.      zrcadlo2.py RAWDIR SAMPLES HEIGHT A:B

He sits there and looks at you. The light gives way for five frames (film2.fade); when it is back his head is tilted. Nothing else moves."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Matrix
import film, flat as F, postavy as P, ps1, step2

END = 2.8
AT = 33.30                                                                  # part 1 stops at 33.5. From here on nothing moves in it but your breath
TILT = 1.80                                                                 # in the middle of film2.FLICKER
film.LEN = AT + END + 1
film.SHOTS['zrcadlo'] = (30.0, film.LEN)
_camera = film.camera


def camera(t):
    """You cannot take your eyes off him: the picture closes in on him."""
    at, yaw, pitch, fov = _camera(t)
    k = film.marks(t - AT, ((-.6, 0), (2.4, 1)))
    return at, yaw - 4.6 * k, pitch + .6 * k, fov - 19 * k


film.camera = camera


def setup(t, cam):
    film.setup(AT + t, cam)
    if t >= TILT:
        o = bpy.data.objects['SpacHead']
        o.matrix_world = o.matrix_world @ Matrix.Rotation(math.radians(-24), 4, 'Y')
        F.sync_mirror('SpacHead')


if __name__ == '__main__':
    raw, samples, height = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    os.makedirs(raw, exist_ok=True)
    cam, M = step2.build()
    s = ps1.setup_render(samples, round(height * 9 / 16), height)
    for a in sys.argv[4:]:
        for f in range(*map(int, a.split(':'))) if ':' in a else (int(a),):
            s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
            if f / film.FPS < END and not os.path.exists(s.render.filepath):
                setup(f / film.FPS, cam)
                bpy.ops.render.render(write_still=True)

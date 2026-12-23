"""Step 3: 3-second crawl test (ceiling -> freeze and stare -> down the wall -> freeze).

  check                     numeric test of every frame: sliding, reach, clipping
  render RAWDIR FIRST LAST STEP SAMPLES
  encode RAWDIR OUT.mp4
"""
import math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import room, creature
from crawl import Crawl, ease

FPS, N = 30, 90
X, W, H = room.DOOR_X, room.W, room.H
WAY = [(X, W - .10), (X - .06, W - .52), (X - .32, W - .98), (X - .78, W - 1.30), (X - 1.28, W - 1.42),
       (X - 1.68, W - 1.26), (X - 1.76, W - .86), (X - 1.50, W - .44), (X - 1.20, W), (X - 1.08, W + .42),
       (X - 1.05, W + 1.0), (X - 1.06, W + 1.7), (X - 1.08, W + 2.1)]
BURSTS = [(0.0, .72, 1.02), (1.32, 2.52, 2.02)]
crawl = Crawl(room, WAY, 1.62, BURSTS, N / FPS, width=lambda q: 1.0 if q < W else .86)


def cam_state(t):
    """Breathing, plus a slow head turn that follows the thing."""
    k = ease((t - 1.15) / 1.6)
    yaw, pitch = 19.5 + 4.0 * ease(t / 1.1) + 3.5 * k, 8.5 - 5.0 * k
    br = math.sin(2 * math.pi * t / 3.6)
    return room.CAM + room.Vector((0, 0, .005 * br)), yaw + .15 * math.sin(t * 1.1), pitch + .28 * br


def check():
    prev, slide, reach, bad, clips, neck = None, 0, 0, [], {}, 0
    for f in range(N):
        t = f / FPS
        b, rep = creature.build(crawl.pose(t, cam_state(t)[0]))
        v = np.asarray(b.v)
        hands = [v[a:a + 24 + 80] for a in b.hand_at]
        if prev:
            for i in range(6):
                if prev[1][i] and crawl.planted[i]:
                    slide = max(slide, float(np.abs(hands[i] - prev[0][i]).max()))
        prev = (hands, list(crawl.planted))
        reach, neck = max(reach, max(rep)), max(neck, crawl.neck_angle)
        n, d = creature.wall_report(b, room)
        if n:
            bad.append((f, n, round(d, 3)))
        for a_, b_, d_ in creature.clip_report(b):
            clips.setdefault((a_, b_), []).append((f, d_))
    print('planted hands: max movement %.6f m | max arm reach %.2f | max neck turn %.0f deg' % (slide, reach, neck))
    print('frames with vertices in walls:', bad)
    print('self-clipping:', {k: (len(v), v[0][0], max(d for _, d in v)) for k, v in clips.items()})
    print('air/planted per frame:', ''.join(str(6 - sum(crawl.hand(i, f / FPS)[1] for i in range(6))) for f in range(N)))


def render(raw, first, last, step, samples):
    import bpy
    from mathutils import Euler
    import ps1
    room.build_scene()
    o, _, _ = creature.make_object(crawl.pose(0, room.CAM))
    v = bpy.data.objects['VentCover']
    v.location, v.rotation_euler = (X - .55, W - .62, .035), (math.radians(94), 0, math.radians(35))
    ps1.add_snap(bpy.data.node_groups['PS1_Snap'])
    s, cam = ps1.setup_render(samples), bpy.data.objects['BedCam']
    for f in range(first, last, step):
        t = f / FPS
        loc, yaw, pitch = cam_state(t)
        cam.location = loc
        cam.rotation_euler = Euler((math.radians(90 + pitch), math.radians(.8), math.radians(-90 + yaw)))
        creature.update_object(o, crawl.pose(t, loc))
        s.render.filepath = os.path.join(raw, 'f%04d.png' % f)
        bpy.ops.render.render(write_still=True)


def encode(raw, out):
    from PIL import Image
    import ps1
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out],
                         stdin=subprocess.PIPE)
    for f in range(N):
        p.stdin.write(ps1.ps1_post(np.array(Image.open(os.path.join(raw, 'f%04d.png' % f)).convert('RGB'))).tobytes())
    p.stdin.close()
    assert p.wait() == 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'check':
        check()
    elif a[0] == 'render':
        render(a[1], *map(int, a[2:6]))
    else:
        encode(a[1], a[2])

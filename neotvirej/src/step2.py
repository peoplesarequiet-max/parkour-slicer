"""Part 1, step 2: stills of the characters -> out/part1/step2_NAME.png      step2.py SAMPLES [NAME ...]"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from PIL import Image
import flat as F
import house as h, postavy as P, ps1
from step1 import peephole

ME = (1.45, .85)                                                            # where you stand in front of the mirror
KUBA = (F.LAMP[0] - .20, F.LAMP[1] - .62, F.GROUND + .012)
#         shoulder (under the blanket), three elbows | heel of the hand, where the fingers point, back of the hand
ARM = (((F.ARM_X, 5.50, .50), (.62, 4.62, .72), (.33, 3.72, 1.40), (.60, 2.50, 2.24)), (1.10, 1.16, 1.83), (.12, -.22, -1), (-.10, .95, -.25))
#        camera, yaw, pitch, field of view, exposure, darker edges
VIEWS = {'kuba': ((F.KX1 - .30, 1.80, 1.68), -90, -40.5, 31, 1.40, .32),
         'kuba_blizko': ((KUBA[0] - 1.9, KUBA[1] + .25, F.GROUND + 1.75), -96, -21, 46, 1.35, .32),
         'zrcadlo': ((*ME, P.EYES), 173, -7, 68, 1.55, .36),
         'ruka': ((1.05, .70, 1.15), 6, 9, 84, 1.55, .38),
         'dvere': ((.525, -.20, 1.52), 180, -16, 100, 1.45, .10)}


def build():
    cam, M = F.build_scene(people=lambda M: (P.materials(M), P.build_you(M, 'you_fear'), P.place_you(*ME, 180), P.build_kuba(M), P.build_kuba(M, 'kuba_talk', 'L_Kuba'), P.build_arm(M, *ARM, side=-1, curl=(8, -14, -24), spread=1.7), P.build_grip(M), P.build_sleeper(M)))
    P.pose_kuba('X_Kuba', *KUBA, 90, 0, 38)
    P.pose_kuba('L_Kuba', .50, -1.32, 0, 0, 0, 24)
    F.only('V_HandLight', (1.30, -.10, 1.25), (1.06, -1.24, 1.72), 0, .25, (.80, .88, 1.0), ('V_Ruka',))
    F.only('V_ArmLight', (.95, -2.35, 1.35), (.50, -3.35, 2.05), 0, .30, (.70, .82, 1.0), ('V_Ruka',))
    F.only('V_FaceLight', (1.45, -.05, 1.35), (1.45, -.85, 1.50), 0, .25, (1.0, .86, .70), ('V_YouHead',))
    F.only('V_SpacLight', (.30, -3.75, 1.55), (.24, -5.3, 1.05), 0, .35, (.72, .78, 1.0), ('V_Spac', 'V_SpacHead'))
    P.pose_sleeper(0, 0)
    for q in ('Spac', 'SpacHead', 'V_Spac', 'V_SpacHead'):
        bpy.data.objects[q].hide_render = True
    F.only('L_FaceLight', (.525, -.20, 1.05), (.55, -.95, 1.02), 2.9, .20, (1.0, .80, .58), ('L_Kuba', 'L_KubaHead'))     # what falls out of your peephole and under your door
    for n in ('HallUp', 'V_HallUp', 'HallLamp', 'V_HallLamp'):
        F.spare(n, ('Ruka', 'V_Ruka'), n + 'Spare')                         # right under the lamp her hand would burn out
    return cam, M


if __name__ == '__main__':
    cam, M = build()
    s = ps1.setup_render(int(sys.argv[1]))
    out = os.path.join(HERE, '..', 'out', 'part1')
    names = sys.argv[2:] or list(VIEWS)
    for n in names:
        at, yaw, pitch, fov, ex, vig = VIEWS[n]
        F.lens(cam, fov), F.show(n == 'dvere')
        h.aim(cam, at, yaw, pitch)
        bpy.data.objects['KitchenWindow'].hide_render = n == 'kuba'
        for q in ('Ruka', 'V_Ruka'):
            bpy.data.objects[q].hide_render = n not in ('zrcadlo', 'ruka')
        F.lift_quilt(1 if n in ('zrcadlo', 'ruka') else 0)
        keep = {l.name: l.data.energy for l in bpy.data.objects if l.type == 'LIGHT'}
        if n in ('zrcadlo', 'ruka'):                                        # the lamp in the hall is nearly dead: she is never fully lit
            F.dead(.40)
            bpy.data.objects['V_HandLight'].data.energy, bpy.data.objects['V_FaceLight'].data.energy = 3.6, .75
        if n == 'dvere':
            F.dark_landing()
        s.render.filepath = os.path.join(tempfile.gettempdir(), 'n2_%s.png' % n)
        bpy.ops.render.render(write_still=True)
        F.dead(1.0) if n in ('zrcadlo', 'ruka') else None
        img = np.array(Image.open(s.render.filepath).convert('RGB'))
        if n == 'dvere':
            img = peephole(img)
        img = ps1.ps1_post(img, exposure=ex, vignette=vig)
        Image.fromarray(img).save(os.path.join(out, 'step2_%s.png' % n))
        l = img @ np.array([.2126, .7152, .0722])
        print('%-11s brightness %.1f, near black %.0f%%, burnt out %.0f%%' % (n, l.mean(), 100 * (l < 10).mean(), 100 * (l > 250).mean()))

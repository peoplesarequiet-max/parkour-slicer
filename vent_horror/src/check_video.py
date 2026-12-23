"""Readability check on a finished MP4: brightness per frame at phone size, frozen spans, dead frames."""
import subprocess, sys
import numpy as np
W, H = 270, 480
raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[1], '-vf', 'scale=%d:%d:flags=area' % (W, H), '-f', 'rawvideo',
                      '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE, check=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)
m, dark = f.mean((1, 2)), (f < 16).mean((1, 2))
d = np.r_[0, np.abs(np.diff(f, axis=0)).mean((1, 2))]
print('frames', len(f), '| mean luma min %.1f max %.1f' % (m.min(), m.max()), '| darkest frame: %.0f%% near black' % (100 * dark.max()))
print('motion per frame:', ' '.join('%.1f' % x for x in d))

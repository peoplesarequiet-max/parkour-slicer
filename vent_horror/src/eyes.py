"""Half-closed eyes: the edge of the eyelids and a few lashes over a low-res frame. They narrow, they never close."""
import numpy as np

_R = np.random.default_rng(21)
LASHES = [(u + _R.uniform(-.035, .035), _R.uniform(.075, .135), _R.uniform(-.05, .05) + u * .16, _R.uniform(.9, 1.5)) for u in np.linspace(-1.0, 1.0, 17)]
LID = np.array((.030, .014, .012))                                          # warm near-black, not a black screen


def lids(rgb, open_, tilt=.03, look=(0, 0)):
    """HxWx3 uint8 -> same. open_: 1 = wide open (lids out of frame), .35 = a slit. Never less than .22.
    look: degrees the eyes are turned (left, up) in a still head: the lids stay with the head, so they slide the other way."""
    o = max(.22, open_)
    a = rgb.astype(np.float32) / 255
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    u, v = (x / w - .5) * 2 - look[0] / 60 * 2 * h / w, y / h - look[1] / 60 * .6      # 60 degrees = the height of the picture
    half = .62 * o
    mid = .50 + .05 * (1 - o)                                               # the upper lid does most of the travelling
    top = mid - half * (1 - .11 * u ** 2) + tilt * u * (1 - o)
    bot = mid + half * .94 * (1 - .06 * u ** 2)
    soft = .035 + .05 * (1 - o)
    k = np.clip((v - top) / soft + .5, 0, 1) * np.clip((bot - v) / (soft * 1.3) + .5, 0, 1)
    k = k * k * (3 - 2 * k)
    if o < .97:
        for c, ln, lean, wd in LASHES:                                      # thin, out of focus, pointing down from the lid
            t0 = mid - half * (1 - .11 * c ** 2) + tilt * c * (1 - o)
            s = np.clip((v - t0) / ln, 0, 1)
            d = np.abs(u - (c + lean * s ** 1.6)) * w / 2
            r = wd * 3.2 * (1 - s) + .6
            k *= 1 - .62 * np.clip(1.25 - d / r, 0, 1) * ((v > t0 - .05) & (v < t0 + ln)) * min(1, (1 - o) * 4)
    return ((a * k[..., None] + LID * (1 - k[..., None])) * 255).astype(np.uint8)

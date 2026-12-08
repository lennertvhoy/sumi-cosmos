"""Shared helpers for the sumi painter. Everything is resolution independent via S (1.0 -> 1152x2048)."""
import math, os, sys
import numpy as np
import cv2
import cairo

S = float(os.environ.get('SUMI_S', '0.5'))
W, H = int(round(1152 * S)), int(round(2048 * S))
CX = W / 2.0
HERE = os.path.dirname(os.path.abspath(__file__))
PHI = (1 + 5 ** 0.5) / 2

# layout in design pixels (1152x2048 space); P() scales to the working canvas
TIP = {'c': 660, 'i': 840, 'o': 960}
TB = {'o': 1440, 'i': 1330, 'c': 1260}
TOWER_X = {'o': 232, 'i': 104, 'c': 0}
RMAX = {'o': 0.40 * 100, 'i': 0.44 * 100, 'c': 0.52 * 100}


def P(v):
    return v * S


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tower_profile(s):
    return (1 - s) * (1 + 1.5 * s) / 1.0417


# ----------------------------------------------------------------------------------------- noise
def vnoise(shape, cells_y, cells_x, seed):
    rng = np.random.default_rng(seed)
    cells_y = max(int(cells_y), 1); cells_x = max(int(cells_x), 1)
    g = rng.random((cells_y + 2, cells_x + 2)).astype(np.float32)
    ys = np.linspace(0, cells_y, shape[0], endpoint=False, dtype=np.float32)
    xs = np.linspace(0, cells_x, shape[1], endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = ys - y0; fx = xs - x0
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]; d = g[np.ix_(y0 + 1, x0 + 1)]
    top = a + (b - a) * fx[None, :]; bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(shape=None, cy=4, cx=4, octaves=4, seed=1, gain=0.5):
    shape = shape or (H, W)
    out = np.zeros(shape, np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        out += amp * vnoise(shape, cy * 2 ** o, cx * 2 ** o, seed * 97 + o); tot += amp; amp *= gain
    return out / tot


def warp(img, amp, scale_cells=6, seed=3):
    """domain-warp an image by smooth noise (feathered, bleeding contours)."""
    h, w = img.shape[:2]
    dx = (fbm((h, w), scale_cells * h / w if w else 6, scale_cells, 3, seed) - 0.5) * 2 * amp
    dy = (fbm((h, w), scale_cells * h / w if w else 6, scale_cells, 3, seed + 50) - 0.5) * 2 * amp
    xx, yy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(img.astype(np.float32), (xx + dx).astype(np.float32), (yy + dy).astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def blur(a, sigma):
    sigma = max(float(sigma), 0.01)
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), sigma)


def streak_noise(angle_w, seed, length=40, width=1.6):
    """anisotropic noise: vertical streaks where angle_w=1 (strokes run vertically), horizontal where 0."""
    nv = vnoise((H, W), max(H / (length * S), 2), W / (width * S), seed)
    nh = vnoise((H, W), H / (width * S), max(W / (length * S), 2), seed + 1)
    return angle_w * nv + (1 - angle_w) * nh


# -------------------------------------------------------------------------------------- cairo
class Layer:
    """A8 cairo canvas; draw with alpha, read back as float [0,1]."""
    def __init__(self, ss=1):
        self.ss = ss
        self.surf = cairo.ImageSurface(cairo.FORMAT_A8, W * ss, H * ss)
        self.ctx = cairo.Context(self.surf)
        self.ctx.scale(ss, ss)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    def array(self):
        self.surf.flush()
        buf = np.frombuffer(self.surf.get_data(), np.uint8).reshape(H * self.ss, self.surf.get_stride())
        a = buf[:, :W * self.ss].astype(np.float32) / 255.0
        if self.ss > 1:
            a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
        return a


def stroke_poly(ctx, pts, widths, alpha=1.0):
    """variable width brush stroke along polyline pts (design px already scaled) with per-point widths."""
    pts = np.asarray(pts, float); widths = np.asarray(widths, float)
    n = len(pts)
    if n < 2:
        return
    d = np.gradient(pts, axis=0)
    ln = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    nx = -d[:, 1] / ln; ny = d[:, 0] / ln
    left = pts + np.stack([nx, ny], 1) * widths[:, None] / 2
    right = pts - np.stack([nx, ny], 1) * widths[:, None] / 2
    ctx.set_source_rgba(0, 0, 0, alpha)
    ctx.move_to(*left[0])
    for p in left[1:]:
        ctx.line_to(*p)
    for p in right[::-1]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.fill()


def hair(ctx, pts, w=0.8, alpha=1.0, closed=False):
    ctx.set_source_rgba(0, 0, 0, alpha)
    ctx.set_line_width(w * S)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if closed:
        ctx.close_path()
    ctx.stroke()


def screen(base, add):
    return 1 - (1 - base) * (1 - np.clip(add, 0, 1))


REQUIRED_PASSES = ('light', 'normal', 'depth', 'ao', 'id', 'oid')
STAGE1_HINT = "Run Stage 1 first: blender -b -P src/facade.py -- ./output/passes 1.0"


def check_passes(passdir):
    missing = [name + '.png' for name in REQUIRED_PASSES if not os.path.isfile(os.path.join(passdir, name + '.png'))]
    if missing:
        raise FileNotFoundError(
            f"Missing Stage 1 Blender render pass(es) in {passdir!r}: {', '.join(missing)}.\n{STAGE1_HINT}"
        )


def load_pass(name, passdir):
    p = os.path.join(passdir, name + '.png')
    if not os.path.isfile(p):
        raise FileNotFoundError(f"Missing Stage 1 Blender render pass {p!r}.\n{STAGE1_HINT}")
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(f"Failed to read Stage 1 Blender render pass {p!r}.\n{STAGE1_HINT}")
    im = im.astype(np.float32) / (65535.0 if im.dtype == np.uint16 else 255.0)
    if im.shape[:2] != (H, W):
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    if im.shape[2] == 4:
        bgr, a = im[..., :3][..., ::-1], im[..., 3]
    else:
        bgr, a = im[..., ::-1], np.ones((H, W), np.float32)
    return bgr.copy(), a   # rgb, alpha


def save_preview(arr, path, gamma=1.0):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    a = np.clip(arr, 0, 1) ** gamma
    if a.ndim == 2:
        cv2.imwrite(path, (a * 255).astype(np.uint8))
    else:
        cv2.imwrite(path, (a[..., ::-1] * 255).astype(np.uint8))

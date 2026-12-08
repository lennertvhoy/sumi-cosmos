"""Cosmos: ink-soaked sheet, bleeding edges, S-curve wash clouds, splattered-ink stars, two spiral galaxies.
Returns Lt: light field (0 = black ink, 1 = bare paper)."""
from common import *


def ink_ground():
    base = 0.020 + 0.028 * fbm(cy=4, cx=2, octaves=3, seed=1)
    wb = warp(fbm(cy=7, cx=4, octaves=4, seed=2), P(46), 5, 9)
    bloom = sstep(0.585, 0.615, wb)            # sharp-edged wet bloom shapes (cauliflower contours)
    halo = blur(bloom, P(5))
    Lt = base + 0.022 * halo * (0.55 + 0.45 * fbm(cy=12, cx=8, octaves=3, seed=4))
    # wet-on-wet blooms: darker rim where a bloom ends
    rim = np.clip(blur(bloom, P(2.5)) - blur(bloom, P(9)), 0, 1)
    Lt = Lt - 0.025 * rim
    # edge bleeding: ink pools dark at the borders, feathered tendrils reach inward
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) / S
    feather = (fbm(cy=26, cx=14, octaves=4, seed=7) - 0.5) * 120
    Lt *= 0.25 + 0.75 * sstep(0, 150, d + feather)
    # faint pale tendrils where ink bled along the edge
    tend = sstep(0.60, 0.74, warp(fbm(cy=30, cx=18, octaves=4, seed=8), P(30), 7, 4)) * (1 - sstep(10, 110, d))
    Lt += 0.05 * blur(tend, P(1.6))
    return np.clip(Lt, 0, 1)


def s_curve(y0, amp, xe, wmax, phase=0.0, n=160, x0=-60):
    t = np.linspace(0, 1, n)
    x = x0 + (xe - x0) * t
    y = y0 + amp * np.sin(2 * math.pi * 0.9 * t + phase) * (0.30 + 0.70 * np.sin(math.pi * t) ** 0.7)
    wd = wmax * np.sin(math.pi * np.clip(t, 0, 1)) ** 0.9 * (0.35 + 0.65 * (1 - t))   # fat at the edge, tapering to the axis
    wd = np.maximum(wd, 1.5)
    return np.stack([P(x), P(y)], 1), P(wd)


def clouds():
    """pale wash clouds sweeping in S-curves toward the axis (left half; mirrored later). Smooth, wet."""
    rng = np.random.default_rng(23)
    lay = Layer()
    specs = [  # y0, amp, xe(design px), width
        (330, 60, 250, 80), (560, -78, 262, 100), (800, 70, 270, 115),
        (1060, -72, 285, 120), (1310, 80, 292, 125), (1590, -62, 300, 110),
        (1850, 48, 305, 85),
    ]
    for k, (y0, amp, xe, wd) in enumerate(specs):
        for st in range(5):
            off = rng.uniform(-0.5, 0.5) * wd
            ph = k * 1.3 + rng.uniform(-0.35, 0.35)
            pts, ws = s_curve(y0 + off, amp * rng.uniform(0.8, 1.2), xe * rng.uniform(0.88, 1.0),
                              wd * rng.uniform(0.3, 0.8), ph)
            stroke_poly(lay.ctx, pts, ws, rng.uniform(0.35, 0.7))
    c = lay.array()
    c = warp(c, P(26), 5, 21)
    wet = 0.62 * blur(c, P(20)) + 0.38 * blur(c, P(6))
    return np.clip(wet * 1.25, 0, 1)


def stars():
    rng = np.random.default_rng(11)
    lay = Layer(ss=2)
    ctx = lay.ctx
    N = int(2400 * S * S) + 400
    for _ in range(N):
        y = abs(rng.normal(0, 0.55)) ** 1.0 * H if rng.random() < 0.6 else rng.random() * H
        x = rng.random() * W
        r = (0.55 + rng.exponential(0.7)) * S
        if rng.random() < 0.06:
            r *= 2.2
        a = rng.uniform(0.35, 1.0)
        n = 9
        ang = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(0, 1)
        rr = r * (1 + rng.uniform(-0.35, 0.35, n))
        ctx.set_source_rgba(0, 0, 0, a)
        ctx.move_to(x + rr[0] * math.cos(ang[0]), y + rr[0] * math.sin(ang[0]))
        for i in range(1, n):
            ctx.line_to(x + rr[i] * math.cos(ang[i]), y + rr[i] * math.sin(ang[i]))
        ctx.close_path(); ctx.fill()
        if r > 2.0 * S and rng.random() < 0.9:   # splash satellites flung out radially
            th0 = rng.uniform(0, 6.28)
            for j in range(rng.integers(3, 9)):
                th = th0 + rng.normal(0, 0.9)
                dist = r * rng.uniform(1.8, 7)
                rs = r * rng.uniform(0.12, 0.4)
                ctx.set_source_rgba(0, 0, 0, a * 0.9)
                ctx.arc(x + dist * math.cos(th), y + dist * math.sin(th), rs, 0, 2 * math.pi); ctx.fill()
    # big pomo splashes: irregular blob, thick tapered teardrop tongues, flung droplets
    for (sx, sy, sr) in ((72, 470, 8), (232, 1190, 6), (150, 1470, 6), (118, 800, 6), (235, 1000, 5), (96, 1730, 7),
                         (190, 640, 5), (60, 1000, 7), (205, 1560, 5)):
        sx, sy, sr = P(sx), P(sy), P(sr)
        m = 12
        ang = np.linspace(0, 2 * math.pi, m, endpoint=False)
        rr = sr * (0.7 + rng.uniform(0, 0.7, m))
        ctx.set_source_rgba(0, 0, 0, 0.55)
        ctx.move_to(sx + rr[0] * math.cos(ang[0]), sy + rr[0] * math.sin(ang[0]))
        for i in range(1, m):
            ctx.line_to(sx + rr[i] * math.cos(ang[i]), sy + rr[i] * math.sin(ang[i]))
        ctx.close_path(); ctx.fill()
        th_main = rng.uniform(0, 6.28)
        for j in range(rng.integers(3, 6)):
            th = th_main + rng.normal(0, 0.55)
            L = sr * rng.uniform(1.2, 3.2); w0 = sr * rng.uniform(0.18, 0.4)
            tip = (sx + L * math.cos(th), sy + L * math.sin(th))
            ctx.move_to(sx + w0 * math.cos(th + 1.57), sy + w0 * math.sin(th + 1.57))
            ctx.curve_to(sx + 0.5 * L * math.cos(th) + 0.8 * w0 * math.cos(th + 1.57), sy + 0.5 * L * math.sin(th) + 0.8 * w0 * math.sin(th + 1.57),
                         tip[0] - 0.3 * w0 * math.cos(th), tip[1] - 0.3 * w0 * math.sin(th), tip[0], tip[1])
            ctx.curve_to(tip[0] - 0.3 * w0 * math.cos(th), tip[1] - 0.3 * w0 * math.sin(th),
                         sx + 0.5 * L * math.cos(th) - 0.8 * w0 * math.cos(th + 1.57), sy + 0.5 * L * math.sin(th) - 0.8 * w0 * math.sin(th + 1.57),
                         sx + w0 * math.cos(th - 1.57), sy + w0 * math.sin(th - 1.57))
            ctx.close_path(); ctx.fill()
            for q in range(rng.integers(1, 4)):
                dd = L * rng.uniform(1.15, 2.2)
                ctx.arc(sx + dd * math.cos(th + rng.normal(0, 0.15)), sy + dd * math.sin(th + rng.normal(0, 0.15)),
                        sr * rng.uniform(0.06, 0.2), 0, 6.28); ctx.fill()
    st = lay.array()
    return np.clip(blur(st, 0.45) * 1.15, 0, 1)


def galaxy(cx, cy, R, rot, tilt, seed):
    rng = np.random.default_rng(seed)
    img = np.zeros((H, W), np.float32)
    for arm in range(2):
        n = int(26000 * S)
        th = rng.uniform(0.0, 6.6, n)
        r = R * 0.07 * np.exp(0.40 * th)
        keep = r < R
        th, r = th[keep], r[keep]
        sc = R * 0.008 + r * 0.055
        ax = r * np.cos(th + arm * math.pi) + rng.normal(0, sc)
        ay = r * np.sin(th + arm * math.pi) + rng.normal(0, sc)
        ay *= tilt
        c, s_ = math.cos(rot), math.sin(rot)
        px = cx + ax * c - ay * s_; py = cy + ax * s_ + ay * c
        w = np.exp(-r / (R * 0.55)) * rng.uniform(0.25, 1.0, len(r))
        ix = np.round(px).astype(int); iy = np.round(py).astype(int)
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        np.add.at(img, (iy[ok], ix[ok]), w[ok])
    img = blur(img, 0.7 * S + 0.3)
    img = img / (np.percentile(img, 99.9) + 1e-6)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    c, s_ = math.cos(rot), math.sin(rot)
    dx = (xx - cx) * c + (yy - cy) * s_; dy = (-(xx - cx) * s_ + (yy - cy) * c) / tilt
    rr = np.hypot(dx, dy)
    core = np.exp(-(rr / (R * 0.07)) ** 2) * 1.0 + np.exp(-(rr / (R * 0.20)) ** 2) * 0.28
    halo = np.exp(-(rr / (R * 0.9)) ** 2) * 0.12
    g = np.clip(img * 0.95 + core + halo, 0, 1.0)
    return g


def ground_brush():
    """large faint dry-brush sweeps with flying-white streaks, so the ink ground shows the hand everywhere."""
    from p_calligraphy import brush
    rng = np.random.default_rng(88)
    lay = Layer(ss=1); ctx = lay.ctx
    for k in range(34):
        y0 = rng.uniform(0, 2048); x0 = rng.uniform(-80, 440)
        L = rng.uniform(260, 560); ang = rng.normal(0.0, 0.5) + (math.pi / 2 if rng.random() < 0.35 else 0)
        t = np.linspace(0, 1, 120)
        bend = rng.normal(0, 90)
        px = x0 + L * t * math.cos(ang) - bend * np.sin(math.pi * t) * math.sin(ang)
        py = y0 + L * t * math.sin(ang) + bend * np.sin(math.pi * t) * math.cos(ang)
        brush(ctx, np.stack([P(px), P(py)], 1), P(rng.uniform(50, 130)), rng, rng.uniform(0.35, 0.8), dry=0.55, bristles=26)
    a = lay.array()
    return blur(a, 0.7 * S)


def build():
    Lt = ink_ground()
    cl = clouds()
    Lt = screen(Lt, 0.20 * cl)
    Lt = screen(Lt, 0.055 * ground_brush())
    st = stars()
    Lt = screen(Lt, 0.9 * st)
    gx = galaxy(P(165), P(160), P(135), 0.5, 0.62, 3)
    Lt = screen(Lt, 0.95 * gx)
    return Lt, cl


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'prev_cosmos.png')
    Lt, cl = build()
    save_preview(Lt, out)
    print('cosmos ok', Lt.shape)

"""Building painted in sumi: wet washes from the Blender passes, calligraphic outlines with flying-white dry brush,
texture strokes, and the unfinished sketchy lower third. Returns a dict of layers."""
from common import *


def sobel_mag(a):
    gx = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)
    return np.hypot(gx, gy), gx, gy


def tower_s_map():
    """per-pixel height fraction s (0 base .. 1 tip) inside each tower's column band, -1 elsewhere; plus tower id."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    s_map = -np.ones((H, W), np.float32)
    tid = -np.ones((H, W), np.int32)
    k = 0
    for key in ('o', 'i', 'c'):
        for sgn in ((-1, 1) if key != 'c' else (1,)):
            cx = P(576 + sgn * TOWER_X[key])
            band = np.abs(xx - cx) < P(RMAX[key] * 1.3)
            s = (P(TB[key]) - yy) / (P(TB[key]) - P(TIP[key]))
            ok = band & (s >= 0) & (s <= 1.02)
            s_map = np.where(ok, s, s_map)
            tid = np.where(ok, k, tid)
            k += 1
    return s_map, tid


def soft_quant(x, levels, soft, offset_noise):
    """wash banding: soft steps whose contours wander (wet-on-wet bleeding)."""
    out = np.zeros_like(x)
    n = len(levels)
    for i in range(1, n):
        thr = (i - 0.5) / (n - 1) + offset_noise
        out += (levels[i] - levels[i - 1]) * sstep(thr - soft, thr + soft, x)
    return out + levels[0]


def build(passdir):
    check_passes(passdir)
    rng = np.random.default_rng(41)
    light, alpha = load_pass('light', passdir)
    nrm, _ = load_pass('normal', passdir)
    dep, _ = load_pass('depth', passdir)
    aop, _ = load_pass('ao', passdir)
    idp, _ = load_pass('id', passdir)
    oidp, _ = load_pass('oid', passdir)
    is_tower = np.abs(oidp[..., 0] * 8 - 1) < 0.25
    A0 = (alpha > 0.5).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ydes = yy / S

    lum = light.mean(2); aoL = aop[..., 0]
    tone = lum * (0.30 + 0.70 * aoL)
    m = A0 > 0
    lo, hi = np.percentile(tone[m], [4, 97])
    tone = np.clip((tone - lo) / (hi - lo + 1e-6), 0, 1)
    tone = tone * A0
    tone = np.clip(tone + 1.5 * (tone - blur(tone, 9 * S)) * A0, 0, 1)      # bring out the melted-wax relief
    tone = np.clip(tone + 0.30 * is_tower * A0, 0, 1)   # spires read as pale stone, not shadow

    s_map, tid = tower_s_map()
    s_map = np.where(is_tower, s_map, -1.0).astype(np.float32)
    in_tower = s_map >= 0
    stone_w = np.where(in_tower, 1 - sstep(0.40, 0.74, s_map), 1.0).astype(np.float32)

    # ---------------------------------------------------------------- wash shading (wet, banded, bleeding)
    wash = blur(tone, 1.4 * S + 0.3)
    wob = (fbm(cy=60, cx=34, octaves=3, seed=5) - 0.5) * 0.16
    banded = soft_quant(wash, [0.0, 0.30, 0.52, 0.74, 1.0], 0.07, wob)
    wet = 0.6 * banded + 0.4 * blur(wash, 2.2 * S)
    wet = warp(wet, P(1.6), 24, 17)
    Lt_b = (0.07 + 0.80 * wet)

    # ---------------------------------------------------------------- edges -> calligraphic outlines
    gd, _, _ = sobel_mag(dep[..., 0] * 1.0)
    gn = np.maximum.reduce([sobel_mag(nrm[..., c])[0] for c in range(3)])
    gi, _, _ = sobel_mag(idp[..., 0])
    ga, _, _ = sobel_mag(A0)
    E = np.maximum.reduce([sstep(0.010, 0.05, gd), sstep(0.35, 0.95, gn), sstep(0.02, 0.2, gi), sstep(0.5, 1.5, ga)])
    E = E * (cv2.erode(A0, np.ones((3, 3), np.uint8)) > 0) + sstep(0.5, 1.5, ga)
    E = np.clip(E, 0, 1)
    E *= stone_w ** 0.6
    sil = np.clip(sstep(0.5, 1.5, ga), 0, 1)

    k3 = np.ones((3, 3), np.uint8)
    kb = max(3, int(round(5 * S)) | 1)
    e_thin = cv2.erode(cv2.dilate(E, k3), k3) if False else E
    e2 = cv2.dilate(E, k3)
    e3 = cv2.dilate(E, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kb, kb)))
    pressure = warp(fbm(cy=30, cx=18, octaves=3, seed=12), P(8), 8, 5)
    L = np.where(pressure < 0.40, E, np.where(pressure < 0.58, e2, e3))
    L = np.maximum(L, cv2.dilate(sil, k3) * 0.85)
    L = blur(L, 0.55 * S + 0.25)
    L *= 0.55 + 0.45 * fbm(cy=40, cx=24, octaves=3, seed=13)

    # flying white (dry brush): gaps stream along the stroke direction
    sm = blur(E, 2.0 * S + 0.5)
    _, gx, gy = sobel_mag(sm)
    wv = (gx * gx) / (gx * gx + gy * gy + 1e-8)
    streak = streak_noise(wv, 77, length=46, width=1.7)
    dry = sstep(0.30, 0.80, warp(fbm(cy=7, cx=5, octaves=3, seed=15), P(50), 4, 6))
    gaps = sstep(0.46, 0.60, streak) * (0.18 + 0.82 * dry)
    L = L * (1 - gaps)

    # ---------------------------------------------------------------- texture strokes (hemp-fibre / axe-cut cun)
    lay = Layer(ss=2); ctx = lay.ctx
    nxs = blur(nrm[..., 0] * 2 - 1, 3 * S)
    shade = 1 - tone
    prob = (shade ** 2.2 + 0.02) * (A0 > 0) * (stone_w > 0.2)
    ys, xs = np.nonzero(prob > 0)
    pw = prob[ys, xs]; pw = pw / pw.sum()
    N = int(5200 * S * S)
    pick = rng.choice(len(ys), size=N, p=pw)
    for idx in pick:
        y0, x0 = ys[idx], xs[idx]
        lean = float(nxs[y0, x0]) * 0.55 + rng.normal(0, 0.12)
        ang = math.pi / 2 + lean
        ln = P(rng.uniform(8, 30))
        ex, ey = x0 + ln * math.cos(ang), y0 + ln * math.sin(ang)
        bend = rng.normal(0, ln * 0.12)
        nb = rng.integers(3, 6)
        w_total = P(rng.uniform(1.4, 3.8))
        a0 = rng.uniform(0.25, 0.6) * (0.4 + shade[y0, x0])
        for b in range(nb):
            off = (b - (nb - 1) / 2) * w_total / nb
            ox, oy = -math.sin(ang) * off, math.cos(ang) * off
            ctx.set_source_rgba(0, 0, 0, a0 * rng.uniform(0.45, 1.0))
            ctx.set_line_width(max(w_total / nb * 0.9, 0.5))
            ctx.move_to(x0 + ox, y0 + oy)
            t0 = rng.uniform(0.0, 0.25); t1 = rng.uniform(0.7, 1.0)
            cxp = (x0 + ex) / 2 + bend * math.cos(ang + 1.57); cyp = (y0 + ey) / 2 + bend * math.sin(ang + 1.57)
            ctx.curve_to(x0 + ox + (cxp - x0) * 0.9, y0 + oy + (cyp - y0) * 0.9, cxp + ox, cyp + oy,
                         x0 + ox + (ex - x0) * t1, y0 + oy + (ey - y0) * t1)
            ctx.stroke()
    tex = lay.array() * 1.0
    tex *= stone_w

    # pale flicks (flying-white highlights) on the ridges
    lay2 = Layer(ss=2); c2 = lay2.ctx
    prob2 = ((tone > 0.45) & (tone < 0.8) & (A0 > 0) & (stone_w > 0.3)).astype(np.float32)
    ys2, xs2 = np.nonzero(prob2)
    if len(ys2):
        for idx in rng.choice(len(ys2), size=int(3500 * S * S)):
            y0, x0 = ys2[idx], xs2[idx]
            ln = P(rng.uniform(8, 30)); ang = math.pi / 2 + rng.normal(0, 0.2)
            c2.set_source_rgba(0, 0, 0, rng.uniform(0.3, 0.8)); c2.set_line_width(P(rng.uniform(0.6, 1.4)))
            c2.move_to(x0, y0); c2.line_to(x0 + ln * math.cos(ang), y0 + ln * math.sin(ang)); c2.stroke()
    flick = lay2.array() * stone_w

    # ---------------------------------------------------------------- unfinished lower third
    U = sstep(1580, 1820, ydes + (fbm(cy=8, cx=5, octaves=3, seed=21) - 0.5) * 120)
    gapn = warp(fbm(cy=18, cx=11, octaves=4, seed=22), P(14), 8, 8)
    thr = 0.14 + 0.36 * U
    gap = (1 - sstep(thr - 0.03, thr + 0.03, gapn)) * (U > 0.03)
    bottom = 1 - sstep(1830, 1935, ydes + (fbm(cy=16, cx=8, octaves=3, seed=23) - 0.5) * 140)
    au_des = np.abs(xx / S - 576)
    limit = 288 - 150 * U ** 1.2                       # the lower third narrows inward as the arms feed it: no plinth
    taper = 1 - sstep(limit - 16, limit + 6, au_des)
    taper_soft = 1 - sstep(limit + 10, limit + 80, au_des)
    fillA = A0 * stone_w * (1 - gap) * (1 - 0.60 * U) * bottom * taper
    # loose half-finished brush outlines: doubled jittered contours with breaks, pale on the black cosmos
    E1 = warp(E, P(2.2), 14, 31); E2 = warp(E, P(3.4), 10, 32)
    E1 = cv2.dilate(E1, k3); E2 = E2
    breaks = sstep(0.36, 0.52, fbm(cy=30, cx=18, octaves=3, seed=33))
    sketch = np.maximum(E1 * 0.85, E2 * 0.6) * breaks
    sketch = blur(sketch, 0.5 * S + 0.2) * U * bottom * taper_soft
    # construction lines: long straight strokes that overshoot the contours
    lay3 = Layer(ss=2); c3 = lay3.ctx
    ey_, ex_ = np.nonzero((E > 0.5) & (ydes > 1540)[...] & (ydes < 1930))
    if len(ey_):
        for idx in rng.choice(len(ey_), size=int(40 * S * S) + 16):
            y0, x0 = ey_[idx], ex_[idx]
            choice = rng.random()
            if choice < 0.35: ang = math.pi / 2 + rng.normal(0, 0.05)
            elif choice < 0.6: ang = rng.normal(0, 0.05)
            else: ang = rng.choice([-1, 1]) * rng.uniform(0.6, 1.25)
            ln = P(rng.uniform(50, 230))
            c3.set_source_rgba(0, 0, 0, rng.uniform(0.2, 0.42)); c3.set_line_width(P(rng.uniform(0.4, 0.7)))
            c3.move_to(x0 - ln * 0.3 * math.cos(ang), y0 - ln * 0.3 * math.sin(ang))
            c3.line_to(x0 + ln * 0.7 * math.cos(ang), y0 + ln * 0.7 * math.sin(ang)); c3.stroke()
    construct = lay3.array() * sstep(1560, 1720, ydes) * bottom * taper_soft

    ink_line = np.clip(L * 0.95 + tex * 0.9, 0, 1)
    return dict(Lt_b=Lt_b, A=fillA, ink=ink_line, flick=flick, sketch=sketch, construct=construct,
                s_map=s_map, tid=tid, stone_w=stone_w, U=U, A0=A0, bottom=bottom, E=E)


if __name__ == '__main__':
    passdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'passes')
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join('.', 'output', 'prev_building.png')
    try:
        d = build(passdir)
    except FileNotFoundError as err:
        print(f"error: {err}", file=sys.stderr)
        sys.exit(1)
    Lt = np.full((H, W), 0.03, np.float32)
    Lt = Lt * (1 - d['A']) + d['Lt_b'] * d['A']
    Lt = Lt * (1 - d['ink'] * 0.95)
    Lt = screen(Lt, 0.4 * d['flick'] + 0.8 * d['sketch'] + 0.55 * d['construct'])
    save_preview(Lt, out)
    print('building ok')

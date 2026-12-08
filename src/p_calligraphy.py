"""Confident calligraphic brushwork drawn from the façade's analytic geometry: parabolic archivolts, the stepped
silhouette, drip flows. Dry-brush bristles with flying-white gaps. Also recess shading inside the portals."""
from common import *

PORTALS = [(0, 150, 330), (-196, 90, 170), (196, 90, 170)]


def top_profile(u):
    au = np.abs(u)
    tc = 1440 - 230 * (1 - np.minimum(au / 150.0, 1) ** 2)
    ts = 1470 - 75 * (1 - np.minimum(np.abs(au - 219) / 70.0, 1) ** 2)
    return np.where(au < 150, tc, ts)


def brush(ctx, pts, wmax, rng, alpha=0.9, dry=0.28, bristles=6, press=None):
    pts = np.asarray(pts, float)
    n = len(pts)
    if n < 4:
        return
    t = np.linspace(0, 1, n)
    d = np.gradient(pts, axis=0); L = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / L[:, None]
    base = 0.18 + 0.82 * np.sin(math.pi * np.clip(t, 0, 1)) ** 0.55
    if press is not None:
        base = base * press
    w = wmax * base * (1 + 0.22 * np.sin(t * rng.uniform(5, 14) + rng.uniform(0, 6)))
    stroke_poly(ctx, pts, w * 0.5, alpha * 0.9)
    for b in range(bristles):
        off = rng.uniform(-0.55, 0.55)
        p = pts + nrm * (off * w)[:, None]
        j = 0
        while j < n - 2:
            step = int(rng.integers(6, 36))
            if rng.random() > dry:
                seg = p[j:j + step + 1]
                ctx.set_source_rgba(0, 0, 0, alpha * rng.uniform(0.35, 0.95))
                ctx.set_line_width(max(w[min(j, n - 1)] / bristles * 1.5, 0.5 * S))
                ctx.move_to(*seg[0])
                for q in seg[1:]:
                    ctx.line_to(*q)
                ctx.stroke()
            j += step


def build():
    rng = np.random.default_rng(61)
    lay = Layer(ss=2); ctx = lay.ctx
    pale = Layer(ss=2); pctx = pale.ctx
    # archivolts (4 nested parabolas per portal)
    for (cx, w, h) in PORTALS:
        for k in range(4):
            wk = w - k * 24; hk = h - k * 30
            u = np.linspace(-1, 1, 160)
            pts = np.stack([P(576 + cx + u * wk / 2), P(1640 - hk * (1 - u * u))], 1)
            pts += rng.normal(0, P(0.25), pts.shape)
            # draw as two strokes (left leg->crown, crown->right leg) like a calligrapher would
            m = len(pts) // 2
            tgt = ctx if k == 0 else pctx
            brush(tgt, pts[:m + 4][::-1], P(7.5 - k * 1.2), rng, 0.95, dry=0.30)
            brush(tgt, pts[m - 4:], P(7.5 - k * 1.2), rng, 0.95, dry=0.30)
    # stepped silhouette across the top of the facade
    for (a, b, wd) in ((-288, -150, 9), (-150, 0, 11), (0, 150, 11), (150, 288, 9)):
        u = np.linspace(a, b, 120)
        pts = np.stack([P(576 + u), P(top_profile(u) + 2)], 1)
        brush(ctx, pts + rng.normal(0, P(0.3), pts.shape), P(wd), rng, 0.9, dry=0.35)
    # long vertical flows (melted-stone drips) down the piers between the portals
    for ux in (-98, 98, -255, 255, -40, 40, -140, 140):
        top = float(top_profile(np.array([ux]))[0]) + 18
        y1 = top + rng.uniform(120, 300)
        yy = np.linspace(top, y1, 90)
        xx = ux + 3 * np.sin(yy / 31.0 + rng.uniform(0, 6)) + np.linspace(0, rng.normal(0, 4), 90)
        brush(ctx, np.stack([P(576 + xx), P(yy)], 1), P(rng.uniform(3, 6)), rng, 0.7, dry=0.45, bristles=4)
    # axe-cut (da fu pi) flat-brush strokes fanning outward from the axis over the facade shadows
    for _ in range(330):
        ux = rng.uniform(-282, 282); vy = rng.uniform(1240, 1700)
        if vy < top_profile(np.array([ux]))[0] + 12:
            continue
        lean = (ux / 288.0) * 0.55 + rng.normal(0, 0.14)
        ang = math.pi / 2 + lean * (1 if rng.random() < 0.85 else -1)
        L = rng.uniform(26, 74)
        tt = np.linspace(0, 1, 50)
        bend = rng.normal(0, L * 0.10)
        px = ux + L * tt * math.cos(ang) + bend * np.sin(math.pi * tt) * -math.sin(ang)
        py = vy + L * tt * math.sin(ang) + bend * np.sin(math.pi * tt) * math.cos(ang)
        brush(ctx, np.stack([P(576 + px), P(py)], 1), P(rng.uniform(5, 13)), rng, rng.uniform(0.35, 0.8), dry=0.42, bristles=8)
    ink = lay.array()
    pale_a = pale.array()

    # recess shading inside the portals (analytic; deeper toward the centre of each nested arch)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    U = xx / S - 576; V = yy / S
    rec = np.zeros((H, W), np.float32)
    for (cx, w, h) in PORTALS:
        for k in range(4):
            wk = w - k * 24; hk = h - k * 30
            vt = 1640 - hk * (1 - np.clip((U - cx) / (wk / 2.0), -1, 1) ** 2)
            inside = (np.abs(U - cx) < wk / 2.0) & (V > vt)
            rec += 0.22 * inside.astype(np.float32)
    rec = blur(np.clip(rec, 0, 1), 1.2 * S)
    return ink, pale_a, rec


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'prev_cal.png')
    ink, pale_a, rec = build()
    save_preview(np.maximum(ink, rec * 0.5)[int(round(1100 * S)):int(round(2000 * S))], out)

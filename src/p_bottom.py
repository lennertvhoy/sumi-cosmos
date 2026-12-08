"""Bottom: molten gold singularity with a cross-shaped glint, two mirrored spiral arms of ink spray + dry-brush grain
that thicken into rough broken stones (loose half-finished outlines with overshooting construction lines).
Also the gold hairline thread up the axis and the vermilion seal (the only asymmetric element)."""
from common import *
from scipy.interpolate import splprep, splev

G = (576.0, 1972.0)


def arm_path():
    ctrl = [(576, 1972), (546, 1996), (492, 2000), (432, 1978), (380, 1934), (342, 1872), (330, 1806), (346, 1744),
            (384, 1700), (430, 1682)]
    pts = np.array(ctrl, float)
    tck, _ = splprep([pts[:, 0], pts[:, 1]], s=0, k=3)
    u = np.linspace(0, 1, 500)
    x, y = splev(u, tck)
    return np.stack([x, y], 1)


def rough_poly(rng, cx, cy, r, n=None):
    n = n or rng.integers(5, 9)
    ang = np.sort(rng.uniform(0, 2 * math.pi, n))
    rr = r * rng.uniform(0.62, 1.25, n)
    return np.stack([cx + rr * np.cos(ang), cy + rr * np.sin(ang) * rng.uniform(0.7, 1.0)], 1)


def arms():
    rng = np.random.default_rng(17)
    spray = Layer(ss=2); sc = spray.ctx
    line = Layer(ss=3); lc = line.ctx
    wash = Layer(ss=1); wc = wash.ctx
    path = arm_path()
    n = len(path)
    d = np.gradient(path, axis=0); ln = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    nx, ny = -d[:, 1] / ln, d[:, 0] / ln
    t = np.linspace(0, 1, n)
    width = 1.5 + 46 * t ** 1.7

    # ---- fine ink spray + dry-brush grain along the arm
    for i in range(0, n):
        k = int((1.1 - t[i]) * 15 * (0.3 + 1.0 * rng.random())) + 1
        for _ in range(k):
            off = rng.normal(0, width[i] * 0.45)
            px, py = path[i, 0] + nx[i] * off, path[i, 1] + ny[i] * off
            rad = rng.uniform(0.25, 1.1) * (1 + 1.4 * t[i])
            sc.set_source_rgba(0, 0, 0, rng.uniform(0.25, 0.9) * (1 - 0.5 * t[i]))
            sc.arc(P(px), P(py), P(rad), 0, 2 * math.pi); sc.fill()
    # dry-brush bristle strokes riding the arm (several parallel hairs with gaps)
    for rep in range(26):
        off0 = rng.uniform(-1, 1)
        a, b = sorted(rng.uniform(0, 1, 2))
        if b - a < 0.15:
            continue
        i0, i1 = int(a * (n - 1)), int(b * (n - 1))
        for bristle in range(rng.integers(3, 6)):
            off = off0 + rng.normal(0, 0.18)
            ptsb = np.stack([path[i0:i1, 0] + nx[i0:i1] * off * width[i0:i1] * 0.55,
                             path[i0:i1, 1] + ny[i0:i1] * off * width[i0:i1] * 0.55], 1)
            if len(ptsb) < 3:
                continue
            # break the stroke into dashes = flying white
            j = 0
            while j < len(ptsb) - 2:
                step = rng.integers(6, 30)
                if rng.random() < 0.72:
                    seg_ = ptsb[j:j + step]
                    lc.set_source_rgba(0, 0, 0, rng.uniform(0.2, 0.55)); lc.set_line_width(P(rng.uniform(0.4, 0.8)))
                    lc.move_to(P(seg_[0, 0]), P(seg_[0, 1]))
                    for q in seg_[1:]:
                        lc.line_to(P(q[0]), P(q[1]))
                    lc.stroke()
                j += step + rng.integers(2, 12)

    # ---- rough broken stones: loose half-finished brush outlines + overshooting construction lines
    ts = []
    tt = 0.30
    while tt < 1.02:
        ts.append(tt); tt += 0.012 + 0.02 * (1 - tt) * rng.random()
    for tt in ts:
        i = min(int(tt * (n - 1)), n - 1)
        r = 3.5 + 24 * ((tt - 0.28) / 0.74) ** 1.3 * rng.uniform(0.6, 1.3)
        off = rng.normal(0, width[i] * 0.55)
        cx_, cy_ = path[i, 0] + nx[i] * off, path[i, 1] + ny[i] * off
        poly = rough_poly(rng, cx_, cy_, r)
        m = len(poly)
        # soft wash on part of the stone (not complete)
        if rng.random() < 0.55:
            wc.set_source_rgba(0, 0, 0, rng.uniform(0.12, 0.34))
            wc.move_to(P(poly[0, 0]), P(poly[0, 1]))
            for q in poly[1:]:
                wc.line_to(P(q[0]), P(q[1]))
            wc.close_path(); wc.fill()
        for e in range(m):
            p0, p1 = poly[e], poly[(e + 1) % m]
            if rng.random() < 0.18:
                continue                                  # unfinished: edge omitted
            for rep in range(rng.integers(1, 3)):         # doubled, wobbling stroke
                j0 = p0 + rng.normal(0, r * 0.05, 2); j1 = p1 + rng.normal(0, r * 0.05, 2)
                lc.set_source_rgba(0, 0, 0, rng.uniform(0.55, 0.95)); lc.set_line_width(P(rng.uniform(0.7, 1.5)))
                lc.move_to(P(j0[0]), P(j0[1])); lc.line_to(P(j1[0]), P(j1[1])); lc.stroke()
            if rng.random() < 0.6:                         # construction line overshoot
                v = p1 - p0; L = np.hypot(*v) + 1e-9; v = v / L
                a_, b_ = rng.uniform(0.2, 0.7) * L, rng.uniform(0.2, 0.9) * L
                lc.set_source_rgba(0, 0, 0, rng.uniform(0.25, 0.5)); lc.set_line_width(P(0.45))
                lc.move_to(P(p0[0] - v[0] * a_), P(p0[1] - v[1] * a_)); lc.line_to(P(p1[0] + v[0] * b_), P(p1[1] + v[1] * b_)); lc.stroke()
        if r > 8 and rng.random() < 0.6:                   # hatching on one face
            for h in range(rng.integers(2, 6)):
                q0 = poly[0] + (poly[2 % m] - poly[0]) * rng.uniform(0.1, 0.9)
                lc.set_source_rgba(0, 0, 0, 0.4); lc.set_line_width(P(0.5))
                lc.move_to(P(q0[0]), P(q0[1])); lc.line_to(P(q0[0] + r * 0.5), P(q0[1] + r * 0.35)); lc.stroke()
    # ---- rubble field: the stones keep thickening and drift inward into the (unfinished) lower third of the building
    for _ in range(95):
        x = rng.uniform(300, 560); y = rng.uniform(1560, 1930)
        if x > 520 and y > 1900:
            continue
        depth = (y - 1560) / 370.0
        r = rng.uniform(14, 44) * (0.8 + 0.5 * (1 - abs(depth - 0.35)))
        poly = rough_poly(rng, x, y, r)
        m = len(poly)
        if rng.random() < 0.6:
            wc.set_source_rgba(0, 0, 0, rng.uniform(0.10, 0.30))
            wc.move_to(P(poly[0, 0]), P(poly[0, 1]))
            for q in poly[1:]:
                wc.line_to(P(q[0]), P(q[1]))
            wc.close_path(); wc.fill()
        for e in range(m):
            p0, p1 = poly[e], poly[(e + 1) % m]
            if rng.random() < 0.28:
                continue
            for rep in range(rng.integers(1, 3)):
                j0 = p0 + rng.normal(0, r * 0.05, 2); j1 = p1 + rng.normal(0, r * 0.05, 2)
                lc.set_source_rgba(0, 0, 0, rng.uniform(0.4, 0.85)); lc.set_line_width(P(rng.uniform(0.7, 1.6)))
                lc.move_to(P(j0[0]), P(j0[1])); lc.line_to(P(j1[0]), P(j1[1])); lc.stroke()
            if rng.random() < 0.28:
                v = p1 - p0; L = np.hypot(*v) + 1e-9; v = v / L
                a_, b_ = rng.uniform(0.15, 0.45) * L, rng.uniform(0.15, 0.55) * L
                lc.set_source_rgba(0, 0, 0, rng.uniform(0.2, 0.45)); lc.set_line_width(P(0.45))
                lc.move_to(P(p0[0] - v[0] * a_), P(p0[1] - v[1] * a_)); lc.line_to(P(p1[0] + v[0] * b_), P(p1[1] + v[1] * b_)); lc.stroke()
    return spray.array(), line.array(), blur(wash.array(), 0.6)


def gold_point():
    """returns an RGB-ish scalar gold intensity layer G (0..~1.5) incl. cross-shaped glint and the axis thread."""
    gx, gy = P(G[0]), P(G[1])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xx = xx + 0.5; yy = yy + 0.5
    r = np.hypot(xx - gx, yy - gy) / S
    g = 1.6 * np.exp(-(r / 4.5) ** 2) + 0.85 * np.exp(-(r / 16) ** 2) + 0.38 * np.exp(-(r / 55) ** 2) + 0.12 * np.exp(-(r / 160) ** 2)
    # cross-shaped glint: 4 tapering spikes (long vertical/horizontal, short diagonals)
    dx = (xx - gx) / S; dy = (yy - gy) / S
    spike = np.zeros_like(r)
    for (ang, L, wd) in ((0, 210, 1.7), (math.pi / 2, 260, 1.7), (math.pi / 4, 80, 1.1), (-math.pi / 4, 80, 1.1)):
        ca, sa = math.cos(ang), math.sin(ang)
        u = dx * ca + dy * sa; v = -dx * sa + dy * ca
        prof = np.exp(-(v / (wd * (1 + 2 * np.abs(u) / L))) ** 2) * np.exp(-np.abs(u) / (L * 0.45))
        spike += prof * (np.abs(u) < L)
    g = g + 0.95 * spike
    # hair-thin thread up the centre axis
    thread = np.zeros_like(g)
    colx = np.abs(xx - CX + 0.0) / S
    t = np.exp(-(colx / 0.7) ** 2) * (yy / S < G[1]) * (0.5 + 0.5 * sstep(0, 400, (G[1] - yy / S)) * 0 + 0.0)
    thread = t * (0.55 + 0.35 * np.exp(-((G[1] - yy / S) / 500)))
    return g, thread


def seal():
    rng = np.random.default_rng(31)
    lay = Layer(ss=3); c = lay.ctx
    carve = Layer(ss=3); k = carve.ctx
    cx, cy, sz = 982, 1916, 62.0
    ang = math.radians(-2.2)

    def tr(x, y):
        return (P(cx + (x * math.cos(ang) - y * math.sin(ang))), P(cy + (x * math.sin(ang) + y * math.cos(ang))))
    n = 40
    poly = []
    for q in range(n * 4):
        side, u = divmod(q, n); u = u / n * 2 - 1
        x, y = [(u, -1), (1, u), (-u, 1), (-1, -u)][side]
        poly.append((x * sz / 2 + rng.normal(0, 0.55), y * sz / 2 + rng.normal(0, 0.55)))
    c.set_source_rgba(0, 0, 0, 1)
    c.move_to(*tr(*poly[0]))
    for p in poly[1:]:
        c.line_to(*tr(*p))
    c.close_path(); c.fill()
    # abstract carved marks (reverse-cut: ground shows through)
    k.set_source_rgba(0, 0, 0, 1); k.set_line_cap(cairo.LINE_CAP_BUTT)
    marks = [((-16, -18), (16, -18), 4.0), ((0, -18), (0, 2), 4.0), ((-17, 2), (-3, 2), 3.2), ((6, -2), (18, 8), 3.4),
             ((-16, 14), (14, 14), 3.6), ((-10, 8), (-10, 22), 3.0), ((10, 14), (10, 24), 3.0), ((-22, -24), (-20, -24), 2.2)]
    for (a, b, w) in marks:
        k.set_line_width(P(w))
        k.move_to(*tr(*a)); k.line_to(*tr(*b)); k.stroke()
    k.set_line_width(P(2.4)); k.arc(*tr(11, -8), P(5.5), 0, 5.0); k.stroke()
    # irregular border nicks
    for _ in range(14):
        e = rng.integers(0, 4); u = rng.uniform(-1, 1) * sz / 2
        x, y = [(u, -sz / 2), (sz / 2, u), (u, sz / 2), (-sz / 2, u)][e]
        k.arc(*tr(x, y), P(rng.uniform(0.6, 1.6)), 0, 6.3); k.fill()
    m = lay.array(); carved = carve.array()
    return m, carved


def build():
    spray, line, wash = arms()
    g, thread = gold_point()
    sm, sc = seal()
    return dict(spray=spray, line=line, wash=wash, gold=g, thread=thread, seal=sm, carve=sc)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'prev_bottom.png')
    d = build()
    img = np.clip(d['spray'] + d['line'] + 0.4 * d['wash'] + 0.5 * d['gold'] + d['seal'] * 0.6, 0, 1)
    save_preview(img[int(round(1400 * S)):int(round(2048 * S))], out)
    print('bottom ok')

"""Tower transformation overlays. Along each spire's full height:
organic stone (painted elsewhere) -> spiral slots straighten into ruled hyperboloid/helicoid lines -> faceted planes
-> hairline geometric construction lines. Cross-faded by height s so there is no horizontal break.
Returns pale hairline alpha + soft facet-plane alpha layers."""
from common import *

N_FACET = 8


def ramp(s, a, b, c, d):
    """0 below a, rises to 1 at b, holds until c, falls to 0 at d."""
    return sstep(a, b, s) * (1 - sstep(c, d, s))


def tower_params(key, sgn):
    cx = 576 + sgn * TOWER_X[key]
    tb, tip = TB[key], TIP[key]
    return cx, tb, tip, RMAX[key]


def pt(cx, tb, tip, rmax, s, theta):
    R = rmax * tower_profile(s)
    return (P(cx + R * math.sin(theta)), P(tb - s * (tb - tip)), math.cos(theta))


def draw_tower(hair, fill, key, sgn, rng, crown_neighbors=None):
    cx, tb, tip, rmax = tower_params(key, sgn)
    hc, fc = hair.ctx, fill.ctx

    # ---- ruled hyperboloid / helicoid lines (two families) --------------------------------
    n_lines = 30
    pieces = 7
    for fam in (+1, -1):
        for k in range(n_lines):
            th0 = 2 * math.pi * k / n_lines + (0.0 if fam > 0 else math.pi / n_lines)
            # long chords: segments of growing twist, so the lattice straightens then turns into helicoids
            s_a = 0.24
            while s_a < 0.94:
                span = 0.15
                s_b = min(s_a + span, 0.96)
                twist = fam * (0.30 + 0.9 * sstep(0.35, 0.9, s_a))
                p1 = pt(cx, tb, tip, rmax, s_a, th0 + fam * 1.9 * (s_a - 0.24))
                p2 = pt(cx, tb, tip, rmax, s_b, th0 + fam * 1.9 * (s_a - 0.24) + twist * span / 0.15)
                for q in range(pieces):
                    t0 = q / pieces; t1 = (q + 1) / pieces
                    sa = s_a + (s_b - s_a) * (t0 + t1) / 2
                    w = ramp(sa, 0.25, 0.42, 0.80, 0.94)
                    if w < 0.02:
                        continue
                    xa = p1[0] + (p2[0] - p1[0]) * t0; ya = p1[1] + (p2[1] - p1[1]) * t0
                    xb = p1[0] + (p2[0] - p1[0]) * t1; yb = p1[1] + (p2[1] - p1[1]) * t1
                    vis = 0.5 * (p1[2] + p2[2])
                    a = w * (0.75 if vis > 0 else 0.28)
                    hc.set_source_rgba(0, 0, 0, a)
                    hc.set_line_width(P(0.55 if vis > 0 else 0.4))
                    hc.move_to(xa, ya); hc.line_to(xb, yb); hc.stroke()
                s_a += span * 0.62

    # ---- faceted planes (twisted prism, slow helicoid twist) --------------------------------
    ss = np.linspace(0.46, 0.97, 64)
    tw = 1.1
    for k in range(N_FACET):
        thl = lambda s, k=k: 2 * math.pi * k / N_FACET + tw * s + 0.3
        thr = lambda s, k=k: 2 * math.pi * (k + 1) / N_FACET + tw * s + 0.3
        L = [pt(cx, tb, tip, rmax, s, thl(s)) for s in ss]
        R_ = [pt(cx, tb, tip, rmax, s, thr(s)) for s in ss]
        mid_vis = math.cos(2 * math.pi * (k + 0.5) / N_FACET + 0.3)
        if mid_vis > -0.15:
            tone = 0.10 + 0.22 * max(0, math.cos(2 * math.pi * (k + 0.5) / N_FACET + 0.3 + 0.9))
            for j in range(len(ss) - 1):
                w = ramp(0.5 * (ss[j] + ss[j + 1]), 0.50, 0.62, 0.90, 0.99)
                if w < 0.02:
                    continue
                fc.set_source_rgba(0, 0, 0, tone * w * (0.85 + 0.3 * ((j // 8 + k) % 2)))
                fc.move_to(L[j][0], L[j][1]); fc.line_to(L[j + 1][0], L[j + 1][1])
                fc.line_to(R_[j + 1][0], R_[j + 1][1]); fc.line_to(R_[j][0], R_[j][1]); fc.close_path(); fc.fill()
        # facet edges as hairlines
        if L[0][2] > -0.1:
            for j in range(len(ss) - 1):
                w = ramp(0.5 * (ss[j] + ss[j + 1]), 0.50, 0.60, 0.94, 1.0)
                if w < 0.02:
                    continue
                hc.set_source_rgba(0, 0, 0, w * 0.85); hc.set_line_width(P(0.8))
                hc.move_to(L[j][0], L[j][1]); hc.line_to(L[j + 1][0], L[j + 1][1]); hc.stroke()
        # triangulating diagonals inside each facet band (faceting of the planes)
        for band in range(6):
            sa = 0.52 + 0.075 * band; sb = sa + 0.075
            if sb > 0.97 or mid_vis < -0.1:
                continue
            w = ramp(0.5 * (sa + sb), 0.50, 0.62, 0.90, 0.99)
            pa = pt(cx, tb, tip, rmax, sa, thl(sa)); pb = pt(cx, tb, tip, rmax, sb, thr(sb))
            hc.set_source_rgba(0, 0, 0, w * 0.55); hc.set_line_width(P(0.45))
            hc.move_to(pa[0], pa[1]); hc.line_to(pb[0], pb[1]); hc.stroke()

    # ---- hairline geometric construction (mathematical drawing) ---------------------------------
    for j in range(14):
        s = 0.70 + 0.30 * j / 13.0
        w = ramp(s, 0.70, 0.82, 0.99, 1.0)
        R = rmax * tower_profile(s)
        y = tb - s * (tb - tip)
        if R * S < 0.6:
            continue
        # horizontal section rings (front half solid, back half faint)
        for half, al in ((0, 0.9), (1, 0.35)):
            pts = []
            for u in np.linspace(0, math.pi, 28):
                th = u + half * math.pi
                pts.append((P(cx + R * math.cos(th)), P(y + 0.16 * R * math.sin(th))))
            hair.ctx.set_source_rgba(0, 0, 0, w * al * 0.8); hair.ctx.set_line_width(P(0.5))
            hair.ctx.move_to(*pts[0])
            for p in pts[1:]:
                hair.ctx.line_to(*p)
            hair.ctx.stroke()
    # construction circles whose diameters span the spindle, chained up the axis
    for s in (0.74, 0.80, 0.86, 0.92):
        R = rmax * tower_profile(s); y = tb - s * (tb - tip)
        w = ramp(s, 0.70, 0.80, 0.99, 1.0)
        hc.set_source_rgba(0, 0, 0, w * 0.55); hc.set_line_width(P(0.45))
        hc.arc(P(cx), P(y), P(R), 0, 2 * math.pi); hc.stroke()
        hc.move_to(P(cx - R * 1.35), P(y)); hc.line_to(P(cx + R * 1.35), P(y)); hc.stroke()   # extended baseline
    # X diagonals + axis
    for (sa, sb) in ((0.70, 0.88), (0.76, 0.94)):
        for sg in (-1, 1):
            Ra = rmax * tower_profile(sa); Rb = rmax * tower_profile(sb)
            hc.set_source_rgba(0, 0, 0, 0.5); hc.set_line_width(P(0.45))
            hc.move_to(P(cx + sg * Ra), P(tb - sa * (tb - tip))); hc.line_to(P(cx - sg * Rb), P(tb - sb * (tb - tip))); hc.stroke()
    for q in range(40):
        s0 = 0.70 + 0.30 * q / 40; s1 = 0.70 + 0.30 * (q + 1) / 40
        w = ramp(s0, 0.70, 0.80, 0.99, 1.0)
        hc.set_source_rgba(0, 0, 0, w * 0.7); hc.set_line_width(P(0.5))
        hc.move_to(P(cx), P(tb - s0 * (tb - tip))); hc.line_to(P(cx), P(tb - s1 * (tb - tip))); hc.stroke()
    # silhouette hairline of the spindle once the stone body has dissolved
    for side in (-1, 1):
        for q in range(60):
            s0 = 0.34 + 0.66 * q / 60; s1 = 0.34 + 0.66 * (q + 1) / 60
            w = sstep(0.34, 0.66, s0)
            R0 = rmax * tower_profile(s0); R1 = rmax * tower_profile(s1)
            hc.set_source_rgba(0, 0, 0, w * 0.75); hc.set_line_width(P(0.65))
            hc.move_to(P(cx + side * R0), P(tb - s0 * (tb - tip))); hc.line_to(P(cx + side * R1), P(tb - s1 * (tb - tip))); hc.stroke()


def build():
    rng = np.random.default_rng(5)
    hair = Layer(ss=3); fill = Layer(ss=2)
    for key in ('o', 'i'):
        for sgn in (-1, 1):
            draw_tower(hair, fill, key, sgn, rng)
    draw_tower(hair, fill, 'c', 1, rng)
    return hair.array(), fill.array()


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'prev_towers.png')
    h, f = build()
    img = np.clip(0.9 * h + 0.5 * f, 0, 1)
    save_preview(img[int(round(250 * S)):int(round(1100 * S))], out)
    print('towers ok')

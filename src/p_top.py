"""Top: hairline sacred geometry in radial symmetry above the central crown, densest linework in the image.
Metatron's Cube, two mirrored golden spirals, concentric armillary rings, radial spokes, fading into stars."""
from common import *
import itertools

C0 = (576.0, 150.0)


def circle(ctx, cx, cy, r, w, a):
    ctx.set_source_rgba(0, 0, 0, a); ctx.set_line_width(P(w))
    ctx.new_sub_path(); ctx.arc(P(cx), P(cy), P(r), 0, 2 * math.pi); ctx.stroke()


def seg(ctx, p, q, w, a):
    ctx.set_source_rgba(0, 0, 0, a); ctx.set_line_width(P(w))
    ctx.move_to(P(p[0]), P(p[1])); ctx.line_to(P(q[0]), P(q[1])); ctx.stroke()


def ellipse(ctx, cx, cy, a, b, rot, w, al, n=160):
    ctx.set_source_rgba(0, 0, 0, al); ctx.set_line_width(P(w))
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        x = a * math.cos(t); y = b * math.sin(t)
        X_ = cx + x * math.cos(rot) - y * math.sin(rot); Y_ = cy + x * math.sin(rot) + y * math.cos(rot)
        (ctx.move_to if i == 0 else ctx.line_to)(P(X_), P(Y_))
    ctx.stroke()


def build():
    lay = Layer(ss=3); ctx = lay.ctx
    cx, cy = C0
    # --- Metatron's Cube: 13 circles (fruit of life) + all 78 connecting lines
    r = 27.0; d = 2 * r
    centres = [(cx, cy)]
    for k in range(6):
        th = math.pi / 6 + k * math.pi / 3
        centres.append((cx + d * math.cos(th), cy + d * math.sin(th)))
    for k in range(6):
        th = math.pi / 6 + k * math.pi / 3
        centres.append((cx + 2 * d * math.cos(th), cy + 2 * d * math.sin(th)))
    for (x, y) in centres:
        circle(ctx, x, y, r, 0.7, 0.9)
    for p, q in itertools.combinations(centres, 2):
        seg(ctx, p, q, 0.5, 0.62)
    # enclosing circles and hexagram/hexagon scaffolding
    circle(ctx, cx, cy, 2 * d + r, 0.9, 0.95)
    circle(ctx, cx, cy, 2 * d + r + 6, 0.4, 0.6)
    circle(ctx, cx, cy, 2 * d, 0.4, 0.5)
    # --- concentric armillary rings
    radii = [158, 174, 192, 214, 236, 262, 292, 326]
    for i, R in enumerate(radii):
        circle(ctx, cx, cy, R, 0.55 + (0.3 if i % 3 == 0 else 0), 0.85 if i % 3 == 0 else 0.55)
    for R in (168, 203, 249):                         # tick rings (graduated bands)
        for k in range(120):
            th = 2 * math.pi * k / 120
            L = 5 if k % 10 == 0 else 2.2
            seg(ctx, (cx + R * math.cos(th), cy + R * math.sin(th)),
                (cx + (R + L) * math.cos(th), cy + (R + L) * math.sin(th)), 0.35, 0.7)
    # armillary great circles: tilted ellipses sharing the centre
    for rot_deg in (0, 30, 60, 90, 120, 150):
        for tilt in (68, 46, 22):
            ellipse(ctx, cx, cy, 236, 236 * math.cos(math.radians(tilt)), math.radians(rot_deg), 0.45, 0.55)
    ellipse(ctx, cx, cy, 292, 292 * 0.14, 0, 0.7, 0.8)          # equatorial ring seen edge-on
    ellipse(ctx, cx, cy, 326, 326 * 0.10, 0, 0.5, 0.6)
    # radial spokes, 24-fold
    for k in range(48):
        th = 2 * math.pi * k / 48
        r0 = 2 * d + r + 8; r1 = 326 if k % 2 == 0 else 262
        seg(ctx, (cx + r0 * math.cos(th), cy + r0 * math.sin(th)), (cx + r1 * math.cos(th), cy + r1 * math.sin(th)), 0.35, 0.5)
    # star polygons {12/5} and {12/4}
    for step, R, al in ((5, 192, 0.6), (4, 214, 0.45), (7, 236, 0.4)):
        for k in range(9):
            a1 = 2 * math.pi * k / 12; a2 = 2 * math.pi * ((k + step) % 12) / 12
            seg(ctx, (cx + R * math.cos(a1), cy + R * math.sin(a1)), (cx + R * math.cos(a2), cy + R * math.sin(a2)), 0.4, al)
    # --- two mirrored golden spirals (log spiral, growth phi per quarter turn) with their golden-square scaffolding
    for sgn in (1, -1):
        pts = []
        for th in np.linspace(0, 3.6 * math.pi, 600):
            rr = 7.0 * PHI ** (2 * th / math.pi)
            pts.append((cx + sgn * rr * math.cos(th - math.pi / 2), cy + rr * math.sin(th - math.pi / 2)))
        ctx.set_source_rgba(0, 0, 0, 0.95); ctx.set_line_width(P(1.35))
        ctx.move_to(P(pts[0][0]), P(pts[0][1]))
        for p in pts[1:]:
            ctx.line_to(P(p[0]), P(p[1]))
        ctx.stroke()
        # golden squares
        side = 7.0 * 1.0 * PHI ** 2
        x, y = cx, cy; dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        sq = 6.0
        px, py = cx, cy
        for k in range(9):
            dx, dy = dirs[k % 4]
            s_ = sq * PHI ** k
            nx, ny = px + sgn * dx * s_, py + dy * s_
            seg(ctx, (px, py), (nx, ny), 0.4, 0.55)
            px, py = nx, ny
    # nodes (small dots) at ring/spoke intersections near the top edge -> the geometry dissolves into stars
    rng = np.random.default_rng(9)
    for k in range(260):
        R = rng.choice(radii); th = rng.uniform(math.pi, 2 * math.pi)
        x = cx + R * math.cos(th); y = cy + R * math.sin(th)
        if y < 110:
            ctx.set_source_rgba(0, 0, 0, rng.uniform(0.5, 1)); ctx.arc(P(x), P(y), P(rng.uniform(0.5, 1.6)), 0, 6.28); ctx.fill()
    a = lay.array()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ydes = yy / S
    fade_top = 0.12 + 0.88 * sstep(0, 135, ydes)                 # fades into stars at the top edge
    fade_low = 1 - sstep(305, 395, ydes)                         # rings dissolve before reaching the crown
    return a * fade_top * fade_low


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join('.', 'output', 'prev_top.png')
    a = build()
    save_preview(a[0:int(round(460 * S))], out)
    print('top ok')

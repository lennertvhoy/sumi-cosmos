"""Compose the full sumi-e cosmos painting from Blender render passes.

Usage:
    python3 src/compose.py [PASSDIR] [OUT] [--scale S]
    SUMI_S=1.0 python3 src/compose.py ./output/passes ./output/sagrada-sumi-cosmos.png
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

PAPER = (0.945, 0.915, 0.845)
INK = (0.012, 0.013, 0.020)
GOLD = (1.0, 0.72, 0.26)
VERMILION = (0.78, 0.12, 0.08)


def mirror_horizontal(a):
    """Mirror the left half onto the right half for bilateral architectural symmetry."""
    w = a.shape[1]
    h = w // 2
    res = a.copy()
    res[:, w - h:] = a[:, :h][:, ::-1]
    return res


def grade_sumi_image(Lt, gold=None, thread=None, seal=None, carve=None, fib=None, pig=None, edge=None):
    """Apply paper fibre, parchment-to-blue-black ink grading, gold screen glow, and vermilion seal."""
    import numpy as np

    Lt = np.asarray(Lt, dtype=np.float32)
    h, w = Lt.shape
    paper = np.array(PAPER, np.float32)
    ink = np.array(INK, np.float32)
    gold_col = np.array(GOLD, np.float32)
    vermilion = np.array(VERMILION, np.float32)

    if fib is not None:
        t = np.clip((Lt - 0.12) / (0.5 - 0.12), 0.0, 1.0)
        s = t * t * (3.0 - 2.0 * t)
        Lt = np.clip(Lt * (0.93 + 0.14 * np.asarray(fib, dtype=np.float32) * s), 0.0, 1.0)
    else:
        Lt = np.clip(Lt, 0.0, 1.0)

    rgb = ink[None, None, :] + (paper - ink)[None, None, :] * (Lt[..., None] ** 0.96)
    rgb[..., 2] += 0.010 * (1.0 - Lt)                       # ink leans blue-black

    if gold is not None:
        g = np.clip(np.asarray(gold, dtype=np.float32), 0.0, 2.2)
        core = np.clip(g - 1.0, 0.0, 1.2)
        rgb = 1.0 - (1.0 - rgb) * (1.0 - gold_col[None, None, :] * np.clip(g, 0.0, 1.0)[..., None])
        rgb = 1.0 - (1.0 - rgb) * (1.0 - np.array([1.0, 0.95, 0.80], np.float32)[None, None, :] * core[..., None] * 0.9)

    if thread is not None:
        thr = np.clip(np.asarray(thread, dtype=np.float32), 0.0, 1.0)
        rgb = 1.0 - (1.0 - rgb) * (1.0 - gold_col[None, None, :] * thr[..., None] * 0.75)

    if seal is not None:
        seal_a = np.asarray(seal, dtype=np.float32)
        carve_a = np.zeros((h, w), np.float32) if carve is None else np.asarray(carve, dtype=np.float32)
        sm = np.clip(seal_a * (1.0 - np.clip(carve_a * 1.3, 0.0, 1.0)), 0.0, 1.0)
        pig_a = np.ones((h, w), np.float32) if pig is None else np.asarray(pig, dtype=np.float32)
        edge_a = np.ones((h, w), np.float32) if edge is None else np.asarray(edge, dtype=np.float32)
        red = vermilion[None, None, :] * (pig_a * edge_a)[..., None]
        rgb = rgb * (1.0 - sm[..., None]) + red * sm[..., None]

    return np.clip(rgb, 0.0, 1.0).astype(np.float32)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description='Compose the Sagrada Familia sumi-e cosmos painting from Blender render passes.'
    )
    parser.add_argument(
        'passdir',
        nargs='?',
        default='./output/passes',
        help='Directory containing Blender render passes (light, normal, depth, ao, id, oid PNGs). Default: ./output/passes',
    )
    parser.add_argument(
        'out',
        nargs='?',
        default='./output/sagrada-sumi-cosmos.png',
        help='Output PNG path. Default: ./output/sagrada-sumi-cosmos.png',
    )
    parser.add_argument(
        '--scale',
        type=float,
        default=None,
        help='Canvas resolution scale factor (1.0 -> 1152x2048, 2.0 -> 2304x4096). Overrides SUMI_S.',
    )
    return parser.parse_args(argv)


def main(passdir='./output/passes', out='./output/sagrada-sumi-cosmos.png'):
    import cv2
    import numpy as np
    from common import H, P, S, W, blur, check_passes, fbm, screen, sstep, vnoise, warp

    check_passes(passdir)
    import p_bottom
    import p_building
    import p_calligraphy
    import p_cosmos
    import p_crowns
    import p_top
    import p_towers

    Lt, clouds = p_cosmos.build()
    bd = p_building.build(passdir)
    A = bd['A']
    Lt = Lt * (1 - A) + bd['Lt_b'] * A
    cal, cal_pale, rec = p_calligraphy.build()
    # wet-on-wet stains with tide lines (pooled ink in the washes)
    st = warp(fbm(cy=9, cx=6, octaves=4, seed=71), P(30), 5, 72)
    pool = sstep(0.52, 0.58, st) * (0.45 + 0.55 * fbm(cy=40, cx=26, octaves=2, seed=73))
    tide = np.clip(blur(sstep(0.52, 0.58, st), 1.2 * S) - blur(sstep(0.52, 0.58, st), 4.5 * S), 0, 1)
    Lt = Lt * (1 - np.clip(A * 1.4, 0, 1) * (0.24 * blur(pool, 1.5 * S) + 0.30 * tide))
    Lt = Lt * (1 - 0.85 * rec * A)                                      # portal recesses deepen into ink
    ink_all = np.clip(np.maximum(bd['ink'], cal * 1.0), 0, 1)
    Lt = Lt * (1 - 0.93 * ink_all * np.clip(A * 1.5, 0, 1))
    bleed = blur(ink_all * A, 2.4 * S + 0.5) * (0.35 + 0.65 * fbm(cy=20, cx=12, octaves=3, seed=75))
    Lt = Lt * (1 - 0.32 * np.clip(bleed * 1.8, 0, 1))                  # ink diffuses into the wet paper
    Lt = screen(Lt, 0.62 * cal_pale * np.clip(A * 1.2, 0, 1))
    Lt = screen(Lt, 0.78 * cal * (1 - np.clip(A * 1.5, 0, 1)) * bd['bottom'] * sstep(1560, 1720, np.mgrid[0:H, 0:W][0] / S))   # same strokes, pale, where the stone is missing
    Lt = screen(Lt, 0.6 * bd['sketch'] + 0.4 * bd['construct'] + 0.5 * bd['flick'] * A)

    th_h, th_f = p_towers.build()
    ch, info = p_crowns.build()
    tp = p_top.build()
    bt = p_bottom.build()
    pen = np.clip(0.85 * th_h + 0.9 * ch + 0.9 * tp, 0, 1)
    Lt = screen(Lt, 0.5 * th_f)
    Lt = screen(Lt, pen)
    Lt = screen(Lt, 0.26 * blur(np.clip(ch + tp + th_h, 0, 1), 3.2 * S + 0.5))
    Lt = screen(Lt, 0.07 * blur(np.clip(ch, 0, 1), 14 * S + 1))             # faint pen glow
    Lt = screen(Lt, 0.82 * bt['spray'] + 0.82 * bt['line'] + 0.26 * bt['wash'])

    Lt = mirror_horizontal(Lt)
    gold = mirror_horizontal(bt['gold']); thread = mirror_horizontal(bt['thread'])

    # paper fibre shows only where paper is bare (washes, stones, lines)
    fib = 0.5 * vnoise((H, W), H / (2.4 * S), W / (60 * S), 4) + 0.5 * vnoise((H, W), H / (60 * S), W / (2.4 * S), 5)
    fib = mirror_horizontal(fib)
    pig = 0.82 + 0.18 * fbm(cy=60, cx=60, octaves=3, seed=44)
    edge = 0.92 + 0.08 * fbm(cy=300, cx=300, octaves=2, seed=45)
    img = grade_sumi_image(Lt, gold=gold, thread=thread, seal=bt['seal'], carve=bt['carve'], fib=fib, pig=pig, edge=edge)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    cv2.imwrite(out, (img[..., ::-1] * 255 + 0.5).astype(np.uint8))
    print('wrote', out, img.shape)


def cli(argv=None):
    args = parse_args(argv)
    if args.scale is not None:
        os.environ['SUMI_S'] = str(args.scale)
    try:
        main(args.passdir, args.out)
    except FileNotFoundError as err:
        print(f"error: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    cli()

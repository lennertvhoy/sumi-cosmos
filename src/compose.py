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

    PAPER = np.array([0.945, 0.915, 0.845], np.float32)
    INK = np.array([0.012, 0.013, 0.020], np.float32)
    GOLD = np.array([1.0, 0.72, 0.26], np.float32)
    VERMILION = np.array([0.78, 0.12, 0.08], np.float32)

    def mirror(a):
        h = W // 2
        res = a.copy()
        res[:, W - h:] = a[:, :h][:, ::-1]
        return res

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

    Lt = mirror(Lt)
    gold = mirror(bt['gold']); thread = mirror(bt['thread'])

    # paper fibre shows only where paper is bare (washes, stones, lines)
    fib = 0.5 * vnoise((H, W), H / (2.4 * S), W / (60 * S), 4) + 0.5 * vnoise((H, W), H / (60 * S), W / (2.4 * S), 5)
    fib = mirror(fib)
    Lt = np.clip(Lt * (0.93 + 0.14 * fib * sstep(0.12, 0.5, Lt)), 0, 1)

    rgb = INK[None, None, :] + (PAPER - INK)[None, None, :] * (Lt[..., None] ** 0.96)
    rgb[..., 2] += 0.010 * (1 - Lt)                       # ink leans blue-black
    # gold: singularity + hair-thin axis thread
    g = np.clip(gold, 0, 2.2)
    core = np.clip(g - 1.0, 0, 1.2)
    rgb = 1 - (1 - rgb) * (1 - GOLD[None, None, :] * np.clip(g, 0, 1)[..., None])
    rgb = 1 - (1 - rgb) * (1 - np.array([1.0, 0.95, 0.80])[None, None, :] * core[..., None] * 0.9)
    rgb = 1 - (1 - rgb) * (1 - GOLD[None, None, :] * np.clip(thread, 0, 1)[..., None] * 0.75)
    # vermilion seal: only asymmetric element
    pig = 0.82 + 0.18 * fbm(cy=60, cx=60, octaves=3, seed=44)
    sm = np.clip(bt['seal'] * (1 - np.clip(bt['carve'] * 1.3, 0, 1)), 0, 1)
    edge = 0.92 + 0.08 * fbm(cy=300, cx=300, octaves=2, seed=45)
    red = VERMILION[None, None, :] * (pig * edge)[..., None]
    rgb = rgb * (1 - sm[..., None]) + red * sm[..., None]
    img = np.clip(rgb, 0, 1)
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

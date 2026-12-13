"""Lightweight deterministic postprocessing regression tests for sumi-cosmos.

Runs without Blender, OpenCV, or PyCairo (requires only stdlib + NumPy + Pillow).
Generates a deterministic 64x64 synthetic relief luminance input (and round-trips it
through a metadata-stripped PNG), executes the compositor's bilateral mirroring and
sumi-e toning/gold/vermilion-seal grading, and asserts output dimensions, valid value
ranges, deterministic repeatability, and ink-coverage bounds.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

import compose


def _make_synthetic_inputs(size: int = 64):
    """Build deterministic 64x64 synthetic pass masks mimicking spire silhouette, ink, gold, and seal."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / float(size - 1)
    v = yy / float(size - 1)

    # Central parabolic spire silhouette (dark ink body against warm cosmos/parchment background).
    dist_x = np.abs(u - 0.5)
    spire_mask = (dist_x < (0.06 + 0.24 * np.clip((v - 0.12) / 0.78, 0.0, 1.0))) & (v >= 0.12) & (v <= 0.90)
    # Luminance field: parchment sky (0.72..0.92) + dark ink spire strokes (0.04..0.28).
    Lt = (0.76 + 0.14 * np.sin(np.pi * u) * np.cos(np.pi * (v - 0.3))).astype(np.float32)
    Lt = np.where(spire_mask, 0.08 + 0.16 * (dist_x / 0.30), Lt).astype(np.float32)
    Lt = np.clip(Lt, 0.0, 1.0)

    # Deterministic anisotropic fibre texture.
    rng = np.random.default_rng(42)
    fib = rng.random((size, size), dtype=np.float32)

    # Gold singularity at lower center + hair-thin central axis thread.
    r2 = (u - 0.5) ** 2 + (v - 0.78) ** 2
    gold = (1.6 * np.exp(-r2 / 0.0025)).astype(np.float32)
    thread = (np.abs(u - 0.5) < (1.0 / size)).astype(np.float32) * 0.6

    # Asymmetric vermilion hanko seal in bottom-right corner.
    seal = ((u >= 0.78) & (u <= 0.91) & (v >= 0.80) & (v <= 0.93)).astype(np.float32)
    carve = ((u >= 0.82) & (u <= 0.87) & (v >= 0.84) & (v <= 0.89)).astype(np.float32) * 0.5

    return Lt, fib, gold, thread, seal, carve


class PostprocessRegressionTests(unittest.TestCase):
    def test_synthetic_64x64_png_roundtrip_and_postprocess_invariants(self):
        Lt, fib, gold, thread, seal, carve = _make_synthetic_inputs(64)

        # Round-trip the synthetic input through a metadata-stripped 8-bit PNG fixture.
        with tempfile.TemporaryDirectory(prefix="sumi-reg-") as td:
            in_png = Path(td) / "synthetic_relief_64.png"
            out_png = Path(td) / "graded_64.png"

            Image.fromarray((Lt * 255.0 + 0.5).astype(np.uint8), mode="L").save(in_png, format="PNG")
            with Image.open(in_png) as reloaded:
                self.assertEqual(reloaded.size, (64, 64))
                self.assertEqual(reloaded.info, {})  # metadata-stripped PNG
                Lt_loaded = np.asarray(reloaded, dtype=np.float32) / 255.0

            Lt_sym = compose.mirror_horizontal(Lt_loaded)
            fib_sym = compose.mirror_horizontal(fib)
            gold_sym = compose.mirror_horizontal(gold)
            thread_sym = compose.mirror_horizontal(thread)

            # Bilateral symmetry check on mirrored channels.
            self.assertTrue(np.array_equal(Lt_sym[:, :32], Lt_sym[:, 32:][:, ::-1]))

            # Deterministic grading run #1 and run #2 must be bit-identical.
            img_a = compose.grade_sumi_image(
                Lt_sym, gold=gold_sym, thread=thread_sym, seal=seal, carve=carve, fib=fib_sym
            )
            img_b = compose.grade_sumi_image(
                Lt_sym, gold=gold_sym, thread=thread_sym, seal=seal, carve=carve, fib=fib_sym
            )

            self.assertEqual(img_a.shape, (64, 64, 3))
            self.assertEqual(img_a.dtype, np.float32)
            self.assertTrue(np.all(np.isfinite(img_a)))
            self.assertGreaterEqual(float(img_a.min()), 0.0)
            self.assertLessEqual(float(img_a.max()), 1.0)
            self.assertTrue(np.array_equal(img_a, img_b))

            # Quantize to 8-bit PNG and verify saved dimensions and value range.
            rgb_u8 = (img_a * 255.0 + 0.5).astype(np.uint8)
            Image.fromarray(rgb_u8, mode="RGB").save(out_png, format="PNG")
            with Image.open(out_png) as out_im:
                self.assertEqual(out_im.size, (64, 64))
                self.assertEqual(out_im.mode, "RGB")
                out_arr = np.asarray(out_im, dtype=np.uint8)
                self.assertEqual(out_arr.shape, (64, 64, 3))
                self.assertEqual(int(out_arr.min()) >= 0 and int(out_arr.max()) <= 255, True)

            # Deterministic ink-coverage bounds (Rec.709 luminance).
            luma = 0.2126 * img_a[..., 0] + 0.7152 * img_a[..., 1] + 0.0722 * img_a[..., 2]
            ink_coverage = float((luma < 0.35).mean())
            paper_coverage = float((luma > 0.65).mean())
            self.assertGreater(ink_coverage, 0.20, f"ink coverage too low: {ink_coverage:.3f}")
            self.assertLess(ink_coverage, 0.45, f"ink coverage too high: {ink_coverage:.3f}")
            self.assertGreater(paper_coverage, 0.45, f"parchment coverage too low: {paper_coverage:.3f}")

            # Verify sumi blue-black ink tint in the dark spire core (B > R).
            spire_px = img_a[32, 30]
            self.assertGreater(float(spire_px[2]), float(spire_px[0]), "ink should lean blue-black")

            # Verify vermilion seal border dominance (R >> B) and carved cutout revealing parchment.
            seal_border_px = img_a[51, 51]
            self.assertGreater(float(seal_border_px[0]), 0.70, "vermilion seal border should have strong red channel")
            self.assertLess(float(seal_border_px[2]), 0.12, "vermilion seal border should suppress blue channel")
            seal_carved_px = img_a[55, 53]
            self.assertGreater(float(seal_carved_px[2]), float(seal_border_px[2]) + 0.20,
                               "reverse-carved cutout should reveal parchment under vermilion")

            # Verify gold singularity core is brighter and warm-tinted relative to dark spire ink.
            gold_px = img_a[50, 32]
            self.assertGreater(float(gold_px[0]), 0.90)
            self.assertGreater(float(gold_px[0]), float(gold_px[2]))

    def test_published_pass_images_exist_and_share_aligned_dimensions(self):
        pass_dir = REPO_ROOT / "docs" / "assets" / "passes"
        pass_files = [
            "01-structural-relief.webp",
            "02-sumi-ink-cosmos.webp",
            "03-gold-leaf-celestial.webp",
            "04-final-composition.webp",
        ]
        sizes = []
        for name in pass_files:
            path = pass_dir / name
            self.assertTrue(path.is_file(), f"missing pass image: {path}")
            with Image.open(path) as im:
                sizes.append(im.size)
        self.assertEqual(len(set(sizes)), 1, f"aligned pass images must share identical dimensions, got {sizes}")


if __name__ == "__main__":
    unittest.main()

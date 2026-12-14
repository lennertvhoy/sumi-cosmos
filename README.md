# sumi-cosmos

A headless Blender and Python pipeline that transforms a 3D relief inspired by the Sagrada Família's Nativity façade into a 4K procedural Japanese ink-wash (*sumi-e*) painting.

Every pixel is synthesized from code with deterministic seeds across 2 execution steps (Blender 3D relief → Python compositor), visualized across 4 progressive render passes (01 Relief → 02 Ink & Cosmos → 03 Celestial & Gold → 04 Final): Step 1 renders six 16-bit orthographic geometry passes in Blender, and Step 2 runs the Python compositor (`pycairo`, `NumPy`, `SciPy`, `OpenCV`) to paint and blend seven procedural layers up to 4K vertical (`2304 × 4096`). Separating 3D relief lighting from 2D Python compositing keeps geometry deterministic while letting you iterate on ink washes, brushwork, and paper texture in seconds without re-rendering Blender. Every visual layer stays independently inspectable and reproducible from fixed seeds. Jump to [Quick start](#quick-start) to render your own or preview individual layers without Blender.

<p align="center">
  <a href="assets/sagrada-sumi-cosmos.webp">
    <img src="assets/sagrada-sumi-cosmos.webp" alt="Sagrada Sumi Cosmos — full 2304x4096 procedural ink-and-cosmos render" width="460" />
  </a>
</p>

<p align="center">
  <em>Full 4K vertical composition (2304 × 4096, 4K 9:16 rendered at <code>--scale 2.0</code>). Click the image to inspect at native resolution, or open the <a href="https://lennertvhoy.github.io/sumi-cosmos/">interactive pass explorer</a> (with a 2.5-minute spoken audio walkthrough and synchronized pixel inspector).</em>
</p>

---

## Detail Studies

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="assets/detail-sacred-geometry.webp">
        <img src="assets/detail-sacred-geometry.webp" alt="Detail crop — Metatron's Cube, armillary rings, golden spirals, and Kepler nested Platonic crowns" width="100%" />
      </a>
      <br />
      <strong>Sacred Geometry &amp; Kepler Platonic Crowns</strong>
      <br />
      <sub><code>p_top.py</code> + <code>p_crowns.py</code> + <code>p_cosmos.py</code>: Metatron's Cube (13 circles, 78 chords), graduated armillary rings, mirrored logarithmic golden spirals, twin spiral galaxies, and orthographic 3D wireframes of Kepler's dual-inscribed Platonic solids balanced vertex-down on the spire tips.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="assets/detail-facade-singularity.webp">
        <img src="assets/detail-facade-singularity.webp" alt="Detail crop — Nativity facade dry-brush calligraphy, unfinished lower third, molten gold singularity, and vermilion hanko seal" width="100%" />
      </a>
      <br />
      <strong>Facade Calligraphy, Gold Singularity &amp; Vermilion Seal</strong>
      <br />
      <sub><code>p_building.py</code> + <code>p_calligraphy.py</code> + <code>p_bottom.py</code>: Wet-on-wet banded washes and edge-detection (Sobel) dry-brush outlines over Blender relief passes, dissolving into an unfinished sketchy rubble base cradled by twin spline ink-spray arms, a screen-blended gold glow, and a procedural vermilion <em>hanko</em> (carved red artist stamp) seal.</sub>
    </td>
  </tr>
</table>

---

## Visual Pass Breakdown

Scrub interactively across all 4 progressive render passes (built from the 2 execution steps: Blender 3D relief → Python compositor) in the [**Visual Pass Explorer**](https://lennertvhoy.github.io/sumi-cosmos/), complete with a 2.5-minute spoken audio walkthrough and a synchronized 4× pixel inspector.

<table>
  <tr>
    <td width="25%" align="center" valign="top">
      <a href="assets/passes/01-structural-relief.webp">
        <img src="assets/passes/01-structural-relief.webp" alt="Pass 01 — Step 1 Blender 3D structural relief" width="100%" />
      </a>
      <br />
      <strong>01 · Structural Relief</strong>
      <br />
      <sub><code>src/facade.py</code>: 16-bit Cycles orthographic passes (light, normal, depth, ambient occlusion [AO], IDs).</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="assets/passes/02-sumi-ink-cosmos.webp">
        <img src="assets/passes/02-sumi-ink-cosmos.webp" alt="Pass 02 — Step 2 Japanese ink-wash and cosmic wash" width="100%" />
      </a>
      <br />
      <strong>02 · Ink &amp; Cosmos</strong>
      <br />
      <sub><code>p_cosmos.py</code> + <code>p_building.py</code> + <code>p_calligraphy.py</code>: wet blooms, S-clouds, dry-brush portal arches (archivolts).</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="assets/passes/03-gold-leaf-celestial.webp">
        <img src="assets/passes/03-gold-leaf-celestial.webp" alt="Pass 03 — Step 2 celestial geometry and molten gold" width="100%" />
      </a>
      <br />
      <strong>03 · Celestial &amp; Gold</strong>
      <br />
      <sub><code>p_towers.py</code> + <code>p_crowns.py</code> + <code>p_top.py</code> + <code>p_bottom.py</code>: Kepler solids, Metatron's Cube, gold singularity.</sub>
    </td>
    <td width="25%" align="center" valign="top">
      <a href="assets/passes/04-final-composition.webp">
        <img src="assets/passes/04-final-composition.webp" alt="Pass 04 — Step 2 final sumi-cosmos composition" width="100%" />
      </a>
      <br />
      <strong>04 · Final Composition</strong>
      <br />
      <sub><code>src/compose.py</code>: bilateral symmetry, textured paper (<em>washi</em>) fibre, warm-ink ramp, vermilion seal.</sub>
    </td>
  </tr>
</table>

---

## How it works

The pipeline runs in **2 execution steps** (Blender 3D relief → Python compositor) visualized across **4 progressive render passes** (01 Relief → 02 Ink & Cosmos → 03 Celestial & Gold → 04 Final), so the 2D brushwork, sacred geometry, and toning can be iterated independently of the 3D render.

```mermaid
flowchart LR
  subgraph S1["Step 1: Headless Blender 3D (Pass 01)"]
    F["src/facade.py (Cycles CPU)"] --> P["6 x 16-bit RGBA Passes (light, normal, depth, ao, id, oid)"]
  end

  subgraph S2["Step 2: Python Compositor (Passes 02 -> 04)"]
    P --> B["p_building.py (Washes, Sobel dry-brush, rubble)"]
    C["p_cosmos.py (Ink ground, S-clouds, stars, galaxies)"]
    K["p_calligraphy.py (Parabolic archivolts, drips, axe-cut)"]
    T["p_towers.py (Hyperboloid chords & faceted spires)"]
    R["p_crowns.py (Kepler nested Platonic solids)"]
    U["p_top.py (Metatron Cube, armillary, golden spirals)"]
    G["p_bottom.py (Spline arms, gold singularity, seal)"]
    B --> M["src/compose.py (Tide lines, ink bleed, bilateral mirror)"]
    C --> M
    K --> M
    T --> M
    R --> M
    U --> M
    G --> M
    M --> O["Washi fibre, warm-ink ramp, gold illumination & vermilion seal -> PNG"]
  end
```

### Module map

| Script | Role | Requires Blender passes? |
|---|---|---|
| `src/facade.py` | Headless Blender script building 5 parabolic slotted spires, a melted-wax heightfield facade with 3 nested parabolic portals, teardrop drips, and a Tree-of-Life cypress; renders 6 orthographic 16-bit RGBA passes. | Runs inside `blender -b` |
| `src/compose.py` | Master compositor combining all seven painting modules, wet-on-wet tide lines, ink diffusion bleed, bilateral symmetry, anisotropic paper fibre, warm parchment-to-blue-black ink grading, molten gold screen glow, and the asymmetric vermilion seal. | Yes |
| `src/common.py` | Resolution-independent coordinate scaling (`SUMI_S`), value noise and fractal noise (fBm), domain warping, Gaussian blur, anisotropic streak noise, supersampled `pycairo` `Layer`, variable-width strokes, and pass I/O. | Shared helper |
| `src/p_cosmos.py` | Ink-soaked paper ground with wet cauliflower blooms and edge bleeding, S-curve pale wash clouds, faint dry-brush sweeps, splattered-ink stars (*pomo*, a traditional splashed-ink droplet technique), and logarithmic spiral galaxies. | No |
| `src/p_building.py` | Converts the Blender passes into wet banded washes, edge-detection (Sobel) dry-brush *flying white* outlines, hemp-fibre and axe-cut brush strokes (*cun*, traditional ink-painting texture strokes for rock and stone), ridge highlights, and the unfinished sketchy lower third. | Yes |
| `src/p_calligraphy.py` | Analytic dry-brush calligraphy for the four nested parabolic portal arches (archivolts) per portal, stepped top silhouette, vertical drip flows, *da fu pi* flat-brush strokes, and portal recess washes. | No |
| `src/p_towers.py` | Continuous vertical height-blended transition along each spire: organic stone into ruled hyperboloid/helicoid chords, twisted faceted planes, and hairline construction rings. | No |
| `src/p_crowns.py` | Exact 3D orthographic wireframes balanced on vertices: outer octahedra, inner dodecahedra, and a central icosahedron enclosing Kepler's dual-inscribed nest (`icosahedron -> dodecahedron -> cube -> tetrahedron -> octahedron`). | No |
| `src/p_top.py` | Radial sacred geometry above the central crown: Metatron's Cube, graduated armillary rings, tilted great circles, 48 radial spokes, `{12/5}` and `{12/4}` star polygons, and mirrored golden spirals. | No |
| `src/p_bottom.py` | Twin mirrored spline arms of ink spray and flying-white grain thickening into half-finished broken stones, the 4-spike molten gold singularity with vertical axis thread, and the carved vermilion *hanko* seal. | No |

---

## Requirements

- **Step 1 (3D passes):** [Blender](https://www.blender.org/) 3.6+ or 4.x available on `PATH`
- **Step 2 (Python ink compositor & previews):** Python 3.10+ and the system `cairo` library (needed to build or load `pycairo`):
  - Arch Linux: `sudo pacman -S cairo`
  - Ubuntu / Debian: `sudo apt-get install libcairo2-dev pkg-config`
  - macOS (Homebrew): `brew install cairo pkg-config`
- **Python packages** (`requirements.txt`): `numpy`, `opencv-python-headless`, `pycairo`, `scipy`
- *(Optional)* `Pillow` is not needed to render PNGs; install it only if you want to transcode output PNGs to WebP.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Quick start

### 1. Full two-step render

Render the 16-bit Blender geometry passes first (Step 1), then compose the final painting in Python (Step 2). Both execution steps share the same resolution scale factor (`0.5` = `576 × 1024` fast draft, `1.0` = `1152 × 2048` standard, `2.0` = `2304 × 4096` 4K vertical):

```bash
# Step 1: render light, normal, depth, ao, id, and oid 16-bit RGBA passes
blender -b -P src/facade.py -- ./output/passes 1.0

# Step 2: paint and composite the final sumi-e PNG
python3 src/compose.py ./output/passes ./output/sagrada-sumi-cosmos.png --scale 1.0
```

For a 4K vertical poster (`2304 × 4096`, matching `assets/sagrada-sumi-cosmos.webp`):

```bash
blender -b -P src/facade.py -- ./output/passes_4k 2.0
python3 src/compose.py ./output/passes_4k ./output/sagrada-sumi-cosmos-4k.png --scale 2.0
```

### 2. CLI reference

```bash
# Inspect CLI flags (both work without Blender installed)
python3 src/facade.py --help
python3 src/compose.py --help
```

- **`src/facade.py`** (`blender -b -P src/facade.py -- [OUTDIR] [SCALE]`):
  - `OUTDIR`: output directory for the six 16-bit RGBA pass PNGs (default: `./output/passes`).
  - `SCALE`: resolution multiplier (`1.0` → `1152 × 2048`, `2.0` → `2304 × 4096`; default: `1.0`).
- **`src/compose.py`** (`python3 src/compose.py [PASSDIR] [OUT] [--scale S]`):
  - `PASSDIR`: directory containing the Step 1 pass PNGs (default: `./output/passes`).
  - `OUT`: output PNG file path (default: `./output/sagrada-sumi-cosmos.png`).
  - `--scale S`: canvas resolution multiplier; overrides the `SUMI_S` environment variable (`common.py` defaults `SUMI_S` to `0.5` when unset).

### 3. Standalone layer previews (no Blender needed for 6 of 7 layers)

Each painting module can be executed directly to inspect its isolated mask under `./output/prev_*.png`. Set `SUMI_S` to choose the preview scale (default `0.5`, i.e. `576 × 1024`):

```bash
# Pure Python procedural layers (no Blender required)
SUMI_S=0.5 python3 src/p_cosmos.py       # -> ./output/prev_cosmos.png
SUMI_S=0.5 python3 src/p_calligraphy.py  # -> ./output/prev_cal.png
SUMI_S=0.5 python3 src/p_towers.py       # -> ./output/prev_towers.png
SUMI_S=0.5 python3 src/p_crowns.py       # -> ./output/prev_crowns.png
SUMI_S=0.5 python3 src/p_top.py          # -> ./output/prev_top.png
SUMI_S=0.5 python3 src/p_bottom.py       # -> ./output/prev_bottom.png

# Requires Step 1 Blender passes in ./output/passes
SUMI_S=0.5 python3 src/p_building.py ./output/passes ./output/prev_building.png
```

---

## Status and limits

- **Archived experiment:** This repository is archived and read-only as a completed artwork; you can still clone it and run both execution steps locally.
- **Verified:** All ten modules compile cleanly under Python 3.10+, CLI `--help` smoke checks run without Blender or graphics libraries, and the full two-step pipeline produced the included `2304 × 4096` artwork in `assets/`.
- **Single authored composition:** Coordinates, spire proportions, portal counts, and seeds are tuned for one vertical 9:16 composition (`1152 × 2048` design space scaled by `SUMI_S`). Producing new architectural compositions means editing the geometry/layout constants in `src/facade.py`, `src/common.py`, and `src/p_*.py` rather than passing prompt flags.
- **CPU-only Blender render:** `src/facade.py` configures Cycles on `CPU` (`48` samples for `light`/`ao`, `6` for auxiliary passes) for headless portability; 4K (`--scale 2.0`) renders take several minutes depending on CPU core count and RAM.
- **System dependency for `pycairo`:** Installing `pycairo` via `pip` requires native `cairo` headers on Linux/macOS if no prebuilt wheel matches your Python/platform.
- **CI scope:** GitHub Actions runs syntax compilation (`py_compile`), `--help` CLI smoke checks, and asset-link validation on `ubuntu-latest`; full Blender Cycles rendering is not executed in CI.

---

## Development and verification

```bash
# Syntax check across all pipeline scripts
python3 -m py_compile src/*.py

# CLI smoke tests (no Blender required)
python3 src/compose.py --help
python3 src/facade.py --help
```

---

## License

MIT License (see [LICENSE](LICENSE)).

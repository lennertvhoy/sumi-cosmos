(function () {
  "use strict";

  var PASSES = [
    {
      id: "01",
      key: "structural-relief",
      short: "01 · Relief",
      label: "01 · 3D Structural Relief",
      stage: "Step 1 · Pass 01 · Headless Blender Cycles",
      modules: ["src/facade.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/01-structural-relief.webp",
      caption:
        "Six 16-bit orthographic geometry passes (light, normal, depth, ambient occlusion [AO], object ID, random ID) of five slotted parabolic spires, a melted-wax Sagrada Família Nativity facade heightfield, teardrop drips, and the Tree-of-Life cypress."
    },
    {
      id: "02",
      key: "sumi-ink-cosmos",
      short: "02 · Ink & Cosmos",
      label: "02 · Sumi-e Ink & Cosmos",
      stage: "Step 2 · Pass 02 · Procedural Ink & Wash",
      modules: ["src/p_cosmos.py", "src/p_building.py", "src/p_calligraphy.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/02-sumi-ink-cosmos.webp",
      caption:
        "Wet-on-wet Japanese ink-wash (sumi-e) paper ground with cauliflower blooms, S-curve pale wash clouds, splattered-ink (pomo) stars, twin spiral galaxies, edge-detection (Sobel) dry-brush portal arches (archivolts), axe-cut brush strokes (cun), and an unfinished sketchy lower third."
    },
    {
      id: "03",
      key: "gold-leaf-celestial",
      short: "03 · Celestial & Gold",
      label: "03 · Celestial & Gold Leaf",
      stage: "Step 2 · Pass 03 · Sacred Geometry & Gold",
      modules: ["src/p_towers.py", "src/p_crowns.py", "src/p_top.py", "src/p_bottom.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/03-gold-leaf-celestial.webp",
      caption:
        "Ruled hyperboloid spire lattices transitioning into faceted planes, Kepler's dual-inscribed Platonic crowns, Metatron's Cube (13 circles, 78 chords), graduated armillary rings, mirrored golden spirals, spline ink-spray arms, and the 4-spike molten gold singularity."
    },
    {
      id: "04",
      key: "final-composition",
      short: "04 · Final",
      label: "04 · Final Composition",
      stage: "Step 2 · Pass 04 · Final Sumi-e Compositor",
      modules: ["src/compose.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/04-final-composition.webp",
      caption:
        "Bilateral mirror compositor unifying wet tide lines, ink diffusion bleed, anisotropic textured paper (washi) fibre, warm parchment-to-blue-black ink toning, molten gold screen illumination, and the painting's sole asymmetric mark: the carved red artist stamp (hanko)."
    }
  ];

  var GALLERY = [
    {
      id: "full-4k",
      title: "Sagrada Sumi Cosmos — Full 4K Composition",
      stage: "Final Artwork · 2304 × 4096 (4K 9:16)",
      src: "assets/sagrada-sumi-cosmos.webp",
      thumb: "assets/passes/04-final-composition.webp",
      caption:
        "Complete vertical 9:16 procedural painting synthesized deterministically from Blender 3D geometry and seven Cairo/NumPy brushwork and sacred-geometry layers."
    },
    {
      id: "detail-sacred",
      title: "Sacred Geometry & Kepler Platonic Crowns",
      stage: "Macro Study · 1600 × 1200 (p_top + p_crowns + p_cosmos)",
      src: "assets/detail-sacred-geometry.webp",
      thumb: "assets/passes/05-detail-sacred-geometry.webp",
      caption:
        "Metatron's Cube, 120-tick graduated armillary rings, mirrored logarithmic golden spirals, twin spiral galaxies, and orthographic wireframes of Kepler's nested Platonic solids."
    },
    {
      id: "detail-facade",
      title: "Facade Calligraphy, Gold Singularity & Vermilion Seal",
      stage: "Macro Study · 1600 × 1200 (p_building + p_calligraphy + p_bottom)",
      src: "assets/detail-facade-singularity.webp",
      thumb: "assets/passes/06-detail-facade-singularity.webp",
      caption:
        "Wet-on-wet banded washes and edge-detection (Sobel) dry-brush outlines dissolving into half-finished rubble cradled by twin spline ink-spray arms, the molten gold singularity, and the reverse-carved red artist stamp (hanko)."
    },
    {
      id: "pass-01",
      title: PASSES[0].label,
      stage: PASSES[0].stage + " · 1200 × 2133",
      src: PASSES[0].src,
      thumb: PASSES[0].src,
      caption: PASSES[0].caption
    },
    {
      id: "pass-02",
      title: PASSES[1].label,
      stage: PASSES[1].stage + " · 1200 × 2133",
      src: PASSES[1].src,
      thumb: PASSES[1].src,
      caption: PASSES[1].caption
    },
    {
      id: "pass-03",
      title: PASSES[2].label,
      stage: PASSES[2].stage + " · 1200 × 2133",
      src: PASSES[2].src,
      thumb: PASSES[2].src,
      caption: PASSES[2].caption
    }
  ];

  // State
  var leftIndex = 0; // 01-structural-relief
  var rightIndex = 3; // 04-final-composition
  var splitPct = 50;
  var isDragging = false;
  var downX = 0;
  var downY = 0;
  var didDrag = false;

  // Synchronized coordinate inspector state
  var PASS_FULL_W = 1200;
  var PASS_FULL_H = 2133;
  var BUF_W = 600;
  var BUF_H = 1066;
  var PATCH_SIZE = 28; // 28x28 source px -> 112x112 loupe (4x)
  var inspectU = 0.5;
  var inspectV = 0.78;
  var inspectLocked = false;
  var inspectRaf = 0;
  var passBuffers = [null, null, null, null];

  // Lightbox state
  var lbIndex = 0;
  var lbZoom = 1;
  var lbPanX = 0;
  var lbPanY = 0;
  var lbPanning = false;
  var lbStartX = 0;
  var lbStartY = 0;
  var lastFocused = null;

  // DOM helpers
  function $(id) {
    return document.getElementById(id);
  }

  function clamp(v, lo, hi) {
    return Math.min(hi, Math.max(lo, v));
  }

  // ---- Theme Toggle ----
  function initTheme() {
    var btn = $("theme-toggle");
    if (!btn) return;
    function syncLabel() {
      var cur = document.documentElement.getAttribute("data-theme") || "dark";
      var isLight = cur === "light";
      var label = btn.querySelector(".theme-label");
      if (label) label.textContent = isLight ? "Dark (Ink)" : "Light (Paper)";
      btn.setAttribute("aria-pressed", isLight ? "true" : "false");
      btn.setAttribute("aria-label", isLight ? "Switch to Dark (Ink) theme" : "Switch to Light (Paper) theme");
    }
    syncLabel();
    btn.addEventListener("click", function () {
      var cur = document.documentElement.getAttribute("data-theme") || "dark";
      var next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("lvh-theme", next);
      } catch (e) {}
      syncLabel();
    });
  }

  // ---- Comparison Slider ----
  function applySplit(pct) {
    splitPct = clamp(pct, 0, 100);
    var afterLayer = $("comp-after-layer");
    var handle = $("comp-handle");
    var readout = $("comp-split-readout");
    if (afterLayer) {
      afterLayer.style.clipPath = "inset(0 0 0 " + splitPct.toFixed(2) + "%)";
    }
    if (handle) {
      handle.style.left = splitPct.toFixed(2) + "%";
      handle.setAttribute("aria-valuenow", String(Math.round(splitPct)));
    }
    if (readout) {
      readout.textContent = Math.round(splitPct) + "%";
    }
  }

  function renderComparator() {
    var left = PASSES[leftIndex];
    var right = PASSES[rightIndex];

    var imgBefore = $("comp-img-before");
    var imgAfter = $("comp-img-after");
    if (imgBefore) {
      imgBefore.src = left.src;
      imgBefore.alt = left.label;
    }
    if (imgAfter) {
      imgAfter.src = right.src;
      imgAfter.alt = right.label;
    }

    var badgeL = $("comp-badge-left");
    var badgeR = $("comp-badge-right");
    if (badgeL) badgeL.textContent = "BEFORE · " + left.short;
    if (badgeR) badgeR.textContent = "AFTER · " + right.short;

    // Update metadata panels
    var metaL = $("meta-before");
    var metaR = $("meta-after");
    if (metaL) {
      metaL.querySelector(".meta-stage").textContent = left.stage;
      metaL.querySelector(".meta-title").textContent = left.label;
      metaL.querySelector(".meta-caption").textContent = left.caption;
      metaL.querySelector(".meta-modules").textContent = left.modules.join(" · ");
    }
    if (metaR) {
      metaR.querySelector(".meta-stage").textContent = right.stage;
      metaR.querySelector(".meta-title").textContent = right.label;
      metaR.querySelector(".meta-caption").textContent = right.caption;
      metaR.querySelector(".meta-modules").textContent = right.modules.join(" · ");
    }

    // Update selector button states
    var leftBtns = document.querySelectorAll("[data-select-left]");
    for (var i = 0; i < leftBtns.length; i++) {
      var idx = Number(leftBtns[i].getAttribute("data-select-left"));
      leftBtns[i].setAttribute("aria-pressed", idx === leftIndex ? "true" : "false");
    }
    var rightBtns = document.querySelectorAll("[data-select-right]");
    for (var j = 0; j < rightBtns.length; j++) {
      var ridx = Number(rightBtns[j].getAttribute("data-select-right"));
      rightBtns[j].setAttribute("aria-pressed", ridx === rightIndex ? "true" : "false");
    }

    var presetBtns = document.querySelectorAll("[data-preset]");
    for (var k = 0; k < presetBtns.length; k++) {
      var pair = presetBtns[k].getAttribute("data-preset").split("-");
      var active = Number(pair[0]) === leftIndex && Number(pair[1]) === rightIndex;
      presetBtns[k].setAttribute("aria-pressed", active ? "true" : "false");
    }

    scheduleInspect();
  }

  // ---- Synchronized Coordinate Inspector & Adjacent-Pass Delta ----
  function toHex(r, g, b) {
    function h(n) {
      var s = clamp(Math.round(n), 0, 255).toString(16);
      return s.length < 2 ? "0" + s : s;
    }
    return "#" + h(r) + h(g) + h(b);
  }

  function updateLockButton() {
    var btn = $("insp-lock-btn");
    if (btn) {
      btn.setAttribute("aria-pressed", inspectLocked ? "true" : "false");
      btn.textContent = inspectLocked ? "Pinned (Click to Follow Cursor)" : "Following Cursor (Click to Pin)";
    }
    var reticle = $("comp-reticle");
    if (reticle) {
      reticle.classList.toggle("is-locked", inspectLocked);
    }
  }

  function setActiveLandmark(activeBtn) {
    var landmarks = document.querySelectorAll("[data-landmark]");
    for (var i = 0; i < landmarks.length; i++) {
      landmarks[i].setAttribute("aria-pressed", landmarks[i] === activeBtn ? "true" : "false");
    }
  }

  function setInspectCoord(u, v) {
    inspectU = clamp(u, 0, 1);
    inspectV = clamp(v, 0, 1);
    scheduleInspect();
  }

  function scheduleInspect() {
    if (inspectRaf) return;
    inspectRaf = window.requestAnimationFrame(function () {
      inspectRaf = 0;
      renderInspector();
    });
  }

  function computePatchDelta(dataA, dataB) {
    if (!dataA || !dataB || dataA.length !== dataB.length || !dataA.length) return null;
    var sum = 0;
    var pxCount = dataA.length / 4;
    for (var i = 0; i < dataA.length; i += 4) {
      sum += Math.abs(dataA[i] - dataB[i]) + Math.abs(dataA[i + 1] - dataB[i + 1]) + Math.abs(dataA[i + 2] - dataB[i + 2]);
    }
    var meanAbs = sum / (3 * pxCount);
    var mid = Math.floor(pxCount / 2) * 4;
    var centerAbs =
      (Math.abs(dataA[mid] - dataB[mid]) +
        Math.abs(dataA[mid + 1] - dataB[mid + 1]) +
        Math.abs(dataA[mid + 2] - dataB[mid + 2])) /
      3;
    return {
      meanAbs: meanAbs,
      pct: (100 * meanAbs) / 255,
      centerAbs: centerAbs
    };
  }

  function updateDeltaRow(barId, valId, delta) {
    var bar = $(barId);
    var val = $(valId);
    if (!delta) {
      if (bar) bar.style.width = "0%";
      if (val) val.textContent = "—";
      return;
    }
    // Scale bar visually so 0..128 ΔRGB spans 0..100% (high-contrast stages saturate nicely).
    var barPct = clamp((delta.meanAbs / 128) * 100, 1, 100);
    if (bar) bar.style.width = barPct.toFixed(1) + "%";
    if (val) {
      val.textContent = "Δ " + delta.meanAbs.toFixed(1) + " (" + delta.pct.toFixed(1) + "%) · px " + delta.centerAbs.toFixed(0);
    }
  }

  function renderInspector() {
    var reticle = $("comp-reticle");
    if (reticle) {
      reticle.style.left = (inspectU * 100).toFixed(2) + "%";
      reticle.style.top = (inspectV * 100).toFixed(2) + "%";
    }

    var fullX = Math.round(inspectU * (PASS_FULL_W - 1));
    var fullY = Math.round(inspectV * (PASS_FULL_H - 1));
    var coordsEl = $("insp-coords");
    if (coordsEl) {
      coordsEl.textContent =
        "x=" + fullX + ", y=" + fullY + " (" + (inspectU * 100).toFixed(1) + "%, " + (inspectV * 100).toFixed(1) + "%)";
    }

    var pairLabel = $("delta-pair-label");
    if (pairLabel) {
      pairLabel.textContent = "Active (" + PASSES[leftIndex].id + " → " + PASSES[rightIndex].id + ")";
    }

    var half = Math.floor(PATCH_SIZE / 2);
    var sx = clamp(Math.round(inspectU * (BUF_W - 1)) - half, 0, BUF_W - PATCH_SIZE);
    var sy = clamp(Math.round(inspectV * (BUF_H - 1)) - half, 0, BUF_H - PATCH_SIZE);
    var patches = [null, null, null, null];
    var anyUnreadable = false;
    var readyCount = 0;

    for (var i = 0; i < PASSES.length; i++) {
      var card = document.querySelector('[data-loupe-card="' + i + '"]');
      var roleEl = $("loupe-role-" + i);
      var isL = i === leftIndex;
      var isR = i === rightIndex;
      if (card) card.classList.toggle("is-active", isL || isR);
      if (roleEl) {
        if (isL && isR) roleEl.textContent = "L/R";
        else if (isL) roleEl.textContent = "BEFORE";
        else if (isR) roleEl.textContent = "AFTER";
        else roleEl.textContent = "";
      }

      var buf = passBuffers[i];
      var loupe = $("loupe-canvas-" + i);
      var swatch = $("loupe-swatch-" + i);
      var rgbEl = $("loupe-rgb-" + i);

      if (!buf || !buf.ready) {
        if (rgbEl) rgbEl.textContent = "loading…";
        continue;
      }
      readyCount++;

      if (loupe) {
        var lctx = loupe.getContext("2d");
        if (lctx) {
          lctx.imageSmoothingEnabled = false;
          lctx.clearRect(0, 0, loupe.width, loupe.height);
          lctx.drawImage(buf.canvas, sx, sy, PATCH_SIZE, PATCH_SIZE, 0, 0, loupe.width, loupe.height);
          // Draw hairline center pixel reticle
          var midX = Math.floor(loupe.width / 2) + 0.5;
          var midY = Math.floor(loupe.height / 2) + 0.5;
          lctx.strokeStyle = "rgba(217, 164, 65, 0.85)";
          lctx.lineWidth = 1;
          lctx.beginPath();
          lctx.moveTo(midX, 0);
          lctx.lineTo(midX, loupe.height);
          lctx.moveTo(0, midY);
          lctx.lineTo(loupe.width, midY);
          lctx.stroke();
        }
      }

      if (buf.readable) {
        try {
          var imgData = buf.ctx.getImageData(sx, sy, PATCH_SIZE, PATCH_SIZE).data;
          patches[i] = imgData;
          var centerIdx = (half * PATCH_SIZE + half) * 4;
          var r = imgData[centerIdx];
          var g = imgData[centerIdx + 1];
          var b = imgData[centerIdx + 2];
          var hex = toHex(r, g, b);
          if (swatch) swatch.style.background = hex;
          if (rgbEl) rgbEl.textContent = r + "," + g + "," + b + " " + hex;
        } catch (err) {
          buf.readable = false;
          anyUnreadable = true;
        }
      } else {
        anyUnreadable = true;
      }

      if (!buf.readable && rgbEl) {
        rgbEl.textContent = "crop only";
      }
    }

    updateDeltaRow("delta-bar-01", "delta-val-01", computePatchDelta(patches[0], patches[1]));
    updateDeltaRow("delta-bar-12", "delta-val-12", computePatchDelta(patches[1], patches[2]));
    updateDeltaRow("delta-bar-23", "delta-val-23", computePatchDelta(patches[2], patches[3]));
    updateDeltaRow("delta-bar-pair", "delta-val-pair", computePatchDelta(patches[leftIndex], patches[rightIndex]));

    var statusEl = $("insp-status");
    if (statusEl) {
      if (anyUnreadable) {
        statusEl.textContent =
          "Magnified 4× crops active; serve over HTTP/GitHub Pages for offscreen pixel |ΔRGB| readback.";
      } else if (readyCount < PASSES.length) {
        statusEl.textContent = "Loading aligned pass buffers (" + readyCount + "/" + PASSES.length + ")…";
      } else {
        statusEl.textContent =
          "4× synchronized loupes · 28×28 patch mean |ΔRGB| (0–255) & center pixel Δ · click image to pin/re-pin.";
      }
    }
  }

  function initInspector() {
    if (!$("inspector-panel")) return;
    updateLockButton();

    for (var i = 0; i < PASSES.length; i++) {
      (function (idx) {
        var img = new Image();
        img.decoding = "async";
        img.onload = function () {
          var c = document.createElement("canvas");
          c.width = BUF_W;
          c.height = BUF_H;
          var ctx = c.getContext("2d", { willReadFrequently: true });
          var readable = false;
          if (ctx) {
            ctx.drawImage(img, 0, 0, BUF_W, BUF_H);
            try {
              ctx.getImageData(0, 0, 1, 1);
              readable = true;
            } catch (err) {
              readable = false;
            }
          }
          passBuffers[idx] = {
            img: img,
            canvas: c,
            ctx: ctx,
            width: BUF_W,
            height: BUF_H,
            ready: true,
            readable: readable
          };
          scheduleInspect();
        };
        img.src = PASSES[idx].src;
      })(i);
    }

    var lockBtn = $("insp-lock-btn");
    if (lockBtn) {
      lockBtn.addEventListener("click", function () {
        inspectLocked = !inspectLocked;
        if (!inspectLocked) setActiveLandmark(null);
        updateLockButton();
      });
    }

    var landmarks = document.querySelectorAll("[data-landmark]");
    for (var k = 0; k < landmarks.length; k++) {
      landmarks[k].addEventListener("click", function () {
        var parts = this.getAttribute("data-landmark").split(",");
        inspectLocked = true;
        setActiveLandmark(this);
        updateLockButton();
        setInspectCoord(Number(parts[0]), Number(parts[1]));
      });
    }

    scheduleInspect();
  }

  function initComparator() {
    var stage = $("comp-stage");
    var handle = $("comp-handle");
    if (!stage || !handle) return;

    function updateFromPointer(clientX) {
      var rect = stage.getBoundingClientRect();
      if (rect.width <= 0) return;
      var pct = ((clientX - rect.left) / rect.width) * 100;
      applySplit(pct);
    }

    function pointerToUV(clientX, clientY) {
      var rect = stage.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return null;
      return {
        u: clamp((clientX - rect.left) / rect.width, 0, 1),
        v: clamp((clientY - rect.top) / rect.height, 0, 1)
      };
    }

    stage.addEventListener("pointerdown", function (e) {
      if (e.button !== 0 && e.pointerType === "mouse") return;
      isDragging = true;
      didDrag = false;
      downX = e.clientX;
      downY = e.clientY;
      stage.setPointerCapture(e.pointerId);
      if (e.target === handle) {
        didDrag = true;
        updateFromPointer(e.clientX);
      }
    });

    stage.addEventListener("pointermove", function (e) {
      if (isDragging) {
        if (!didDrag && Math.hypot(e.clientX - downX, e.clientY - downY) > 4) {
          didDrag = true;
        }
        if (didDrag) {
          updateFromPointer(e.clientX);
          return;
        }
      }
      if (!inspectLocked) {
        var uv = pointerToUV(e.clientX, e.clientY);
        if (uv) setInspectCoord(uv.u, uv.v);
      }
    });

    function stopDrag(e) {
      if (!isDragging) return;
      var wasClick = !didDrag;
      isDragging = false;
      didDrag = false;
      try {
        stage.releasePointerCapture(e.pointerId);
      } catch (err) {}
      if (wasClick) {
        var uv = pointerToUV(e.clientX, e.clientY);
        if (uv) {
          inspectLocked = true;
          setActiveLandmark(null);
          updateLockButton();
          setInspectCoord(uv.u, uv.v);
        }
      }
    }

    stage.addEventListener("pointerup", stopDrag);
    stage.addEventListener("pointercancel", stopDrag);

    handle.addEventListener("keydown", function (e) {
      var step = e.shiftKey ? 10 : 2;
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        applySplit(splitPct - step);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        applySplit(splitPct + step);
      } else if (e.key === "Home") {
        e.preventDefault();
        applySplit(0);
      } else if (e.key === "End") {
        e.preventDefault();
        applySplit(100);
      }
    });

    // Pass selectors
    var leftBtns = document.querySelectorAll("[data-select-left]");
    for (var i = 0; i < leftBtns.length; i++) {
      leftBtns[i].addEventListener("click", function () {
        leftIndex = Number(this.getAttribute("data-select-left"));
        renderComparator();
      });
    }

    var rightBtns = document.querySelectorAll("[data-select-right]");
    for (var j = 0; j < rightBtns.length; j++) {
      rightBtns[j].addEventListener("click", function () {
        rightIndex = Number(this.getAttribute("data-select-right"));
        renderComparator();
      });
    }

    var presetBtns = document.querySelectorAll("[data-preset]");
    for (var k = 0; k < presetBtns.length; k++) {
      presetBtns[k].addEventListener("click", function () {
        var pair = this.getAttribute("data-preset").split("-");
        leftIndex = Number(pair[0]);
        rightIndex = Number(pair[1]);
        applySplit(50);
        renderComparator();
      });
    }

    var swapBtn = $("comp-swap");
    if (swapBtn) {
      swapBtn.addEventListener("click", function () {
        var tmp = leftIndex;
        leftIndex = rightIndex;
        rightIndex = tmp;
        renderComparator();
      });
    }

    var zoomLeftBtn = $("comp-zoom-left");
    if (zoomLeftBtn) {
      zoomLeftBtn.addEventListener("click", function () {
        openLightboxBySrc(PASSES[leftIndex].src);
      });
    }

    var zoomRightBtn = $("comp-zoom-right");
    if (zoomRightBtn) {
      zoomRightBtn.addEventListener("click", function () {
        openLightboxBySrc(PASSES[rightIndex].src);
      });
    }

    renderComparator();
    applySplit(50);
  }

  // ---- Lightbox ----
  function applyLightboxTransform() {
    var img = $("lb-image");
    var stage = $("lb-stage");
    var zoomLabel = $("lb-zoom-readout");
    if (!img) return;
    img.style.transform =
      "translate(" + lbPanX.toFixed(1) + "px, " + lbPanY.toFixed(1) + "px) scale(" + lbZoom.toFixed(2) + ")";
    if (stage) {
      stage.classList.toggle("is-zoomed", lbZoom > 1.01);
    }
    if (zoomLabel) {
      zoomLabel.textContent = Math.round(lbZoom * 100) + "%";
    }
  }

  function resetLightboxZoom() {
    lbZoom = 1;
    lbPanX = 0;
    lbPanY = 0;
    applyLightboxTransform();
  }

  function showLightboxItem(index) {
    lbIndex = (index + GALLERY.length) % GALLERY.length;
    var item = GALLERY[lbIndex];
    var img = $("lb-image");
    var title = $("lb-title");
    var stage = $("lb-meta-stage");
    var caption = $("lb-caption");
    var counter = $("lb-counter");
    if (img) {
      img.src = item.src;
      img.alt = item.title;
    }
    if (title) title.textContent = item.title;
    if (stage) stage.textContent = item.stage;
    if (caption) caption.textContent = item.caption;
    if (counter) counter.textContent = lbIndex + 1 + " / " + GALLERY.length;
    resetLightboxZoom();
  }

  function openLightbox(index) {
    var modal = $("lightbox");
    if (!modal) return;
    lastFocused = document.activeElement;
    showLightboxItem(index);
    modal.hidden = false;
    document.body.style.overflow = "hidden";
    var closeBtn = $("lb-close");
    if (closeBtn) closeBtn.focus();
  }

  function openLightboxBySrc(src) {
    for (var i = 0; i < GALLERY.length; i++) {
      if (GALLERY[i].src === src || GALLERY[i].thumb === src) {
        openLightbox(i);
        return;
      }
    }
    openLightbox(0);
  }

  function closeLightbox() {
    var modal = $("lightbox");
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.body.style.overflow = "";
    resetLightboxZoom();
    if (lastFocused && typeof lastFocused.focus === "function") {
      lastFocused.focus();
    }
  }

  function initLightbox() {
    var triggers = document.querySelectorAll("[data-lightbox-index]");
    for (var i = 0; i < triggers.length; i++) {
      triggers[i].addEventListener("click", function () {
        var idx = Number(this.getAttribute("data-lightbox-index"));
        openLightbox(idx);
      });
    }

    var stageLoadTriggers = document.querySelectorAll("[data-load-pass]");
    for (var j = 0; j < stageLoadTriggers.length; j++) {
      stageLoadTriggers[j].addEventListener("click", function () {
        var idx = Number(this.getAttribute("data-load-pass"));
        rightIndex = idx;
        if (leftIndex === rightIndex) {
          leftIndex = idx === 0 ? 3 : 0;
        }
        renderComparator();
        var el = $("comparator-section");
        if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    var closeBtn = $("lb-close");
    if (closeBtn) closeBtn.addEventListener("click", closeLightbox);

    var prevBtn = $("lb-prev");
    if (prevBtn) prevBtn.addEventListener("click", function () { showLightboxItem(lbIndex - 1); });

    var nextBtn = $("lb-next");
    if (nextBtn) nextBtn.addEventListener("click", function () { showLightboxItem(lbIndex + 1); });

    var zoomInBtn = $("lb-zoom-in");
    if (zoomInBtn) {
      zoomInBtn.addEventListener("click", function () {
        lbZoom = clamp(lbZoom + 0.5, 1, 4);
        applyLightboxTransform();
      });
    }

    var zoomOutBtn = $("lb-zoom-out");
    if (zoomOutBtn) {
      zoomOutBtn.addEventListener("click", function () {
        lbZoom = clamp(lbZoom - 0.5, 1, 4);
        if (lbZoom <= 1.01) resetLightboxZoom();
        else applyLightboxTransform();
      });
    }

    var zoomResetBtn = $("lb-zoom-reset");
    if (zoomResetBtn) {
      zoomResetBtn.addEventListener("click", resetLightboxZoom);
    }

    var modal = $("lightbox");
    var lbStage = $("lb-stage");
    var lbImg = $("lb-image");

    if (modal) {
      modal.addEventListener("click", function (e) {
        if (e.target === modal || e.target === lbStage) {
          if (lbZoom <= 1.01) closeLightbox();
        }
      });
    }

    if (lbImg) {
      var movedSinceDown = false;
      lbImg.addEventListener("pointerdown", function (e) {
        if (lbZoom <= 1.01) return;
        e.preventDefault();
        lbPanning = true;
        movedSinceDown = false;
        lbStartX = e.clientX - lbPanX;
        lbStartY = e.clientY - lbPanY;
        lbImg.setPointerCapture(e.pointerId);
      });

      lbImg.addEventListener("pointermove", function (e) {
        if (!lbPanning) return;
        movedSinceDown = true;
        lbPanX = clamp(e.clientX - lbStartX, -900, 900);
        lbPanY = clamp(e.clientY - lbStartY, -1200, 1200);
        applyLightboxTransform();
      });

      lbImg.addEventListener("pointerup", function (e) {
        if (lbPanning) {
          lbPanning = false;
          try {
            lbImg.releasePointerCapture(e.pointerId);
          } catch (err) {}
          if (movedSinceDown) return;
        }
        // Single click toggles 1x <-> 2.25x zoom
        if (lbZoom <= 1.01) {
          lbZoom = 2.25;
          applyLightboxTransform();
        } else {
          resetLightboxZoom();
        }
      });
    }

    if (lbStage) {
      lbStage.addEventListener(
        "wheel",
        function (e) {
          if ($("lightbox").hidden) return;
          e.preventDefault();
          var delta = e.deltaY < 0 ? 0.25 : -0.25;
          lbZoom = clamp(lbZoom + delta, 1, 4);
          if (lbZoom <= 1.01) resetLightboxZoom();
          else applyLightboxTransform();
        },
        { passive: false }
      );
    }

    document.addEventListener("keydown", function (e) {
      var m = $("lightbox");
      if (!m || m.hidden) return;
      if (e.key === "Escape") {
        e.preventDefault();
        closeLightbox();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        showLightboxItem(lbIndex - 1);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        showLightboxItem(lbIndex + 1);
      } else if (e.key === "+" || e.key === "=") {
        e.preventDefault();
        lbZoom = clamp(lbZoom + 0.5, 1, 4);
        applyLightboxTransform();
      } else if (e.key === "-") {
        e.preventDefault();
        lbZoom = clamp(lbZoom - 0.5, 1, 4);
        if (lbZoom <= 1.01) resetLightboxZoom();
        else applyLightboxTransform();
      } else if (e.key === "0") {
        e.preventDefault();
        resetLightboxZoom();
      }
    });
  }

  function initAudioGuide() {
    var guide = $("audio-guide");
    var audio = $("audio-guide-el");
    if (!guide || !audio) return;

    var STORAGE_KEY = "lvh-audio-sumi-cosmos";
    var SPEEDS = [1, 1.25, 1.5, 2];
    var speedIdx = 0;
    var chBtns = Array.prototype.slice.call(guide.querySelectorAll("[data-audio-start]"));
    var backBtn = $("audio-back-15");
    var fwdBtn = $("audio-fwd-30");
    var speedBtn = $("audio-speed-btn");
    var resumeNote = $("audio-resume-note");

    function fmtTime(sec) {
      var s = Math.max(0, Math.floor(sec || 0));
      var m = Math.floor(s / 60);
      var r = s % 60;
      return m + ":" + (r < 10 ? "0" : "") + r;
    }

    function syncChapters() {
      var t = audio.currentTime || 0;
      var activeIdx = 0;
      for (var i = 0; i < chBtns.length; i++) {
        var start = parseFloat(chBtns[i].getAttribute("data-audio-start") || "0");
        if (t + 0.25 >= start) activeIdx = i;
      }
      for (var j = 0; j < chBtns.length; j++) {
        chBtns[j].classList.toggle("is-active", j === activeIdx);
      }
    }

    var savedTime = 0;
    try {
      var saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
      if (saved && typeof saved.time === "number" && saved.time > 2 && saved.time < 153) {
        savedTime = saved.time;
        if (resumeNote) resumeNote.textContent = "Resume from " + fmtTime(savedTime) + " · English";
      }
      if (saved && typeof saved.rate === "number") {
        var idx = SPEEDS.indexOf(saved.rate);
        if (idx >= 0) {
          speedIdx = idx;
          audio.playbackRate = SPEEDS[speedIdx];
          if (speedBtn) speedBtn.textContent = "Speed: " + SPEEDS[speedIdx] + "x";
        }
      }
    } catch (err) {}

    var appliedResume = false;
    audio.addEventListener("loadedmetadata", function () {
      if (!appliedResume && savedTime > 0 && savedTime < (audio.duration || 157.04) - 2) {
        audio.currentTime = savedTime;
        appliedResume = true;
        syncChapters();
      }
    });

    function saveState() {
      try {
        localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({
            time: audio.ended ? 0 : Math.floor(audio.currentTime || 0),
            rate: audio.playbackRate || 1
          })
        );
      } catch (err) {}
    }

    audio.addEventListener("timeupdate", function () {
      syncChapters();
      if (Math.floor(audio.currentTime) % 3 === 0) saveState();
    });
    audio.addEventListener("pause", saveState);
    audio.addEventListener("ended", saveState);

    if (backBtn) {
      backBtn.addEventListener("click", function () {
        audio.currentTime = Math.max(0, (audio.currentTime || 0) - 15);
        syncChapters();
        saveState();
      });
    }
    if (fwdBtn) {
      fwdBtn.addEventListener("click", function () {
        var dur = Number.isFinite(audio.duration) ? audio.duration : 157.04;
        audio.currentTime = Math.min(dur, (audio.currentTime || 0) + 30);
        syncChapters();
        saveState();
      });
    }
    if (speedBtn) {
      speedBtn.addEventListener("click", function () {
        speedIdx = (speedIdx + 1) % SPEEDS.length;
        audio.playbackRate = SPEEDS[speedIdx];
        speedBtn.textContent = "Speed: " + SPEEDS[speedIdx] + "x";
        saveState();
      });
    }
    for (var k = 0; k < chBtns.length; k++) {
      chBtns[k].addEventListener("click", function () {
        var target = parseFloat(this.getAttribute("data-audio-start") || "0");
        appliedResume = true;
        if (audio.readyState >= 1) {
          audio.currentTime = target;
        } else {
          audio.addEventListener(
            "loadedmetadata",
            function () {
              audio.currentTime = target;
            },
            { once: true }
          );
        }
        var p = audio.play();
        if (p && typeof p.catch === "function") p.catch(function () {});
        syncChapters();
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initComparator();
    initInspector();
    initLightbox();
    initAudioGuide();
  });
})();

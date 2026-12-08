(function () {
  "use strict";

  var PASSES = [
    {
      id: "01",
      key: "structural-relief",
      short: "01 · Relief",
      label: "01 · 3D Structural Relief",
      stage: "Stage 1 · Headless Blender Cycles",
      modules: ["src/facade.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/01-structural-relief.webp",
      caption:
        "Six 16-bit orthographic geometry passes (light, normal, depth, AO, object ID, random ID) of five slotted parabolic spires, a melted-wax Nativity facade heightfield, teardrop drips, and the Tree-of-Life cypress."
    },
    {
      id: "02",
      key: "sumi-ink-cosmos",
      short: "02 · Ink & Cosmos",
      stage: "Stage 2a · Procedural Ink & Wash",
      modules: ["src/p_cosmos.py", "src/p_building.py", "src/p_calligraphy.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/02-sumi-ink-cosmos.webp",
      caption:
        "Wet-on-wet ink paper ground with cauliflower blooms, S-curve pale wash clouds, pomo splattered stars, twin spiral galaxies, Sobel-driven dry-brush facade archivolts, axe-cut cun strokes, and an unfinished sketchy lower third."
    },
    {
      id: "03",
      key: "gold-leaf-celestial",
      short: "03 · Celestial & Gold",
      stage: "Stage 2b · Sacred Geometry & Gold",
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
      stage: "Stage 3 · Sumi-e Compositor",
      modules: ["src/compose.py"],
      resolution: "1200 × 2133 WebP",
      src: "assets/passes/04-final-composition.webp",
      caption:
        "Bilateral mirror compositor unifying wet tide lines, ink diffusion bleed, anisotropic paper fibre, warm parchment-to-blue-black ink toning, molten gold screen illumination, and the painting's sole asymmetric mark: the carved vermilion hanko seal."
    }
  ];

  var GALLERY = [
    {
      id: "full-4k",
      title: "Sagrada Sumi Cosmos — Full 4K Composition",
      stage: "Final Artwork · 2304 × 4096 (--scale 2.0)",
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
        "Wet-on-wet banded washes and Sobel-derived dry-brush outlines dissolving into half-finished rubble cradled by twin spline ink-spray arms, the molten gold singularity, and the reverse-carved vermilion seal."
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
      var label = btn.querySelector(".theme-label");
      if (label) label.textContent = cur === "dark" ? "Paper" : "Ink";
      btn.setAttribute("aria-pressed", cur === "light" ? "true" : "false");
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

    stage.addEventListener("pointerdown", function (e) {
      if (e.button !== 0 && e.pointerType === "mouse") return;
      isDragging = true;
      stage.setPointerCapture(e.pointerId);
      updateFromPointer(e.clientX);
    });

    stage.addEventListener("pointermove", function (e) {
      if (!isDragging) return;
      updateFromPointer(e.clientX);
    });

    function stopDrag(e) {
      if (!isDragging) return;
      isDragging = false;
      try {
        stage.releasePointerCapture(e.pointerId);
      } catch (err) {}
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

  document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initComparator();
    initLightbox();
  });
})();

/**
 * Horizontal swipe on mobile category pills: move to prev/next category filter.
 */
(function () {
  function initNav(container) {
    if (!container || container.dataset.swipeBound || window.matchMedia("(min-width: 768px)").matches) return;
    container.dataset.swipeBound = "1";
    var links = Array.prototype.slice.call(container.querySelectorAll("a[href]"));
    if (links.length < 2) return;
    var i0 = null;

    container.addEventListener(
      "touchstart",
      function (e) {
        if (e.touches.length === 1) i0 = e.touches[0].clientX;
      },
      { passive: true },
    );
    container.addEventListener(
      "touchend",
      function (e) {
        if (i0 == null || !e.changedTouches.length) return;
        var dx = e.changedTouches[0].clientX - i0;
        i0 = null;
        if (Math.abs(dx) < 56) return;
        var activeIdx = links.findIndex(function (a) {
          return a.classList.contains("border-amber-700");
        });
        if (activeIdx < 0) activeIdx = 0;
        var nextIdx = dx < 0 ? Math.min(activeIdx + 1, links.length - 1) : Math.max(activeIdx - 1, 0);
        if (nextIdx !== activeIdx) links[nextIdx].click();
      },
      { passive: true },
    );
  }

  function run() {
    document.querySelectorAll("[data-category-swipe]").forEach(initNav);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run);
  else run();
})();

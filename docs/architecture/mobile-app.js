/* Progressive enhancement: desktop HTML and all documentation work without JS. */
(() => {
  "use strict";
  const mobile = matchMedia("(max-width: 1000px), (hover: none) and (pointer: coarse)");
  const body = document.body;
  const main = document.querySelector("main");
  const drawer = document.querySelector("#chapter-drawer");
  const trigger = document.querySelector(".menu-trigger");
  const close = document.querySelector(".drawer-close");
  const tabs = [...document.querySelectorAll(".app-tab[data-view]")];
  const screenHashes = Object.freeze({blocks: "#mobile-blocks", flow: "#mobile-flow", read: "#contents", diagram: "#diagram-view"});
  const gesture = Object.freeze({distance: 72, dominance: 1.6, edge: 24, maxDuration: 700});

  function screenForHash(hash) {
    if (!hash || hash === "#main" || hash === screenHashes.blocks) return "blocks";
    if (hash === screenHashes.flow) return "flow";
    if (hash === screenHashes.diagram) return "diagram";
    return "read";
  }

  function render({scroll = false} = {}) {
    body.classList.toggle("app-ready", mobile.matches);
    if (!mobile.matches) {
      if (drawer.open) drawer.close();
      return;
    }
    const view = screenForHash(location.hash);
    body.dataset.view = view;
    tabs.forEach(tab => {
      if (tab.dataset.view === (view === "diagram" ? "flow" : view)) {
        tab.setAttribute("aria-current", "page");
      } else {
        tab.removeAttribute("aria-current");
      }
    });
    if (scroll) {
      const target = document.getElementById(location.hash.slice(1));
      if (view === "read" && target && target.id !== "contents") {
        target.scrollIntoView({block: "start", behavior: "instant"});
      } else {
        window.scrollTo({top: 0, behavior: "instant"});
      }
    }
  }

  function openDrawer() {
    if (mobile.matches && !drawer.open) {
      drawer.showModal();
      trigger.setAttribute("aria-expanded", "true");
      body.classList.add("drawer-open");
      close.focus();
    }
  }

  trigger.addEventListener("click", openDrawer);
  close.addEventListener("click", () => drawer.close());
  drawer.addEventListener("close", () => {
    trigger.setAttribute("aria-expanded", "false");
    body.classList.remove("drawer-open");
    if (mobile.matches) trigger.focus({preventScroll: true});
  });
  drawer.addEventListener("click", event => {
    if (event.target === drawer) {
      const rect = drawer.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right ||
          event.clientY < rect.top || event.clientY > rect.bottom) drawer.close();
    }
  });
  drawer.querySelectorAll("a").forEach(link => link.addEventListener("click", () => drawer.close()));
  window.addEventListener("hashchange", () => render({scroll: true}));
  mobile.addEventListener("change", () => render({scroll: true}));

  function chapter(direction) {
    const destination = body.dataset[direction];
    if (!destination) return;
    const view = screenForHash(location.hash);
    location.assign(destination + screenHashes[view === "diagram" ? "flow" : view]);
  }

  // The reader scrolls vertically normally, diagram panning and pinch remain native.
  // Reserve the outer edges for the operating system's back gesture.
  function watchSwipe(element, callback, {edgeGuard = true} = {}) {
    let start = null;
    const reset = () => { start = null; delete element.dataset.swipe; };
    element.addEventListener("touchstart", event => {
      const touch = event.touches[0];
      if (!mobile.matches || event.touches.length !== 1 ||
          event.target.closest("[data-no-swipe], input, textarea, select, button") ||
          (edgeGuard && (touch.clientX < gesture.edge || touch.clientX > innerWidth - gesture.edge))) {
        reset();
        return;
      }
      start = {x: touch.clientX, y: touch.clientY, time: performance.now(), id: touch.identifier};
    }, {passive: true});
    element.addEventListener("touchmove", event => {
      if (event.touches.length !== 1) { reset(); return; }
      if (!start) return;
      const dx = event.touches[0].clientX - start.x, dy = event.touches[0].clientY - start.y;
      if (Math.abs(dy) > 40 && Math.abs(dy) > Math.abs(dx)) { reset(); return; }
      if (Math.abs(dx) > 28 && Math.abs(dx) > Math.abs(dy) * gesture.dominance) {
        element.dataset.swipe = dx < 0 ? "next" : "previous";
      } else {
        delete element.dataset.swipe;
      }
    }, {passive: true});
    element.addEventListener("touchcancel", reset, {passive: true});
    element.addEventListener("touchend", event => {
      if (!start) return;
      const origin = start;
      reset();
      const touch = [...event.changedTouches].find(item => item.identifier === origin.id);
      if (!touch || event.touches.length || performance.now() - origin.time > gesture.maxDuration) return;
      const dx = touch.clientX - origin.x, dy = touch.clientY - origin.y;
      if (Math.abs(dx) >= gesture.distance && Math.abs(dx) > Math.abs(dy) * gesture.dominance) callback(dx);
    }, {passive: true});
  }

  watchSwipe(main, dx => {
    if (!drawer.open && screenForHash(location.hash) !== "diagram") chapter(dx < 0 ? "next" : "previous");
  });
  watchSwipe(drawer, dx => { if (dx < 0 && drawer.open) drawer.close(); }, {edgeGuard: false});
  // Preserve the selected view when using the chapter arrows instead of swiping.
  document.querySelectorAll(".chapter-arrow").forEach(link => link.addEventListener("click", event => {
    if (!mobile.matches || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    chapter(link.getAttribute("aria-label") === "Next chapter" ? "next" : "previous");
  }));

  render({scroll: Boolean(location.hash)});
})();

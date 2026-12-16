"use strict";
(() => {
  const tabs = document.querySelectorAll(".tabs a");
  const structure = document.getElementById("structure");
  const flow = document.getElementById("flow");
  const reader = document.getElementById("read");
  const drawer = document.getElementById("chapter-drawer");
  const menu = document.querySelector(".menu-trigger");
  if (drawer && menu) {
    menu.addEventListener("click", () => {drawer.showModal();menu.setAttribute("aria-expanded","true");});
    drawer.querySelector(".drawer-close").addEventListener("click", () => drawer.close());
    drawer.addEventListener("close", () => menu.setAttribute("aria-expanded","false"));
  }
  function modeForHash() {
    if (location.hash === "#flow") return "flow";
    if (location.hash === "#read" || location.hash.startsWith("#doc-")) return "read";
    return "structure";
  }
  function preserveBreadcrumbMode() {
    const mode = modeForHash();
    document.querySelectorAll(".breadcrumbs a, a[data-chapter]").forEach(link => {
      const target = new URL(link.href);
      target.hash = mode;
      link.href = target.href;
    });
  }
  if (!structure || !flow || !flow.querySelector(".flow-graph")) {
    preserveBreadcrumbMode();
    window.addEventListener("hashchange", preserveBreadcrumbMode);
    return;
  }
  const graph = flow.querySelector(".flow-graph");
  const svg = graph.querySelector("svg");
  const ns = "http://www.w3.org/2000/svg";
  function element(tag, attributes) {
    const node = document.createElementNS(ns, tag);
    Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  }
  function drawAtSpacing(extra) {
    graph.style.setProperty("--flow-extra-spacing", extra+"px");
    svg.replaceChildren();
    const bounds = graph.getBoundingClientRect();
    const defs = element("defs", {});
    const marker = element("marker", {id:"arrow",markerWidth:8,markerHeight:8,refX:7,refY:4,orient:"auto"});
    marker.append(element("path",{d:"M0 0 L8 4 L0 8 Z",fill:"#64748b"}));
    defs.append(marker);svg.append(defs);
    const cards = new Map(Array.from(graph.querySelectorAll("[data-node]"), n => {
      const r=n.getBoundingClientRect();
      return [n.dataset.node,{x:r.left-bounds.left,y:r.top-bounds.top,width:r.width,height:r.height}];
    }));
    const boxes=Array.from(cards.values());
    const occupied=boxes.slice();
    const labels=[];
    flow.querySelectorAll("[data-source]").forEach((edge,index) => {
      const d=window.GDEFlow.geometry(cards.get(edge.dataset.source),cards.get(edge.dataset.target),boxes,bounds.width,index);
      const path=element("path",{d,fill:"none",stroke:"#718096","stroke-width":1.5,
        "marker-end":"url(#arrow)","data-edge":index+1});
      const title=element("title",{});
      title.textContent=edge.dataset.label;
      path.append(title);svg.append(path);
      labels.push({path,edge,index});
    });
    let complete=true;
    labels.forEach(({path,edge,index})=>{
      const text=element("text",{"class":"edge-label","text-anchor":"middle",
        "dominant-baseline":"middle","data-edge-label":index+1});
      text.textContent=edge.dataset.label;
      svg.append(text);
      if (!window.GDEFlow.placeLabel(text,path,occupied,bounds.width,bounds.height,index)) complete=false;
    });
    return complete;
  }
  function draw() {
    if (flow.hidden) return;
    // Prefer compact diagrams; expand vertical routing space only if the full
    // semantic labels cannot fit. Bounded and deterministic across redraws.
    for (const extra of [0,32,64,112,176]) {
      if (drawAtSpacing(extra)) break;
    }
  }
  document.querySelectorAll("[data-export]").forEach(button => {
    button.addEventListener("click", () => {
      if (button.dataset.export === "flow") draw();
      window.GDEExport.download(button.dataset.export);
    });
  });
  function switchView() {
    const mode = modeForHash();
    const flowMode = mode === "flow";
    structure.hidden = mode !== "structure"; flow.hidden = !flowMode;
    preserveBreadcrumbMode();
    tabs.forEach(tab => {
      if (tab.hash === "#"+mode) tab.setAttribute("aria-current","true");
      else tab.removeAttribute("aria-current");
    });
    draw();
  }
  // A fragment may have been hidden when the browser resolved navigation.
  // Align the target after switching views, including history traversal.
  function alignFragment() {
    const hash = location.hash;
    if (!["#structure", "#flow", "#read"].includes(hash) && !hash.startsWith("#doc-")) return;
    requestAnimationFrame(() => {
      if (location.hash !== hash) return;
      const target = document.getElementById(hash.slice(1));
      if (target) target.scrollIntoView({block:"start",behavior:"auto"});
    });
  }
  tabs.forEach(tab => tab.addEventListener("click", event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey ||
        event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    // Changing the fragment creates one native history entry. Re-clicking
    // the selected tab instead repositions it without adding an entry.
    if (location.hash === tab.hash) alignFragment();
    else location.hash = tab.hash;
  }));
  window.addEventListener("hashchange", () => {
    switchView();
    alignFragment();
  });
  window.addEventListener("resize",draw);
  // Observe width changes only; adaptive row spacing changes height itself.
  // Defer writes outside the observer delivery cycle.
  if (typeof ResizeObserver !== "undefined") {
    let observedWidth = -1;
    let pending = false;
    new ResizeObserver(entries => {
      const width = entries[0].contentRect.width;
      if (width === observedWidth) return;
      observedWidth = width;
      if (pending) return;
      pending = true;
      requestAnimationFrame(() => { pending = false; draw(); });
    }).observe(graph);
  }
  switchView();
})();

"use strict";
(() => {
  const tabs = document.querySelectorAll(".tabs a");
  const structure = document.getElementById("structure");
  const flow = document.getElementById("flow");
  function preserveBreadcrumbMode() {
    const mode = location.hash === "#flow" ? "flow" : "structure";
    document.querySelectorAll(".breadcrumbs a").forEach(link => {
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
  function draw() {
    if (flow.hidden) return;
    svg.replaceChildren();
    const bounds = graph.getBoundingClientRect();
    const defs = element("defs", {});
    const marker = element("marker", {id:"arrow",markerWidth:8,markerHeight:8,refX:7,refY:4,orient:"auto"});
    marker.append(element("path",{d:"M0 0 L8 4 L0 8 Z",fill:"#64748b"}));
    defs.append(marker);svg.append(defs);
    const cards = new Map(Array.from(graph.querySelectorAll("[data-node]"), n => [n.dataset.node,n]));
    flow.querySelectorAll("[data-source]").forEach((edge, index) => {
      const a = cards.get(edge.dataset.source).getBoundingClientRect();
      const b = cards.get(edge.dataset.target).getBoundingClientRect();
      const x1 = a.left+a.width/2-bounds.left, x2 = b.left+b.width/2-bounds.left;
      const down = b.top >= a.bottom;
      const y1 = (down?a.bottom:a.top)-bounds.top;
      const y2 = (down?b.top:b.bottom)-bounds.top;
      const mid = (y1+y2)/2;
      const d = down ? "M"+x1+" "+y1+" V"+mid+" H"+x2+" V"+y2
                     : "M"+x1+" "+y1+" H4 V"+y2+" H"+x2;
      const path = element("path",{d,fill:"none",stroke:"#64748b","stroke-width":1.5,"marker-end":"url(#arrow)","data-edge":index+1});
      const title = element("title",{});
      title.textContent = edge.textContent.trim();
      path.append(title); svg.append(path);
      // Numbered transition markers map to the accessible ordered edge list.
      const x = down ? (x1+x2)/2 : 12;
      const y = mid;
      const label = element("g",{"class":"edge-marker"});
      label.append(element("circle",{cx:x,cy:y,r:9}));
      const text = element("text",{x,y:y+3,"text-anchor":"middle"});
      text.textContent = index+1;
      label.append(text); svg.append(label);
    });
  }
  function switchView() {
    const flowMode = location.hash === "#flow";
    structure.hidden = flowMode; flow.hidden = !flowMode;
    preserveBreadcrumbMode();
    tabs.forEach(tab => {
      if (tab.hash === (flowMode?"#flow":"#structure")) tab.setAttribute("aria-current","true");
      else tab.removeAttribute("aria-current");
    });
    draw();
  }
  window.addEventListener("hashchange",switchView);
  window.addEventListener("resize",draw);
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(draw).observe(graph);
  switchView();
})();

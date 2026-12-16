/* Export the measured trusted HTML diagram as a portable, script-free SVG. */
"use strict";
window.GDEExport = (() => {
  const NS = "http://www.w3.org/2000/svg";
  function element(tag, attributes = {}, value) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attributes).forEach(([key, data]) => node.setAttribute(key, data));
    if (value !== undefined) node.textContent = value;
    return node;
  }
  function rectangle(node, origin) {
    const r = node.getBoundingClientRect();
    return {x:r.left-origin.left,y:r.top-origin.top,width:r.width,height:r.height};
  }
  function textStyle(node) {
    const style = getComputedStyle(node);
    return {"font-family":style.fontFamily,"font-size":style.fontSize,
      "font-weight":style.fontWeight,fill:style.color};
  }
  // Recover the browser's line wrapping, rather than approximating HTML with
  // a fixed character count. Each label is a plain-text element from the renderer.
  function lines(node, origin) {
    const text = node.firstChild;
    if (!text || text.nodeType !== Node.TEXT_NODE) return [];
    const result = [];
    const range = document.createRange();
    let offset = 0;
    for (const character of text.data) {
      range.setStart(text,offset);
      offset += character.length;
      range.setEnd(text,offset);
      const rect = range.getBoundingClientRect();
      if (!rect.height) continue;
      const previous = result[result.length-1];
      if (previous && Math.abs(previous.top-rect.top)<1) {
        previous.value += character;
      } else {
        result.push({top:rect.top,x:rect.left-origin.left,
          y:rect.top-origin.top+rect.height*.5,value:character});
      }
    }
    return result;
  }
  function appendText(parent,node,origin) {
    const style = textStyle(node);
    for (const line of lines(node,origin)) {
      parent.append(element("text",{...style,x:line.x,y:line.y,
        "dominant-baseline":"central","xml:space":"preserve"},line.value));
    }
  }
  function background(node,origin) {
    const style=getComputedStyle(node);
    const rect=element("rect",{...rectangle(node,origin),rx:parseFloat(style.borderRadius)||0,
      fill:style.backgroundColor==="rgba(0, 0, 0, 0)"?"none":style.backgroundColor,
      stroke:style.borderTopColor,"stroke-width":parseFloat(style.borderTopWidth)||0});
    if(style.borderTopStyle==="dashed") rect.setAttribute("stroke-dasharray","6 4");
    if(style.borderTopStyle==="dotted") rect.setAttribute("stroke-dasharray","1 3");
    return rect;
  }
  function appendCard(parent,card,origin) {
    const url=new URL(card.getAttribute("href"),document.baseURI);
    if(!["https:","http:","file:"].includes(url.protocol)) throw new Error("Unsupported card link");
    const link=element("a",{href:url.href,"data-component":card.getAttribute("href").split(".html#")[0]});
    link.append(element("title",{},card.textContent.trim()),background(card,origin));
    for(const node of card.querySelectorAll("strong,span,small")) appendText(link,node,origin);
    parent.append(link);
  }
  function appendFlow(parent,graph) {
    const overlay=graph.querySelector(".flow-lines");
    for(const child of overlay.children) {
      const copy=child.cloneNode(true);
      if(child.matches("text")) {
        const s=getComputedStyle(child);
        for(const [key,value] of Object.entries({"font-family":s.fontFamily,
          "font-size":s.fontSize,"font-weight":s.fontWeight,fill:s.fill,
          stroke:s.stroke,"stroke-width":s.strokeWidth,"stroke-linejoin":s.strokeLinejoin,
          "paint-order":"stroke"})) copy.setAttribute(key,value);
      }
      parent.append(copy);
    }
  }
  function legend(parent,flow,origin) {
    const fallback=Array.from(flow.querySelectorAll("[data-label-fallback]"));
    if(!fallback.length) return 0;
    const entries=Array.from(document.querySelectorAll("#flow li[data-label]"));
    const canvas=document.createElement("canvas"), ctx=canvas.getContext("2d");
    ctx.font="12px system-ui, sans-serif";
    let y=origin.height+28;
    parent.append(element("text",{x:12,y,"font-family":"system-ui, sans-serif",
      "font-size":13,"font-weight":700,fill:"#334155"},"Numbered transitions"));
    for(const label of fallback) {
      const index=Number(label.dataset.edgeLabel);
      const entry=entries[index-1];
      const message=index+". "+entry.textContent.trim();
      let line="";
      for(const word of message.split(/\s+/)) {
        const candidate=line?line+" "+word:word;
        if(line && ctx.measureText(candidate).width>origin.width-24) {
          y+=18;parent.append(element("text",{x:12,y,"font-family":"system-ui, sans-serif",
            "font-size":12,fill:"#334155"},line));line=word;
        } else line=candidate;
      }
      y+=18;parent.append(element("text",{x:12,y,"font-family":"system-ui, sans-serif",
        "font-size":12,fill:"#334155"},line));
    }
    return y-origin.height+16;
  }
  function build(mode) {
    const diagram=document.querySelector(mode==="flow"?"#flow .flow-graph":"#structure .structure-diagram");
    if(!["structure","flow"].includes(mode)||!diagram||!diagram.getBoundingClientRect().width)
      throw new Error("Select a visible diagram to export");
    const origin=diagram.getBoundingClientRect(), heading=document.querySelector("main h1").textContent;
    const root=element("svg",{role:"img","aria-labelledby":"diagram-title"});
    root.append(element("title",{id:"diagram-title"},heading+" — "+mode));
    root.append(element("desc",{}, "Linked architecture diagram. Open a component link to read its explanation in the original atlas."));
    const content=element("g",{transform:"translate(12 38)"});
    if(mode==="structure") {
      for(const layer of diagram.querySelectorAll(".layer")) {
        content.append(background(layer,origin));
        appendText(content,layer.querySelector("h2 a"),origin);
      }
    } else appendFlow(content,diagram);
    for(const card of diagram.querySelectorAll(".architecture-card")) appendCard(content,card,origin);
    const extra=mode==="flow"?legend(content,diagram,origin):0;
    const width=Math.ceil(origin.width+24), height=Math.ceil(origin.height+extra+50);
    root.setAttribute("width",width);root.setAttribute("height",height);
    root.setAttribute("viewBox","0 0 "+width+" "+height);
    root.append(element("rect",{width,height,fill:"#fff"}),
      element("text",{x:12,y:24,"font-family":"system-ui, sans-serif",
        "font-weight":700,"font-size":16,fill:"#18283c"},heading+" — "+mode),content);
    return new XMLSerializer().serializeToString(root);
  }
  function download(mode) {
    const svg=build(mode), blob=new Blob([svg],{type:"image/svg+xml;charset=utf-8"});
    const url=URL.createObjectURL(blob), link=document.createElement("a");
    link.href=url;
    const filename=location.pathname.split("/").pop().replace(/\.html$/,"")||"index";
    link.download=filename+"-"+mode+".svg";
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  return {build,download};
})();

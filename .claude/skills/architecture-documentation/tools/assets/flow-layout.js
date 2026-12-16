/* Trusted deterministic flow geometry; no layout code from the JSON payload. */
"use strict";
window.GDEFlow = (() => {
  const overlap = (a,b) => a.x < b.x+b.width && a.x+a.width > b.x &&
                            a.y < b.y+b.height && a.y+a.height > b.y;
  function geometry(a,b,boxes,width,index) {
    const x1=a.x+a.width/2, x2=b.x+b.width/2;
    const bottom=a.y+a.height, targetBottom=b.y+b.height;
    const down=b.y>=bottom, up=a.y>=targetBottom;
    const lane=index%4, offset=14+lane*5;
    const intervening=boxes.some(c => c!==a && c!==b &&
      (down ? c.y>=bottom && c.y+c.height<=b.y : up && c.y>=targetBottom && c.y+c.height<=a.y));
    if (down && !intervening) {
      const y1=bottom+2,y2=b.y-3,mid=(y1+y2)/2;
      return "M"+x1+" "+y1+" C"+x1+" "+mid+" "+x2+" "+mid+" "+x2+" "+y2;
    }
    if (!up && !down && a!==b) {
      const y=Math.min(a.y,b.y)-offset;
      return "M"+x1+" "+(a.y-2)+" V"+y+" H"+x2+" V"+(b.y-3);
    }
    const gutter=index%2===0 ? 5+lane*4 : width-5-lane*4;
    if (down) return "M"+x1+" "+(bottom+2)+" V"+(bottom+offset)+" H"+gutter+
      " V"+(b.y-offset)+" H"+x2+" V"+(b.y-3);
    if (up) return "M"+x1+" "+(a.y-2)+" V"+(a.y-offset)+" H"+gutter+
      " V"+(targetBottom+offset)+" H"+x2+" V"+(targetBottom+3);
    return "M"+x1+" "+(a.y-2)+" V"+(a.y-offset)+" H"+gutter+
      " V"+(bottom+offset)+" H"+x2+" V"+(bottom+3);
  }

  function placeLabel(text,path,occupied,width,height,index) {
    const size=text.getBBox(), length=path.getTotalLength();
    const margin=4;
    for (const fraction of [.5,.4,.6,.3,.7,.2,.8,.1,.9,.05,.95]) {
      const p=path.getPointAtLength(length*fraction);
      for (const [dx,dy] of [[0,-10],[0,12],[-12,-10],[12,-10],[-12,12],[12,12],
                              [0,-23],[0,25],[-24,-23],[24,-23],[-24,25],[24,25]]) {
        const x=Math.max(size.width/2+margin,Math.min(width-size.width/2-margin,p.x+dx));
        const y=p.y+dy;
        const rect={x:x-size.width/2-margin,y:y-size.height/2-margin,
                    width:size.width+2*margin,height:size.height+2*margin};
        if(rect.x<0 || rect.x+rect.width>width || rect.y<0 || rect.y+rect.height>height ||
           occupied.some(b=>overlap(rect,b))) continue;
        text.setAttribute("x",x);text.setAttribute("y",y);
        occupied.push(rect);return true;
      }
    }
    // Dense graphs retain an explicit numbered fallback, resolved by the edge list.
    text.textContent=String(index+1);
    const p=path.getPointAtLength(length*.5);
    text.setAttribute("x",Math.max(9,Math.min(width-9,p.x)));
    text.setAttribute("y",Math.max(10,Math.min(height-10,p.y-8)));
    text.setAttribute("data-label-fallback","true");
    return false;
  }
  return {geometry,placeLabel};
})();

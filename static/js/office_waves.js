// The two water surfaces share a clock. Offshore, bend narrow bands of the
// painted water; at the strand, follow the foam line in the beach artwork.
(() => {
  const sea = document.querySelector(".beach-swells");
  const surf = document.querySelector(".beach-surf");
  if (!sea || !surf) return;
  const water = sea.getContext("2d");
  const foam = surf.getContext("2d");
  if (!water || !foam) return;

  const plate = new Image();
  const tile = document.createElement("canvas");
  const width = tile.width = sea.width;
  const height = tile.height = sea.height;
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let visible = false, ready = false, timer = 0;

  function swells(time) {
    if (!ready) return;
    water.imageSmoothingEnabled = false;
    for (let y = 0; y < height; y += 2) {
      const depth = y / height;
      const wave = Math.sin(y * .16 - time * 1.5) + .46 * Math.sin(y * .26 - time * 1.1);
      const shift = Math.round(depth * wave * 3);
      const sample = Math.min(height-2, Math.max(0, y + Math.round(depth * wave * 1.9)));
      water.drawImage(tile, 5+shift,sample,width-10,2, 0,y,width,2);
    }
    // Short, broken whitecaps on the forward face of a travelling swell.
    // Both wavelength and crest width grow toward the foreground.
    for (let i=1; i<=24; i++) {
      const phase = (i*.617 + time*.105) % 1;
      const depth = (i*.391 + phase*.055) % 1;
      const x = (i*191 + phase*9) % width;
      const y = 3 + depth*depth*(height-8);
      const span = 3+depth*15;
      const alpha = Math.sin(Math.PI*phase)**3 * (.14+depth*.24);
      water.fillStyle = 'rgba(204,255,250,' + alpha + ')';
      for (let j=0; j<span; j+=2) {
        if ((i+j)%9 < 2) continue;
        const rise = Math.sin(j/span*Math.PI)*depth*2;
        water.fillRect(Math.round(x+j),Math.round(y-rise),2,1);
      }
    }
  }

  // Outer edge of the breakers in the 640-pixel-wide map. Stop at the rock
  // garden and the hut so foam never crosses them.
  const strand = [[65,78],[86,84],[112,90],[140,82],[162,87],[185,105],[211,113],
    [234,117],[258,111],[279,100],[306,99],[330,105],[354,111],[374,109],
    [395,96],[416,83],[438,74],[461,80],[482,75],[503,66]];
  function breakers(time) {
    foam.clearRect(0,0,surf.width,surf.height);
    let edge = 1;
    for (let x=65; x<503; x+=2) {
      while (x > strand[edge][0]) edge++;
      const [ax,ay] = strand[edge-1], [bx,by] = strand[edge];
      const beach = ay + (by-ay)*(x-ax)/(bx-ax);
      const phase = time*.94 + x*.018 + .65*Math.sin(x*.055);
      const run = (1+Math.sin(phase))*.5;
      const lace = Math.sin(x*.33 + time) + .65*Math.sin(x*.72-time*.6);
      const lip = Math.round(beach + 6*run + 2*lace);
      const fade = Math.min(1,(x-65)/20,(503-x)/18);
      // Transparent green water rolls under the crest and washes onto the sand.
      foam.fillStyle = '#65cbb9';
      foam.globalAlpha = fade*(.12+.19*run);
      foam.fillRect(x,lip-5,2,6+Math.round(4*run));
      foam.fillStyle = '#fff8df';
      foam.globalAlpha = fade*(.29+.55*run);
      foam.fillRect(x,lip,2,1+Math.round(run*(1+lace*.5)));
      // Broken flecks between the leading lip and the previous swell.
      if (Math.sin(x*.16+phase*1.5) + Math.cos(x*.47-time) > .4) {
        foam.globalAlpha *= .64;
        foam.fillRect(x,Math.round(lip-3-lace),2,1);
        foam.fillRect(x,Math.round(beach-8+3*Math.sin(phase-1.6)+lace),3,1);
      }
    }
    foam.globalAlpha = 1;
  }

  function draw() {
    const time = motion.matches ? 1.5 : performance.now()/1000;
    swells(time);
    breakers(time);
  }
  function refresh() {
    clearInterval(timer);
    if (!visible || document.hidden) return;
    draw();
    if (!motion.matches) timer = setInterval(draw, 1000/14);
  }
  plate.addEventListener("load", () => {
    const surface = tile.getContext("2d");
    if (!surface) return;
    const horizon = Math.ceil(plate.naturalHeight * .505);
    surface.drawImage(plate,0,horizon,plate.naturalWidth,plate.naturalHeight-horizon,0,0,width,height);
    ready = true;
    refresh();
  });
  plate.src = "/static/img/beach-horizon.webp";
  // The shore and horizon can be panned independently out of view.
  const showing = new Set();
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) showing.add(entry.target);
      else showing.delete(entry.target);
    }
    visible = showing.size > 0;
    refresh();
  });
  observer.observe(sea);
  observer.observe(surf);
  motion.addEventListener("change",refresh);
  document.addEventListener("visibilitychange",refresh);
})();

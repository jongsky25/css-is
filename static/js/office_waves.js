// The two water surfaces share a clock. Offshore, bend narrow bands of the
// painted water; at the strand, follow the foam line in the beach artwork.
(() => {
  const sea = document.querySelector(".beach-swells");
  const surf = document.querySelector(".beach-surf");
  const dolphins = document.querySelector(".beach-dolphins");
  if (!sea || !surf || !dolphins) return;
  const water = sea.getContext("2d");
  const foam = surf.getContext("2d");
  const pod = dolphins.getContext("2d");
  if (!water || !foam || !pod) return;
  const dolphin = new Image();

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

  // Clip each silhouette at its own waterline as it rises and submerges.
  const whale = [[-22,3],[-28,-2],[-26,2],[-30,4],[-23,5],[-16,3],[-11,0],
    [-8,-4],[-6,-2],[1,-4],[11,-5],[18,-4],[22,-1],[22,2],[16,5],[-8,6]];

  function surfaceAnimal(shape, x, line, lift, color) {
    water.save();
    water.beginPath();
    water.rect(0,0,width,line);
    water.clip();
    water.translate(Math.round(x),Math.round(line + 8 - lift));
    water.fillStyle = color;
    water.beginPath();
    for (const [dx,dy] of shape) water.lineTo(dx,dy);
    water.closePath();
    water.fill();
    water.restore();
  }

  function splash(x, line, age, size) {
    if (age < 0 || age >= 1) return;
    pod.save();
    pod.globalAlpha = 1 - age;
    pod.strokeStyle = "#dffbef";
    pod.lineWidth = 1.5;
    pod.beginPath();
    pod.ellipse(x,line,(5+age*18)*size,(1+age*4)*size,0,0,Math.PI*2);
    pod.stroke();
    pod.fillStyle = "#f1fff5";
    for (let i=-3; i<=3; i++) {
      const rise = (5 - Math.abs(i)) * 11 * age * (1-age);
      pod.fillRect(Math.round(x+i*(2+age*4)*size),Math.round(line-rise*size),2*size,2*size);
    }
    pod.restore();
  }

  function leap(time, follower) {
    const clock = time + (follower ? .05 : .95);
    const jump = Math.floor(clock/4.4);
    const phase = clock % 4.4;
    const direction = jump % 2 ? -1 : 1;
    const size = follower ? .86 : 1.12;
    const center = width * (.49 + .15*Math.sin(jump*1.8)) - (follower ? 94 : 0)*direction;
    const line = height * (follower ? .59 : .73);
    const progress = Math.min(1,phase/2.9);
    const x = center + (progress-.5)*126*direction;
    const y = line + 20*size - 4*progress*(1-progress)*68*size;
    splash(center-52*direction,line,(phase-.17)/.95,size);
    splash(center+52*direction,line,(phase-2.56)/1.1,size);
    if (phase >= 2.9) return;
    pod.save();
    pod.beginPath();
    pod.rect(0,0,width,line);
    pod.clip();
    pod.translate(Math.round(x),Math.round(y));
    pod.scale(direction*size,size);
    pod.rotate((progress-.5)*1.75);
    pod.imageSmoothingEnabled = false;
    pod.drawImage(dolphin,-30,-16);
    pod.restore();
  }

  function wildlife(time) {
    pod.clearRect(0,0,width,height);
    if (dolphin.naturalWidth) {
      leap(time,true);
      leap(time,false);
    }
    const rise = Math.max(0,Math.cos(time * .29));
    const wx = (width*.78 + time*1.4) % (width+65) - 32;
    surfaceAnimal(whale,wx,height*.32,rise*9,"#3c627e");
    if (rise > .85) {
      water.fillStyle = "rgba(208,243,245," + ((rise-.85)*4) + ")";
      const y = Math.round(height*.32-4);
      for (const [dx,dy] of [[0,0],[0,-2],[-1,-4],[1,-4],[-3,-5],[3,-5]]) {
        water.fillRect(Math.round(wx+14)+dx,y+dy,2,2);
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
    const {season, seasonArtwork, seasonEffects} = document.documentElement.dataset;
    const luminous = season === "newyear" && seasonArtwork === "1" && seasonEffects === "1";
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
      foam.fillStyle = luminous ? '#44e4df' : '#65cbb9';
      foam.globalAlpha = fade*(.12+.19*run);
      foam.fillRect(x,lip-5,2,6+Math.round(4*run));
      foam.fillStyle = luminous ? '#abfffa' : '#fff8df';
      foam.globalAlpha = fade*(.29+.55*run);
      foam.fillRect(x,lip,2,1+Math.round(run*(1+lace*.5)));
      if (luminous) {
        foam.globalAlpha = fade * run ** 3 * .26;
        foam.fillRect(x, lip - 3, 2, 6);
      }
      // Broken flecks between the leading lip and the previous swell.
      if (Math.sin(x*.16+phase*1.5) + Math.cos(x*.47-time) > .4) {
        foam.globalAlpha = fade*(.29+.55*run)*.64;
        foam.fillRect(x,Math.round(lip-3-lace),2,1);
        foam.fillRect(x,Math.round(beach-8+3*Math.sin(phase-1.6)+lace),3,1);
      }
    }
    foam.globalAlpha = 1;
  }

  function draw() {
    const time = motion.matches ? 1.5 : performance.now()/1000;
    swells(time);
    if (ready) wildlife(time);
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
  dolphin.addEventListener("load", refresh);
  dolphin.src = "/static/img/beach-dolphin.png";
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
  new MutationObserver(refresh).observe(document.documentElement, {
    attributes: true, attributeFilter: ["data-season", "data-season-artwork", "data-season-effects"]
  });
  motion.addEventListener("change",refresh);
  document.addEventListener("visibilitychange",refresh);
})();

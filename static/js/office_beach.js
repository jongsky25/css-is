// Solar elevation at Manila (14.60 N, 120.98 E). UTC and longitude give local
// solar time independently of the device time zone.
(() => {
  const scene = document.querySelector(".of-scene-leave");
  if (!scene) return;
  const sea = scene.querySelector(".beach-sea");
  const camera = sea.closest(".of-camera");
  const canvas = sea.querySelector(".beach-sky");
  const ctx = canvas.getContext("2d");
  const clamp = n => Math.max(0, Math.min(1, n));
  let elevation, angle, darkness, twilight;
  let frame = 0;

  function paint() {
    frame = 0;
    const box = sea.getBoundingClientRect();
    if (!ctx || !box.width) return;
    const view = camera.getBoundingClientRect();
    const left = clamp((view.left - box.left) / box.width);
    const right = clamp((view.right - box.left) / box.width);
    // Keep the distant show in the visible sky as the beach camera pans or zooms.
    sea.style.setProperty("--sky-left", (left * 100) + "%");
    sea.style.setProperty("--sky-width", ((right - left) * 100) + "%");
    const {width, height} = canvas;
    const horizon = Math.round(height * .50);
    const night = elevation < -6;
    const bodyHeight = night ? -elevation : elevation;
    const progress = Math.sin(angle) * (night ? -1 : 1);
    // Distant lights have less parallax than the shoreline. Keep the sky body
    // inside the visible bay even when a phone crops the horizontal panorama.
    const x = width * (left + (right-left) * (.5 + .28 * progress));
    const y = horizon - Math.sin(bodyHeight * Math.PI/180) * horizon * .55;
    const radius = 10;
    ctx.clearRect(0, 0, width, height);
    ctx.save();
    // Occlude lights at the island ridgelines and where the sea meets the sky.
    ctx.beginPath();
    const skyline = [[0,0],[1,0],[1,.40],[.97,.38],[.94,.41],[.91,.43],[.87,.45],
      [.82,.46],[.72,.50],[.26,.50],[.20,.46],[.16,.45],[.12,.40],[.08,.38],[.04,.42],[0,.42]];
    skyline.forEach(([px,py]) => ctx.lineTo(px*width,py*height));
    ctx.clip();
    for (let i = 1; i <= 65 && darkness > 0; i++) {
      const sx = ((i*137 + i*i*17) % 719);
      const sy = ((i*83 + i*i*11) % (horizon-6));
      ctx.fillStyle = 'rgba(234,244,255,' + darkness*(.35 + (i%4)*.17) + ')';
      ctx.fillRect(sx,sy,i%8 ? 1 : 2,i%8 ? 1 : 2);
    }
    const visibility = night ? clamp((-elevation-6)/6) : clamp((elevation+5)/4);
    const glow = ctx.createRadialGradient(x,y,radius*.5,x,y,radius*4);
    glow.addColorStop(0, night ? '#d6ecff88' : '#ffe297bb');
    glow.addColorStop(1, night ? '#b3d9ff00' : '#ffd88100');
    ctx.globalAlpha = visibility;
    ctx.fillStyle = glow;
    ctx.fillRect(x-radius*4,y-radius*4,radius*8,radius*8);
    // Discrete scan lines keep the disc, crescent and water glints pixel sharp.
    ctx.fillStyle = night ? '#fff4cf' : '#fff4a8';
    for (let row=-radius; row<=radius; row++) {
      const half = Math.sqrt(radius*radius-row*row);
      const cut = night ? Math.sqrt(Math.max(0,radius*radius-(row+3)**2))-5 : -half;
      const start = Math.max(-half,cut);
      if (start < half) ctx.fillRect(Math.round(x+start),Math.round(y+row),Math.ceil(half-start),1);
    }
    ctx.restore();

    // office_waves.js draws the twinkling path of light on the water beneath it.
    sea.style.setProperty("--glint-x", (x / width).toFixed(4));
    sea.style.setProperty("--glint", (visibility * (night ? .75 : .55 + .35*twilight)).toFixed(3));
    sea.dataset.skyBody = night ? "moon" : "sun";
  }

  function queuePaint() {
    if (!frame) frame = requestAnimationFrame(paint);
  }
  function daysUntilChristmas(now) {
    // Manila is UTC+8 year-round. Count calendar dates across midnight and leap years.
    const manila = new Date(now.getTime() + 8*3600000);
    const year = manila.getUTCFullYear();
    const today = Date.UTC(year,manila.getUTCMonth(),manila.getUTCDate());
    const christmas = Date.UTC(year,11,25);
    const target = today > christmas ? Date.UTC(year+1,11,25) : christmas;
    return (target-today)/86400000;
  }

  function light() {
    const now = new Date();
    const year = now.getUTCFullYear();
    const day = (now - Date.UTC(year, 0, 1)) / 86400000;
    const gamma = 2 * Math.PI * (day - .5) / 365;
    const c = Math.cos, s = Math.sin;
    const equation = 229.18 * (.000075 + .001868*c(gamma) - .032077*s(gamma)
      - .014615*c(2*gamma) - .040849*s(2*gamma));
    const decl = .006918 - .399912*c(gamma) + .070257*s(gamma) - .006758*c(2*gamma)
      + .000907*s(2*gamma) - .002697*c(3*gamma) + .00148*s(3*gamma);
    const rad = Math.PI / 180;
    const minutes = now.getUTCHours()*60 + now.getUTCMinutes();
    angle = ((minutes + equation + 4*120.98)/4 - 180)*rad;
    elevation = Math.asin(s(14.60*rad)*s(decl) + c(14.60*rad)*c(decl)*c(angle))/rad;
    const moonlit = document.documentElement.matches('[data-season="newyear"][data-season-artwork="1"]');
    if (moonlit) {
      angle = Math.PI / 5;
      elevation = -32;
    }
    darkness = clamp((5-elevation)/16);
    twilight = clamp(1-Math.abs(elevation-1)/15);
    scene.style.setProperty("--darkness", darkness);
    scene.style.setProperty("--twilight", twilight);
    scene.style.setProperty("--night", .55 * clamp((6-elevation)/16));
    scene.style.setProperty("--gold", .42 * clamp(1-Math.abs(elevation-3)/14));
    scene.style.setProperty("--sun-side", s(angle) < 0 ? "right" : "left");
    const label = elevation < -6 ? "Moonlit bay" : elevation > 12 ? "Sun over the bay" :
      s(angle) < 0 ? "Sunrise over the bay" : "Sunset over the bay";
    const days = daysUntilChristmas(now);
    const count = days === 0 ? "Christmas" : days + (days === 1 ? " day" : " days");
    const caption = days === 0 ? "is today!" : "until Christmas";
    sea.querySelector(".beach-countdown-days").textContent = count;
    sea.querySelector(".beach-countdown-caption").textContent = caption;
    // Over the New Year bay Santa flies until Christmas Day, then makes way for the new year.
    const manila = new Date(now.getTime() + 8*3600000);
    const christmasDone = moonlit && (manila.getUTCMonth() === 0 ||
      (manila.getUTCMonth() === 11 && manila.getUTCDate() > 25));
    sea.toggleAttribute("data-santa-home", christmasDone);
    sea.setAttribute("aria-label", label + " in Manila" + (elevation < -6 && !christmasDone ?
      ", with Santa towing a banner: " + count + " " + caption : ""));
    queuePaint();
  }
  new MutationObserver(light).observe(document.documentElement, {
    attributes: true, attributeFilter: ["data-season", "data-season-artwork"]
  });
  light();
  setInterval(light, 60000);
  document.addEventListener("visibilitychange", light);
  camera.addEventListener("scroll", queuePaint, {passive:true});
  new ResizeObserver(queuePaint).observe(sea);
})();

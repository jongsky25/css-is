// The bay's moving parts share one clock. The painted water stays still; swells,
// glints, the whale and the dolphins are drawn over it on the artwork's own
// pixel grid, the breakers follow the foam line, and fireworks fill the night sky.
(() => {
  const sea = document.querySelector(".beach-swells");
  const surf = document.querySelector(".beach-surf");
  const life = document.querySelector(".beach-dolphins");
  const show = document.querySelector(".beach-fireworks");
  if (!sea || !surf || !life || !show) return;
  const bay = sea.closest(".beach-sea");
  const scene = sea.closest(".of-scene-leave");
  const water = sea.getContext("2d");
  const foam = surf.getContext("2d");
  const f = life.getContext("2d");
  const sky = show.getContext("2d");
  if (!water || !foam || !f || !sky) return;

  const plate = new Image();
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const LW = life.width, LH = life.height;
  // The overlay starts at the horizon and runs 9% past the bottom of the panorama.
  const seaEnd = Math.round(LH * .5 / .59) + 8;
  const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const clamp = n => Math.max(0, Math.min(1, n));
  const mix = (a, c, k) => a.map((v, i) => Math.round(v + (c[i] - v) * k));
  let visible = false, ready = false, timer = 0, last = 0;

  function lighting() {
    const read = (el, name) => parseFloat(el.style.getPropertyValue(name)) || 0;
    const darkness = read(scene, "--darkness"), twilight = read(scene, "--twilight") * (1 - darkness);
    // office_beach.js places the sun or moon and says how strongly it lights the water.
    return {darkness, twilight, night: bay.dataset.skyBody === "moon",
      glintX: read(bay, "--glint-x") || .5, glint: read(bay, "--glint")};
  }
  const tone = (day, dusk, night, light) => mix(mix(day, dusk, light.twilight), night, light.darkness);

  /* ---------- Painted water, then rolling swells and whitecaps ---------- */
  function paintWater() {
    water.imageSmoothingEnabled = false;
    const horizon = Math.ceil(plate.naturalHeight * .505);
    water.drawImage(plate, 0, horizon, plate.naturalWidth, plate.naturalHeight - horizon, 0, 0, sea.width, sea.height);
  }

  function swells(time, light) {
    const fade = 1 - .55 * light.darkness;
    for (let y = 1; y < seaEnd; y++) {
      const d = y / seaEnd, dist = 1 / (d + .12);
      const wave = Math.sin(dist * 3.4 + time * 1.15);
      const a = Math.abs(wave) ** 3 * .09 * (.35 + d) * fade;
      if (a < .005) continue;
      for (let x = 0; x < LW; x += 6) {
        const m = .5 + .5 * Math.sin(x * .07 + dist * 2.3 + Math.sin(x * .021 + time * .3) * 2);
        f.fillStyle = wave > 0 ? `rgba(225,255,250,${a * m})` : `rgba(8,40,70,${a * m * 1.2})`;
        f.fillRect(x, y, 6, 1);
      }
    }
    const cap = tone([236,255,250], [255,226,200], [170,215,235], light).join(",");
    for (let i = 0; i < 80; i++) {
      const period = 3.5 + hash(i) * 2;
      const age = time / period + hash(i * 3.3), cycle = Math.floor(age), phase = age - cycle;
      const d = Math.min(1, hash(i * 9.1 + cycle * .7) * .9 + phase * .1);
      const y = Math.round(1 + d ** 1.5 * (seaEnd - 1));
      const len = Math.round(2 + d * 13);
      const x = Math.round(hash(i * 5.7 + cycle * 2.9) * LW + Math.sin(time * .4 + i) * 2);
      const a = Math.sin(Math.PI * phase) ** 2 * (.25 + d * .45) * fade;
      for (let j = 0; j < len; j++) {
        if ((i + j) % 7 === 3) continue;
        const lift = Math.round(Math.sin(j / len * Math.PI) * d);
        f.fillStyle = `rgba(${cap},${a})`;
        f.fillRect(x + j, y - lift, 1, 1);
        if (d > .35) { f.fillStyle = `rgba(4,40,60,${a * .35})`; f.fillRect(x + j, y + 1 - lift, 1, 1); }
      }
    }
  }

  // Twinkling glints under the sun or moon, widening toward the shore.
  function glints(time, light) {
    if (light.glint <= 0) return;
    const color = tone([255,252,226], [255,206,140], [214,234,255], light).join(",");
    const x0 = light.glintX * LW, wide = light.twilight > .4 ? 1.4 : 1;
    const sparse = light.night || light.twilight > .4 ? .35 : .62;
    f.save();
    f.globalCompositeOperation = "lighter";
    for (let y = 1; y < seaEnd; y++) {
      const d = y / seaEnd, spread = (2 + d * 18) * wide;
      for (let k = 0; k < 3; k++) {
        const slot = Math.floor(time * 5 + hash(y * 3 + k) * 9);
        const r = hash(y * 7.3 + k * 13 + slot * 1.7);
        if (r < sparse) continue;
        const x = x0 + (hash(y + k * 51 + slot * 3.1) - .5) * 2 * spread;
        f.fillStyle = `rgba(${color},${clamp(light.glint * (1 - d * .55) * r)})`;
        f.fillRect(Math.round(x), y, 1 + Math.floor(r * (1 + d * 3)), 1);
      }
    }
    f.restore();
  }

  /* ---------- Whale: surfaces far out, blows, then lifts its tail ---------- */
  const waterLine = d => Math.round(3 + d ** 1.5 * (seaEnd - 6));
  function whale(time, light, held) {
    const period = 16, local = held ? 2 : time % period, n = Math.floor(time / period);
    const wy = waterLine(.22), x = LW * (.3 + .4 * hash(n * 5 + 2));
    const body = `rgb(${tone([52,88,111], [75,71,102], [27,45,68], light)})`;
    f.save();
    f.beginPath(); f.rect(0, 0, LW, wy + 1); f.clip();
    if (local < 4.5) {
      const rise = Math.sin(Math.PI * local / 4.5) * 3.2;
      f.fillStyle = body;
      for (let j = -12; j <= 12; j++) {
        const h = Math.round(Math.sqrt(Math.max(0, 1 - (j / 12) ** 2)) * rise);
        f.fillRect(Math.round(x + j), wy - h + 1, 1, h);
      }
      f.fillStyle = `rgb(${tone([143,183,201], [196,160,170], [125,152,180], light)})`;
      f.fillRect(Math.round(x - 4), Math.round(wy - rise + 1), 6, 1);
      if (!held && local > 1.2 && local < 3.4) {
        const k = (local - 1.2) / 2.2;
        for (let i = 0; i < 14; i++) {
          const up = (3 + hash(i) * 8) * Math.min(1, k * 3), side = (i % 2 ? 1 : -1) * hash(i * 2) * 4 * k;
          f.fillStyle = `rgba(232,246,250,${(1 - k) * .8})`;
          f.fillRect(Math.round(x - 2 + side), Math.round(wy - rise - up), 1, 1);
        }
      }
    } else if (local > 5.5 && local < 9) {
      const k = (local - 5.5) / 3.5, lift = Math.sin(Math.PI * k) * 8, tail = x + 18;
      f.fillStyle = body;
      f.fillRect(Math.round(tail), Math.round(wy - lift * .7), 2, Math.ceil(lift * .7) + 1);
      for (let j = -5; j <= 5; j++) {
        f.fillRect(Math.round(tail + j), Math.round(wy - lift - Math.abs(j) * .4), 1, 1 + Math.round(Math.abs(j) * .35));
      }
    }
    f.restore();
  }

  /* ---------- Dolphins: drawn on the pixel grid each frame, so they bend and turn cleanly ---------- */
  const art = document.createElement("canvas");
  const pen = art.getContext("2d", {willReadFrequently: true});
  function dolphin(L, angle, flex, haze, flip, light) {
    const S = Math.ceil(L * 1.6) + 6;
    art.width = art.height = S;
    pen.save(); pen.translate(S / 2, S / 2); pen.rotate(angle); if (flip) pen.scale(1, -1);
    const spine = [], up = [], lo = [];
    for (let i = 0; i <= 24; i++) {
      const s = i / 24, s2 = Math.min(1, s + .01);
      const x = (s - .5) * L, y = -flex * L * .22 * Math.sin(Math.PI * s);
      const x2 = (s2 - .5) * L, y2 = -flex * L * .22 * Math.sin(Math.PI * s2);
      const n = Math.atan2(y2 - y, x2 - x) - Math.PI / 2;
      // Slim tail stock, full chest, rounded melon and a short blunt beak.
      const k = s < .25 ? .22 + (s / .25) ** 1.2 * .78
        : s < .72 ? 1 - ((s - .5) / .3) ** 2 * .1
        : s < .9 ? .95 - (s - .72) / .18 * .4
        : .34 - (s - .9) / .1 * .14;
      const th = L * .14 * k;
      spine.push([x, y, n]);
      up.push([x + Math.cos(n) * th, y + Math.sin(n) * th]);
      lo.push([x - Math.cos(n) * th * .92, y - Math.sin(n) * th * .92]);
    }
    const poly = (pts, color) => { pen.fillStyle = color; pen.beginPath(); pts.forEach(p => pen.lineTo(p[0], p[1])); pen.closePath(); pen.fill(); };
    const at = (s, side, k) => { const [x, y, n] = spine[Math.round(s * 24)]; return [x + Math.cos(n) * side * k, y + Math.sin(n) * side * k]; };
    poly([...up, ...lo.slice().reverse()], "#f00");
    poly([up[11], up[15], at(.43, 1, L * .27)], "#f00");        // dorsal fin
    poly([lo[16], lo[18], at(.58, -1, L * .22)], "#f00");       // flipper
    const [tx, ty, tn] = spine[0], tang = tn + Math.PI / 2;
    const tip = (back, side) => [tx - Math.cos(tang) * L * back + Math.cos(tn) * L * side,
                                 ty - Math.sin(tang) * L * back + Math.sin(tn) * L * side];
    poly([tip(-.06, 0), tip(.1, .17), tip(.02, 0), tip(.1, -.17)], "#f00");   // flukes
    poly([...spine.slice(6, 23).map(([x, y, n]) => [x - Math.cos(n) * L * .01, y - Math.sin(n) * L * .01]),
          ...lo.slice(6, 23).reverse()], "#0f0");
    const eye = at(.84, 1, L * .03);
    pen.fillStyle = "#00f"; pen.fillRect(Math.round(eye[0] + S / 2) - S / 2, Math.round(eye[1] + S / 2) - S / 2, 1, 1);
    pen.restore();
    // Snap every pixel to a solid colour, then outline it and catch the light on its back.
    const hazeTo = tone([120,180,214], [214,160,170], [34,56,88], light);
    const back = mix(tone([66,113,140], [86,86,120], [22,38,58], light), hazeTo, haze);
    const belly = mix(tone([220,237,223], [236,196,176], [44,68,92], light), hazeTo, haze * .8);
    const line = mix(tone([24,52,72], [40,32,62], [9,18,30], light), hazeTo, haze * .7);
    const rim = mix(tone([150,196,214], [255,196,150], [184,212,238], light), hazeTo, haze * .5);
    const lit = light.darkness > .4 || light.twilight > .4;
    const img = pen.getImageData(0, 0, S, S), px = img.data, solid = new Uint8Array(S * S);
    for (let i = 0; i < S * S; i++) solid[i] = px[i * 4 + 3] > 120 ? 1 : 0;
    const open = (x, y) => x < 0 || y < 0 || x >= S || y >= S || !solid[y * S + x];
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const i = y * S + x, o = i * 4;
      if (!solid[i]) { px[o + 3] = 0; continue; }
      let c = px[o + 2] > 120 ? line : px[o + 1] > 120 ? belly : back;
      if (open(x, y - 1)) c = lit ? rim : line;
      else if (open(x - 1, y) || open(x + 1, y) || open(x, y + 1)) c = line;
      else if (!lit && open(x, y - 2) && px[o + 1] < 120) c = rim;
      px[o] = c[0]; px[o + 1] = c[1]; px[o + 2] = c[2]; px[o + 3] = 255;
    }
    pen.putImageData(img, 0, 0);
    return S;
  }

  // A pair leaps together near the shore; a third jumps farther out.
  const pod = [{id: 1, d: .86, period: 6.4, offset: 0},
               {id: 2, d: .82, period: 6.4, offset: 0, delay: .4, buddy: 1},
               {id: 3, d: .42, period: 7.9, offset: 2.7}];
  const drops = [], rings = [];
  function splash(x, y, scale, big) {
    for (let i = 0; i < (big ? 16 : 9); i++) {
      drops.push({x: x + (Math.random() - .5) * 4 * scale, y, line: y, vx: (Math.random() - .5) * 1.1 * scale,
        vy: -(.8 + Math.random() * 1.5) * scale, g: .13 * scale});
    }
    rings.push({x, y, age: 0, scale});
  }
  function leap(dp, xs, dir, p, light) {
    const scale = .42 + dp.d * .62, wy = waterLine(dp.d), haze = Math.max(0, .55 - dp.d * .6);
    const span = 46 * scale, L = 34 * scale, height = 33 * scale, sink = 7 * scale;
    const pos = q => [xs + dir * q * span, wy + sink - 4 * q * (1 - q) * height];
    const [x, y] = pos(p), [x2, y2] = pos(Math.min(1, p + .02)), [x0, y0] = pos(Math.max(0, p - .02));
    const S = dolphin(L, Math.atan2(y2 - y0, x2 - x0), .2 + .2 * Math.sin(Math.PI * p), haze, dir < 0, light);
    f.save();
    f.beginPath(); f.rect(0, 0, LW, wy + 1); f.clip();
    f.drawImage(art, Math.round(x - S / 2), Math.round(y - S / 2));
    f.restore();
    if (p < .25 || p > .8) {              // water sheets off the body at the surface
      const at = p < .25 ? xs : xs + dir * span;
      f.fillStyle = light.night ? "rgba(170,210,235,.7)" : "rgba(240,255,252,.9)";
      for (let j = -3; j <= 3; j++) f.fillRect(Math.round(at + j * 1.5 * scale), wy - (j % 2 ? 1 : 0), 2, 1);
    }
  }
  function swim(dp, time, light) {
    const scale = .42 + dp.d * .62, wy = waterLine(dp.d);
    const base = time + dp.offset, n = Math.floor(base / dp.period);
    const local = base - n * dp.period - (dp.delay || 0);
    const key = dp.buddy || dp.id, dir = hash(n * 3 + key) > .5 ? 1 : -1;
    const span = 46 * scale;
    const xs = LW * (.18 + .5 * hash(n * 7 + key * 11)) + (dp.buddy ? -dir * 16 * scale : 0);
    const was = dp.last ?? local;
    dp.last = local;
    if (local < 0) return;
    if (was < 1.6 && local >= 1.6) splash(xs, wy, scale, false);
    if (was < 3.05 && local >= 3.05) splash(xs + dir * span, wy, scale, true);
    if (local < 1.6) {                     // a shadow glides just under the surface first
      const k = local / 1.6, x = xs - dir * (1 - k) * 34 * scale, len = Math.round(34 * scale * .9);
      f.fillStyle = `rgba(6,30,48,${.32 * Math.sin(Math.PI * Math.min(1, k * 1.25)) ** .5})`;
      for (let j = 0; j < len; j++) {
        f.fillRect(Math.round(x - len / 2 + j), wy + 2, 1, 1 + Math.round(Math.sin(Math.PI * j / len) * 2 * scale));
      }
    } else if (local <= 3.05) leap(dp, xs, dir, (local - 1.6) / 1.45, light);
  }
  function spray(light) {
    const c = light.night ? "190,222,240" : "246,255,252";
    for (let i = drops.length - 1; i >= 0; i--) {
      const dr = drops[i];
      dr.x += dr.vx; dr.y += dr.vy; dr.vy += dr.g;
      if (dr.y > dr.line) { drops.splice(i, 1); continue; }
      f.fillStyle = `rgba(${c},.95)`;
      f.fillRect(Math.round(dr.x), Math.round(dr.y), 1, 1);
    }
    for (let i = rings.length - 1; i >= 0; i--) {
      const r = rings[i];
      r.age += 1 / 36;
      if (r.age >= 1) { rings.splice(i, 1); continue; }
      const rx = (3 + r.age * 16) * r.scale, ry = rx * .28;
      f.fillStyle = `rgba(${c},${(1 - r.age) * .75})`;
      for (let a = 0; a < Math.PI * 2; a += .9 / rx) f.fillRect(Math.round(r.x + Math.cos(a) * rx), Math.round(r.y + Math.sin(a) * ry), 1, 1);
    }
  }

  /* ---------- Fireworks over the bay on every night; a fuller show at New Year ---------- */
  const SW = show.width, SH = show.height, horizon = Math.round(SH * .502);
  const SHELLS = [
    {kind: "peony", colors: ["#ff5d8f", "#ffd166", "#7bdff2", "#b892ff", "#7cf29c"]},
    {kind: "willow", colors: ["#ffcf7a"]},
    {kind: "ring", colors: ["#9be7ff", "#ff9bd2", "#fff1a8"]},
    {kind: "crackle", colors: ["#ffffff", "#ffe08a"]}
  ];
  const stars = [], rockets = [], flashes = [];
  let nextLaunch = 0;
  const rgba = (hex, a) => {
    const n = parseInt(hex.slice(1), 16);
    return `rgba(${n >> 16},${n >> 8 & 255},${n & 255},${clamp(a)})`;
  };
  const festive = () => {
    const {season, seasonEffects} = document.documentElement.dataset;
    return season === "newyear" && seasonEffects === "1";
  };
  const lit = () => getComputedStyle(show).display !== "none";
  function skyWindow() {
    const left = parseFloat(bay.style.getPropertyValue("--sky-left")) / 100 || 0;
    const width = parseFloat(bay.style.getPropertyValue("--sky-width")) / 100 || 1;
    return [left, width];
  }
  function launch(x, top) {
    const shell = SHELLS[Math.floor(Math.random() * SHELLS.length)];
    rockets.push({x, y: horizon - 1, vx: (Math.random() - .5) * .25, vy: -(1.9 + Math.random() * .5),
      top: top ?? 16 + Math.random() * horizon * .4, shell});
  }
  function burst(r) {
    const {kind, colors} = r.shell, color = colors[Math.floor(Math.random() * colors.length)];
    const count = {peony: 90, willow: 70, ring: 56, crackle: 54}[kind];
    for (let i = 0; i < count; i++) {
      const a = kind === "ring" ? i / count * Math.PI * 2 : Math.random() * Math.PI * 2;
      const speed = kind === "ring" ? 1.05 : (kind === "willow" ? .95 : 1.25) * Math.sqrt(.3 + .7 * Math.random());
      stars.push({x: r.x, y: r.y, vx: Math.cos(a) * speed, vy: Math.sin(a) * speed * (kind === "ring" ? .55 : 1),
        age: 0, max: kind === "willow" ? 95 + Math.random() * 30 : 48 + Math.random() * 22,
        drag: kind === "willow" ? .975 : .968, g: kind === "willow" ? .016 : .022, color, kind, trail: []});
    }
    flashes.push({x: r.x, y: r.y, color, k: 1});
  }
  function fireworks(time) {
    sky.clearRect(0, 0, SW, SH);
    if (!lit()) { stars.length = rockets.length = flashes.length = 0; return; }
    const grand = festive();
    show.dataset.show = grand ? "newyear" : "night";
    if (time > nextLaunch) {
      const [left, width] = skyWindow();
      const finale = grand && Math.floor(time / 12) !== Math.floor(last / 12);
      for (let i = 0; i < (finale ? 5 : 1); i++) launch(SW * (left + width * (.15 + Math.random() * .7)));
      nextLaunch = time + (grand ? .7 + Math.random() * .9 : 2.2 + Math.random() * 2.8);
    }
    sky.save();
    sky.globalCompositeOperation = "lighter";
    for (let i = flashes.length - 1; i >= 0; i--) {
      const fl = flashes[i];
      fl.k *= .93;
      if (fl.k < .03) { flashes.splice(i, 1); continue; }
      const glow = sky.createRadialGradient(fl.x, fl.y, 0, fl.x, fl.y, 46);
      glow.addColorStop(0, rgba(fl.color, .45 * fl.k)); glow.addColorStop(1, rgba(fl.color, 0));
      sky.fillStyle = glow; sky.fillRect(fl.x - 46, fl.y - 46, 92, 92);
      // A soft pool of the same colour on the water under the burst.
      const pool = sky.createRadialGradient(fl.x, horizon + 10, 0, fl.x, horizon + 10, 60);
      pool.addColorStop(0, rgba(fl.color, .24 * fl.k)); pool.addColorStop(1, rgba(fl.color, 0));
      sky.fillStyle = pool; sky.fillRect(fl.x - 60, horizon + 1, 120, SH - horizon);
    }
    for (let i = rockets.length - 1; i >= 0; i--) {
      const r = rockets[i];
      r.x += r.vx; r.y += r.vy; r.vy += .018;
      stars.push({x: r.x + Math.random() - .5, y: r.y + 1, vx: 0, vy: .15, age: 0, max: 14, drag: .9, g: 0, color: "#ffd9a0", kind: "spark", trail: []});
      sky.fillStyle = "#fff3d6";
      sky.fillRect(Math.round(r.x), Math.round(r.y), 1, 2);
      if (r.y <= r.top || r.vy > -.35) { burst(r); rockets.splice(i, 1); }
    }
    for (let i = stars.length - 1; i >= 0; i--) {
      const q = stars[i];
      q.trail.push([q.x, q.y]);
      if (q.trail.length > (q.kind === "willow" ? 7 : 3)) q.trail.shift();
      q.vx *= q.drag; q.vy = q.vy * q.drag + q.g; q.x += q.vx; q.y += q.vy; q.age++;
      if (q.age > q.max || q.y > horizon + 1) {
        if (q.kind === "crackle" && q.age > q.max) for (let k = 0; k < 2; k++) {
          stars.push({x: q.x, y: q.y, vx: (Math.random() - .5) * .8, vy: (Math.random() - .5) * .8, age: 0, max: 8, drag: .9, g: .01, color: "#ffffff", kind: "spark", trail: []});
        }
        stars.splice(i, 1);
        continue;
      }
      const fade = 1 - q.age / q.max;
      const twinkle = q.kind === "peony" && fade < .35 ? (Math.random() > .5 ? 1 : .25) : 1;
      const a = Math.min(1, fade * 1.6) * twinkle;
      q.trail.forEach(([tx, ty], k) => {
        sky.fillStyle = rgba(q.color, a * (k + 1) / (q.trail.length + 2) * .6);
        sky.fillRect(Math.round(tx), Math.round(ty), 1, 1);
      });
      if (q.kind !== "spark" && fade > .45) {          // a soft halo while the star is hot
        sky.fillStyle = rgba(q.color, a * .22);
        sky.fillRect(Math.round(q.x) - 1, Math.round(q.y) - 1, 3, 3);
      }
      const size = q.age < 10 ? 2 : 1;
      sky.fillStyle = rgba(q.age < 8 ? "#ffffff" : q.color, a);
      sky.fillRect(Math.round(q.x), Math.round(q.y), size, size);
      // Mirror into the bay, squashed and broken up by the ripples.
      const ry = horizon + (horizon - q.y) * .5 + 1;
      if (ry < SH && Math.sin(ry * 2.1 + time * 9 + q.x) > -.3) {
        const depth = (ry - horizon) / (SH - horizon);
        sky.fillStyle = rgba(q.color, a * .42 * (1 - depth * .7));
        sky.fillRect(Math.round(q.x + Math.sin(ry * 1.3 + time * 7) * (.5 + depth * 3)), Math.round(ry), 1 + Math.round(depth * 2), 1);
      }
    }
    sky.restore();
  }
  // Tap the night sky to send one up.
  bay.addEventListener("click", e => {
    if (!lit() || motion.matches) return;
    const box = show.getBoundingClientRect();
    const y = (e.clientY - box.top) / box.height * SH;
    if (y >= horizon - 4) return;
    launch((e.clientX - box.left) / box.width * SW, Math.max(10, y));
    if (!timer) refresh();
  });

  /* ---------- Breakers along the strand ---------- */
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

  /* ---------- One clock for all of it ---------- */
  function draw() {
    const still = motion.matches;
    const time = still ? 1.5 : performance.now() / 1000;
    const light = lighting();
    f.clearRect(0, 0, LW, LH);
    f.imageSmoothingEnabled = false;
    if (ready) {
      swells(time, light);
      glints(time, light);
      whale(time, light, still);
      if (still) {
        // A held frame: the near pair's leader and the distant dolphin, both mid-leap.
        leap(pod[0], LW * .2, 1, .45, light);
        leap(pod[2], LW * .62, -1, .5, light);
      } else {
        pod.slice().sort((a, c) => a.d - c.d).forEach(dp => swim(dp, time, light));
        spray(light);
      }
    }
    breakers(time);
    if (!still) fireworks(time); else sky.clearRect(0, 0, SW, SH);
    last = time;
  }
  function refresh() {
    clearInterval(timer);
    timer = 0;
    if (!visible || document.hidden) return;
    draw();
    if (!motion.matches) timer = setInterval(draw, 1000/20);
  }
  plate.addEventListener("load", () => {
    paintWater();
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
  new MutationObserver(refresh).observe(document.documentElement, {
    attributes: true, attributeFilter: ["data-season", "data-season-artwork", "data-season-effects", "data-theme"]
  });
  motion.addEventListener("change",refresh);
  document.addEventListener("visibilitychange",refresh);
})();

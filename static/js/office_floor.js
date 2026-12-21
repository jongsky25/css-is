function tappedOutside(dialog, e) {
  const r = dialog.getBoundingClientRect();
  return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
}
// The neighborhood map's ferry is cut from the landscape or the portrait artwork, and
// only one is on screen. An SVG <image> downloads even when hidden, so each gets its
// address only once its map is shown (UX telemetry, December 2026: about 0.5 MB saved).
function loadVisibleHarborArt() {
  document.querySelectorAll(".of-harbor image[data-href]").forEach((img) => {
    const svg = img.closest("svg");
    if (svg && getComputedStyle(svg).display !== "none") {
      img.setAttribute("href", img.dataset.href);
      img.removeAttribute("data-href");
    }
  });
}
loadVisibleHarborArt();
window.matchMedia("(orientation: portrait)").addEventListener("change", loadVisibleHarborArt);

// The Field's flowing-water texture (0.65 MB) loads once someone opens the Field, not
// with every visit to the Office floor.
function loadFieldArtWhenShown() {
  const room = document.getElementById("of-room");
  const texture = document.querySelector(".field-flow-texture[data-href]");
  if (!room || !texture) return;
  const load = () => {
    if (room.dataset.scene !== "field" || !texture.dataset.href) return;
    texture.setAttribute("href", texture.dataset.href);
    texture.removeAttribute("data-href");
  };
  load();
  new MutationObserver(load).observe(room, {attributes: true, attributeFilter: ["data-scene"]});
}
loadFieldArtWhenShown();
// Virtual office (/office): work settings, live presence, walking companions, pokes and
// chat bubbles. Nothing here is stored: bubbles and walks exist only in open pages.
// Each page walks the companions itself, so the server never streams positions.
(function () {
  "use strict";
  const room = document.getElementById("of-room");
  if (!room) return;
  const me = Number(room.dataset.me);
  const status = document.getElementById("of-status");
  const form = document.getElementById("of-say");
  const input = document.getElementById("of-text");
  const mate = (id) => room.querySelector('.of-mate[data-id="' + Number(id) + '"]');
  const nameOf = (id) => { const d = mate(id); return d ? d.dataset.name : "Someone"; };
  const reducedMotion = "(prefers-reduced-motion: reduce)";
  const still = () => window.matchMedia(reducedMotion).matches;
  let statusTimer = null;

  function note(text) {
    const output = document.querySelector("#of-viewer[open] #of-viewer-status") || status;
    output.textContent = text;
    clearTimeout(statusTimer);
    statusTimer = setTimeout(() => { status.textContent = ""; document.getElementById("of-viewer-status").textContent = ""; }, 4000);
  }

  function bubble(id, text, ms, kind) {
    const d = mate(id);
    if (!d) return;
    actors.get(d)?.endPass?.();
    stopIdle(d);
    const old = d.querySelector(".of-bubble");
    if (old) old.remove();
    const b = document.createElement("span");
    b.className = "of-bubble" + (kind ? " " + kind : "");
    b.textContent = text;                       // textContent: never interpreted as HTML
    const bounds = d.getBoundingClientRect();
    if (bounds.left < 80) b.classList.add("l");
    else if (window.innerWidth - bounds.right < 80) b.classList.add("r");
    d.appendChild(b);
    setTimeout(() => b.remove(), ms || 7000);
  }

  // Map and directory use the same companion buttons, including their live state.
  const destinations = document.querySelectorAll("#of-destinations [data-scene]");
  const mapLight = document.querySelector(".of-map-light");
  function updateMapLight(distanceFromNoon) {
    const night = Math.max(0, Math.min(1, distanceFromNoon - 6));
    const warmth = Math.max(0, 1 - Math.abs(distanceFromNoon - 6) / 2);
    const alpha = night * 0.34 + warmth * 0.20 * (1 - night);
    const tint = [255, 163, 67].map((day, i) =>
      Math.round(day + ([27, 44, 90][i] - day) * night));
    mapLight.style.backgroundColor = `rgba(${tint.join(",")}, ${alpha})`;
  }
  const list = document.getElementById("of-list");
  const zoom = document.getElementById("of-zoom");
  const {Terrain, distance, standingGap} = window.OfficeTerrain;
  const lanterns = Array.from(room.querySelectorAll(".of-parol"));
  const huntDialog = document.getElementById("parol-dialog");
  const huntMessage = document.getElementById("parol-message");
  const interact = document.getElementById("parol-interact");
  const equipNow = document.getElementById("parol-equip");
  const skinButton = document.getElementById("office-skin");
  let selectedParol = null;
  let approachAccepted = false;
  let collecting = false;
  const idleSelector = '[data-motion="pastime"],[data-motion="stretch"],[data-motion^="idle-"]';
  const actors = new Map();
  let floorCamera;
  // Companions change spots within a scene. Reading offsetParent between
  // position writes forces the browser to lay out the floor for each walker.
  const visible = el => actors.get(el)?.scene === room.dataset.scene;
  const onMap = el => room.classList.contains("map-mode") && visible(el);
  const walks = el => actors.has(el);

  // Let the beach light reach the sand through its dusk overlay. The shade
  // samples each wearer's position without changing the avatar's depth order.
  const beachShade = room.querySelector(".beach-shade");
  const beachLights = new Set();
  function beachLight(el, equipped) {
    if (!el.closest(".of-scene-leave") || el.classList.contains("tile") ||
        beachLights.has(el) === equipped) return;
    if (equipped) {
      beachLights.add(el);
      const {x,y} = actors.get(el).position;
      beachShade.style.setProperty("--lamp-" + el.dataset.id, x + "% " + (y-3) + "%");
    } else {
      beachLights.delete(el);
      beachShade.style.removeProperty("--lamp-" + el.dataset.id);
    }
    beachShade.style.maskImage = Array.from(beachLights, wearer =>
      "radial-gradient(ellipse 13cqw 10cqw at var(--lamp-" + wearer.dataset.id +
      "), rgb(0 0 0 / calc(1 - var(--darkness))) 12%, black 100%)").join(",");
  }

  function draw(el, point) {
    const actor = actors.get(el);
    actor.position = point;
    if (beachLights.has(el)) beachShade.style.setProperty("--lamp-" + el.dataset.id,
      point.x + "% " + (point.y-3) + "%");
    if (el.classList.contains("me")) floorCamera?.track(point);
    if (el.hasAttribute("data-afloat")) {
      // Project the whole seated sprite from the bay horizon (y ≈ -32)
      // to the surf at the launch. These are map coordinates, independent of zoom.
      const depth = Math.max(0, Math.min(1, (point.y + 32) / 53));
      el.style.setProperty("--kayak-scale", .20 + .97 * depth);
      el.toggleAttribute("data-offshore", depth < .4);
      if (el.classList.contains("me")) {
        const map = el.closest(".of-map");
        map.style.setProperty("--kayak-x", point.x + "%");
        map.style.setProperty("--kayak-y", point.y + "%");
      }
    }
    if (selectedParol && el.dataset.id === String(me)) updateInteraction();
    el.style.setProperty("--x", point.x + "%");
    el.style.setProperty("--y", point.y + "%");
    // Maps are 4:3. Supply lengths directly since WebKit can resolve CSS
    // percentage division against the button instead of the painted map.
    el.style.setProperty("--of-shift", point.x + "cqw " + point.y * .75 + "cqw");
    el.style.setProperty("--depth", String(Math.round(point.y)));
  }

  function occupied(world, except, partner) {
    const points = [];
    for (const a of actors.values()) {
      if (a.world !== world || a === except || a === partner) continue;
      points.push(a.goal);
      // Reserve the destination immediately, while still allowing room to
      // pass a walker or a companion already seated beyond the approach.
      if (world.dense || a.area === "beach") {
        if (a.position !== a.goal) points.push(a.position);
        if (a.walking && a.contact) points.push(a.contact);
      }
    }
    return points;
  }

  // Anchor points are percentages of the 4:3 sand painting. Keep the body
  // above the feet clear of landmark buttons as well as their walk-up points.
  function prepareBeach(scene, world, approaches) {
    const controls = Array.from(scene.querySelectorAll(".beach-landmark"), button => {
      const style = getComputedStyle(button);
      // The plus sign sits at the lower right of the button.
      return {x:parseFloat(style.getPropertyValue("--beach-x")) + 2,
              y:parseFloat(style.getPropertyValue("--beach-y")) + 6};
    }).filter(p => Number.isFinite(p.x) && Number.isFinite(p.y));
    const crowded = scene.classList.contains("crowded");
    const furniture = Array.from(scene.querySelectorAll(".of-item:not(.beach-landmark)"),
      item => ({x:Number(item.dataset.x), y:Number(item.dataset.y)}));
    const grill = scene.querySelector('.beach-landmark[data-item="bbq"]');
    const diner = {x:Number(grill.dataset.x), y:Number(grill.dataset.y)};
    for (const p of world.areas.beach) {
      // Reserve the diner's tap area, including space for heads below the stall.
      if (Math.abs(p.x-diner.x) < 7 && Math.abs(p.y-diner.y) < 10) {
        p.sandSpace = 0;
        continue;
      }
      // The lounger, striped chair and coffee table extend above their
      // anchors. Keep their centers clear of standing buttons, including
      // the invisible portion above a smaller companion on a phone.
      if (furniture.some(q => Math.abs(p.x-q.x) < (crowded ? 6 : 7) &&
                              p.y > q.y-6 && p.y < q.y+(crowded ? 11 : 16))) {
        p.sandSpace = 0;
        continue;
      }
      // Allow a closer approach to furniture than to another companion.
      p.sandSpace = Math.min(...approaches.map(q => distance(p,q)+2),
                             ...controls.map(q => distance(p,q)+1));
    }
  }

  function beachSpace(p, neighbours, own) {
    let space = p.sandSpace;
    // Use the rectangular footprint of 6:7 artwork on a 4:3 map.
    for (const q of neighbours) {
      space = Math.min(space, standingGap(p,q));
    }
    // Leave room for the viewer's nameplate under their feet.
    if (own) {
      const dx = Math.max(0, Math.abs(p.x-own.x)-7);
      const dy = Math.max(0, Math.abs(p.y-own.y-8)-4);
      space = Math.min(space, Math.hypot(dx,dy*.75)+1);
    }
    return space;
  }

  function beachStart(choices, neighbours, own) {
    let best, high = -1;
    for (const p of choices) {
      const space = beachSpace(p,neighbours,own);
      if (space > high) { high = space; best = p; }
    }
    return best;
  }

  for (const scene of room.querySelectorAll(".of-scene")) {
    const world = new Terrain(scene.dataset.scene,scene.classList.contains("dense"));
    // Leave furniture approaches open when placing the initial standing roster.
    const approaches = Array.from(scene.querySelectorAll(".of-item"), item => ({
      x:Number(item.dataset.x), y:Number(item.dataset.y)
    }));
    // A lantern is anchored near the feet. Reserve space below it so it
    // does not cover a face on arrival.
    for (const lantern of scene.querySelectorAll(".of-parol:not([hidden])")) {
      approaches.push({x:Number(lantern.dataset.x), y:Number(lantern.dataset.y) + 5});
    }
    const sprites = Array.from(scene.querySelectorAll(".of-mate:not(.tile)"));
    const self = scene.querySelector(".of-mate.me:not(.tile)");
    if (world.areas.beach) prepareBeach(scene,world,approaches);
    // Give the viewer first choice of a clear spot for their nameplate.
    // The list and keyboard order stay unchanged.
    if (world.areas.beach || sprites.length >= 4) {
      sprites.sort((a,b) => Number(b === self) - Number(a === self));
    }
    const useStarts = world.dense || (scene.dataset.scene === "office" && sprites.length >= 4);
    const arrivals = {};
    for (const el of sprites) {
      const area = el.parentElement.dataset.spot;
      const index = arrivals[area] || 0;
      arrivals[area] = index + 1;
      let goal = useStarts && world.starts[area]?.[index];
      if (!goal) {
        const neighbours = occupied(world);
        const choices = world.areas[area];
        goal = area === "beach" ? beachStart(choices,neighbours,actors.get(self)?.goal) :
          world.place(area,[...approaches,...neighbours],Number(el.dataset.id) * 79);
      }
      const profile = scene.dataset.scene === "office" && window.OfficeRoutines.interest(el.dataset.id);
      if (profile) el.dataset.interest = profile.key;
      actors.set(el, {world, profile, scene:scene.dataset.scene, goal, area, position:goal, journey:0, nextAt:Date.now() + Math.random()*3500,
                      gait:gait(el), pace:.9 + Math.random()*.2,
                      idleSince:Date.now(), idleAfter:0, manualUntil:0});
      draw(el,goal);
      if (el.classList.contains("christmas-outfit")) beachLight(el,true);
    }
  }
  room.classList.add("tabbed", "map-mode");
  list.hidden = zoom.hidden = false;

  const neighborhood = document.getElementById("of-neighborhood");
  const mapButton = document.getElementById("of-open-map");
  function openMap() {
    stopIdles();
    neighborhood.showModal();
    neighborhood.querySelector(`[data-scene="${room.dataset.scene}"]`).focus({preventScroll:true});
  }
  function positionOf(companion = mate(me)) {
    return actors.get(companion)?.position;
  }
  floorCamera = window.officeFloorCamera(room, centerCamera, openMap, positionOf);
  mapButton.hidden = false;
  mapButton.addEventListener("click", openMap);
  neighborhood.addEventListener("cancel", event => {
    event.preventDefault();
    neighborhood.querySelector(".of-map-home").focus();
  });

  function setList(active) {
    if (active) stopIdles();
    room.classList.toggle("map-mode", !active);
    list.setAttribute("aria-pressed", String(active));
    zoom.hidden = document.getElementById("of-expand").hidden = active;
  }
  list.addEventListener("click", () => setList(room.classList.contains("map-mode")));

  function centerCamera() {
    const scene = room.querySelector('.of-scene[data-scene="' + room.dataset.scene + '"]');
    const camera = scene.querySelector(".of-camera");
    const own = actors.get(scene.querySelector(".of-mate.me"));
    const point = own ? own.position : {x:50,y:50};
    camera.scrollLeft = camera.scrollWidth * point.x / 100 - camera.clientWidth / 2;
    if (scene.dataset.scene === "leave") {
      camera.scrollTop = 0;
    } else {
      camera.scrollTop = camera.scrollHeight * point.y / 100 - camera.clientHeight / 2;
    }
  }
  zoom.addEventListener("click", () => {
    const active = room.classList.toggle("zoomed");
    zoom.textContent = active ? "Zoom out" : "Zoom in";
    zoom.setAttribute("aria-pressed", String(active));
    centerCamera();
  });
  destinations.forEach(pin => pin.addEventListener("click", () => {
    neighborhood.close();
    room.dataset.scene = pin.dataset.scene;
    setList(false);
    floorCamera.open();
  }));
  // People tap the buildings, not only their small labels (UX telemetry, December 2026:
  // 96 taps on the map itself did nothing). A tap on the artwork goes to the nearest
  // place if it is reasonably close to its label; a tap in open water does nothing.
  const destinationMap = document.getElementById("of-destinations");
  if (destinationMap) destinationMap.addEventListener("click", (e) => {
    if (e.target.closest("button, a")) return;
    let best = null, bestDist = Infinity;
    destinations.forEach(pin => {
      const r = pin.getBoundingClientRect();
      if (!r.width) return;
      const d = Math.hypot(e.clientX - (r.left + r.width / 2), e.clientY - (r.top + r.height / 2));
      if (d < bestDist) { best = pin; bestDist = d; }
    });
    const reach = Math.min(window.innerWidth, window.innerHeight) * 0.22;
    if (best && bestDist <= reach) best.click();
  });
  openMap();
  function lanternPoint(button) {
    return {x:Number(button.dataset.x), y:Number(button.dataset.y)};
  }

  function updateInteraction() {
    if (!selectedParol || !approachAccepted || interact.hidden) return;
    const position = actors.get(mate(me)).position;
    const nearby = distance(position, lanternPoint(selectedParol)) <= 3;
    interact.disabled = !nearby;
    const label = nearby ? "Interact" : "Walking…";
    if (interact.textContent !== label) interact.textContent = label;
  }

  function showCollection(keys) {
    const collected = new Set(keys);
    for (const button of lanterns) button.hidden = collected.has(button.dataset.parol);
    document.getElementById("parol-count").textContent = collected.size + " of " + lanterns.length + " collected";
    skinButton.hidden = collected.size !== lanterns.length;
  }

  function showSkin(el, equipped) {
    if (!el) return;
    el.classList.toggle("christmas-outfit", equipped);
    beachLight(el,equipped);
    if (Number(el.dataset.id) === me) {
      room.classList.toggle("christmas-office", equipped);
      skinButton.textContent = equipped ? "Remove Christmas skin" : "Equip Christmas skin";
    }
  }

  for (const button of lanterns) button.addEventListener("click", async () => {
    if (collecting) return;
    huntDialog.classList.remove("reward-unlocked");
    document.getElementById("parol-name").textContent = button.dataset.name + " Parol";
    const own = mate(me);
    if (own?.dataset.movable !== "1") {
      huntMessage.textContent = "Visit when your companion is on the office floor.";
      equipNow.hidden = true;
      huntDialog.showModal();
      return;
    }
    selectedParol = button;
    approachAccepted = false;
    interact.hidden = false;
    interact.disabled = true;
    interact.textContent = "Walking…";
    interact.style.left = button.style.left;
    interact.style.top = button.style.top;
    const point = lanternPoint(button);
    interact.classList.toggle("above", point.y > 80);
    const spot = button.dataset.spotName;
    const ok = await post("/office/move", {scene:"office", spot, point}, () => selectedParol === button);
    if (selectedParol !== button) return;
    if (!ok) {
      interact.hidden = true;
      selectedParol = null;
      return;
    }
    approachAccepted = true;
    const actor = actors.get(own);
    if (distance(actor.goal, point) > .01) floorMove(me, spot, point);
    updateInteraction();
  });

  interact.addEventListener("click", async () => {
    const button = selectedParol;
    if (!button || interact.disabled) return;
    approachAccepted = false;
    collecting = true;
    interact.disabled = true;
    const result = await post("/office/parol", {parol:button.dataset.parol});
    collecting = false;
    selectedParol = null;
    interact.hidden = true;
    equipNow.hidden = true;
    if (!result) {
      huntMessage.textContent = "Couldn’t save this pickup. Close and try again.";
      huntDialog.showModal();
      return;
    }
    showCollection(result.collected);
    const count = result.collected.length;
    const remaining = lanterns.length - count;
    huntMessage.textContent = count + " of " + lanterns.length + " collected · " +
      (remaining ? remaining + " left." : "0 left. Christmas skin unlocked! Equip your glowing cape and lantern-lit office.");
    document.getElementById("parol-name").textContent = button.dataset.name + " Parol found!";
    if (remaining === 0) {
      huntDialog.classList.add("reward-unlocked");
      document.getElementById("parol-name").textContent = "Parol Keeper";
    }
    equipNow.hidden = remaining !== 0;
    huntDialog.showModal();
    (remaining ? document.getElementById("parol-close") : equipNow).focus();
  });

  document.getElementById("parol-close").addEventListener("click", () => huntDialog.close());

  async function setSkin(equipped) {
    skinButton.disabled = equipNow.disabled = true;
    const result = await post("/office/skin", {equipped});
    skinButton.disabled = equipNow.disabled = false;
    if (result) {
      const own = mate(me);
      showSkin(own, result.equipped);
      if (own && result.equipped) {
        own.classList.add("of-reveal");
        window.setTimeout(() => own.classList.remove("of-reveal"), 950);
      }
      if (huntDialog.open) huntDialog.close();
    } else if (huntDialog.open) huntMessage.textContent = "Couldn’t equip the skin. Try again.";
  }
  equipNow.addEventListener("click", () => setSkin(true));
  skinButton.addEventListener("click", () => setSkin(!room.classList.contains("christmas-office")));

  // Distances are percentages of map width; each gait has its own ground speed and step time.
  function gait(el) {
    const w = el.querySelector(".avwrap");
    if (w.dataset.gait === "av-do-plod") {
      return {name:"av-do-plod", speed:5.3, step:1.15, push:.23};
    }
    if (w.dataset.gait === "av-do-bound") return {name:"av-do-bound", speed:9.6, step:.48, push:.52};
    if (w.dataset.gait === "av-do-fly") return {name:w.dataset.gait, speed:10, step:.48, push:.12};
    if (w.dataset.gait === "av-do-swim") return {name:w.dataset.gait, speed:7, step:.85, push:.18};
    return {name:"av-do-trot", speed:8.3, step:.57, push:.12};
  }

  // The button stays anchored at the feet. Only its artwork acts out a beat.
  // Let the seat finish its own animation, ignoring events from the gait inside.
  function endMotion(event) {
    if (!event.target.classList.contains("of-seat")) return;
    const el = event.target.closest(".of-mate");
    if (!el) return;
    const motion = el.dataset.motion;
    if (event.animationName === "of-" + (motion?.startsWith("idle-") ? "idle" : motion)) delete el.dataset.motion;
  }
  room.addEventListener("animationend", endMotion);
  room.addEventListener("animationcancel", endMotion);

  // Integral of smoothstep velocity. Each ramp covers half the distance
  // of cruising for the same time, preserving trip duration and seat timing.
  function rampDistance(time, ramp) {
    const u = time / ramp;
    return time * u * u * (1 - u/2);
  }

  // Contact points are inside the furniture footprint. Only the final step from its
  // walkable approach may cross the terrain boundary. Reverse that step on exit.
  const contacts = {
    office:{computer:[35.2,55.5],"computer-west":[24.8,55.5],"computer-east":[62.5,55.5],
            "computer-window":[72.9,55.5],coffee:[73,79.5],chair:[26,30.2],"chair-window":[20,19.8],sofa:[17,71]},
    field:{hut:[70.6,18.6],"water-hut":[88.1,27.1],"water-path":[73.7,77.9],computer:[62,76],coffee:[66.4,40],chair:[44,52.8]},
    leave:{treehouse:[88,26],kayak:[16,30],mat:[85,64],"umbrella-mat":[18,54],coffee:[47.4,82],chair:[64,54],sofa:[34,62]},
    cafe:{coffee:[47,25],pastry:[69,25],muffin:[72,25],booth:[5.6,35],"booth-inner":[12.2,33],chair:[80,76],sofa:[7.1,55],computer:[37.4,65],"computer-middle":[51.1,65],"computer-right":[64.8,65]},
  };

  const settingPoses = {cafe:{booth:"chair","booth-inner":"chair"}, office:{chair:"meeting-near","chair-window":"meeting-window"}, field:{computer:"survey"}, leave:{chair:"lookout"}};

  // Sample only frames the motion loop is already drawing. Drop optional
  // movement for this visit below 40 fps. Ignore idle gaps and cap the
  // weight of a single stall so it cannot trigger the fallback on its own.
  const light = room.querySelector(".of-light");
  let quiet = navigator.connection?.saveData || navigator.deviceMemory <= 2 ||
              navigator.hardwareConcurrency <= 2;
  light.classList.toggle("of-quiet", quiet);
  let lastFrame = 0, samples = 0, frameTime = 0;
  function sampleMotion(now) {
    const gap = now - lastFrame;
    lastFrame = now;
    if (gap > 250) {
      samples = frameTime = 0;
      return;
    }
    frameTime += Math.min(gap, 50);
    if (++samples < 18) return;
    if (frameTime / samples > 25) {
      quiet = true;
      light.classList.add("of-quiet");
      settleChairs();
      stopIdles();
    }
    samples = frameTime = 0;
  }

  // One clock for all trips. A new destination replaces the previous step,
  // even if an arrival handler redirects another walker in the same frame.
  const motions = new Map();
  let pendingFrame = null;
  function schedule(actor, step) {
    motions.set(actor, step);
    if (pendingFrame === null) pendingFrame = requestAnimationFrame(advance);
  }
  function advance(now) {
    pendingFrame = null;
    const animate = !document.hidden && !still() && room.classList.contains("map-mode");
    if (!animate) settleChairs();
    else if (!quiet && room.dataset.scene === "office") sampleMotion(now);
    for (const [actor, step] of [...motions]) {
      if (motions.get(actor) !== step) continue;
      motions.delete(actor);
      step(now, animate && actor.scene === room.dataset.scene);
    }
  }

  function paddleHeading(el,start,target) {
    el.toggleAttribute("data-paddle-left", target.x < start.x);
    const heading = Math.atan2((target.y-start.y)*.75, target.x-start.x);
    el.style.setProperty("--wake-angle", heading + "rad");
  }

  // Water is outside the walking mesh. Keep the shore approach so the next
  // ordinary walk disembarks via the launch point, even mid-paddle.
  function paddle(el, target, boarding = false) {
    const actor = actors.get(el);
    motions.delete(actor);
    const start = actor.position;
    paddleHeading(el,start,target);
    const duration = still() || !onMap(el) || document.hidden ? 0 : distance(start,target) * 140;
    const settle = boarding && duration && !quiet ? 540 : 0;
    const began = performance.now() + settle;
    el.toggleAttribute("data-boarding", settle > 0);
    el.toggleAttribute("data-paddling", duration > 0 && !settle);
    const step = (now, animate) => {
      if (animate && now < began) return schedule(actor,step);
      if (el.hasAttribute("data-boarding")) {
        el.removeAttribute("data-boarding");
        el.toggleAttribute("data-paddling", animate);
      }
      const t = animate && duration ? Math.max(0,Math.min(1,(now-began)/duration)) : 1;
      draw(el, {x:start.x+(target.x-start.x)*t, y:start.y+(target.y-start.y)*t});
      if (t < 1) schedule(actor, step);
      else el.removeAttribute("data-paddling");
    };
    step(performance.now(), true);
  }

  // Tire contact follows the dirt loop and entrance traced on the 480 × 360 painting.
  const fieldRoad = new Path2D("M266 60Q305 56 346 76Q356 96 351 115Q407 161 368 199Q379 228 322 245Q271 255 241 300Q187 290 145 267Q126 247 142 228Q143 210 112 197Q73 178 97 145Q111 107 153 99Q190 96 217 79L266 60M241 300L238 360");
  const roadSurface = document.createElement("canvas").getContext("2d");
  roadSurface.lineWidth = 24;
  roadSurface.lineJoin = "round";

  function travel(el, goal, arrived, {wandering = false, contact = null, planned = false} = {}) {
    const a = actors.get(el);
    el.removeAttribute("data-paddling");
    el.removeAttribute("data-boarding");
    el.removeAttribute("data-driving");
    el.removeAttribute("data-on-dirt");
    delete el.dataset.motion;
    endGreeting(el);
    a.endPass?.();
    a.journey++;
    motions.delete(a);
    el.classList.remove("of-walking");
    const sprite = el.querySelector(".avwrap");
    const gait = a.gait;
    sprite.classList.remove(gait.name, "of-travelling");
    a.walking = false;
    const bend = wandering ? (Math.random()-.5)*.34 : 0;
    const exit = a.approach;
    let path = a.world.path(exit || a.position,goal,bend);
    if (!path.length) return;
    if (a.area === "beach") {
      a.scenicUntil = 0;
      if (distance(exit || a.position,goal) + 1e-6 >= 2.5) {
        a.recentSand = [exit || a.position, ...(a.recentSand || [])].slice(0,3);
      }
    }
    if (!planned && (a.world.dense || a.area === "beach") && !a.entering && !still() && onMap(el) && !document.hidden &&
        el.dataset.using !== "jeep" && !el.hasAttribute("data-afloat")) {
      path = a.world.passAround(path,occupied(a.world,a));
    }
    // Return to the hull painted on the sand before walking up the beach.
    // The dock lies outside the walking mesh, like a seat beyond its approach.
    const landing = exit && el.hasAttribute("data-afloat") && el.dataset.item !== "kayak";
    if (landing) path.unshift(stationContact("leave","kayak"));
    if (exit) path.unshift(a.position);
    if (contact) path.push(contact);
    a.goal = goal;
    a.contact = contact;
    function finish(animate = false) {
      a.endPass?.();
      el.removeAttribute("data-driving");
      el.removeAttribute("data-on-dirt");
      el.removeAttribute("data-paddling");
      el.toggleAttribute("data-afloat", el.dataset.item === "kayak");
      el.classList.remove("of-walking");
      a.approach = contact ? goal : null;
      draw(el,contact || goal);
      a.walking = false;
      sprite.classList.remove(gait.name, "of-travelling");
      const rest = 1800 + Math.random()**2 * (a.area === "beach" ? 16000 : 10500);
      a.nextAt = Math.max(a.nextAt, Date.now() + rest);
      delete el.dataset.motion;
      a.idleSince = Date.now();
      if (arrived) arrived();
      // An arrival can start another trip (boarding a kayak, for example).
      if (!animate || el.dataset.motion || a.walking || el.hasAttribute("data-afloat") || driving) return;
      if (/^(chair|meeting-|type|sofa|survey|lookout)/.test(el.dataset.pose || "")) {
        el.dataset.motion = "sit";
      } else if (!el.dataset.using && !a.chat) el.dataset.motion = "stop";
    }
    const lengths = [0];
    for (let i = 1; i < path.length; i++) lengths.push(lengths[i-1] + distance(path[i-1],path[i]));
    const length = lengths[lengths.length-1];
    const driving = el.dataset.using === "jeep";
    if (a.entering || length < .01 || !walks(el) || still() || !onMap(el) || document.hidden) { finish(); return; }

    const pace = a.pace * (.94 + Math.random()*.12) * (wandering ? .87 : 1);
    const speed = gait.speed * pace * (driving ? 2 : 1);
    const ramp = Math.min(.45, length/speed);
    const duration = length/speed + ramp;
    // Leave time to finish using a timed station after a long route.
    const timed = ["coffee","printer","dispenser","jump-rope","dumbbells","feeder"].includes(el.dataset.item);
    const playback = timed ? Math.max(1,duration/7) : 1;
    const strides = Math.max(1,Math.round(duration*pace/gait.step));
    const step = duration/strides;
    sprite.style.setProperty("--of-step", step/playback + "s");
    el.toggleAttribute("data-driving", driving);
    const onFoot = !driving && !el.hasAttribute("data-afloat");
    if (landing) {
      paddleHeading(el,a.position,path[1]);
      el.setAttribute("data-paddling","");
    } else if (onFoot) sprite.classList.add(gait.name, "of-travelling");
    if (onFoot) el.dataset.motion = exit ? "rise" : "push";
    el.classList.add("of-walking");
    a.walking = true;
    let index = 1, headingIndex = 0, pivotAt = 0;
    let faceLeft = el.classList.contains("left");
    const start = performance.now();
    function frame(now, animate) {
      const elapsed = Math.max(0,now-start)*playback/1000;
      if (elapsed >= duration || !animate) {
        if (pivotAt) el.classList.toggle("left",faceLeft);
        finish(animate);
        return;
      }
      // Accelerate over the first few steps and brake before reaching the destination.
      // Bounders cover more ground in the air and settle briefly on landing.
      const phase = elapsed/step * 2*Math.PI;
      const time = elapsed - gait.push * step/(2*Math.PI) * Math.sin(phase);
      let along = speed*(time-ramp/2);
      if (time < ramp) along = speed * rampDistance(time,ramp);
      else if (time > duration-ramp) along = length - speed * rampDistance(duration-time,ramp);
      while (index < path.length-1 && lengths[index] <= along) index++;
      a.approach = contact && index === path.length-1 ? goal : (exit && index <= (landing ? 2 : 1) ? exit : null);
      if (landing && index > 1 && el.hasAttribute("data-afloat")) {
        el.removeAttribute("data-afloat");
        el.removeAttribute("data-paddling");
        sprite.classList.add(gait.name, "of-travelling");
        el.dataset.motion = "rise";
      }
      const p = path[index-1], q = path[index];
      const span = lengths[index]-lengths[index-1];
      // A delayed frame can predate the segment already reached. Never extrapolate
      // backwards through furniture, or the next redirect can start inside it.
      const t = span ? Math.max(0,(along-lengths[index-1])/span) : 1;
      // Keep the previous facing through near-vertical sections. Change
      // sides at the narrowest part of the pivot, on the shared clock.
      if (index !== headingIndex && span > 0) {
        headingIndex = index;
        a.heading = {x:(q.x-p.x)/span, y:.75*(q.y-p.y)/span};
        if (Math.abs(a.heading.x) > .22 && faceLeft !== (a.heading.x < 0)) {
          faceLeft = a.heading.x < 0;
          if (onFoot) {
            el.dataset.motion = "turn";
            pivotAt = now + 90;
          } else el.classList.toggle("left",faceLeft);
        }
      }
      if (pivotAt && now >= pivotAt) {
        el.classList.toggle("left",faceLeft);
        pivotAt = 0;
      }
      const position = {x:p.x+(q.x-p.x)*t, y:p.y+(q.y-p.y)*t};
      if (driving) el.toggleAttribute("data-on-dirt", roadSurface.isPointInStroke(fieldRoad, position.x*4.8, position.y*3.6));
      draw(el,position);
      schedule(a, frame);
    }
    schedule(a, frame);
  }

  // Three vertical grid steps span 6.43% of the map width in sprite space.
  const roomToStand = (p,q) => standingGap(p,q) >= 6.4;

  // Map percentages describe the surf, the two palm shadows and the clear
  // sides of the stall. Keep the diner and the grill button outside the group.
  function beachZone(p) {
    if (p.y <= 37 && p.x >= 27 && p.x <= 70) return "shore";
    if ((p.y >= 70 && p.x <= 30) || (p.y >= 80 && p.x >= 59)) return "palms";
    if ((p.x >= 56 && p.x <= 60 && p.y >= 40 && p.y <= 60) ||
        (p.x >= 40 && p.x <= 58 && p.y >= 66 && p.y <= 70)) return "grill";
  }

  // Recent stops are per companion. Manual destinations always take priority.
  function recentlyVisited(a,p,radius = 5) {
    return a.recentSand?.some(q => distance(p,q) < radius);
  }

  // Parallel trips use the ordinary gait and pace of each walker. Look for
  // two clear lanes across the sand, or room to follow along the narrow surf.
  function beachRoute(walkers) {
    const [,a] = walkers[0], b = walkers[1]?.[1];
    const shore = walkers.every(([,actor]) => beachZone(actor.position) === "shore");
    const reserved = occupied(a.world,a,b);
    const own = walkers.findIndex(([el]) => el === beachCompanion);
    const viewer = actors.get(beachCompanion)?.goal;
    const sign = a.position.x < 50 ? 1 : -1;
    const steps = [[15*sign,0],[-15*sign,0],[10*sign,0],[-10*sign,0]];
    if (!shore) steps.push([0,40/3],[0,-40/3]);
    steps.push([7.5*sign,0],[-7.5*sign,0]);
    for (const [dx,dy] of steps) {
      // Snap each endpoint to reachable sand, keeping the two paths parallel.
      const goals = walkers.map(([,actor]) => a.world.areas.beach.find(p =>
        Math.abs(p.x-actor.position.x-dx) <= 1.25 && Math.abs(p.y-actor.position.y-dy) <= 5/3));
      const nameplate = own >= 0 ? goals[own] : viewer;
      if (goals.some((p,i) => !p || (shore && beachZone(p) !== "shore") ||
          recentlyVisited(walkers[i][1],p) ||
          beachSpace(p,reserved,i === own ? null : nameplate) < 6.4)) continue;
      if (b) {
        // Even at different points in their strides, side-by-side walkers
        // have a full standing gap across the path. Along the water allow
        // a short staggered walk with extra space for the faster follower.
        const across = (p,q) => dx ? Math.abs(p.y-q.y)*.75*6/7 : Math.abs(p.x-q.x);
        const separate = [a.position,goals[0]].every(p =>
          [b.position,goals[1]].every(q => across(p,q) >= 6.4));
        const follow = shore && Math.abs(dx) <= 10 &&
          Math.min(Math.abs(a.position.x-b.position.x),Math.abs(goals[0].x-goals[1].x)) >= 11;
        if (!separate && !follow) continue;
      }
      if (goals.every((p,i) => a.world.strollCost(walkers[i][1].position,p,reserved) === 0)) return goals;
    }
  }

  let nextPair = 0, nextShore = 0;
  function beachStroll(el,a,roster,now,budget) {
    if (neighborhood.open || still() || a.approach || el.dataset.motion || a.strollAfter > now ||
        beachZone(a.position) === "grill") return 0;
    const walkers = [[el,a]];
    let goals;
    if (budget >= 2 && now >= nextPair) {
      const speed = a.gait.speed*a.pace;
      for (const [other,b] of roster) {
        if (other === el || b.nextAt > now + 3500 || b.strollAfter > now || b.approach ||
            other.dataset.ambient || other.dataset.motion || beachZone(b.position) === "grill" ||
            distance(a.position,b.position) > 16 || !roomToStand(a.position,b.position) ||
            !available(other,b,now)) continue;
        const partnerSpeed = b.gait.speed*b.pace;
        if (Math.min(speed,partnerSpeed) < .86*Math.max(speed,partnerSpeed)) continue;
        const partner = [other,b];
        goals = beachRoute([...walkers,partner]);
        if (goals) {
          walkers.push(partner);
          nextPair = now + 22000;
          break;
        }
      }
    }
    if (!goals && now >= nextShore && beachZone(a.position) === "shore") {
      goals = beachRoute(walkers);
      if (goals) nextShore = now + 10000;
    }
    if (!goals) return 0;
    // Reserve both destinations in this turn. Each walk remains independent
    // so a tap, greeting or live claim can redirect one without moving the other.
    walkers.forEach(([member,actor],i) => {
      actor.initialized = true;
      actor.strollAfter = now + 45000;
      member.dataset.activity = walkers.length === 2 ? "Walking together" : "Walking along the shore";
      travel(member,goals[i],() => {
        actor.scenicUntil = actor.nextAt = Date.now() + 4800 + Math.random()*1800;
        member.dataset.activity = beachZone(actor.position) === "shore" ? "Watching the waves" : "Taking in the view";
      },{planned:true});
    });
    return walkers.length;
  }

  function wanderGoal(el,a,neighbours) {
    const own = a.area === "beach" && !el.classList.contains("me") ?
      actors.get(beachCompanion)?.goal : null;
    // On packed sand allow a single clear grid step when a longer walk
    // would cross another companion. Keep the same clearance at the goal.
    const minWalk = a.world.dense && a.area === "beach" ? 2.5 : 5;
    let choices = a.world.areas[el.parentElement.dataset.spot].filter(p => {
      const gap = distance(a.position,p);
      if (gap + 1e-6 < minWalk || gap > 24) return false;
      if (a.world.dense && neighbours.some(q => standingGap(p,q) < 5)) return false;
      if (a.area === "beach") return beachSpace(p,neighbours,own) >= 6;
      return neighbours.every(other => distance(other,p) > 6);
    });
    if (a.world.dense) {
      const open = choices.filter(p => neighbours.every(q => roomToStand(p,q)));
      if (open.length) choices = open;
    }
    // Return to an open arrival spot when a seat has no nearby free cell.
    if (!choices.length && a.world.dense && a.approach) {
      const free = a.world.starts[a.area].filter(p => neighbours.every(q => roomToStand(p,q)));
      if (free.length) return a.world.nearest(a.position,free);
    }
    if (!choices.length) return null;
    // Mix small adjustments with longer strolls. Prefer an onward, open stretch
    // over doubling back or cutting straight through someone else's resting place.
    const fromZone = a.area === "beach" && beachZone(a.position);
    const reach = 5 + Math.random()**(a.profile?.reach ?? 1.4) * 19;
    let best, high = -Infinity;
    // Office trips often need to round desks or pass through a door.
    // Requiring a straight line there funnels walkers into the center aisle.
    const openFloor = a.area === "beach" || (a.world.dense && a.scene !== "office");
    // Sample different parts of the candidate list on a busy floor.
    // Avoid repeating the same choice when only a few cells are open.
    const count = openFloor ? Math.min(12,choices.length) : 8;
    const offset = openFloor ? Math.random() : 0;
    for (let i = 0; i < count; i++) {
      const fraction = openFloor ? (i + offset)/count : Math.random();
      const p = choices[Math.floor(fraction*choices.length)];
      const dx = p.x-a.position.x, dy = (p.y-a.position.y)*.75;
      const gap = Math.hypot(dx,dy);
      const onward = a.heading ? (dx*a.heading.x + dy*a.heading.y)/gap : 0;
      let score = onward*3 - Math.abs(reach-gap)*.5 + Math.random()*2;
      if (openFloor) {
        const cost = a.world.strollCost(a.approach || a.position,p,neighbours);
        // A companion leaving a seat still needs a way out. For an
        // optional stroll, wait for a clearer route if everyone is close.
        if (!a.approach && cost > 4) continue;
        score -= cost;
        if (gap < 5) score -= 5;
      } else {
        for (const other of neighbours) {
          const x = other.x-a.position.x, y = (other.y-a.position.y)*.75;
          const t = (x*dx + y*dy)/(gap*gap);
          if (t > 0 && t < 1 && Math.hypot(x-t*dx,y-t*dy) < 3) score -= 4;
        }
      }
      // A nearby destination can win a close choice, never a blocked one.
      if (a.area === "beach") {
        const zone = beachZone(p);
        if (zone && zone !== fromZone) score += 3;
        if (recentlyVisited(a,p)) {
          // On packed sand wait for a new opening before retracing a step.
          // Never hold a seat just because the only exit leads back.
          if (!a.approach && Date.now()-a.idleSince < 30000 && recentlyVisited(a,p,2)) continue;
          score -= 12;
        }
      }
      if (score > high) { high = score; best = p; }
    }
    return best;
  }

  // Ambient visits only live in this page. Reserve both actors during the approach.
  function endChat(el) {
    const chat = actors.get(el)?.chat;
    if (!chat) return;
    for (const member of chat.members) {
      const actor = actors.get(member);
      actor.chat = null;
      actor.socialAfter = Date.now() + 35000;
      if (!chat.pantry) actor.nextAt = Date.now() + 2000 + Math.random()*6000;
      delete member.dataset.speaking;
      delete member.dataset.response;
      delete member.dataset.chatFacing;
      if (!chat.pantry) delete member.dataset.activity;
    }
  }

  function available(el,a,now) {
    return !el.hasAttribute("data-assigned") && !el.dataset.item && !a.walking &&
      !a.chat && !(a.scenicUntil > now) && now >= a.manualUntil && !el.matches(":hover,:focus-visible,:has(.of-bubble,.of-gesture)");
  }

  // Change poses on a handoff, not on every routine tick. One listener
  // reacts a little later and picks up the next line.
  function chatTurn(chat,now) {
    const {members,lines,turn} = chat;
    if (turn >= lines.length || (turn > 0 && (now < chat.nextTurn || still()))) return;
    chat.turn++;
    const speaker = members[turn % members.length];
    const listener = members[(turn+1) % members.length];
    const line = lines[turn];
    chat.nextTurn = now + (line.length > 10 ? 3600 : 3000);
    for (const member of members) {
      const here = actors.get(member).position;
      const there = actors.get(member === speaker ? listener : speaker).position;
      member.classList.toggle("left",there.x < here.x);
      member.dataset.chatFacing = here.y - there.y > Math.abs(here.x - there.x)*1.5 ? "away" : "across";
      member.toggleAttribute("data-speaking",member === speaker);
      delete member.dataset.response;
    }
    const {area,position} = actors.get(speaker);
    const {x,y} = position;
    const bubble = speaker.querySelector(".of-small-talk");
    // Keep the speech on the speaker's side of the grill and its plus sign.
    const besideGrill = area === "beach" && beachZone(position) === "grill";
    const below = besideGrill && y >= 66;
    bubble.classList.toggle("below-grill",below);
    let shift = x < 14 || besideGrill ? "0%" : x > 86 ? "-100%" : "-50%";
    // Below the stall, leave the coffee pot at x=47 clear on narrow maps.
    if (below) shift = x < 46 ? `calc(-100% + ${43-x}cqw)` : (54-x) + "cqw";
    bubble.style.setProperty("--bubble-shift",shift);
    bubble.textContent = line;
    if (!still()) listener.dataset.response = turn === lines.length-2 ? "laugh" : "nod";
  }

  // A passing hello never borrows the live greeting's walk or sends a poke.
  let nextPass = 0;
  function waveInPassing(el,other,now) {
    const pair = [el,other];
    const a = actors.get(el), b = actors.get(other);
    const dy = b.position.y-a.position.y;
    if (Math.abs(dy) < 4 && Math.abs(a.heading.x) > .7) {
      (dy < 0 ? el : other).setAttribute("data-lower-name","");
    }
    function finish() {
      clearTimeout(timer);
      for (const member of pair) {
        delete member.dataset.passing;
        delete member.dataset.lowerName;
        delete actors.get(member).endPass;
      }
    }
    const timer = setTimeout(finish,1500);
    nextPass = now + 5500;
    for (const member of pair) {
      const actor = actors.get(member);
      stopIdle(member);
      actor.waveAfter = now + actor.profile.waveDelay*1000;
      actor.endPass = finish;
      member.dataset.passing = member === el ? "wave" : "reply";
      member.querySelector(".of-small-talk").textContent = "👋";
    }
  }

  // Check positions on the routine clock. At most one pair waves at a time.
  function passingHello(roster,now) {
    if (now < nextPass || neighborhood.open || still() || quiet || room.dataset.scene !== "office") return;
    const free = (el,a) => !a.chat && !a.greeting && !a.approach && !(a.waveAfter > now) &&
      !el.matches("[data-assigned],[data-using],[data-item],[data-carrying],:has(.of-bubble,.of-gesture)");
    for (const [el,a] of roster) {
      if (!a.walking || !a.heading || !free(el,a)) continue;
      for (const [other,b] of roster) {
        if (a === b) continue;
        const gap = distance(a.position,b.position);
        if (gap < 3 || gap > 13) continue;
        const dx = b.position.x-a.position.x, dy = (b.position.y-a.position.y)*.75;
        // Look ahead, ignoring parallel walkers, arrivals and people across a desk.
        const ahead = dx*a.heading.x + dy*a.heading.y;
        if (ahead < 2 || distance(a.position,a.goal) < ahead ||
            (b.walking && (!b.heading || dx*b.heading.x + dy*b.heading.y >= 0)) ||
            !free(other,b) || !a.world.clear(a.position,b.position)) continue;
        waveInPassing(el,other,now);
        return;
      }
    }
  }

  function startChat(el,a,now,budget) {
    const partners = Array.from(actors).filter(([other,b]) =>
      other !== el && b.world === a.world && b.area === a.area && !other.dataset.ambient && !b.pantry &&
      available(other,b,now) && !(b.socialAfter > now) && distance(a.position,b.position) <= (a.profile?.chatRange ?? 32));
    partners.sort(([,b],[,c]) => distance(a.position,b.position)-distance(a.position,c.position));
    const chat = {members:[el], turn:0, until:now + 30000};
    const grill = a.area === "beach" && beachZone(a.position) === "grill";
    const destinations = [a.position];
    const moves = [];
    const nearby = a.world.areas[a.area].filter(p => distance(a.position,p) <= 10 &&
      (a.area !== "beach" || p.sandSpace >= 5) && a.world.clear(a.position,p));
    for (const [other,b] of partners) {
      // Prefer a trio. Fourth and fifth participants join from the immediate vicinity.
      if (chat.members.length >= 3 && distance(a.position,b.position) > 15) break;
      const fits = p => (!grill || beachZone(p) === "grill") && destinations.every(q =>
        (grill || a.world.dense ? roomToStand(p,q) : distance(p,q) >= 5) &&
        distance(p,q) <= 15 && a.world.clear(q,p));
      let goal = b.position;
      if (b.approach || distance(a.position,goal) > 10 || !fits(goal)) {
        if (moves.length >= budget) continue;
        const reserved = occupied(a.world,b);
        const choices = nearby.filter(p => fits(p) && (a.area === "beach" ?
          beachSpace(p,reserved,other === beachCompanion ? null : actors.get(beachCompanion)?.goal) >= 6.4 :
          reserved.every(q => a.world.dense ? roomToStand(p,q) : distance(q,p) >= 3)));
        if (!choices.length) continue;
        goal = a.world.nearest(b.position,choices);
        if (a.area === "beach" && !a.world.openVisit(b.position,goal,reserved)) continue;
        moves.push([other,goal]);
      }
      destinations.push(goal);
      chat.members.push(other);
      if (chat.members.length === (grill ? 3 : 5)) break;
    }
    if (chat.members.length < 2) return null;
    const hour = new Date(now).getHours();
    if (a.profile && !a.saidMorning && hour >= 6 && hour < 10) {
      chat.lines = ["Magandang umaga!", "Good morning!", a.profile.invitation, "Sure!", "See you later!"];
      for (const member of chat.members) actors.get(member).saidMorning = true;
    } else if (grill) {
      chat.lines = ["Smells good!", "Grilled skewers?", "Save me one!", "Of course!", "Thanks!"];
    } else chat.lines = window.OfficeRoutines.topic(a.profile,a.lastTopic);
    a.lastTopic = chat.lines;
    for (const member of chat.members) {
      const actor = actors.get(member);
      actor.endPass?.();
      stopIdle(member);
      actor.chat = chat;
    }
    let pending = moves.length;
    function begin() {
      chat.started = Date.now();
      chat.until = chat.started + 24000;
      for (const participant of chat.members) participant.dataset.activity = "Chatting";
      chatTurn(chat,chat.started);
    }
    if (!pending) begin();
    for (const [member,goal] of moves) travel(member,goal,() => {
      if (actors.get(member).chat === chat && --pending === 0) begin();
    });
    return moves.length;
  }

  function stopIdle(el) {
    if (el.matches(idleSelector)) delete el.dataset.motion;
  }

  function stopIdles() {
    room.querySelectorAll(idleSelector).forEach(stopIdle);
  }

  // Keep gesture selection independent of the random choices for walks.
  const idleMoves = {
    leave: ["idle-shore", "idle-rest", "idle-breeze"],
    office: ["stretch", "idle-notes", "idle-glance"],
    cafe: ["idle-sip", "idle-read", "idle-window"],
    field: ["idle-inspect", "idle-write", "idle-wipe"],
  };
  const idleTurns = {};
  let nextIdle = 0, nextPastime = 0, pastimeCursor = 0;
  function idleGesture(roster, now) {
    const scene = room.dataset.scene;
    const moves = idleMoves[scene];
    const hobbies = scene === "office" && !quiet && now >= nextPastime;
    if (!moves || (!hobbies && now < nextIdle) || neighborhood.open || still() || (quiet && scene !== "office")) return;
    function resting(el,a) {
      return !a.walking && !a.chat && !a.pantry && !a.endPass && !el.dataset.motion &&
        !el.matches("[data-greeting],[data-using],[data-item],[data-assigned],[data-carrying],[data-afloat]," +
                    "[data-driving],[data-hut-place],[data-at-table],[data-coffee],[data-empty-cup],[data-pastry]") &&
        !el.querySelector(".of-bubble,.of-gesture");
    }
    // Hobbies keep their own cadence and first choice of companion.
    if (hobbies) {
      for (let i=0; i<roster.length; i++) {
        const index = (pastimeCursor + i) % roster.length;
        const [el,a] = roster[index];
        if (!a.profile || now - a.idleSince < 3000 || a.pastimeAfter > now || !resting(el,a)) continue;
        el.dataset.motion = "pastime";
        a.pastimeAfter = now + 60000;
        a.idleAfter = Math.max(a.idleAfter, now + 6000);
        pastimeCursor = index + 1;
        nextPastime = now + 4800;
        nextIdle = Math.max(nextIdle, now + 3000);
        return;
      }
    }
    if (now < nextIdle || roster.some(([el]) => el.matches(idleSelector))) return;
    const turn = idleTurns[scene] ??= {cursor:0, step:0};
    for (let i=0; i<roster.length; i++) {
      const index = (turn.cursor + i) % roster.length;
      const [el,a] = roster[index];
      if (now < a.idleAfter || now - a.idleSince < (a.scenicUntil > now ? 1200 : 6000) || !resting(el,a)) continue;
      // With a multiple of three companions, avoid assigning the same pose forever.
      if (moves[turn.step] === a.lastIdle) turn.step = (turn.step + 1) % moves.length;
      let motion = quiet ? "stretch" : moves[turn.step];
      if (scene === "leave") {
        const zone = beachZone(a.position);
        if (zone === "shore" && a.lastIdle !== "idle-shore") motion = "idle-shore";
        else if (zone === "palms" && a.lastIdle !== "idle-palm") motion = "idle-palm";
        else if (motion === "idle-shore") motion = a.lastIdle === "idle-breeze" ? "idle-rest" : "idle-breeze";
      }
      el.dataset.motion = a.lastIdle = motion;
      turn.step = (turn.step + 1) % moves.length;
      turn.cursor = index + 1;
      a.idleAfter = now + (quiet ? 55000 : 24000);
      nextIdle = now + 9000;
      return;
    }
  }

  // When every computer is occupied, reuse the distributed standing areas
  // instead of forming a queue in the desk aisle after every break.
  function deskFallback(el) {
    const area = el.dataset.restArea;
    return !area || (area === "conference" && context.room) ? "desks" : area;
  }

  function leaveForWork(el,a) {
    const spot = deskFallback(el);
    goTo(el.dataset.id,spot,true,a.world.place(spot,occupied(a.world,a),Number(el.dataset.id)*79));
  }

  // Local breaks borrow open furniture only. A live claim can interrupt any
  // step, including a walk to the brewer or a conversation at the table.
  function pantryStop(el,a,key) {
    const line = key + "-line";
    const waiting = stationOwner(a.world,line);
    if (!waiting && useAvailableStation(el,"pantry",key,true)) return;
    const queue = key === "coffee" ? {x:69,y:80} : {x:62,y:72};
    const reserved = occupied(a.world,a);
    if (!waiting && (!a.world.dense || reserved.every(p => standingGap(p,queue) >= 4))) {
      el.dataset.ambient = line;
      goTo(el.dataset.id,"pantry",true,queue,line);
    } else {
      const goal = a.world.place("pantry",reserved,Number(el.dataset.id)*79);
      goTo(el.dataset.id,"pantry",true,goal);
    }
  }

  // Called on the routine clock after arrival. Return the number of new walks
  // so queue handoffs and trips back to work share the existing movement limit.
  function advancePantry(el,a,now,routine) {
    const key = a.pantry;
    const age = now-a.idleSince;
    const food = el.dataset.carrying;
    if (!food) {
      if (el.dataset.using !== key) {
        if (stationOwner(a.world,key)) return 0;
        const waiting = stationOwner(a.world,key+"-line");
        if (waiting && waiting !== el) return 0;
        // Keep the queue spot until the counter itself is clear.
        return useAvailableStation(el,"pantry",key,true) ? 1 : 0;
      }
      if (age < (key === "coffee" ? 7000 : 6000)) return 0;
      leaveStation(el);
      if (!useAvailableStation(el,"pantry","pantry-seat",true)) {
        const goal = a.world.place("pantry",occupied(a.world,a),Number(el.dataset.id)*79);
        goTo(el.dataset.id,"pantry",true,goal);
      }
      el.dataset.carrying = key === "lunch" ? "meal" : "cup";
      return 1;
    }
    if (age < (key === "lunch" ? 48000 : 22000)) return 0;
    clearAmbient(el);
    if (!useAvailableStation(el,"desks","computer",true)) {
      leaveForWork(el,a);
    }
    if (key === "coffee") el.dataset.carrying = "cup";
    if (routine.spot === "pantry") a.finishedBreak = routine.label;
    a.lastSchedule = el.dataset.activity = "Desk time";
    a.nextAt = now + 120000;
    return 1;
  }

  function pantryCompany(roster,now) {
    const guests = [];
    for (const [el,a] of roster) {
      const food = el.dataset.carrying;
      if (a.walking || !food || food === "book" || food === "water") continue;
      const age = now-a.idleSince;
      if (food === "paper") {
        if (!errands.has(el) && age >= 8000) delete el.dataset.carrying;
        continue;
      }
      if (food === "meal" && age >= 45000) {
        if (a.chat?.pantry) endChat(el);
        el.dataset.carrying = "tray";
      }
      if (!a.pantry && ((food === "tray" && age >= 48000) || (food === "cup" && age >= 35000))) {
        if (a.chat?.pantry) endChat(el);
        delete el.dataset.carrying;
        continue;
      }
      if (a.area === "pantry" && age > 1500 && age < (food === "cup" ? 16000 : 33000) &&
          !a.chat && !(a.socialAfter > now) && !el.querySelector(".of-bubble")) guests.push(el);
    }
    for (const guest of guests) {
      const a = actors.get(guest);
      const friend = guests.find(el => el !== guest && distance(a.position,actors.get(el).position) <= 13);
      if (!friend) continue;
      const coffee = [guest,friend].every(el => el.dataset.carrying === "cup" && !el.querySelector(".fam-plant"));
      // Let the other guest lead a birthday toast. These lines stay local.
      const members = guest.classList.contains("bday") ? [friend,guest] : [guest,friend];
      const recipient = actors.get(members[1]);
      const birthday = members[1].classList.contains("bday") && !recipient.toasted;
      if (birthday) recipient.toasted = true;
      const lines = window.OfficeRoutines.tableTalk(actors.get(members[0]).profile,coffee,birthday);
      const chat = {pantry:true, members, turn:0, lines, started:now, until:now+14000};
      a.chat = actors.get(friend).chat = chat;
      if (birthday) react(members[1],"party",now);
      chatTurn(chat,now);
      break;
    }
  }

  // One local routine per occupied Office computer. The windows contain
  // illustrations only and never consult tasks, messages or account data.
  const desks = new Map();
  const deskSteps = [
    ["type",4200], ["scroll",1800], ["think",3000], ["type",3600],
    ["click",1800], ["sip",3000], ["type",4800], ["phone",3000],
    ["scroll",1800], ["click",1800], ["study",3000], ["type",3600],
    ["done",2400], ["stretch",3000]
  ];
  const deskWindows = ["document","sheet","chart"];
  // Start neighboring seats at different parts of the routine.
  const deskStarts = {"computer-west":[0,1], computer:[6,0], "computer-east":[3,2], "computer-window":[9,1]};

  function seatAtDesk(el,station) {
    const screen = station.querySelector(".of-live-screen");
    const [step,page] = deskStarts[station.dataset.item] || [0,0];
    const desk = {screen, page, step, next:0,
      pace:actors.get(el).profile.deskPace, plant:!!el.querySelector(".fam-plant")};
    desks.set(el,desk);
    screen.dataset.window = deskWindows[desk.page];
    const now = Date.now();
    const hour = new Date(now).getHours();
    const actor = actors.get(el);
    // A brief sunrise on arrival, at most once per local morning.
    const day = new Date(now).toDateString();
    if (hour >= 6 && hour < 10 && actor.arrived !== day) {
      actor.arrived = day;
      react(el,"sunrise",now);
    }
    deskTurn(el,desk,now,quiet || still());
  }

  function deskTurn(el,desk,now,rest) {
    if (rest) {
      if (el.dataset.desk !== "idle") {
        el.dataset.desk = desk.screen.dataset.desk = "idle";
        desk.next = 0;
      }
      return;
    }
    if (now < desk.next) return;
    if (!desk.next && el.dataset.carrying === "cup") desk.step = 3;
    let [action,duration] = deskSteps[desk.step];
    if (action === "sip" && (desk.plant || el.dataset.carrying !== "cup")) action = "study";
    // Change the window after the click, once the pointer reaches the tab.
    if (el.dataset.desk === "click" || el.dataset.desk === "stretch") {
      desk.page = (desk.page+1) % deskWindows.length;
      desk.screen.dataset.window = deskWindows[desk.page];
    }
    el.dataset.desk = desk.screen.dataset.desk = action;
    if (action === "think") react(el,actors.get(el).profile.key,now);
    if (action === "done" && el.classList.contains("me")) {
      react(el,"star",now);
      for (const neighbor of desks.keys()) {
        if (neighbor !== el && !moments.has(neighbor) &&
            distance(actors.get(neighbor).position,actors.get(el).position) < 13) {
          react(neighbor,"party",now);
          break;
        }
      }
    }
    desk.next = now + duration*desk.pace;
    desk.step = (desk.step+1) % deskSteps.length;
  }

  function leaveDesk(el) {
    const desk = desks.get(el);
    if (!desk) return;
    delete desk.screen.dataset.window;
    delete desk.screen.dataset.desk;
    delete el.dataset.desk;
    desks.delete(el);
  }

  // The mat owns the equipment template. Only the companion using it
  // needs a copy, and the set clock starts once their feet reach the mat.
  const workouts = new Map();
  // A short reaction belongs to an illustration. Never send it as a chat or reward.
  const moments = new Map();
  const momentArt = document.getElementById("garden-moment").content.firstElementChild;
  function clearMoment(el) {
    moments.get(el)?.art.remove();
    moments.delete(el);
    delete el.dataset.moment;
  }
  function react(el,kind,now) {
    if (!onMap(el) || el.dataset.speaking !== undefined || el.querySelector(".of-gesture,.of-bubble")) return;
    clearMoment(el);
    const art = momentArt.cloneNode(true);
    art.querySelector("use").setAttribute("href","#garden-" + kind);
    el.dataset.moment = kind;
    el.append(art);
    moments.set(el,{art,until:now+2700});
  }
  for (const el of room.querySelectorAll(".of-scene-office .of-mate.bday")) {
    const cake = momentArt.cloneNode(true);
    cake.querySelector("use").setAttribute("href","#garden-cake");
    cake.classList.add("garden-birthday");
    el.append(cake);
  }
  function startWorkout(el,station) {
    const gear = station.querySelector("template").content.firstElementChild.cloneNode(true);
    el.querySelector(".of-seat").append(gear);
    station.dataset.workout = el.dataset.workout = "active";
    workouts.set(el,{station,gear});
  }

  function finishSets(now) {
    for (const [el,{station,gear}] of workouts) {
      if (el.dataset.workout !== "active" || now-actors.get(el).idleSince < 6000) continue;
      gear.remove();
      station.dataset.workout = el.dataset.workout = "done";
      react(el,"star",now);
      // The first finisher cheers when their partner completes the set.
      for (const other of workouts.keys()) {
        if (other !== el && other.dataset.workout === "done") react(other,"heart",now);
      }
    }
  }

  // Only occupied machines need attention. Service starts on arrival so a
  // long walk cannot consume the time for the page to print or glass to fill.
  const errands = new Map();
  const rollers = new Map(Array.from(room.querySelectorAll("[data-desk-seat]"),
    chair => [chair.dataset.deskSeat,chair]));
  for (const chair of rollers.values()) {
    const settle = () => chair.removeAttribute("data-rolling");
    chair.addEventListener("animationend",settle);
    chair.addEventListener("animationcancel",settle);
  }

  // If motion is disabled before the first paint, there may be no CSS
  // animation to cancel. Do not replay that departure when motion resumes.
  function settleChairs() {
    for (const chair of rollers.values()) chair.removeAttribute("data-rolling");
  }
  window.matchMedia(reducedMotion).addEventListener("change", event => {
    if (event.matches) { settleChairs(); stopIdles(); }
  });

  function startService(el,station) {
    station.dataset.service = "busy";
    errands.set(el,station);
  }

  function updateService(now,budget) {
    let trips = 0;
    for (const [el,station] of errands) {
      const a = actors.get(el);
      const age = now-a.idleSince;
      const printing = station.dataset.item === "printer";
      if (age < 3000) continue;
      if (station.dataset.service === "busy") {
        station.dataset.service = "ready";
        el.dataset.carrying = printing ? "paper" : "water";
        react(el,printing ? "page" : "drop",now);
      }
      if (age < (printing ? 4800 : 7200)) continue;
      if (!printing) delete el.dataset.carrying;
      // Manual claims end with a server release or the next tap.
      if (!el.dataset.ambient || trips >= budget) continue;
      const desk = a.returnDesk;
      clearAmbient(el);
      if (!(desk && useAvailableStation(el,"desks",desk,true)) &&
          !useAvailableStation(el,"desks","computer",true)) {
        leaveForWork(el,a);
      }
      if (printing) el.dataset.carrying = "paper";
      el.dataset.activity = "Desk time";
      a.nextAt = now + 120000;
      trips++;
    }
    return trips;
  }

  function leaveFurniture(el) {
    if (moments.has(el)) clearMoment(el);
    const workout = workouts.get(el);
    if (workout) {
      workout.gear.remove();
      delete workout.station.dataset.workout;
      delete el.dataset.workout;
      workouts.delete(el);
    }
    const station = errands.get(el);
    if (station) {
      delete station.dataset.service;
      errands.delete(el);
    }
    const actor = actors.get(el);
    delete actor.returnDesk;
    const chair = actor.scene === "office" && rollers.get(el.dataset.using);
    if (chair && onMap(el) && !quiet && !still() && !document.hidden) {
      chair.setAttribute("data-rolling","");
    }
  }

  function tick() {
    if (document.hidden || !room.classList.contains("map-mode")) return;
    const now = Date.now();
    for (const [el,reaction] of moments) {
      if (now >= reaction.until || !visible(el)) clearMoment(el);
    }
    const roster = Array.from(actors).filter(([el]) => visible(el));
    const limit = Math.min(roster.length, Math.max(2, Math.min(4,Math.ceil(roster.length/5))));
    let moving = roster.filter(([,a]) => a.walking).length;
    const chats = new Set(roster.map(([,a]) => a.chat).filter(Boolean));
    for (const chat of chats) {
      if (now >= chat.until) endChat(chat.members[0]);
      else if (chat.started) chatTurn(chat,now);
    }
    if (attendees.length && room.dataset.scene === "office" && !neighborhood.open) meetingTurn(now);
    if (room.dataset.scene === "office") {
      if (workouts.size) finishSets(now);
      moving += updateService(now,limit-moving);
      pantryCompany(roster,now);
      if (desks.size) {
        const rest = quiet || still();
        for (const [el,desk] of desks) deskTurn(el,desk,now,rest);
      }
    }
    if (moving) passingHello(roster,now);
    let groups = chats.size;
    for (const [el,a] of roster) {
      if (moving >= limit || a.walking || (!a.pantry && !available(el,a,now))) continue;
      const office = a.world.areas.desks && el.dataset.movable === "1";
      let routine = office && window.OfficeRoutines.activity(el.dataset.id,new Date(now));
      if (a.finishedBreak && routine.label !== a.finishedBreak) delete a.finishedBreak;
      if (a.finishedBreak) routine = {spot:"desks",label:"Desk time"};
      if (a.pantry) {
        if (routine.label === a.lastSchedule) {
          moving += advancePantry(el,a,now,routine);
          continue;
        }
        clearAmbient(el);
        if (!available(el,a,now)) continue;
      }
      // Keep the roster stable in list view. Only leave the shelf on a
      // visible routine tick with space for another walker.
      if (el.dataset.ambient === "bookshelf" && routine.label === a.lastSchedule) {
        if (now - a.idleSince < 6000) continue;
        clearAmbient(el);
        if (useAvailableStation(el,"lounge","sofa",true)) {
          el.dataset.activity = "Reading";
        } else {
          const goal = a.world.place(a.area,occupied(a.world,a),Number(el.dataset.id)*79);
          goTo(el.dataset.id,a.area,true,goal);
        }
        el.dataset.carrying = "book";
        moving++;
        continue;
      }
      const first = !a.initialized;
      const changed = routine && !first && routine.label !== a.lastSchedule;
      if (now < a.nextAt && !changed) continue;
      a.initialized = true;
      // A busy scene opens with some companions already settled and others free to mingle.
      const settled = first && roster.length >= 5 && Number(el.dataset.id) % 3 === 0;
      const scheduled = changed || (first && routine && (roster.length === 1 || settled || routine.spot !== "desks"));
      if (routine) a.lastSchedule = routine.label;
      const leavingStation = Boolean(el.dataset.ambient);
      const desk = office && el.dataset.ambient?.startsWith("computer") && el.dataset.ambient;
      clearAmbient(el);
      if (a.area === "beach" && !settled && !leavingStation) {
        const strolling = beachStroll(el,a,roster,now,limit-moving);
        if (strolling) {
          moving += strolling;
          continue;
        }
      }
      if (!settled && !scheduled && !leavingStation && !(a.socialAfter > now) &&
          groups < Math.min(2,Math.ceil(roster.length/10))) {
        const joined = startChat(el,a,now,limit-moving);
        if (joined !== null) {
          groups++;
          moving += joined;
          continue;
        }
      }

      const roll = settled ? .3 : Math.random();
      let spot = a.area, key, label;
      let pause = 30000 + Math.random()*60000;
      // Prefer a short errand on the way out of a desk. Never reserve the
      // empty chair while away, and skip a busy machine instead of queueing.
      if (office && !scheduled && routine.spot === "desks" &&
          (desk ? roll < .7 : !leavingStation && roll >= .68 && roll < .8)) {
        const machine = a.position.x < 50 ? "printer" : "dispenser";
        if (useAvailableStation(el,machine === "dispenser" ? "pantry" : "desks",machine,true)) {
          a.returnDesk = desk;
          el.dataset.activity = machine === "printer" ? "Printing" : "Water break";
          a.nextAt = now + 30000;
          moving++;
          continue;
        }
      }
      if (office && (scheduled || (!leavingStation && roll < .68))) {
        spot = routine.spot;
        label = routine.label;
        key = label === "Lunch" ? "lunch" : stationForRoom[spot];
        if (!scheduled && spot === "desks" && roll < .32) {
          [spot,key,label] = window.OfficeRoutines.chooseBreak(a.profile,roll/.32);
        }
      } else if (!office && !leavingStation && roll < .65) {
        key = {site:"computer", cafe:roll < .4 ? "computer" : "booth", beach:"chair"}[spot];
        label = key === "computer" ? "Working" : "Taking a break";
        if (spot === "beach" && roll >= .42 && a.position.x < 48) {
          key = "umbrella-mat";
          label = "Resting in the shade";
        }
      }
      if (key === "computer") pause = 120000 + Math.random()*180000;
      a.entering = settled;
      if (office && (key === "lunch" || key === "coffee")) {
        a.pantry = key;
        el.dataset.activity = label;
        pantryStop(el,a,key);
      } else if (label && key && useAvailableStation(el,spot,key,true)) {
        el.dataset.activity = label;
      } else {
        if (office && key === "computer") spot = deskFallback(el);
        const reserved = occupied(a.world,a);
        const goal = label && spot !== a.area ? a.world.place(spot,reserved,Number(el.dataset.id)*79) : wanderGoal(el,a,reserved);
        if (!goal || reserved.some(p => a.world.dense ? standingGap(goal,p) < 5 : distance(goal,p) < 2)) {
          a.entering = false;
          a.nextAt = now + 5000;
          continue;
        }
        // A stroll after missing a chair should not inherit the long
        // pause reserved for a seated break or a work session.
        if (a.world.dense && a.scene !== "office" && label) {
          label = null;
          a.entering = false;
          pause = (spot === "beach" ? 10000 : 25000) + Math.random()*20000;
        } else if (!label) {
          pause = 5000 + Math.random()*(spot === "beach" ? 25000 : 12000);
        }
        el.dataset.activity = label || "Strolling";
        goTo(el.dataset.id,spot,true,goal);
      }
      a.entering = false;
      a.nextAt = now + (settled ? Math.random()*pause : pause);
      moving++;
    }
    idleGesture(roster,now);
  }
  setInterval(tick, 600);

  function stationContact(scene,item,station) {
    const seat = station?.dataset.contactX ? [+station.dataset.contactX,+station.dataset.contactY] : contacts[scene]?.[item];
    return seat ? {x:seat[0],y:seat[1]} : null;
  }

  function goTo(id, spot, automatic = false, goal = null, item = null) {
    const el = mate(id);
    const actor = actors.get(el);
    if (!actor || !actor.world.areas[spot]) return;
    const previous = el.parentElement;
    // Outdoor companions can choose a point within their scene. Room changes are office-only.
    if (el.dataset.movable !== "1" && (!goal || previous.dataset.spot !== spot)) return;
    if (!automatic) {
      endChat(el);
      actor.manualUntil = Date.now() + 10*60*1000;
      actor.lastSchedule = null;
      delete el.dataset.activity;
    }
    if (previous.dataset.spot === spot && !goal) return;
    if (previous.dataset.spot !== spot) {
      const next = el.closest(".of-scene").querySelector('.of-spot[data-spot="' + spot + '"]');
      actor.area = spot;
      next.appendChild(el);
      for (const group of [previous,next]) {
        room.querySelector('[data-count="' + group.dataset.spot + '"]').textContent = group.querySelectorAll(".of-mate").length;
      }
    }
    const destination = goal || actor.world.place(spot,occupied(actor.world,actor),Number(id)*79);
    const scene = el.closest(".of-scene").dataset.scene;
    const station = item && el.closest(".of-map").querySelector(`.of-item[data-item="${CSS.escape(item)}"]`);
    const boarding = item === "jeep" && goal?.x === 56 && goal.y === 21;
    const seat = boarding ? {x:55.4,y:18.3} : stationContact(scene,item,station);
    travel(el,destination, () => {
      if (el.dataset.assigned && spot === "conference") {
        el.dataset.atTable = item ? "seated" : "standing";
        meetingChanged = true;
      }
      if (item && (el.dataset.item === item || el.dataset.ambient === item || el.dataset.meetingSeat === item)) {
        if (!el.dataset.atTable) el.classList.toggle("left", ["bookshelf","printer","pantry-seat-right","chair-east"].includes(item));
        el.dataset.using = item;
        el.dataset.pose = station?.dataset.pose || settingPoses[scene]?.[item] || (item.startsWith("computer") ? "type" : item);
        if (scene === "office" && station) {
          rollers.get(item)?.removeAttribute("data-rolling");
          if (item.startsWith("computer")) seatAtDesk(el,station);
          if (item === "printer" || item === "dispenser") startService(el,station);
          if (item === "jump-rope" || item === "dumbbells") startWorkout(el,station);
        }
        if (scene === "field") fieldArrival(el, item);
        if (scene === "field" && item === "chair" && el.dataset.item && el === mate(me)) note("Seated. Tap the path to stand up.");
        if (item === "bbq" && el === mate(me)) note("Enjoying a grilled skewer. Tap Finish meal when you’re ready.");
        if (scene === "cafe" && el === mate(me) && pastryNotes[item]) note(pastryNotes[item]);
        if (scene === "cafe" && el === mate(me) && el.dataset.item === "coffee") note("Your cup is ready.");
        if (item === "kayak") {
          paddle(el, {x:34, y:-13},true);
          if (el === mate(me)) note("Tap open water to paddle. Tap Return to shore to land.");
        }

        return;
      }
      if (el.hasAttribute("data-assigned") && !el.dataset.atTable) {
        el.classList.toggle("left", actor.facingLeft);
        return;
      }
    },{contact:seat});
  }

  function stationOwner(world, item) {
    for (const [el, actor] of actors) {
      if (actor.world === world && (el.dataset.item === item || el.dataset.ambient === item ||
          el.dataset.meetingSeat === item)) return el;
    }
  }

  const stationForRoom = {lounge:"sofa",conference:"chair",desks:"computer",pantry:"coffee"};

  function useAvailableStation(el, spot, key, automatic) {
    const actor = actors.get(el);
    const world = actor.world;
    const floor = el.closest(".of-map");
    const stations = Array.from(floor.querySelectorAll(".of-item"));
    // A favorite seat never displaces a claimant or redirects an explicit visit.
    const favorite = automatic && key === "computer" && actor.profile?.seat;
    if (favorite) {
      const index = stations.findIndex(station => station.dataset.item === favorite);
      if (index > 0) stations.unshift(...stations.splice(index,1));
    }
    for (const station of stations) {
      const item = station.dataset.item;
      if (item !== key && !item.startsWith(key + "-")) continue;
      if (stationOwner(world,item)) continue;
      const goal = {x:Number(station.dataset.x),y:Number(station.dataset.y)};
      if (automatic && spot === "beach") {
        const reserved = occupied(world,actor);
        const seat = stationContact(actor.scene,item,station) || goal;
        if (recentlyVisited(actor,goal) || reserved.some(q => !roomToStand(seat,q) || !roomToStand(goal,q)) ||
            !world.openVisit(actor.position,goal,reserved)) continue;
      } else if (automatic && world.dense) {
        // An unclaimed chair can still have someone standing on it or
        // walking away. Check the actual seat, including pending arrivals.
        const seat = stationContact(actor.scene,item,station) || goal;
        if (occupied(world,actor).some(q => standingGap(seat,q) < 4)) continue;
      }
      if (el.dataset.ambient) leaveStation(el);
      el.dataset.ambient = item;
      goTo(el.dataset.id,spot,automatic,goal,item);
      return true;
    }
    return false;
  }

  function clearAmbient(el) {
    delete actors.get(el).pantry;
    delete el.dataset.carrying;
    leaveStation(el);
  }

  // A counter or seat can change hands while the break continues.
  function leaveStation(el) {
    leaveFurniture(el);
    leaveDesk(el);
    if (actors.get(el).chat?.pantry) endChat(el);
    delete el.dataset.waiting;
    if (!el.dataset.ambient) return;
    delete el.dataset.ambient;
    delete el.dataset.using;
    delete el.dataset.pose;
  }

  function floorMove(id, spot, point, item) {
    const actor = actors.get(mate(id));
    if (!actor || mate(id).hasAttribute("data-assigned") || !actor.world.areas[spot]) return;
    // Reconnecting can replay the same launch claim. Preserve local progress,
    // including a paddle target that only exists in this browser.
    if (item === "kayak" && mate(id).dataset.item === "kayak") return;
    const previousItem = mate(id).dataset.using;
    const paper = mate(id).dataset.carrying === "paper";
    const cup = actor.scene === "office" && (mate(id).dataset.carrying === "cup" ||
      (previousItem === "coffee" && Date.now()-actor.idleSince >= 3200));
    if (previousItem === "jeep" && point && (item === "jeep" || (!item && point.x === 56 && point.y === 21))) {
      const el = mate(id);
      const nearest = actor.world.nearest(point);
      travel(el, actor.world.clear(nearest, point) ? point : nearest, () => {
        if (!item) clearItem(id);
      });
      return;
    }
    clearItem(id);
    if (paper && (!item || item.startsWith("computer"))) mate(id).dataset.carrying = "paper";
    if (cup && (!item || item.startsWith("computer") || item.startsWith("pantry-seat")))
      mate(id).dataset.carrying = "cup";
    if (previousItem === "bookshelf" && item?.startsWith("sofa")) mate(id).dataset.carrying = "book";
    if (previousItem === "lunch" && item?.startsWith("pantry-seat")) mate(id).dataset.carrying = "meal";
    if (!point) {
      if (!useAvailableStation(mate(id),spot,stationForRoom[spot],false)) goTo(id,spot);
      return;
    }
    const nearest = actor.world.nearest(point);
    if (item) {
      const previous = stationOwner(actor.world,item);
      if (previous && previous.dataset.ambient) {
        const other = actors.get(previous);
        if (other.pantry) leaveStation(previous);
        else clearAmbient(previous);
        const reserved = [point,...occupied(other.world,other)];
        const waiting = other.area === "beach" ?
          beachStart(other.world.areas.beach,reserved,previous === beachCompanion ? null : actors.get(beachCompanion)?.goal) :
          other.world.place(other.area,reserved,Number(previous.dataset.id)*79);
        if (other.area === "beach") delete previous.dataset.activity;
        else previous.dataset.waiting = previous.dataset.activity || "";
        goTo(previous.dataset.id,other.area,true,waiting);
      }
      mate(id).dataset.item = item;
      if (previous?.dataset.meetingSeat) applyContext(context);
    }
    goTo(id,spot,false,actor.world.clear(nearest,point) ? point : nearest,item);
    if (item) actor.manualUntil = Infinity;
  }

  function clearItem(id) {
    const el = mate(id);
    if (!el) return;
    endChat(el);
    clearAmbient(el);
    if (!el.dataset.item) return;
    if (el === mate(me) && el.dataset.using === "hut") {
      hutWalk?.cancel();
      hutWalk = null;
      el.classList.remove("hut-walking");
      delete el.dataset.hutPlace;
      fieldBench.disabled = fieldReturn.disabled = false;
      fieldBench.textContent = "Sit by the window";
      fieldBench.setAttribute("aria-pressed", "false");
    }
    delete el.dataset.item;
    delete el.dataset.using;
    delete el.dataset.pose;
    actors.get(el).manualUntil = Date.now() + 10000;
  }

  const matMenu = room.querySelector(".beach-menu");
  matMenu.addEventListener("close", () => {
    const el = mate(me);
    if (!el || room.dataset.scene !== "leave") return;
    if (matMenu.returnValue === "hat") {
      el.toggleAttribute("data-sunhat");
    } else if (matMenu.returnValue === "rest") {
      beachAction(room.querySelector('.beach-landmark[data-item="mat"]'));
    }
  });

  const beachCompanion = room.querySelector(".of-scene-leave .me");
  if (beachCompanion) {
    room.querySelector(".beach-land")?.addEventListener("click", () => {
      if (beachCompanion.dataset.item === "kayak") beachAction(room.querySelector('.beach-landmark[data-item="kayak"]'));
    });
    const exitLabels = {bbq:"Finish meal", kayak:"Return to shore", treehouse:"Climb down", "umbrella-mat":"Get up"};
    const landmarks = room.querySelectorAll(".beach-landmark");
    for (const button of landmarks) button.dataset.enterLabel = button.title;
    let kayaking = beachCompanion.dataset.item === "kayak";
    const updateLabels = () => {
      if (kayaking !== (beachCompanion.dataset.item === "kayak")) {
        kayaking = beachCompanion.dataset.item === "kayak";
        floorCamera.kayakChanged();
      }
      for (const button of landmarks) {
        const exit = beachCompanion.dataset.item === button.dataset.item && exitLabels[button.dataset.item];
        const approaching = exit && button.dataset.item === "kayak" && !beachCompanion.hasAttribute("data-afloat");
        button.title = approaching ? "Cancel launch" : exit || button.dataset.enterLabel;
        button.setAttribute("aria-label", button.title);
        button.firstElementChild.textContent = approaching ? "×" : exit || "+";
        button.firstElementChild.classList.toggle("beach-exit", Boolean(exit && !approaching));
      }
    };
    new MutationObserver(updateLabels).observe(beachCompanion, {attributes:true, attributeFilter:["data-item","data-afloat"]});
    updateLabels();
  }

  function beachAction(button) {
    const item = button.dataset.item;
    if (mate(me).dataset.item === item) {
      post("/office/move", {spot:"beach", point:{x:Number(button.dataset.x), y:Number(button.dataset.y)}});
    } else {
      post("/office/move", {scene:"leave", item});
    }
  }

  const pastryNotes = {pastry:"You picked a croissant from the case.", muffin:"You picked a blueberry muffin."};
  const pastryMenu = room.querySelector(".cafe-case");
  const brew = room.querySelector(".cafe-brew");
  const boothPrompt = room.querySelector(".cafe-booth-prompt");
  const occupiedBooth = '.of-mate[data-item^="booth"][data-using^="booth"]';
  function updateBoothPrompt() {
    const mine = mate(me);
    const seats = boothPrompt.closest('.of-map').querySelectorAll(occupiedBooth);
    const atBooth = mine?.matches(occupiedBooth);
    boothPrompt.hidden = !mine || mine.hasAttribute("data-assigned") ||
      !(atBooth ? seats.length === 2 : seats.length === 1);
    boothPrompt.textContent = atBooth ? "Talk to the office" : "Join booth";
  }
  if (boothPrompt) {
    new MutationObserver(updateBoothPrompt).observe(boothPrompt.closest(".of-map"), {
      subtree:true, attributes:true, attributeFilter:["data-using","data-assigned"]
    });
    boothPrompt.addEventListener("click", () => {
      if (mate(me)?.matches(occupiedBooth)) {
        floorCamera.close();
        input.focus();
      } else post("/office/move", {scene:"cafe", item:"booth"});
    });
  }
  let brewTimer;
  pastryMenu.addEventListener("close", () => {
    const choice = pastryMenu.returnValue;
    if (!pastryNotes[choice]) return;
    if (pastryMenu.closest(".of-map").contains(mate(me))) {
      post("/office/move", {scene:"cafe", item:choice});
    } else {
      note(pastryNotes[choice]);
    }
  });

  const field = room.querySelector(".of-scene-field");
  const fieldReturn = field.querySelector(".field-return");
  const fieldTimers = new WeakMap();
  const fieldBench = field.querySelector(".field-bench");
  let hutWalk = null;

  async function walkInHouse(el, place) {
    const start = getComputedStyle(el);
    const from = {left:start.left, top:start.top};
    el.dataset.hutPlace = place;
    el.classList.toggle("left", place === "bench");
    if (!still()) {
      el.classList.add("hut-walking");
      const end = getComputedStyle(el);
      const animation = el.animate([from, {left:end.left, top:end.top}], {
        duration:place === "floor" ? 260 : 900, easing:"ease-in-out"
      });
      hutWalk = animation;
      try { await animation.finished; } catch { return false; }
      if (hutWalk !== animation) return false;
      hutWalk = null;
      el.classList.remove("hut-walking");
    }
    return el.dataset.using === "hut";
  }

  function fieldArrival(el, item) {
    if (item.startsWith("water-")) {
      const bed = field.querySelector(`[data-field-action="${item}"]`);
      clearTimeout(fieldTimers.get(bed));
      el.classList.add("left");
      bed.classList.remove("watered");
      void bed.offsetWidth;
      bed.classList.add("watered");
      el.classList.add("pouring");
      clearTimeout(fieldTimers.get(el));
      fieldTimers.set(el, setTimeout(() => el.classList.remove("pouring"), 1900));
      fieldTimers.set(bed, setTimeout(() => bed.classList.remove("watered"), 45000));
      if (el === mate(me)) note("Seedlings watered.");
    } else if (el === mate(me) && (item === "jeep" || item === "hut")) {
      fieldReturn.textContent = item === "jeep" ? "Park and get out" : "Leave the house";
      note(item === "jeep" ? "Tap a field path to drive." : "Inside the field house.");
      if (item === "hut") fieldReturn.focus({preventScroll:true});
    }
  }

  field.addEventListener("click", async event => {
    const button = event.target.closest("[data-field-action], .field-return, .field-bench");
    if (!button) return;
    event.stopPropagation();
    const el = mate(me);
    if (!field.contains(el) || el.hasAttribute("data-assigned")) return;
    if (el.dataset.using === "hut") {
      fieldBench.disabled = fieldReturn.disabled = true;
      const sit = button === fieldBench && el.dataset.hutPlace !== "bench";
      const place = button === fieldReturn ? "door" : sit ? "bench" : "floor";
      if (!await walkInHouse(el, place)) return;
      fieldBench.disabled = fieldReturn.disabled = false;
      fieldBench.textContent = sit ? "Stand up" : "Sit by the window";
      fieldBench.setAttribute("aria-pressed", String(sit));
      if (button === fieldBench) {
        note(sit ? "Seated by the window." : "Standing by the bench.");
        fieldBench.focus({preventScroll:true});
        return;
      }
    }
    const item = button.dataset.fieldAction;
    const body = item ? {scene:"field", item} : {spot:"site",
      point:el.dataset.using === "hut" ? {x:71,y:23} : {x:56,y:21}};
    post("/office/move", body, () => field.contains(el) && !el.hasAttribute("data-assigned"));
  });

  room.addEventListener("click", e => {
    const item = e.target.closest("button.of-item");
    const counter = item?.closest(".of-scene-cafe") && item.dataset.item;
    const visiting = counter && !item.closest(".of-map").contains(mate(me));
    if (counter === "pastry" && (visiting || !mate(me)?.hasAttribute("data-assigned"))) {
      pastryMenu.returnValue = "";
      pastryMenu.showModal();
      return;
    }
    if (visiting && counter === "coffee") {
      clearTimeout(brewTimer);
      brew.classList.remove("serving");
      void brew.offsetWidth;
      brew.classList.add("serving");
      note("Brewing your coffee…");
      brewTimer = setTimeout(() => { brew.classList.remove("serving"); note("Your coffee is ready."); }, still() ? 0 : 2400);
      return;
    }
    if (mate(me)?.hasAttribute("data-assigned") && (item || !e.target.closest("button,a"))) {
      note(mate(me).dataset.assigned);
      return;
    }
    if (item && item.closest(".of-map").contains(mate(me))) {
      if (item.matches(".beach-landmark")) {
        if (item.dataset.item === "mat") {
          matMenu.returnValue = "";
          matMenu.querySelector('[value="rest"]').textContent = mate(me).dataset.item === "mat" ? "Get up" : "Lie down";
          matMenu.querySelector('[value="hat"]').textContent = mate(me).hasAttribute("data-sunhat") ? "Remove hat" : "Wear hat";
          matMenu.showModal();
        } else beachAction(item);
        return;
      }
      selectedParol = null;
      interact.hidden = true;
      if (room.dataset.scene === "field" && item.dataset.item === "chair") note("Walking to the striped chair…");
      post("/office/move", {scene:room.dataset.scene, item:item.dataset.item});
      return;
    }
    const sea = e.target.closest(".beach-sea");
    const map = sea ? sea.nextElementSibling : e.target.closest(".of-map");
    const el = mate(me);
    const actor = actors.get(el);
    if (!map || !actor || !map.contains(el) || !onMap(el) ||
        e.target.closest("button,a")) return;
    const box = map.getBoundingClientRect();
    const point = {x:100*(e.clientX-box.left)/box.width, y:100*(e.clientY-box.top)/box.height};
    // Only the lower half of the panorama is water. Leave room for the hull
    // below the horizon and preserve the original reef boundaries on the map.
    const bay = sea && e.clientY > sea.getBoundingClientRect().top + sea.clientHeight * .545;
    const reef = !sea && point.x >= 21 && point.x <= 74 && point.y >= 0 && point.y <= 20;
    if (el.dataset.using === "kayak" && (bay || reef)) {
      point.x = Math.min(94, Math.max(6, point.x));
      paddle(el,point);
      return;
    }
    if (sea || el.dataset.using === "hut") return;
    const cell = actor.world.nearest(point);
    if (!actor.world.clear(cell,point)) return;
    const spot = Object.keys(actor.world.areas).find(key => actor.world.areas[key].includes(cell)) || actor.area;
    selectedParol = null;
    interact.hidden = true;
    const marker = document.createElement("span");
    marker.className = "of-destination";
    marker.setAttribute("aria-hidden","true");
    marker.style.left = point.x + "%";
    marker.style.top = point.y + "%";
    map.querySelector(".of-destination")?.remove();
    map.append(marker);
    setTimeout(() => marker.remove(),1100);
    post("/office/move", el.dataset.using === "jeep" ? {scene:"field", item:"jeep", point} : {spot, point});
    if (spot === "gym") openWellness();
  });

  // A new trip by either participant releases both nameplates.
  function endGreeting(el) {
    const partner = actors.get(el).greeting;
    if (!partner) return;
    for (const member of [el,partner]) {
      actors.get(member).greeting = null;
      delete member.dataset.greeting;
    }
  }

  // Approach a neighbouring walkable tile, greet, then walk back. Video callers and
  // people in a different scene receive the live reaction directly.
  function visit(fromId,toId,kind) {
    const el = mate(fromId), receiver = mate(toId);
    const a = actors.get(el), b = actors.get(receiver);

    if (!b || still() || !onMap(receiver) || document.hidden) return;
    if (!a || a.world !== b.world || el.dataset.item || receiver.dataset.item ||
        el.hasAttribute("data-assigned") || receiver.hasAttribute("data-assigned")) {
      if (!b.walking && !receiver.dataset.using) receiver.dataset.motion = kind;
      return;
    }
    endChat(el);
    endChat(receiver);
    for (const member of [el,receiver]) {
      clearAmbient(member);
      delete member.dataset.activity;
    }
    b.socialAfter = a.socialAfter = Date.now() + 20000;
    const home = a.world.nearest(a.position);
    const cell = b.world.nearest(b.position);
    if (b.walking || b.approach) travel(receiver,cell);
    const target = b.goal;
    // Leave room for both faces. Prefer an open spot beside the receiver,
    // falling back to a connected neighbour in a narrow aisle.
    const side = a.position.x < target.x ? -1 : 1;
    const reserved = occupied(a.world,a);
    const beside = [side,-side].map(sign => ({x:target.x + sign*4.6,y:target.y}))
      .find(p => a.world.clear(target,p) && reserved.every(q => distance(q,p) > 2)) ||
      a.world.nearest(a.position,cell.neighbours);
    b.nextAt = a.nextAt = Date.now() + 20000;
    endGreeting(receiver);
    travel(el,beside,() => {
      const visitId = a.journey;
      setTimeout(() => {
        if (a.journey === visitId) travel(el,home);
      },1100 + Math.random()*700);
      if (document.hidden || still() || !onMap(el) || b.walking || receiver.dataset.using ||
          distance(a.position,b.position) > 5) return;
      const facing = b.position.x-a.position.x;
      if (Math.abs(facing) > .2) {
        el.classList.toggle("left",facing < 0);
        receiver.classList.toggle("left",facing > 0);
      }
      el.dataset.motion = kind === "poke" ? "prod" : kind;
      receiver.dataset.motion = kind;
      if (receiver.querySelector(".of-bubble.poke")) return;
      const gesture = document.createElement("span");
      gesture.className = "of-gesture";
      gesture.setAttribute("aria-hidden","true");
      gesture.textContent = NUDGE[kind].icon;
      receiver.appendChild(gesture);
      setTimeout(() => gesture.remove(),1200);
    });
    if (a.goal === beside) {
      a.greeting = receiver;
      b.greeting = el;
      el.dataset.greeting = beside.x <= target.x ? "left" : "right";
      receiver.dataset.greeting = beside.x <= target.x ? "right" : "left";
    }
  }

  function setState(id, state) {
    const d = mate(id);
    if (!d) return;
    d.dataset.state = state;
    if (state === "offline" && d.dataset.item && actors.has(d)) {
      const a = actors.get(d);
      clearItem(id);
      travel(d,a.world.nearest(a.position));
    }
  }

  const count = document.getElementById("of-online-count");
  function recount() {
    if (count) count.textContent = room.querySelectorAll('.of-mate:not([data-state="offline"])').length;
  }

  const NUDGE = {
    poke: { icon: "👉", verb: "poked you" },
    wave: { icon: "👋", verb: "waved at you" },
    high5: { icon: "🙌", verb: "gave you a high-five" },
  };

  function showTray(el, tray) {
    if (!el) return;
    if (tray) stopIdle(el);
    if (tray?.pastry) el.dataset.pastry = tray.pastry;
    else delete el.dataset.pastry;
    el.toggleAttribute("data-coffee", tray?.drink === "coffee");
    el.toggleAttribute("data-empty-cup", tray?.drink === "empty-cup");
  }

  function onEvent(ev) {
    if (ev.type === "snapshot") {
      if (ev.collected) showCollection(ev.collected);
      const skins = new Set(ev.skins || []);
      room.querySelectorAll(".of-mate").forEach((d) => {
        if (ev.skins) showSkin(d, skins.has(Number(d.dataset.id)));
        d.dataset.state = ev.presence[d.dataset.id] || "offline";
        if (actors.has(d)) {
          showTray(d, ev.trays?.[d.dataset.id]);
          const spot = (ev.spots || {})[d.dataset.id];
          if (spot) floorMove(d.dataset.id, spot, ev.points?.[d.dataset.id], ev.items?.[d.dataset.id]);
          else if (d.dataset.item) clearItem(d.dataset.id);
        }
      });
      recount();
    } else if (ev.type === "refreshment") {
      const el = mate(ev.id);
      showTray(el, ev.tray);
      if (el && onMap(el) && !still() && ["coffee","croissant","muffin"].includes(ev.served)) {
        const bite = document.createElement("img");
        bite.className = "cafe-taste";
        bite.alt = "";
        bite.src = "/static/img/cafe-" + ev.served + ".webp";
        el.querySelector(".of-seat").append(bite);
        const sip = ev.served === "coffee";
        bite.animate([{transform:"none"}, {transform:sip ? "translate(-30%,-58%) rotate(-25deg)" : "translate(-26%,-40%) scale(.6)", offset:.7},
          {transform:sip ? "translateY(0)" : "scale(.18)", opacity:0}], 850).finished.then(() => bite.remove());
      }
    } else if (ev.type === "skin") {
      showSkin(mate(ev.id), ev.equipped);
    } else if (ev.type === "presence") {
      if (!ev.here) showTray(mate(ev.id));
      setState(ev.id, ev.here ? "here" : (ev.online ? "online" : "offline"));
      recount();
    } else if (ev.type === "say") {
      endChat(mate(ev.from));
      bubble(ev.from, ev.text);
    } else if (ev.type === "move") {
      showTray(mate(ev.id), ev.tray);
      floorMove(ev.id, ev.spot, ev.point, ev.item);
    } else if (ev.type === "release") {
      showTray(mate(ev.id), ev.tray);
      const el = mate(ev.id), actor = actors.get(el);
      const served = actor?.scene === "office" && el.dataset.using === "coffee";
      const printed = el?.dataset.using === "printer";
      clearItem(ev.id);
      if (ev.point && actor && !el.hasAttribute("data-assigned")) {
        if (printed) el.dataset.carrying = "paper";
        if (served) {
          el.dataset.carrying = "cup";
          delete actor.finishedBreak;
          actor.pantry = "coffee";
          actor.lastSchedule = window.OfficeRoutines.activity(ev.id,new Date()).label;
        }
        goTo(ev.id,ev.spot,true,ev.point);
      }
    } else if (ev.type === "poke") {
      const kind = NUDGE[ev.kind] ? ev.kind : "poke";
      // The bubble arrives immediately, even if a walk interrupts the visit.
      bubble(ev.to, NUDGE[kind].icon + " " + nameOf(ev.from), 3500, "poke");
      visit(ev.from, ev.to, kind);
      if (ev.to === me) {
        note(nameOf(ev.from) + " " + NUDGE[kind].verb + "!");
        if (navigator.vibrate) navigator.vibrate(120);
      }
    }
  }

  let es = null;
  function connect() {
    es = new EventSource("/office/stream");
    es.onmessage = (m) => { try { onEvent(JSON.parse(m.data)); } catch (e) { /* ignore a bad frame */ } };
  }
  connect();
  let context = JSON.parse(document.getElementById("of-context").textContent);
  const join = document.getElementById("of-join");
  function openWellness() {
    document.dispatchEvent(new Event("office-wellness"));
  }
  room.querySelectorAll("[data-wellness]").forEach(button => button.addEventListener("click", () => {
    // Opening the form from a mat must not send a second move and drop its claim.
    const self = mate(me);
    if (!context.assignments[me] && button.classList.contains("of-gym-door") &&
        button.closest(".of-scene").contains(self) && self.parentElement.dataset.spot !== "gym") {
      post("/office/move", {spot:"gym"});
    }
    openWellness();
  }));

  // The office has one bookable room. Use the same approach points as taps,
  // without making a furniture claim on behalf of an attendee.
  const chairs = new Map(["chair-window","chair","chair-east","chair-west","chair-far-right","chair-near-left"].map(seat => {
    const station = room.querySelector('.of-scene-office .of-item[data-item="' + seat + '"]');
    return [seat,{seat,goal:{x:Number(station.dataset.x),y:Number(station.dataset.y)}}];
  }));
  const slides = room.querySelector(".of-slides");
  // The ball finishes a loop on the winning point. Both viewers follow
  // that clock even if one joins midway through the rally.
  room.querySelector(".of-rally-ball").addEventListener("animationiteration", () => {
    if (document.hidden || quiet || still() || neighborhood.open || slides.hasAttribute("data-slide")) return;
    for (const el of room.querySelectorAll('.of-mate[data-pose="watch"]')) {
      if (onMap(el) && !el.dataset.motion && !el.querySelector(".of-bubble,.of-gesture")) {
        el.dataset.motion = "cheer";
      }
    }
  });

  let attendees = [], presenter = null, nextSpeakerAt = 0, round = 0;
  let meetingChanged = false, meetingMotion = false;
  function meetingPlaces(ordered,next) {
    attendees = ordered.map(([el]) => el).filter(el => next.assignments[el.dataset.id]?.spot === "conference");
    const places = new Map();
    if (!attendees.length) return places;
    const free = new Map(chairs);
    for (const [el,a] of ordered) {
      if (a.scene !== "office" || next.assignments[el.dataset.id]) continue;
      free.delete(el.dataset.item || el.dataset.ambient);
    }
    // Retain seated people when someone joins, leaves or takes a break.
    for (const el of attendees) {
      const seat = el.dataset.meetingSeat || el.dataset.item || el.dataset.ambient;
      if (free.delete(seat)) places.set(el,chairs.get(seat));
    }
    const world = actors.get(attendees[0]).world;
    const aisle = world.areas.conference.filter(p => p.x >= 35 && (p.y < 23 || p.y > 30));
    const standing = [];
    for (const el of attendees) {
      if (places.has(el)) continue;
      const chair = free.values().next().value;
      if (chair) {
        free.delete(chair.seat);
        places.set(el,chair);
        continue;
      }
      // Leave the booking button clear. Spread larger groups over open tiles
      // once the aisle fills, using the terrain's normal crowd placement.
      const open = aisle.filter(p => standing.every(q => distance(p,q) >= 6));
      const goal = open.length ? world.nearest({x:36,y:24},open) :
        world.place("conference",standing,Number(el.dataset.id)*79);
      standing.push(goal);
      places.set(el,{goal});
    }
    return places;
  }

  function leaveTable(el) {
    if (el.dataset.meetingSeat) {
      delete el.dataset.meetingSeat;
      delete el.dataset.using;
      delete el.dataset.pose;
    }
    delete el.dataset.atTable;
    delete el.dataset.tableAway;
    delete el.dataset.meetingRole;
  }

  // The visible roster supplies the cast. All turns, reactions and slides are
  // illustrative and stay in this tab. Only update on arrivals and handoffs.
  function meetingTurn(now) {
    const motion = !still() && !quiet;
    if (!meetingChanged && motion === meetingMotion && (!motion || now < nextSpeakerAt)) return;
    meetingChanged = false;
    meetingMotion = motion;
    const ready = attendees.filter(el => el.dataset.atTable);
    if (!ready.length) {
      presenter = null;
      round = 0;
      delete slides.dataset.slide;
      return;
    }
    let index = ready.indexOf(presenter);
    if (index < 0) {
      index = 0;
      nextSpeakerAt = now + 6000;
    } else if (motion && ready.length > 1 && now >= nextSpeakerAt) {
      index = (index+1) % ready.length;
      nextSpeakerAt = now + 6000;
      round++;
    }
    presenter = ready[index];
    const slide = String(round % 3);
    if (slides.dataset.slide !== slide) slides.dataset.slide = slide;
    const target = actors.get(presenter).position;
    ready.forEach((el,i) => {
      const offset = (i-index+ready.length) % ready.length;
      const {x,y} = actors.get(el).position;
      const focus = offset ? target : {x:23,y:23};
      el.classList.toggle("left", x > focus.x);
      el.toggleAttribute("data-table-away", y-focus.y > Math.abs(x-focus.x)*.9);
      let role = "listen";
      if (ready.length > 1 && !offset) role = "present";
      else if (motion && offset === 1) role = ["write","raise","nod"][round % 3];
      else if (motion && offset === 2) role = round % 3 === 0 ? "nod" : "write";
      if (el.dataset.meetingRole !== role) el.dataset.meetingRole = role;
    });
  }

  function applyContext(next) {
    const seats = new Map();
    const ordered = Array.from(actors).sort(([a],[b]) => Number(a.dataset.id)-Number(b.dataset.id));
    // A returning remote participant needs the new map before we place seats.
    if (ordered.some(([el,actor]) => (next.settings[el.dataset.id] || "office") !== actor.scene)) {
      location.reload();
      return;
    }
    const table = meetingPlaces(ordered,next);
    for (const [el,actor] of ordered) {
      const id = el.dataset.id;
      const assignment = next.assignments[id];
      if (!assignment) {
        if (el.hasAttribute("data-assigned")) {
          leaveTable(el);
          delete el.dataset.assigned;
          el.removeAttribute("title");
          el.querySelector(".of-assignment")?.remove();
          goTo(id,el.dataset.home,true,actor.world.place(el.dataset.home,occupied(actor.world,actor),Number(id)*79));
        }
        continue;
      }
      const {spot,group,label} = assignment;
      const place = table.get(el);
      let goal = place?.goal;
      if (!goal) {
        const cells = actor.world.areas[spot];
        const restPoints = { gym:{x:42,y:82}, cafe:{x:16,y:60}, site:{x:45,y:56} };
        const anchor = group ? cells[(Math.abs(group)*79) % cells.length] :
          actor.world.nearest(restPoints[spot],cells);
        const key = [actor.scene,spot,group].join("/");
        const taken = seats.get(key) || [];
        const candidates = cells.filter(cell => taken.every(other => distance(cell,other) >= 5));
        goal = actor.world.nearest(anchor,candidates.length ? candidates : cells);
        taken.push(goal);
        seats.set(key,taken);
        actor.facingLeft = anchor.x < goal.x;
      }
      if (el.dataset.assigned === label && actor.area === spot && el.dataset.meetingSeat === place?.seat &&
          distance(actor.goal,goal) < .01) continue;
      leaveTable(el);
      clearItem(id);
      delete el.dataset.activity;
      el.dataset.assigned = label;
      el.title = label;
      let caption = el.querySelector(".of-assignment");
      if (!caption) {
        caption = document.createElement("small");
        caption.className = "of-assignment";
        el.querySelector(".of-name").append(caption);
      }
      caption.textContent = label;
      if (place?.seat) el.dataset.meetingSeat = place.seat;
      goTo(id,spot,true,goal,place?.seat);
    }
    if (context.reservation !== next.reservation) {
      presenter = null;
      round = 0;
    }
    context = next;
    meetingChanged = true;
    meetingTurn(Date.now());
    const booking = next.room;
    const sign = room.querySelector(".of-meeting-now");
    sign.textContent = booking ? "In use · " + booking.title + " · until " + booking.until : "Room unbooked";

    sign.title = sign.textContent;
    sign.dataset.short = booking ? "In use" : "Free";
    const currentBooking = document.getElementById("of-current-booking");
    currentBooking.hidden = !booking || !next.reservation;
    if (!currentBooking.hidden) currentBooking.href = "/calendar/rooms/" + next.reservation;
    join.hidden = !booking || (next.settings[me] || "office") !== "office";
    join.textContent = next.joined ? "Leave current meeting" : "Join current meeting";
    document.getElementById("of-pending").hidden = !next.pending;
  }
  let checking = false;
  async function refreshSettings() {
    if (document.hidden || checking) return;
    checking = true;
    try {
      const response = await fetch("/office/context");
      if (response.ok) applyContext(await response.json());
    } catch { /* Retry on the next poll. */ }
    finally { checking = false; }
  }
  join.addEventListener("click", async () => {
    if (await post("/office/join", {reservation:context.reservation, joined:!context.joined})) await refreshSettings();
  });
  applyContext(context);
  setInterval(refreshSettings, 15000);
  // Presence follows the page: drop the stream while the tab is hidden, reopen on return.
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { stopIdles(); if (es) { es.close(); es = null; } }
    else { if (!es) connect(); refreshSettings(); }
  });

  async function post(url, body, retryMove = null) {
    try {
      const r = await fetch(url, { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (r.status === 429 && retryMove) {
        // A quick pickup can finish inside the quarter-second point-move cooldown.
        await new Promise(resolve => setTimeout(resolve, 300));
        return retryMove() && post(url, body);
      }
      const data = await r.json().catch(() => ({}));
      if (!r.ok) note(data.error || "That did not go through. Try again.");
      return r.ok && data.ok ? data : false;
    } catch (e) {
      note("You seem to be offline.");
      return false;
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    if (await post("/office/say", { text })) input.value = "";
  });
  document.querySelectorAll("[data-preset]").forEach((b) => {
    b.addEventListener("click", () => {
      const menu = b.closest("details");
      if (menu) menu.open = false;
      post("/office/say", { text: b.dataset.preset });
    });
  });

  // Tapping a colleague opens a small card; nothing is sent until a button is chosen,
  // so scrolling past someone on a phone never pokes them by accident. Tapping yourself
  // offers places to walk to.
  const card = document.getElementById("of-card");
  const go = document.getElementById("of-card-go");
  let target = null;
  const WHERE = { gym:"In the wellness gym", desks: "At the desks", conference: "In the conference room", pantry: "In the pantry",
                  lounge: "In the lounge", screen: "On the video call", site: "At the field site", beach: "At the beach", cafe: "At the café" };
  room.addEventListener("click", (e) => {
    const d = e.target.closest(".of-mate");
    if (!d || !card) return;
    target = Number(d.dataset.id);
    const mine = target === me;
    if (!mine && d.matches(occupiedBooth) && mate(me)?.matches(occupiedBooth)) {
      floorCamera.close();
      input.focus();
      return;
    }
    const spot = d.parentElement.closest("[data-spot]");
    document.getElementById("of-card-name").textContent = d.dataset.name + (mine ? " (you)" : "");
    const state = d.dataset.state === "here" ? "Here now" : (d.dataset.state === "online" ? "Online" : "Offline");
    const assignment = context.assignments[target];
    const link = document.getElementById("of-activity-link");
    link.hidden = !assignment?.url;
    if (assignment?.url) link.href = assignment.url;
    const meta = [state, assignment?.label, mine && context.pending ? "Wellness break pending approval" : "", d.dataset.team, d.dataset.status, spot ? WHERE[spot.dataset.spot] : "", d.dataset.activity ? "Visual routine: " + d.dataset.activity : ""].filter(Boolean);
    document.getElementById("of-card-meta").textContent = meta.join(" · ");
    const profile = actors.get(d)?.profile;
    const interest = document.getElementById("of-card-interest");
    interest.hidden = !profile;
    if (profile) {
      interest.dataset.interest = profile.key;
      interest.querySelector("strong").textContent = profile.name;
      interest.querySelector("span").textContent = profile.hint;
    }
    document.getElementById("of-card-actions").hidden = mine;
    const seated = mine && d.dataset.item && !assignment && d.closest(".of-scene-cafe") &&
      /^(chair|sofa|computer(?:-.+)?|booth(?:-inner)?)$/.test(d.dataset.using || "");
    card.querySelector('[data-refreshment="eat"]').hidden = !seated || !["muffin","croissant"].includes(d.dataset.pastry);
    card.querySelector('[data-refreshment="sip"]').hidden = !seated || !d.hasAttribute("data-coffee");
    if (go) {
      go.hidden = !(mine && d.dataset.movable === "1" && !assignment);
      go.querySelectorAll("[data-go]").forEach((b) => {
        b.setAttribute("aria-current", spot && spot.dataset.spot === b.dataset.go ? "true" : "false");
      });
    }
    if (typeof card.showModal === "function") card.showModal(); else card.setAttribute("open", "");
  });
  if (card) {
    card.querySelectorAll("[data-refreshment]").forEach(button => {
      button.addEventListener("click", async () => {
        card.close();
        const action = button.dataset.refreshment;
        if (await post("/office/refreshment", {action})) note(action === "eat" ? "You finished your pastry." : "You finished your coffee.");
      });
    });
    card.querySelectorAll("[data-kind]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (target === null) return;
        const ok = await post("/office/poke", { to: target, kind: b.dataset.kind });
        if (ok) note("Sent " + NUDGE[b.dataset.kind].icon + " to " + nameOf(target) + ".");
        card.close();
      });
    });
    card.querySelectorAll("[data-go]").forEach((b) => {
      b.addEventListener("click", async () => {
        card.close();
        const spot = b.dataset.go;
        if (spot === "gym") openWellness();
        await post("/office/move", spot === "pantry" ? {item:"coffee"} : {spot});
      });
    });
    // Tap outside closes. The card's own blank padding is the dialog too, so only a tap
    // beyond its edges counts (UX telemetry, December 2026).
    card.addEventListener("click", (e) => { if (e.target === card && tappedOutside(card, e)) card.close(); });
  }

  // Local light changes on the existing minute tick. Restrict inherited
  // variables to the painted layer, outside the companion SVGs.
  // Read the same companion standings as the gym, only when reception opens.
  const board = document.getElementById("garden-board");
  const leaders = board.querySelector(".garden-leaders");
  let standings;
  async function openReception() {
    document.getElementById("of-places").close();
    const birthdays = board.querySelector(".garden-birthdays");
    const names = Array.from(room.querySelectorAll(".of-mate.bday"), el => el.dataset.name);
    birthdays.hidden = !names.length;
    birthdays.textContent = names.length ? "Happy birthday, " + names.join(", ") + "!" : "";
    leaders.textContent = "Checking scores…";
    board.showModal();
    board.scrollTop = 0;
    standings?.abort();
    const request = standings = new AbortController();
    try {
      const response = await fetch("/office/gym/weekly",{signal:request.signal});
      if (!response.ok) throw new Error();
      const scores = (await response.json()).leaders;
      if (request.signal.aborted) return;
      leaders.textContent = scores.length ? "" : "Play Daily Boss in the gym to post the first score.";
      for (const {rank,score,pet} of scores) {
        const row = document.createElement("div");
        const name = document.createElement("strong");
        const points = document.createElement("span");
        name.textContent = pet;
        const place = document.createElement("b");
        place.textContent = rank;
        name.prepend(place);
        points.textContent = score + (score === 1 ? " point" : " points");
        row.append(name,points);
        leaders.append(row);
      }
    } catch {
      if (!request.signal.aborted) leaders.textContent = "Scores unavailable. Reopen reception to retry.";
    }
  }
  document.querySelectorAll("[data-reception]").forEach(button => button.addEventListener("click",openReception));
  board.addEventListener("close", () => standings?.abort());
  board.querySelector("header button").addEventListener("click", () => board.close());
  board.querySelectorAll("[data-open]").forEach(button => button.addEventListener("click", () => {
    board.close();
    room.querySelector('[data-office-panel="' + button.dataset.open + '"]').click();
  }));

  const studio = document.getElementById("garden-studio");
  const settings = studio.querySelector("form");
  const controls = settings.elements;
  const studioKey = "office.garden.v1";
  // Keep the visual clock separate from schedules, presence and other rooms.
  const period = h => h >= 18 || h < 5 ? "night" : h < 8 ? "morning" : h >= 16 ? "evening" : "day";
  function daylight() {
    const now = new Date();
    const local = now.getHours() + now.getMinutes()/60;
    room.dataset.time = period(local);
    if (mapLight) updateMapLight(Math.abs(local - 12));
    const h = controls.lighting.value === "auto" ? local : Number(controls.lighting.value);
    room.dataset.gardenTime = period(h);
    room.toggleAttribute("data-hide-parols", !controls.markers.checked);
    if (!controls.markers.checked && selectedParol) {
      selectedParol = null;
      interact.hidden = true;
    }
    light.toggleAttribute("data-rain", controls.rain.checked);
    room.dataset.decor = controls.decor.value;
    room.dataset.deskArt = controls.desk.value;
    const clamp = n => Math.min(1,Math.max(0,n));
    const fromNoon = Math.abs(h-12);
    light.style.setProperty("--west", clamp((h-13)/4) * clamp((18.5-h)*2));
    light.style.setProperty("--east", h < 5 ? 0 : clamp((10-h)/4));
    const night = clamp((fromNoon-5)/2);
    const warmth = clamp(1-Math.abs(fromNoon-5.5)/2);
    // Fade directional shadows as the lamps take over.
    const lowSun = clamp(fromNoon/6) * (1-night);
    const slant = Math.sign(h-12) * lowSun * 32;
    const levels = {
      night, lamps:clamp((fromNoon-4)/2), amber:warmth*(h < 12 ? .08 : .14),
      reflection:(1-night)*.28,
      sun:(1-night)*(.29 + .30*lowSun),
      reach:.72 + .94*lowSun,
    };
    for (const [name,value] of Object.entries(levels)) {
      light.style.setProperty("--" + name, value.toFixed(3));
    }
    light.classList.toggle("of-dark", night === 1);
    light.style.setProperty("--slant", slant.toFixed(2) + "deg");
  }
  document.getElementById("garden-edit").addEventListener("click", () => {
    document.getElementById("of-places").close();
    studio.showModal();
  });
  function applyStudio() {
    daylight();
    const view = Object.fromEntries(new FormData(settings));
    view.markers = controls.markers.checked ? "on" : "off";
    try { localStorage.setItem(studioKey, JSON.stringify(view)); } catch { /* Private session */ }
  }
  settings.addEventListener("change", applyStudio);
  settings.querySelector('[type="reset"]').addEventListener("click", event => {
    event.preventDefault();
    settings.reset();
    applyStudio();
  });
  try {
    const saved = JSON.parse(localStorage.getItem(studioKey));
    if (saved) {
      for (const key of ["lighting","decor","desk"]) {
        if (typeof saved[key] === "string") controls[key].value = saved[key];
      }
      controls.markers.checked = saved.markers !== "off";
      controls.rain.checked = saved.rain === "on";
    }
  } catch { /* Local time is also the fallback when storage is disabled. */ }
  daylight();
  setInterval(() => { if (!document.hidden) daylight(); }, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) daylight(); });
})();

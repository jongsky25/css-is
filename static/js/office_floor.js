// Virtual office (/office): three scenes, live presence, walking companions, pokes and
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
  const still = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const WALKERS_PER_SCENE = 30;
  let statusTimer = null;

  function note(text) {
    status.textContent = text;
    clearTimeout(statusTimer);
    statusTimer = setTimeout(() => { status.textContent = ""; }, 4000);
  }

  function bubble(id, text, ms, kind) {
    const d = mate(id);
    if (!d) return;
    const old = d.querySelector(".of-bubble");
    if (old) old.remove();
    const b = document.createElement("span");
    b.className = "of-bubble" + (kind ? " " + kind : "");
    b.textContent = text;                       // textContent: never interpreted as HTML
    const x = parseFloat(d.style.left);
    if (x < 22) b.classList.add("l"); else if (x > 78) b.classList.add("r");   // keep it inside near an edge
    d.appendChild(b);
    setTimeout(() => b.remove(), ms || 7000);
  }

  // ---- scenes: tabs on phones -------------------------------------------------
  const tabs = document.querySelectorAll("#of-tabs [data-scene]");
  room.classList.add("tabbed");
  function showScene(key) {
    room.dataset.scene = key;
    tabs.forEach((t) => t.setAttribute("aria-selected", t.dataset.scene === key ? "true" : "false"));
  }
  tabs.forEach((t) => t.addEventListener("click", () => showScene(t.dataset.scene)));

  // ---- walking ------------------------------------------------------------------
  // Online companions stroll inside their spot; offline ones stay where they are.
  const visible = (el) => el.offsetParent !== null;
  const walks = (d) => !d.classList.contains("tile") && d.dataset.state !== "offline";
  function gait(d) {
    const w = d.querySelector(".avwrap");
    if (!w) return "av-do-trot";
    if (w.classList.contains("fam-plant")) return "av-do-plod";
    return { bird: "av-do-bound", rabbit: "av-do-bound", turtle: "av-do-plod" }[w.dataset.kind] || "av-do-trot";
  }
  function stepping(d, ms) {
    const w = d.querySelector(".avwrap");
    if (!w || still()) return;
    const g = gait(d);
    w.classList.add(g);
    clearTimeout(d._gaitT);
    d._gaitT = setTimeout(() => w.classList.remove(g), ms);
  }
  const pct = (v) => parseFloat(v) || 50;
  function setSpot(d, x, y) {
    d.style.left = x.toFixed(1) + "%";
    d.style.top = y.toFixed(1) + "%";
    d.style.zIndex = String(Math.round(y));
  }
  function stroll(d) {
    const box = d.parentElement.getBoundingClientRect();
    if (!box.width) return;
    const x0 = pct(d.style.left), y0 = pct(d.style.top);
    const x = Math.min(90, Math.max(10, x0 + (Math.random() - 0.5) * 50));
    const y = Math.min(96, Math.max(52, y0 + (Math.random() - 0.5) * 30));
    const px = Math.hypot((x - x0) * box.width / 100, (y - y0) * box.height / 100);
    const ms = Math.min(5000, Math.max(1200, px * 28));
    d.classList.toggle("left", x < x0);
    d.style.transition = "left " + ms + "ms linear, top " + ms + "ms linear";
    setSpot(d, x, y);
    stepping(d, ms);
    d._busyUntil = Date.now() + ms;
  }
  function tick() {
    if (document.hidden || still()) return;
    const now = Date.now();
    room.querySelectorAll(".of-scene").forEach((scene) => {
      if (!visible(scene)) return;
      let n = 0;
      scene.querySelectorAll(".of-mate").forEach((d) => {
        if (!walks(d) || n >= WALKERS_PER_SCENE) return;
        n += 1;
        if (!d._nextAt) d._nextAt = now + 1000 + Math.random() * 6000;
        if (now < d._nextAt || (d._busyUntil && now < d._busyUntil)) return;
        d._nextAt = now + 5000 + Math.random() * 9000;
        stroll(d);
      });
    });
  }
  setInterval(tick, 1000);

  // Walk a companion to another spot: move it in the page, then let it walk the gap.
  function relocate(d, spotEl) {
    if (!spotEl || d.parentElement === spotEl) return;
    const first = d.getBoundingClientRect();
    d.style.transition = "none";
    d.style.translate = "0px 0px";
    spotEl.appendChild(d);
    setSpot(d, 25 + Math.random() * 50, 62 + Math.random() * 28);
    if (still() || !first.width) return;
    const last = d.getBoundingClientRect();
    const dx = first.left - last.left, dy = first.top - last.top;
    const ms = Math.min(4500, Math.max(1200, Math.hypot(dx, dy) * 9));
    d.style.translate = dx + "px " + dy + "px";
    void d.offsetWidth;
    d.classList.toggle("left", dx > 0);
    d.style.transition = "translate " + ms + "ms ease-in-out";
    d.style.translate = "0px 0px";
    stepping(d, ms);
    d._busyUntil = Date.now() + ms + 1500;
  }
  function goTo(id, spot) {
    const d = mate(id);
    if (!d || d.dataset.movable !== "1") return;
    const scene = d.closest(".of-scene");
    relocate(d, scene && scene.querySelector('.of-spot[data-spot="' + spot + '"]'));
  }

  // A poke walks the sender over to the person (same scene only), then back.
  function visit(fromId, toId, done) {
    const a = mate(fromId), b = mate(toId);
    if (!a || !b || !walks(a) || still() || !visible(a) || a.closest(".of-scene") !== b.closest(".of-scene")) { done(); return; }
    const ar = a.getBoundingClientRect(), br = b.getBoundingClientRect();
    const side = ar.left < br.left ? -1 : 1;
    const dx = br.left - ar.left + side * Math.min(46, br.width * 0.7), dy = br.top - ar.top + 6;
    const ms = Math.min(2500, Math.max(700, Math.hypot(dx, dy) * 6));
    a._busyUntil = Date.now() + ms * 2 + 2500;
    a.classList.toggle("left", dx < 0);
    a.style.transition = "translate " + ms + "ms ease-in-out";
    a.style.translate = dx + "px " + dy + "px";
    a.style.zIndex = "150";
    stepping(a, ms);
    setTimeout(() => {
      done();
      setTimeout(() => {
        a.classList.toggle("left", dx > 0);
        a.style.translate = "0px 0px";
        stepping(a, ms);
        setTimeout(() => { a.style.zIndex = String(Math.round(pct(a.style.top))); }, ms);
      }, 1600);
    }, ms);
  }

  function setState(id, state) {
    const d = mate(id);
    if (!d) return;
    d.dataset.state = state;
    if (state === "offline") goTo(id, d.dataset.home);     // an offline companion goes back to its place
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

  function onEvent(ev) {
    if (ev.type === "snapshot") {
      room.querySelectorAll(".of-mate").forEach((d) => {
        d.dataset.state = ev.presence[d.dataset.id] || "offline";
        if (d.dataset.movable === "1") goTo(d.dataset.id, (ev.spots || {})[d.dataset.id] || d.dataset.home);
      });
      recount();
    } else if (ev.type === "presence") {
      setState(ev.id, ev.here ? "here" : (ev.online ? "online" : "offline"));
      recount();
    } else if (ev.type === "say") {
      bubble(ev.from, ev.text);
    } else if (ev.type === "move") {
      goTo(ev.id, ev.spot);
    } else if (ev.type === "poke") {
      const kind = NUDGE[ev.kind] ? ev.kind : "poke";
      visit(ev.from, ev.to, () => {
        const d = mate(ev.to);
        if (d) { d.classList.remove("poked"); void d.offsetWidth; d.classList.add("poked"); }
        bubble(ev.to, NUDGE[kind].icon + " " + nameOf(ev.from), 3500, "poke");
      });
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
  // Presence follows the page: drop the stream while the tab is hidden, reopen on return.
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { if (es) { es.close(); es = null; } }
    else if (!es) connect();
  });

  async function post(url, body) {
    try {
      const r = await fetch(url, { method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await r.json().catch(() => ({}));
      if (!r.ok) note(data.error || "That did not go through. Try again.");
      return r.ok;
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
    b.addEventListener("click", () => post("/office/say", { text: b.dataset.preset }));
  });

  // Tapping a colleague opens a small card; nothing is sent until a button is chosen,
  // so scrolling past someone on a phone never pokes them by accident. Tapping yourself
  // offers places to walk to.
  const card = document.getElementById("of-card");
  const go = document.getElementById("of-card-go");
  let target = null;
  const WHERE = { desks: "At the desks", conference: "In the conference room", pantry: "In the pantry",
                  lounge: "In the lounge", screen: "On the video call", site: "At the field site", beach: "At the beach" };
  room.addEventListener("click", (e) => {
    const d = e.target.closest(".of-mate");
    if (!d || !card) return;
    target = Number(d.dataset.id);
    const mine = target === me;
    const spot = d.parentElement.closest("[data-spot]");
    document.getElementById("of-card-name").textContent = d.dataset.name + (mine ? " (you)" : "");
    const state = d.dataset.state === "here" ? "Here now" : (d.dataset.state === "online" ? "Online" : "Offline");
    const meta = [state, d.dataset.team, d.dataset.status, spot ? WHERE[spot.dataset.spot] : ""].filter(Boolean);
    document.getElementById("of-card-meta").textContent = meta.join(" · ");
    document.getElementById("of-card-actions").hidden = mine;
    if (go) {
      go.hidden = !(mine && d.dataset.movable === "1");
      go.querySelectorAll("[data-go]").forEach((b) => {
        b.setAttribute("aria-current", spot && spot.dataset.spot === b.dataset.go ? "true" : "false");
      });
    }
    if (typeof card.showModal === "function") card.showModal(); else card.setAttribute("open", "");
  });
  if (card) {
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
        await post("/office/move", { spot: b.dataset.go });     // the stream brings the walk back
      });
    });
    card.addEventListener("click", (e) => { if (e.target === card) card.close(); });   // tap outside closes
  }

  // Light the scenes for the viewer's time of day; the clock shows the hour.
  const CLOCKS = "🕛🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚";
  function daylight() {
    const h = new Date().getHours();
    room.dataset.time = h >= 18 || h < 5 ? "night" : (h < 8 ? "morning" : (h >= 16 ? "evening" : "day"));
    const clock = document.getElementById("of-clock");
    if (clock) clock.textContent = Array.from(CLOCKS)[h % 12];
  }
  daylight();
  setInterval(daylight, 60000);
})();

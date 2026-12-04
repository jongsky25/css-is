// Virtual office floor (/office): live presence, pokes and chat bubbles.
// Nothing here is stored: bubbles exist only in the open pages that receive them.
(function () {
  "use strict";
  const room = document.getElementById("of-room");
  if (!room) return;
  const me = Number(room.dataset.me);
  const status = document.getElementById("of-status");
  const form = document.getElementById("of-say");
  const input = document.getElementById("of-text");
  const desk = (id) => room.querySelector('.of-desk[data-id="' + Number(id) + '"]');
  const nameOf = (id) => { const d = desk(id); return d ? d.dataset.name : "Someone"; };
  let statusTimer = null;

  function note(text) {
    status.textContent = text;
    clearTimeout(statusTimer);
    statusTimer = setTimeout(() => { status.textContent = ""; }, 4000);
  }

  function bubble(id, text, ms, kind) {
    const d = desk(id);
    if (!d) return;
    const old = d.querySelector(".of-bubble");
    if (old) old.remove();
    const b = document.createElement("span");
    b.className = "of-bubble" + (kind ? " " + kind : "");
    b.textContent = text;                       // textContent: never interpreted as HTML
    d.appendChild(b);
    setTimeout(() => b.remove(), ms || 7000);
  }

  function setState(id, state) {
    const d = desk(id);
    if (d) d.dataset.state = state;
  }

  const count = document.getElementById("of-online-count");
  function recount() {
    if (count) count.textContent = room.querySelectorAll('.of-desk:not([data-state="offline"])').length;
  }

  const NUDGE = {
    poke: { icon: "👉", verb: "poked you" },
    wave: { icon: "👋", verb: "waved at you" },
    high5: { icon: "🙌", verb: "gave you a high-five" },
  };

  function onEvent(ev) {
    if (ev.type === "snapshot") {
      room.querySelectorAll(".of-desk").forEach((d) => {
        d.dataset.state = ev.presence[d.dataset.id] || "offline";
      });
      recount();
    } else if (ev.type === "presence") {
      setState(ev.id, ev.here ? "here" : (ev.online ? "online" : "offline"));
      recount();
    } else if (ev.type === "say") {
      bubble(ev.from, ev.text);
    } else if (ev.type === "poke") {
      const kind = NUDGE[ev.kind] ? ev.kind : "poke";
      const d = desk(ev.to);
      if (d) { d.classList.remove("poked"); void d.offsetWidth; d.classList.add("poked"); }
      bubble(ev.to, NUDGE[kind].icon + " " + nameOf(ev.from), 3500, "poke");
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
  // so scrolling past someone on a phone never pokes them by accident.
  const card = document.getElementById("of-card");
  let target = null;
  room.addEventListener("click", (e) => {
    const d = e.target.closest(".of-desk");
    if (!d || !card) return;
    target = Number(d.dataset.id);
    const mine = target === me;
    document.getElementById("of-card-name").textContent = d.dataset.name + (mine ? " (you)" : "");
    const meta = [d.dataset.team, d.dataset.status].filter(Boolean);
    const state = d.dataset.state === "here" ? "Here now" : (d.dataset.state === "online" ? "Online" : "Offline");
    document.getElementById("of-card-meta").textContent = [state].concat(meta).join(" · ");
    document.getElementById("of-card-actions").hidden = mine;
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
    card.addEventListener("click", (e) => { if (e.target === card) card.close(); });   // tap outside closes
  }

  // Light the room for the viewer's time of day; the clock shows the hour.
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

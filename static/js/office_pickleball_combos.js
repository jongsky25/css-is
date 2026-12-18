"use strict";

// Only this player's accepted contacts count. A won point keeps the run alive.
// Keep each personal best under a separate key so modes can't overwrite one another.
function pickleCombos(account, sound) {
  const $ = id => document.getElementById(id);
  const panel = $("gy-court-panel"), badge = $("gy-combo");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const records = [...$("gy-combo-records").querySelectorAll("[data-mode]")];
  const prefix = "office.gym.combo.v1." + account + ".";
  const memory = new Map();
  let run = 0, best = 0;

  function read(mode) {
    const cached = memory.get(mode) || 0;
    try {
      const n = Number(localStorage.getItem(prefix + mode));
      return Number.isSafeInteger(n) && n >= 2 ? Math.max(n, cached) : cached;
    } catch { return cached; }
  }
  function refresh() {
    for (const cell of records) {
      const n = read(cell.dataset.mode);
      cell.textContent = n ? "×" + n : "—";
    }
    $("gy-combo-warning").hidden = !memory.size;
  }
  window.addEventListener("storage", e => {
    if (!e.key || e.key.startsWith(prefix)) refresh();
  });
  refresh();

  function breakRun() {
    run = 0;
    badge.hidden = true;
    delete panel.dataset.combo;
  }
  function reset() {
    breakRun();
    best = 0;
  }
  function contact(input) {
    if (!input?.perfect) { breakRun(); return 0; }
    if (++run < 2) return run;
    best = Math.max(best, run);
    const tier = run >= 8 ? 4 : run >= 5 ? 3 : run >= 3 ? 2 : 1;
    panel.dataset.combo = tier;
    $("gy-combo-count").textContent = "×" + run;
    badge.hidden = false;
    if (!reduced.matches) {
      badge.animate([{transform:"scale(.86)"}, {transform:"scale(1.1)", offset:.42},
        {transform:"scale(1)"}], {duration:240, easing:"ease-out"});
    }
    sound.combo(tier);
    return run;
  }
  function finish(mode) {
    breakRun();
    if (!best) return;
    const improved = best > read(mode);
    if (improved) {
      try {
        localStorage.setItem(prefix + mode, String(best));
        memory.delete(mode);
      } catch { memory.set(mode, best); }
      refresh();
    }
    const note = document.createElement("span");
    note.className = "gy-combo-best";
    note.textContent = (improved ? "New combo record" : "Best combo") + " ×" + best;
    $("gy-summary").append(note);
    best = 0;
  }
  const record = () => Math.max(...records.map(cell => read(cell.dataset.mode)));
  return {contact, breakRun, reset, finish, record};
}

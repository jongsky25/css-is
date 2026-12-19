"use strict";

function pickleMedals(me) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-medals"), key = "office.gym.medals.v1." + me;
  const buttons = [...$("gy-medal-grid").children];
  const kinds = buttons.map(button => button.dataset.medal);
  const goals = {mvp:"Top MVP score", perfect:"Most Perfect hits", defender:"Most defenses", combo:"Best Perfect streak"};
  const count = n => Number.isSafeInteger(n) && n > 0 ? n : 0;
  let temporary = false, state;

  function load() {
    if (temporary) return;
    let saved;
    try { saved = JSON.parse(localStorage.getItem(key)); }
    catch (error) {
      if (!(error instanceof SyntaxError)) {
        temporary = true;
        if (state) return;
      }
    }
    const counts = Object.fromEntries(kinds.map(kind => [kind, count(saved?.counts?.[kind])]));
    const selected = Array.isArray(saved?.featured) ? saved.featured : [];
    state = {
      counts, best:counts.mvp ? count(saved?.best) : 0,
      featured:[...new Set(selected.filter(kind => kinds.includes(kind) && counts[kind]))].slice(0, 2),
      last:typeof saved?.last === "string" ? saved.last : null
    };
  }

  function refresh() {
    const total = Object.values(state.counts).reduce((sum, n) => sum + n, 0);
    const best = state.best ? state.best + (state.best === 1 ? " pt" : " pts") : "—";
    $("gy-medals-status").textContent = total ? total + " earned" + (state.best ? " · Best MVP " + best : "") :
      "Earn awards in live matches";
    $("gy-medals-total").textContent = total;
    $("gy-medals-label").textContent = total === 1 ? "Medal earned" : "Medals earned";
    $("gy-medals-best").textContent = best;
    const full = state.featured.length === 2;
    for (const button of buttons) {
      const kind = button.dataset.medal, n = state.counts[kind];
      const featured = state.featured.includes(kind);
      button.setAttribute("aria-pressed", String(featured));
      button.disabled = !n || (full && !featured);
      button.classList.toggle("gy-unearned", !n);
      button.querySelector(".gy-medal-count").textContent = n ? n + " earned" : goals[kind];
      button.querySelector(".gy-medal-action").textContent = !n ? "Locked" :
        featured ? "✓ Featured" : full ? "Card full" : "+ Feature";
    }
    $("gy-medals-tip").textContent = !total ? "Earn medals in live singles or doubles. Shared awards count too." :
      full ? "Your Player Card is full. Tap a featured medal to remove it." :
      "Tap up to two medals to feature them on your Player Card.";
    $("gy-medals-note").textContent = temporary ? "Storage unavailable. Changes last until reload." :
      "Saved in this browser. Counts and scores stay private.";
  }
  function save() {
    try { localStorage.setItem(key, JSON.stringify(state)); }
    catch { temporary = true; }
    refresh();
  }

  // Every tab receives the same finish. Re-read the account record before crediting it.
  function record(result, awards) {
    if (!result || !awards) return;
    const won = kinds.filter(kind => awards[kind]?.players.includes(me));
    if (!won.length) return;
    load();
    if (state.last === result) return;
    state.last = result;
    for (const kind of won) state.counts[kind]++;
    if (won.includes("mvp")) state.best = Math.max(state.best, awards.mvp.value);
    save();
  }
  function featured() {
    load();
    return state.featured.slice();
  }
  function draw(row, medals) {
    for (const kind of medals) {
      const source = buttons.find(button => button.dataset.medal === kind);
      if (!source) continue;
      const badge = document.createElement("span");
      badge.dataset.medal = kind;
      badge.append(source.querySelector("svg").cloneNode(true), source.querySelector("b").textContent);
      row.append(badge);
    }
    row.hidden = !row.childElementCount;
  }

  for (const button of buttons) button.onclick = () => {
    load();
    const kind = button.dataset.medal;
    if (state.featured.includes(kind)) state.featured = state.featured.filter(id => id !== kind);
    else if (state.counts[kind] && state.featured.length < 2) state.featured.push(kind);
    save();
  };
  function open() {
    load();
    refresh();
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  $("gy-medals-open").onclick = $("gy-card-medals").onclick = $("gy-awards-medals").onclick = open;
  $("gy-medals-close").onclick = () => dialog.close();
  window.addEventListener("storage", event => {
    if (!event.key || event.key === key) { load(); refresh(); }
  });
  load();
  refresh();
  return {record, featured, draw, close:() => dialog.close()};
}

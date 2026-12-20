"use strict";

// A single high-water mark per incoming shot. A clean Fast set earns
// both Gold and the corresponding court crest, even on the first try.
function pickleShotMastery({kinds, plural, pace, start, equip}) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-mastery"), award = $("gy-mastery-award"), court = $("gy-court-crest");
  const buttons = [...$("gy-mastery-grid").querySelectorAll("button")];
  const ranks = ["Unranked", "Bronze", "Silver", "Gold", "Gold"];
  const wear = $("gy-crest-equip");
  let state, selected = "serve";

  function rank(row) {
    const n = row?.mastery;
    return Number.isInteger(n) && n >= 1 && n <= 4 && row.total >= 5 && row.perfect >= (n === 4 ? 5 : 4) ? n : 0;
  }
  // Old training records lack badges. Ignore invalid cosmetic fields
  // without discarding the player's existing scores or saved pace.
  function restore(data) {
    for (const row of Object.values(data.shots)) {
      if (!rank(row)) delete row.mastery;
    }
    if (typeof data.crest !== "string" || rank(data.shots[data.crest]) !== 4) delete data.crest;
  }
  function unlocked(kind) {
    return Object.hasOwn(kinds, kind) && rank(state.shots[kind]) === 4;
  }
  function mark(element, kind) {
    element.querySelector(".gy-crest-mark").setAttribute("href", "#gy-mark-" + kind);
  }
  function earn(row, drill, perfect) {
    if (perfect < 4) return;
    const next = drill.level === 2 && perfect === 5 ? 4 : drill.level + 1;
    const previous = rank(row);
    if (next <= previous) return;
    row.mastery = next;
    const name = kinds[drill.kind][0];
    mark(award, drill.kind);
    award.dataset.rank = next;
    award.querySelector("b").textContent = name + " · " + ranks[next];
    award.querySelector("small").textContent = next === 4 ? "Court crest unlocked" : "New mastery badge";
    award.onclick = () => open(drill.kind);
    award.hidden = false;
  }
  function select(kind) {
    selected = kind;
    const row = state.shots[kind], n = rank(row), level = pace(row);
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.kind === kind));
    const name = kinds[kind][0];
    $("gy-mastery-name").textContent = name + " · " + ranks[n];
    const target = Math.max(level, n);
    const goal = target >= 3 ? "Hit 5/5 Perfect at Fast pace to unlock the court crest." :
      "Hit 4/5 Perfect at " + picklePaces[target] + " pace for " + ranks[target + 1] + ".";
    $("gy-mastery-goal").textContent = n === 4 ? "Court crest unlocked. Show it on your side of the court." :
      level < Math.min(n, 2) ? "Hit 4/5 Perfect to speed up. " + goal : goal;
    wear.hidden = n !== 4;
    wear.textContent = state.crest === kind ? "Remove crest" : "Equip crest";
    $("gy-mastery-play").textContent = "Train " + plural(kind) + " · " + picklePaces[level];
  }
  function refresh(data, temporary) {
    state = data;
    const equipped = unlocked(state.crest);
    court.toggleAttribute("hidden", !equipped);
    if (equipped) mark(court, state.crest);
    else court.querySelector(".gy-crest-mark").removeAttribute("href");
    let count = 0;
    for (const button of buttons) {
      const kind = button.dataset.kind, n = rank(state.shots[kind]);
      button.dataset.rank = n;
      button.querySelector("span").textContent = kinds[kind][0];
      button.querySelector("small").textContent = n === 4 && state.crest === kind ? "Equipped" : ranks[n];
      if (n === 4) count++;
    }
    $("gy-crest-count").textContent = count + " / " + buttons.length;
    $("gy-mastery-note").textContent = temporary ? "Storage unavailable. New badges last until reload." :
      "Your highest badge stays earned. Saved for your account in this browser.";
    if (dialog.open) select(selected);
  }
  function open(kind) {
    select(kind);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  function close() {
    dialog.close();
    award.hidden = true;
  }
  for (const button of buttons) button.onclick = () => select(button.dataset.kind);
  $("gy-mastery-open").onclick = () => open(selected);
  $("gy-mastery-close").onclick = () => dialog.close();
  $("gy-mastery-play").onclick = () => start(selected);
  wear.onclick = () => { if (unlocked(selected)) equip(selected); };
  dialog.onkeydown = e => { if (e.key === "Escape") e.stopPropagation(); };
  return {restore, earn, refresh, close};
}

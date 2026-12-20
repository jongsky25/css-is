"use strict";

// A single high-water mark per incoming shot. A clean Fast set earns
// both Gold and the corresponding court crest, even on the first try.
function pickleShotMastery({kinds, plural, pace, start, equip}) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-mastery"), award = $("gy-mastery-award"), court = $("gy-court-crest");
  const buttons = [...$("gy-mastery-grid").querySelectorAll("button[data-kind]")];
  const gauntlet = $("gy-gauntlet"), recap = $("gy-gauntlet-recap");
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
    if (!Number.isInteger(data.gauntletBest) || data.gauntletBest < 0 || data.gauntletBest > 7)
      delete data.gauntletBest;
    if (!unlocked(data.crest, data)) delete data.crest;
  }
  function unlocked(kind, data = state) {
    if (kind === "gauntlet") return data.gauntletBest === 7;
    return typeof kind === "string" && Object.hasOwn(kinds, kind) && rank(data.shots[kind]) === 4;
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
    announce(drill.kind, next, kinds[drill.kind][0] + " · " + ranks[next]);
  }
  function announce(kind, tier, title) {
    mark(award, kind);
    award.dataset.rank = tier;
    award.querySelector("b").textContent = title;
    award.querySelector("small").textContent = tier === 4 ? "Court crest unlocked" : "New mastery badge";
    award.onclick = () => open(kind);
    award.hidden = false;
  }
  function select(kind) {
    selected = kind;
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.kind === kind));
    gauntlet.setAttribute("aria-pressed", String(kind === "gauntlet"));
    wear.hidden = !unlocked(kind);
    wear.textContent = state.crest === kind ? "Remove crest" : "Equip crest";
    if (kind === "gauntlet") {
      $("gy-mastery-name").textContent = "Mastery Gauntlet";
      $("gy-mastery-goal").textContent = "All seven shots in random order at Match pace. " +
        (unlocked(kind) ? "All-Rounder crest unlocked!" : "Hit 7/7 Perfect for the All-Rounder crest.");
      $("gy-mastery-play").textContent = "Start Gauntlet";
      return;
    }
    const row = state.shots[kind], n = rank(row), level = pace(row);
    const name = kinds[kind][0];
    $("gy-mastery-name").textContent = name + " · " + ranks[n];
    const target = Math.max(level, n);
    const goal = target >= 3 ? "Hit 5/5 Perfect at Fast pace to unlock the court crest." :
      "Hit 4/5 Perfect at " + picklePaces[target] + " pace for " + ranks[target + 1] + ".";
    $("gy-mastery-goal").textContent = n === 4 ? "Court crest unlocked. Show it on your side of the court." :
      level < Math.min(n, 2) ? "Hit 4/5 Perfect to speed up. " + goal : goal;
    $("gy-mastery-play").textContent = "Train " + plural(kind) + " · " + picklePaces[level];
  }
  function finishGauntlet(data, results) {
    const score = results.filter(r => r.grade === "perfect").length;
    const previous = data.gauntletBest ?? 0;
    data.gauntletBest = Math.max(previous, score);
    if (score === 7 && previous < 7) announce("gauntlet", 4, "All-Rounder");
    recap.replaceChildren();
    for (const {type, grade} of results) {
      const chip = document.createElement("span");
      const icon = buttons.find(b => b.dataset.kind === type).querySelector("svg").cloneNode(true);
      chip.dataset.grade = grade || "miss";
      chip.setAttribute("role", "img");
      chip.setAttribute("aria-label", kinds[type][0] + " · " + (grade || "miss"));
      chip.append(icon, grade === "perfect" ? "✓" : grade ? "•" : "×");
      recap.append(chip);
    }
    recap.hidden = false;
    $("gy-winner").textContent = score === 7 ? "Perfect run!" : score > previous ? "New best!" : "Gauntlet complete";
    $("gy-summary").textContent = score + "/7 Perfect · Best " + data.gauntletBest + "/7";
    $("gy-again").textContent = "Shuffle & retry";
    $("gy-again").onclick = () => start("gauntlet");
    $("gy-reselect").textContent = "Mastery";
    $("gy-reselect").onclick = () => open("gauntlet");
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
    gauntlet.toggleAttribute("data-won", unlocked("gauntlet"));
    gauntlet.querySelector("small").textContent = state.gauntletBest == null ? "7 shots" :
      state.crest === "gauntlet" ? "Equipped" : "Best " + state.gauntletBest + "/7";
    $("gy-mastery-note").textContent = temporary ? "Storage unavailable. New records and badges last until reload." :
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
    recap.hidden = award.hidden = true;
  }
  for (const button of buttons) button.onclick = () => select(button.dataset.kind);
  gauntlet.onclick = () => select("gauntlet");
  $("gy-mastery-open").onclick = () => open(selected);
  $("gy-mastery-close").onclick = () => dialog.close();
  $("gy-mastery-play").onclick = () => start(selected);
  wear.onclick = () => { if (unlocked(selected)) equip(selected); };
  dialog.onkeydown = e => { if (e.key === "Escape") e.stopPropagation(); };
  return {restore, earn, finishGauntlet, refresh, close};
}

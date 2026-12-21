"use strict";

// A single high-water mark per incoming shot. A clean Fast set earns
// both Gold and the corresponding court crest, even on the first try.
function pickleShotMastery({kinds, plural, pace, start, equip}) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-mastery"), award = $("gy-mastery-award"), court = $("gy-court-crest");
  const buttons = [...$("gy-mastery-grid").querySelectorAll("button[data-kind]")];
  const gauntlet = $("gy-gauntlet"), recap = $("gy-gauntlet-recap");
  const daily = $("gy-daily-gauntlet"), dayResult = $("gy-gauntlet-day");
  const clock = pickleOfficeClock(() => {
    drawDaily();
    if (dialog.open && selected === "daily") select(selected);
    if (!dayResult.hidden && Number(dayResult.dataset.day) !== clock.day())
      $("gy-again").textContent = "Play today’s run";
  });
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
    const run = data.dailyGauntlet;
    if (run && (!Number.isInteger(run.day) || run.day < 1 || run.day > clock.day() ||
        !Number.isInteger(run.best) || run.best < 0 || run.best > 7 ||
        !Number.isInteger(run.streak) || run.streak < 1 || run.streak > run.day))
      delete data.dailyGauntlet;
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
  function drawDaily() {
    const today = clock.day(), last = state.dailyGauntlet;
    const done = last?.day === today;
    const streak = last?.day >= today - 1 ? last.streak : 0;
    daily.toggleAttribute("data-done", done);
    $("gy-gauntlet-date").textContent = clock.label(today) + (done ? " · Best " + last.best + "/7" : " · 7 shots");
    $("gy-gauntlet-streak").textContent = streak ? streak + "-day streak" : "Start a streak";
  }
  function select(kind) {
    selected = kind;
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.kind === kind));
    gauntlet.setAttribute("aria-pressed", String(kind === "gauntlet"));
    daily.setAttribute("aria-pressed", String(kind === "daily"));
    wear.hidden = !unlocked(kind);
    wear.textContent = state.crest === kind ? "Remove crest" : "Equip crest";
    if (kind === "daily") {
      $("gy-mastery-name").textContent = "Daily Gauntlet";
      $("gy-mastery-goal").textContent = "Same 7 shots for everyone. Finish each day to build a streak. Resets at midnight, office time.";
      $("gy-mastery-play").textContent = state.dailyGauntlet?.day === clock.day() ? "Retry today’s run" : "Play today’s run";
      return;
    }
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
  function finishDaily(data, day, score) {
    const last = data.dailyGauntlet;
    const same = last?.day === day;
    const previous = same ? last.best : 0;
    const streak = same ? last.streak : last?.day === day - 1 ? last.streak + 1 : 1;
    const best = Math.max(previous, score);
    // Credit the day the run started. Never replace a newer result from another tab.
    const stale = last?.day > day || clock.day() > day + 1;
    if (!stale) data.dailyGauntlet = {day, best, streak};
    dayResult.dataset.day = day;
    dayResult.textContent = clock.label(day) + (stale ? " · Run expired" : " · " + streak + "-day streak");
    dayResult.hidden = false;
    $("gy-winner").textContent = score === 7 ? "Perfect run!" : same && score > previous ? "New daily best!" : "Daily complete";
    $("gy-summary").textContent = score + "/7 Perfect" + (stale ? "" : " · Daily best " + best + "/7");
    $("gy-again").textContent = day === clock.day() ? "Retry today’s run" : "Play today’s run";
    $("gy-again").onclick = () => start("daily");
    $("gy-reselect").onclick = () => open("daily");
  }
  function finishGauntlet(data, {results, day}) {
    const score = results.filter(r => r.grade === "perfect").length;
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
    $("gy-reselect").textContent = "Mastery";
    if (day != null) return finishDaily(data, day, score);
    const previous = data.gauntletBest ?? 0;
    data.gauntletBest = Math.max(previous, score);
    if (score === 7 && previous < 7) announce("gauntlet", 4, "All-Rounder");
    $("gy-winner").textContent = score === 7 ? "Perfect run!" : score > previous ? "New best!" : "Gauntlet complete";
    $("gy-summary").textContent = score + "/7 Perfect · Best " + data.gauntletBest + "/7";
    $("gy-again").textContent = "Shuffle & retry";
    $("gy-again").onclick = () => start("gauntlet");
    $("gy-reselect").onclick = () => open("gauntlet");
  }
  function refresh(data, temporary) {
    state = data;
    drawDaily();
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
    dayResult.hidden = recap.hidden = award.hidden = true;
  }
  for (const button of buttons) button.onclick = () => select(button.dataset.kind);
  daily.onclick = () => select("daily");
  gauntlet.onclick = () => select("gauntlet");
  $("gy-mastery-open").onclick = () => open(selected);
  $("gy-mastery-close").onclick = () => dialog.close();
  $("gy-mastery-play").onclick = () => start(selected);
  wear.onclick = () => { if (unlocked(selected)) equip(selected); };
  dialog.onkeydown = e => { if (e.key === "Escape") e.stopPropagation(); };
  return {restore, earn, finishGauntlet, refresh, close, today:clock.day};
}

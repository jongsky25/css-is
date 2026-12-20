"use strict";

// Store totals and five short recaps per account. Court frames, player names
// and original match results stay out of the training record.
function pickleTrainingHistory(account, startDrill) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-training-log"), key = "office.gym.training.v1." + account;
  const kinds = {
    serve:["Serve", "Watch the ring at your paddle as the serve comes in."],
    feed:["Feed", "Let the opening feed reach the ring before you tap."],
    normal:["Return", "Aim when the timing ring turns gold."],
    drive:["Drive", "Get ready early. Drives reach the ring quickly."],
    dink:["Dink", "Wait a beat for the short bounce before you tap."],
    lob:["Lob", "Wait for the ball to drop before you swing."],
    smash:["Smash", "Pick a lane early so you can block the fast ball."]
  };
  const plural = kind => kind === "smash" ? "smashes" : kinds[kind][0].toLowerCase() + "s";
  const rate = row => row.perfect / row.total;
  function pace(row) {
    if (!row) return 0;
    return row.level ?? (rate(row) >= .8 ? 2 : rate(row) >= .4 ? 1 : 0);
  }
  function ranked() {
    return Object.entries(state.shots).sort(([, a], [, b]) => rate(a) - rate(b) || b.total - a.total);
  }
  let state, temporary = false;
  const mastery = pickleShotMastery({kinds, plural, pace, start, equip});
  const empty = () => ({sets:0, improved:0, best:0, most:0, shots:{}, recent:[]});
  const count = (n, max) => Number.isSafeInteger(n) && n >= 0 && n <= max;
  function valid(data) {
    if (!count(data?.sets, Number.MAX_SAFE_INTEGER / 5) || !count(data.improved, data.sets * 5) ||
        !count(data.best, 5) || !count(data.most, 5) || !data.shots || typeof data.shots !== "object" ||
        Array.isArray(data.shots) || !Array.isArray(data.recent) ||
        data.recent.length !== Math.min(data.sets, 5)) return false;
    let attempts = 0;
    for (const [kind, row] of Object.entries(data.shots)) {
      if (!Object.hasOwn(kinds, kind) || !count(row?.total, data.sets * 5) || !row.total ||
          !count(row.perfect, row.total) || (row.level !== undefined && !count(row.level, 2))) return false;
      attempts += row.total;
    }
    return attempts === data.sets * 5 && data.recent.every(set =>
      count(set?.returned, 5) && (set.drill === undefined || set.drill === "check" || Object.hasOwn(kinds, set.drill)) &&
      count(set.perfect, Math.min(set.returned, data.best)) &&
      count(set.improved, Math.min(set.returned, data.most)) && count(set.at, 8640000000000000));
  }
  function load() {
    if (temporary) return;
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      state = valid(saved) ? saved : empty();
      mastery.restore(state);
    } catch (error) {
      temporary = !(error instanceof SyntaxError);
      state ??= empty();
    }
  }
  function record(results, drill) {
    if (results.length !== 5) return;
    load();
    const set = {at:Date.now(), returned:0, perfect:0, improved:0};
    for (const {incoming, grade, improved} of results) {
      const kind = !incoming.rally ? (incoming.kitchen ? "feed" : "serve") :
        Object.hasOwn(kinds, incoming.style) ? incoming.style : "normal";
      const row = state.shots[kind] ??= {total:0, perfect:0};
      row.total++;
      if (grade && grade !== "miss") set.returned++;
      if (grade === "perfect") { row.perfect++; set.perfect++; }
      if (improved) set.improved++;
    }
    if (drill) {
      set.drill = drill.kind || "check";
      if (drill.kind) {
        const step = set.perfect >= 4 ? 1 : set.perfect <= 1 ? -1 : 0;
        const row = state.shots[drill.kind];
        row.level = Math.max(0, Math.min(2, drill.level + step));
        mastery.earn(row, drill, set.perfect);
      }
    }
    state.sets++;
    state.improved += set.improved;
    state.best = Math.max(state.best, set.perfect);
    state.most = Math.max(state.most, set.improved);
    state.recent.push(set);
    if (state.recent.length > 5) state.recent.shift();
    save();
    return set;
  }
  function equip(kind) {
    load();
    state.crest = state.crest === kind ? null : kind;
    save();
  }
  function save() {
    if (!temporary) {
      try { localStorage.setItem(key, JSON.stringify(state)); }
      catch { temporary = true; }
    }
    refresh();
  }

  function chart() {
    const bars = $("gy-log-bars");
    bars.replaceChildren();
    state.recent.forEach((set, i) => {
      const number = state.sets - state.recent.length + i + 1;
      const percent = set.perfect * 20 + "%";
      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("aria-label", "Set " + number + ", " + percent + " Perfect");
      button.style.setProperty("--rate", percent);
      button.textContent = percent;
      const label = document.createElement("span");
      label.textContent = number === state.sets ? "Latest" : "#" + number;
      button.append(label);
      button.onclick = () => {
        for (const bar of bars.querySelectorAll("button")) bar.setAttribute("aria-pressed", String(bar === button));
        const date = new Date(set.at).toLocaleDateString("en", {month:"short", day:"numeric"});
        const label = set.drill === "check" ? "Check" : kinds[set.drill]?.[0];
        $("gy-log-selection").textContent = label ?
          date + " · " + label + " · " + set.perfect + "/5 Perfect" :
          date + " · " + set.returned + " returned · " + set.improved + " improved";
      };
      bars.append(button);
    });
    bars.lastElementChild.click();
    if (state.sets === 1) {
      const hint = document.createElement("p");
      hint.textContent = "Finish another set to compare your Perfect rate.";
      bars.append(hint);
    }
  }
  function breakdown(rows) {
    const list = $("gy-log-shots");
    list.replaceChildren();
    for (const [kind, row] of rows) {
      const item = document.createElement("li"), meter = document.createElement("i");
      meter.style.setProperty("--rate", rate(row) * 100 + "%");
      item.append(kinds[kind][0] + " ", meter, row.perfect + " / " + row.total);
      list.append(item);
    }
    const [kind, weakest] = rows[0];
    const level = pace(weakest);
    $("gy-adaptive-start").textContent = "Train " + plural(kind) + " ›";
    $("gy-adaptive-pace").textContent = picklePaces[level];
    $("gy-adaptive-pace").dataset.level = level;
    $("gy-adaptive-rule").textContent = level === 2 ? "5 balls · Keep the pace with 2 Perfect" :
      "5 balls · Hit 4 Perfect to speed up";
    $("gy-log-tip").textContent = weakest.perfect === weakest.total ? "Every shot was Perfect. Keep it up!" :
      "Focus on " + plural(kind) + ". " + kinds[kind][1];
  }
  function refresh() {
    mastery.refresh(state, temporary);
    const rows = ranked();
    const perfect = rows.reduce((sum, [, row]) => sum + row.perfect, 0);
    const rate = state.sets ? Math.round(100 * perfect / (5 * state.sets)) + "%" : "—";
    $("gy-training-status").textContent = state.sets ?
      state.sets + (state.sets === 1 ? " set" : " sets") + " · " + rate + " Perfect" : "Try a 5-shot check";
    $("gy-log-note").textContent = temporary ? "Storage unavailable. New sets last until reload." :
      "Saved for your account in this browser. Only completed sets count.";
    if (state.sets) $("gy-log-note").textContent += " Improved counts higher grades on shots from a match.";
    $("gy-log-empty").hidden = !!state.sets;
    $("gy-log-data").hidden = !state.sets;
    if (!state.sets || !dialog.open) return;
    $("gy-log-rate").textContent = rate;
    $("gy-log-count").textContent = state.sets;
    $("gy-log-improved").textContent = state.improved;
    $("gy-log-best").textContent = state.best + " Perfect · " + state.most + " improved";
    chart();
    breakdown(rows);
  }
  function open() {
    load();
    dialog.showModal();
    refresh();
    dialog.scrollTop = 0;
  }
  function start(kind) {
    load();
    const day = kind === "daily" ? mastery.today() : null;
    const focus = day != null ? "gauntlet" : kind || ranked()[0]?.[0];
    const level = !focus || focus === "gauntlet" ? 1 : pace(state.shots[focus]);
    close();
    startDrill(pickleAdaptiveDrill(focus, level, day));
  }
  function finish(drill) {
    // Seven-ball runs have their own best and never enter five-shot totals.
    if (drill.kind === "gauntlet") {
      if (drill.results.length !== 7) return;
      load();
      mastery.finishGauntlet(state, drill);
      save();
      return;
    }
    const set = record(drill.results, drill);
    const kind = drill.kind || ranked()[0][0];
    const next = pace(state.shots[kind]);
    const change = !drill.kind ? "Next up" : next > drill.level ? "Pace up!" :
      next < drill.level ? "Slower pace" : set.perfect === 5 ? "Clean sweep!" : "Set complete";
    $("gy-winner").textContent = change;
    $("gy-summary").textContent = set.returned + " returned · " + set.perfect + "/5 Perfect";
    $("gy-again").textContent = "Train " + plural(kind) + " · " + picklePaces[next];
    $("gy-again").onclick = () => start(kind);
    $("gy-reselect").textContent = "History";
    $("gy-reselect").onclick = open;
  }
  function close() {
    mastery.close();
    dialog.close();
  }
  $("gy-adaptive-start").onclick = $("gy-adaptive-check").onclick = () => start();
  $("gy-training-open").onclick = $("gy-set-history").onclick = $("gy-coach-log").onclick = open;
  $("gy-log-close").onclick = close;
  // Escape closes this dialog without also backing out of the completed set.
  dialog.onkeydown = e => { if (e.key === "Escape") e.stopPropagation(); };
  window.addEventListener("storage", e => {
    if (!e.key || e.key === key) { load(); refresh(); }
  });
  load();
  refresh();
  return {record, close, finish};
}

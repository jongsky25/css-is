"use strict";

// Store totals and five short recaps per account. Court frames, player names
// and original match results stay out of the training record.
function pickleTrainingHistory(account) {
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
  let state, temporary = false;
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
          !count(row.perfect, row.total)) return false;
      attempts += row.total;
    }
    return attempts === data.sets * 5 && data.recent.every(set =>
      count(set?.returned, 5) && count(set.perfect, Math.min(set.returned, data.best)) &&
      count(set.improved, Math.min(set.returned, data.most)) && count(set.at, 8640000000000000));
  }
  function load() {
    if (temporary) return;
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      state = valid(saved) ? saved : empty();
    } catch (error) {
      temporary = !(error instanceof SyntaxError);
      state ??= empty();
    }
  }
  function record(results) {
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
    state.sets++;
    state.improved += set.improved;
    state.best = Math.max(state.best, set.perfect);
    state.most = Math.max(state.most, set.improved);
    state.recent.push(set);
    if (state.recent.length > 5) state.recent.shift();
    if (!temporary) {
      try { localStorage.setItem(key, JSON.stringify(state)); }
      catch { temporary = true; }
    }
    refresh();
    return set;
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
        $("gy-log-selection").textContent = date + " · " + set.returned + " returned · " + set.improved + " improved";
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
    const rate = row => row.perfect / row.total;
    rows.sort(([, a], [, b]) => rate(a) - rate(b) || b.total - a.total);
    for (const [kind, row] of rows) {
      const item = document.createElement("li"), meter = document.createElement("i");
      meter.style.setProperty("--rate", rate(row) * 100 + "%");
      item.append(kinds[kind][0] + " ", meter, row.perfect + " / " + row.total);
      list.append(item);
    }
    const [kind, weakest] = rows[0];
    $("gy-log-tip").textContent = weakest.perfect === weakest.total ? "Every shot was Perfect. Keep it up!" :
      "Focus on " + (kind === "smash" ? "smashes" : kinds[kind][0].toLowerCase() + "s") + ". " + kinds[kind][1];
  }
  function refresh() {
    const rows = Object.entries(state.shots);
    const perfect = rows.reduce((sum, [, row]) => sum + row.perfect, 0);
    const rate = state.sets ? Math.round(100 * perfect / (5 * state.sets)) + "%" : "—";
    $("gy-training-status").textContent = state.sets ?
      state.sets + (state.sets === 1 ? " set" : " sets") + " · " + rate + " Perfect" : "Start a 5-shot session in Coach";
    $("gy-log-note").textContent = temporary ? "Storage unavailable. New sets last until reload." :
      "Saved for your account in this browser. Only completed sets count.";
    if (state.sets) $("gy-log-note").textContent += " Improved means a higher grade than in the match.";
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
  const close = () => dialog.close();
  $("gy-training-open").onclick = $("gy-set-history").onclick = $("gy-coach-log").onclick = open;
  $("gy-log-close").onclick = close;
  // Escape closes this dialog without also backing out of the completed set.
  dialog.onkeydown = e => { if (e.key === "Escape") e.stopPropagation(); };
  window.addEventListener("storage", e => {
    if (!e.key || e.key === key) { load(); refresh(); }
  });
  load();
  refresh();
  return {record, close};
}

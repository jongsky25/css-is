"use strict";

// Each difficulty has its own draw. Only completed rounds go into the save.
function pickleCup(account, start) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-cup"), play = $("gy-cup-play");
  const divisions = [...dialog.querySelectorAll("[data-division]")];
  const names = {beginner:"Bronze", intermediate:"Silver", advanced:"Gold", champion:"Diamond"};
  const styles = new Map([...$("gy-style").querySelectorAll("[data-tour]")].map(o => [o.value, o]));
  const rows = [...$("gy-cup-rounds").children];
  const rounds = rows.map(row => row.querySelector("small").textContent);
  const key = "office.gym.cup.v1." + account;
  const win = Number($("gym").dataset.win);
  let data = {}, temporary = false, division;
  const lost = run => run.scores.some(([, other]) => other === win);
  const ended = run => lost(run) || run.scores.length === rounds.length;

  function valid(run) {
    if (!run || typeof run.id !== "string" || !Number.isSafeInteger(run.titles) || run.titles < 0 ||
        !Array.isArray(run.draw) || run.draw.length !== rounds.length || new Set(run.draw).size !== rounds.length ||
        !run.draw.every(style => styles.has(style)) || !Array.isArray(run.scores) || run.scores.length > rounds.length) return false;
    return run.scores.every((score, i) => Array.isArray(score) && score.length === 2 &&
      score.every(n => Number.isInteger(n) && n >= 0) && Math.max(...score) === win && score[0] !== score[1] &&
      (i === run.scores.length - 1 || score[0] === win));
  }

  function load() {
    if (temporary) return;
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      data = {};
      if (typeof saved?.last === "string" && Object.hasOwn(names, saved.last)) data.last = saved.last;
      for (const level of Object.keys(names)) {
        if (valid(saved?.[level])) data[level] = saved[level];
      }
    } catch (error) {
      if (error instanceof SyntaxError) data = {};
      else temporary = true;
    }
  }
  function save() {
    if (temporary) return;
    try { localStorage.setItem(key, JSON.stringify(data)); }
    catch { temporary = true; }
  }

  function draw(previous) {
    const pool = [...styles.keys()];
    const opponents = rounds.map((_, i) => {
      const choices = i ? pool : pool.filter(style => style !== previous?.draw[0]);
      const style = choices[Math.floor(Math.random() * choices.length)];
      pool.splice(pool.indexOf(style), 1);
      return style;
    });
    return {id:crypto.getRandomValues(new Uint32Array(2)).join("-"), draw:opponents,
      scores:[], titles:previous?.titles ?? 0};
  }

  function display() {
    const run = data[division], next = run.scores.length, remaining = rounds.length - next;
    dialog.dataset.level = division;
    for (const btn of divisions) {
      const level = btn.dataset.division;
      btn.setAttribute("aria-pressed", String(level === division));
      btn.classList.toggle("gy-titled", !!data[level]?.titles);
    }
    $("gy-cup-name").textContent = names[division] + " Cup";
    $("gy-cup-record").textContent = run.titles + (run.titles === 1 ? " title" : " titles") + " · " +
      Object.keys(names).filter(level => data[level]?.titles).length + "/4 trophies";
    $("gy-cup-state").textContent = lost(run) ? "Out in the " + rounds[next - 1].toLowerCase() :
      ended(run) ? "Cup champion!" : remaining + (remaining === 1 ? " win" : " wins") + " to go";
    rows.forEach((row, i) => {
      const option = styles.get(run.draw[i]), score = run.scores[i];
      row.dataset.state = score ? (score[0] === win ? "won" : "lost") :
        i === next && !ended(run) ? "next" : "waiting";
      row.querySelector("strong").textContent = option.textContent;
      row.querySelector("path").setAttribute("d", option.dataset.icon);
      row.querySelector("b").textContent = score ? score.join("–") : row.dataset.state === "next" ? "Up next" : "—";
    });
    $("gy-cup-tip").textContent = ended(run) ? "A new draw gives you a different opening opponent." :
      styles.get(run.draw[next]).dataset.tip + ".";
    play.textContent = ended(run) ? "New draw" : "Play " + rounds[next].toLowerCase();
    $("gy-cup-save").textContent = temporary ? "Storage blocked. Reloading resets the cup." :
      "Rounds and trophies saved in this browser.";
  }

  function select(level) {
    load();
    division = level || data.last || "beginner";
    data[division] ??= draw();
    data.last = division;
    save();
    display();
  }
  function open(level) {
    select(level);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  $("gy-cup-open").onclick = () => open();
  $("gy-cup-close").onclick = () => dialog.close();
  for (const btn of divisions) btn.onclick = () => select(btn.dataset.division);
  play.onclick = () => {
    const shown = data[division];
    load();
    const run = data[division];
    if (shown.id !== run?.id || shown.scores.length !== run.scores.length) {
      select(division);
      return;
    }
    if (ended(run)) {
      data[division] = draw(run);
      save();
      display();
      return;
    }
    dialog.close();
    const index = run.scores.length;
    start(false, {level:division, id:run.id, index, stage:rounds[index], style:run.draw[index]});
  };

  function finish(round, me, other) {
    load();
    const run = data[round.level];
    // A result from another tab may have settled this round already.
    if (run?.id !== round.id || ended(run) || run.scores.length !== round.index) return "Cup already updated";
    run.scores.push([me, other]);
    if (ended(run) && !lost(run)) {
      run.titles++;
      round.champion = true;
    }
    save();
    if (lost(run)) return "Out in the " + round.stage.toLowerCase();
    return ended(run) ? names[round.level] + " Cup champion!" : round.stage + " won!";
  }
  function titles() {
    load();
    return Object.keys(names).map(level => ({level, name:names[level], count:data[level]?.titles ?? 0}));
  }
  return {open, finish, titles};
}

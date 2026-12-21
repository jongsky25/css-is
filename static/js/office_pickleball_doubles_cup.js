"use strict";

// One knockout run for this account. Only finished matches advance the draw.
function pickleDoublesCup(account) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.doubles.cup.v1." + account;
  const win = Number($("gym").dataset.win);
  const rounds = [...$("gy-duo-bracket").children].map(row => {
    const [top, wing] = [...row.querySelectorAll("[data-boss]")].map(el => el.dataset.boss);
    return {row, lineup:{top, wing}, stage:row.querySelector("small span").textContent,
      name:row.dataset.team, difficulty:Number(row.dataset.difficulty)};
  });
  const lost = run => run.scores.some(([, other]) => other === win);
  const done = run => lost(run) || run.scores.length === rounds.length;
  let run, shown, temporary = false;

  function valid(data) {
    return Number.isSafeInteger(data?.id) && data.id >= 0 &&
      Number.isSafeInteger(data.titles) && data.titles >= 0 &&
      Number.isInteger(data.charge) && data.charge >= 0 && data.charge < 3 &&
      Array.isArray(data.scores) && data.scores.length <= rounds.length &&
      data.scores.every((pair, i) => Array.isArray(pair) && pair.length === 2 &&
        pair.every(n => Number.isInteger(n) && n >= 0) && Math.max(...pair) === win &&
        pair[0] !== pair[1] && (i === data.scores.length - 1 || pair[0] === win));
  }
  function load() {
    if (temporary) return;
    try {
      const data = JSON.parse(localStorage.getItem(key));
      run = valid(data) ? data : null;
    } catch (error) {
      if (error instanceof SyntaxError) run = null;
      else temporary = true;
    }
  }
  function save() {
    if (temporary) return;
    try { localStorage.setItem(key, JSON.stringify(run)); }
    catch { temporary = true; }
  }
  function reset() {
    run = {id:crypto.getRandomValues(new Uint32Array(1))[0], titles:run?.titles ?? 0, charge:0, scores:[]};
    save();
  }
  function display() {
    load();
    if (!run) reset();
    const index = run.scores.length;
    shown = {id:run.id, index};
    const over = done(run);
    $("gy-duo-state").textContent = lost(run) ? "Knocked out" : over ? "Cup champions!" :
      index ? rounds[index].stage + " next" : "Win three in a row";
    $("gy-duo-titles").textContent = run.titles + (run.titles === 1 ? " title" : " titles");
    $("gy-duo-charge").textContent = "Chemistry " + run.charge + "/3";
    $("gy-duo-track").value = run.charge;
    $("gy-duo-save").textContent = temporary ? "Storage blocked · Resets on reload" : "Rounds saved in this browser";
    for (const [i, {row}] of rounds.entries()) {
      const pair = run.scores[i];
      const state = pair ? pair[0] === win ? "Won" : "Lost" : i === index && !over ? "Next" : "";
      row.dataset.state = state;
      row.querySelector("b").textContent = pair ? pair.join("–") : state || "—";
    }
    $("gy-doubles-play").textContent = over ? "New cup" : "Play " + rounds[index].stage.toLowerCase();
  }
  function current(round) {
    return run && round.id === run.id && round.index === run.scores.length;
  }
  function next() {
    load();
    if (!current(shown)) { display(); return; }
    if (done(run)) { reset(); display(); return; }
    const {lineup, name, stage, difficulty} = rounds[shown.index];
    return {...shown, lineup, name, stage, difficulty, charge:run.charge};
  }
  function finish(game) {
    load();
    const round = game.pairCup;
    if (!current(round) || done(run)) return "Cup already updated";
    const result = {...run, scores:[...run.scores, [game.me, game.pet]], charge:game.team.charge};
    if (!valid(result)) return "Invalid cup result";
    run = result;
    if (done(run) && !lost(run)) {
      run.titles++;
      round.champion = true;
    }
    save();
    return lost(run) ? "Knocked out!" : done(run) ? "Cup champions!" : round.stage + " won!";
  }
  function titles() {
    load();
    return run?.titles ?? 0;
  }
  return {display, next, finish, titles};
}

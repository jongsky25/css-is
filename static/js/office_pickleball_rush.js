"use strict";

// Target Rush scores the chosen lane at contact. Each target stays put until
// the return arrives, including a shot still in flight when the clock runs out.
function pickleRush(account, sound, timeUp) {
  const $ = id => document.getElementById(id);
  const panel = $("gy-court-panel"), bar = $("gy-rush-bar"), clock = $("gy-rush-time");
  const target = $("gy-target"), boost = $("gy-rush-boost");
  const key = "office.gym.rush.v1." + account;
  let temporary = 0, timer, deadline, remaining;
  let attempts, hits, streak, best, score, lane, gold, points;

  function record() {
    try {
      const n = Number(localStorage.getItem(key));
      if (Number.isSafeInteger(n) && n > 0) return Math.max(n, temporary);
    } catch { /* Keep playing in this tab. */ }
    return temporary;
  }
  function refresh() {
    $("gy-rush-record").textContent = "Best " + record() + (temporary ? " · tab only" : "");
  }
  refresh();
  window.addEventListener("storage", e => { if (!e.key || e.key === key) refresh(); });

  function reset() {
    clearTimeout(timer);
    bar.hidden = boost.hidden = true;
    delete panel.dataset.rush;
    delete target.dataset.value;
    delete target.dataset.side;
  }
  function inTime() { return performance.now() < deadline; }
  function tick() {
    const left = Math.max(0, deadline - performance.now());
    const seconds = Math.ceil(left / 1000);
    clock.textContent = seconds === 60 ? "1:00" : "0:" + String(seconds).padStart(2, "0");
    clock.classList.toggle("gy-urgent", seconds <= 10);
    if (!seconds) { timeUp(); return; }
    if (seconds <= 3) sound.countdown(seconds, false);
    // Schedule the next displayed second from the deadline to avoid timer drift.
    timer = setTimeout(tick, Math.ceil(left - (seconds - 1) * 1000));
  }
  function pause() {
    remaining = Math.max(0, deadline - performance.now());
    clearTimeout(timer);
  }
  function resume() {
    deadline = performance.now() + remaining;
    tick();
  }
  function begin() {
    attempts = hits = streak = best = score = 0;
    lane = 0;
    bar.hidden = boost.hidden = false;
    $("gy-rush-score").textContent = "0 pts";
    remaining = 60000;
    resume();
  }
  function feed() {
    // Pick one of the other two lanes. A center target uses the Hit button.
    lane = (lane + 2 + Math.floor(Math.random() * 2)) % 3 - 1;
    gold = (attempts + 1) % 5 === 0;
    panel.dataset.rush = gold ? "gold" : "normal";
    target.hidden = false;
    target.style.left = (50 + lane * 24) + "%";
    $("gy-rush-aim").textContent = (gold ? "★ " : "") + ["← Left", "Hit", "Right →"][lane + 1];
    const multiplier = Math.min(5, streak + 1);
    points = multiplier * (gold ? 200 : 100);
    target.dataset.side = lane === 1 ? "left" : "right";
    target.dataset.value = "+" + points;
    boost.textContent = "×" + multiplier;
    const pace = deadline - performance.now() > 20000 ? .91 : .76;
    return {lane:Math.floor(Math.random() * 3) - 1, pace, extra:45};
  }
  function judge(input) {
    attempts++;
    const ok = input?.lane === lane;
    streak = ok ? streak + 1 : 0;
    best = Math.max(best, streak);
    if (ok) {
      hits++;
      score += points;
      $("gy-rush-score").textContent = score + " pts";
    }
    return {ok, message:ok ? (gold ? "Gold! +" : "+") + points : input ? "Off target" : "Miss"};
  }
  function finish() {
    reset();
    target.hidden = true;
    const improved = score > record();
    if (improved) {
      try {
        localStorage.setItem(key, String(score));
        temporary = 0;
      } catch { temporary = score; }
      refresh();
    }
    $("gy-winner").textContent = score + " pts";
    $("gy-summary").textContent = "Target Rush · " + hits + "/" + attempts +
      " on target · Best streak " + best;
    const note = document.createElement("strong");
    note.className = "gy-rush-best";
    note.textContent = (improved ? "New best!" : "Best " + record() + " pts") +
      (temporary ? " · This tab only" : "");
    $("gy-summary").append(note);
    sound.point(hits > 0, true);
    return {attempts, improved};
  }
  return {begin, feed, judge, inTime, pause, resume, finish, reset};
}

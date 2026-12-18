"use strict";

// Target Rush scores the chosen lane at contact. Each target stays put until
// the return arrives, including a shot still in flight when the clock runs out.
function pickleRush(account, sound, timeUp) {
  const $ = id => document.getElementById(id);
  const panel = $("gy-court-panel"), bar = $("gy-rush-bar"), clock = $("gy-rush-time");
  const target = $("gy-target"), boost = $("gy-rush-boost");
  const save = pickleArcadeRecord("office.gym.rush.v1." + account, $("gy-rush-record"));
  let timer, deadline, remaining;
  let attempts, hits, streak, best, score, lane, gold, points;

  function reset() {
    clearTimeout(timer);
    bar.hidden = boost.hidden = true;
    $("gy-rush-earned").hidden = true;
    delete panel.dataset.rush;
    delete target.dataset.near;
    delete target.dataset.value;
    delete target.dataset.side;
    delete target.dataset.lane;
  }
  function inTime() { return performance.now() < deadline; }
  function renderTime(left) {
    const seconds = Math.ceil(left / 1000);
    clock.textContent = seconds === 60 ? "1:00" : "0:" + String(seconds).padStart(2, "0");
    clock.classList.toggle("gy-urgent", seconds <= 10);
    return seconds;
  }
  function tick() {
    const left = Math.max(0, deadline - performance.now());
    const seconds = renderTime(left);
    if (!seconds) { timeUp(); return; }
    if (seconds <= 3) sound.countdown(seconds, false);
    // Schedule the next displayed second from the deadline to avoid timer drift.
    timer = setTimeout(tick, Math.ceil(left - (seconds - 1) * 1000));
  }
  function pause() {
    clearTimeout(timer);
    if (!panel.hasAttribute("data-coop")) remaining = Math.max(0, deadline - performance.now());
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
  function draw(aim, golden, multiplier, value, partner) {
    panel.dataset.rush = golden ? "gold" : "normal";
    target.hidden = false;
    target.style.left = (50 + aim * 24) + "%";
    $("gy-rush-aim").textContent = partner || (golden ? "★ " : "") + ["← Left", "Hit", "Right →"][aim + 1];
    target.dataset.lane = aim;
    target.dataset.side = aim === 1 ? "left" : "right";
    target.dataset.value = "+" + value;
    boost.textContent = "×" + multiplier;
  }
  // The room owns the deadline and score. Never run the solo finish or save path here.
  function shared(m, received, bottom, partner) {
    const r = m.rush, near = m.turn !== bottom;
    clearTimeout(timer);
    bar.hidden = boost.hidden = false;
    $("gy-rally-label").hidden = true;
    $("gy-rush-score").textContent = r.score + " pts";
    const earned = $("gy-rush-earned");
    earned.hidden = !r.attempts;
    earned.textContent = r.earned ? "+" + r.earned : m.rally ? "Off target" : "Miss";
    target.toggleAttribute("data-near", near);
    draw(near ? -r.lane : r.lane, r.gold, r.multiplier, r.value, partner);
    const start = received + r.wait;
    function syncTime() {
      const elapsed = m.away.length ? 0 : Math.max(0, performance.now() - start);
      const left = Math.max(0, r.remaining - elapsed);
      const seconds = renderTime(left);
      if (!seconds || m.away.length) return;
      timer = setTimeout(syncTime, Math.ceil(Math.max(0, start - performance.now()) + left - (seconds - 1)*1000));
    }
    syncTime();
  }
  function feed() {
    // Pick one of the other two lanes. A center target uses the Hit button.
    lane = (lane + 2 + Math.floor(Math.random() * 2)) % 3 - 1;
    gold = (attempts + 1) % 5 === 0;
    const multiplier = Math.min(5, streak + 1);
    points = multiplier * (gold ? 200 : 100);
    draw(lane, gold, multiplier, points);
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
    const {improved, best:high, temporary} = save(score);
    $("gy-winner").textContent = score + " pts";
    $("gy-summary").textContent = "Target Rush · " + hits + "/" + attempts +
      " on target · Best streak " + best;
    const note = document.createElement("strong");
    note.className = "gy-rush-best";
    note.textContent = (improved ? "New best!" : "Best " + high + " pts") +
      (temporary ? " · This tab only" : "");
    $("gy-summary").append(note);
    sound.point(hits > 0, true);
    return {attempts, improved};
  }
  const status = () => clock.textContent + " · " + $("gy-rush-score").textContent;
  return {begin, shared, feed, judge, inTime, pause, resume, finish, reset, status};
}

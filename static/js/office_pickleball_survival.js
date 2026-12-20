"use strict";

// One continuous rally per life. Losing a heart restarts the rally glow,
// but the companion keeps the pace earned across the whole run.
function pickleSurvival(account, sound) {
  const $ = id => document.getElementById(id);
  const bar = $("gy-survival-bar"), hearts = $("gy-survival-hearts"), meter = $("gy-survival-charge");
  const save = pickleArcadeRecord("office.gym.survival.v1." + account, $("gy-survival-record"));
  const capacity = hearts.children.length, goal = meter.querySelectorAll("i").length;
  let lives, returns, misses, earned;

  // Cap incoming speed at 2.5 times the opening pace, even on very long runs.
  const duration = () => Math.round(660 + 990 * .93 ** returns);
  const score = () => returns + (returns === 1 ? " return" : " returns");
  const lifeCount = () => lives === 1 ? "Last life" : lives + " lives";
  function draw(combo) {
    hearts.setAttribute("aria-label", lifeCount());
    [...hearts.children].forEach((heart, i) => heart.classList.toggle("gy-full", i < lives));
    bar.classList.toggle("gy-last-life", lives === 1);
    $("gy-survival-score").textContent = score();
    $("gy-survival-pace").textContent = (1650 / duration()).toFixed(2) + "×";
    const charge = lives === capacity ? goal : combo % goal;
    meter.querySelectorAll("i").forEach((pip, i) => pip.classList.toggle("gy-full", i < charge));
    meter.setAttribute("aria-label", lives === capacity ? "Full lives" : charge + " of " + goal + " Perfect hits");
  }
  function reset() {
    bar.hidden = meter.hidden = true;
  }
  function begin() {
    lives = 3;
    returns = misses = earned = 0;
    bar.hidden = meter.hidden = false;
    draw(0);
  }
  function hit(combo) {
    returns++;
    const bonus = lives < capacity && combo > 0 && combo % goal === 0;
    if (bonus) {
      lives++;
      earned++;
      sound.feedback(true);
    }
    draw(combo);
    return bonus;
  }
  function miss() {
    lives--;
    misses++;
    draw(0);
    sound.point(false);
    return lives ? lifeCount() : "";
  }
  function feed(outgoing) {
    const lane = Math.floor(Math.random() * 3) - 1;
    const reply = outgoing ? pickleReturn(outgoing, "auto", "good", false) : {};
    return {...reply, origin:outgoing?.lane ?? 0, lane, flightMs:duration()};
  }
  function finish() {
    reset();
    const {improved, best, temporary} = save(returns);
    $("gy-winner").textContent = score();
    $("gy-summary").textContent = "Survival · " + misses + " lives used · " + earned + " earned";
    const note = document.createElement("strong");
    note.className = "gy-survival-best";
    note.textContent = (improved ? "New best!" : "Best " + best) + (temporary ? " · This tab only" : "");
    $("gy-summary").append(note);
    if (improved) sound.point(true, true);
    return {attempts:returns + misses, improved};
  }
  return {begin, hit, miss, feed, finish, reset, status:() => score() + " · " + lifeCount()};
}

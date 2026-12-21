"use strict";

// Each group of four returns tightens the timing requirement. A failed
// target still keeps the rally alive if the player made paddle contact.
function pickleFrenzy(account, sound) {
  const $ = id => document.getElementById(id);
  const panel = $("gy-court-panel"), target = $("gy-target");
  const bar = $("gy-frenzy-bar"), call = $("gy-frenzy-call"), wave = $("gy-frenzy-wave");
  const save = pickleArcadeRecord("office.gym.frenzy.v1." + account, $("gy-frenzy-record"));
  const rules = ["Any hit", "Great or better", "Perfect only"];
  const lanes = ["Left", "Hit", "Right"];
  const flights = [[1650, 1050, 1550, 1000], [1500, 950, 1400, 900], [1400, 850, 1300, 800]];
  const total = flights.length * 4;
  let attempts, hits, doubles, score, lane, round, bonus, points;

  $("gy-frenzy-open").onclick = () => $("gy-frenzy").showModal();
  function reset() {
    $("gy-frenzy").close();
    bar.hidden = call.hidden = wave.hidden = true;
    delete panel.dataset.frenzy;
    delete call.dataset.result;
    delete target.dataset.points;
    delete target.dataset.lane;
  }
  function begin() {
    attempts = hits = doubles = score = 0;
    lane = 0;
    bar.hidden = call.hidden = wave.hidden = false;
    $("gy-frenzy-score").textContent = "0 pts";
  }
  function feed(outgoing) {
    round = Math.floor(attempts / 4);
    const index = attempts % 4;
    bonus = index === 3;
    points = (round + 1) * (bonus ? 200 : 100);
    lane = (lane + 2 + Math.floor(Math.random() * 2)) % 3 - 1;
    panel.dataset.frenzy = round + 1;
    target.hidden = false;
    target.style.left = (50 + lane * 24) + "%";
    target.dataset.points = "+" + points;
    target.dataset.lane = lane;
    $("gy-frenzy-count").textContent = (attempts + 1) + " / " + total;
    $("gy-frenzy-aim").textContent = ["← Left", "Hit", "Right →"][lane + 1];
    wave.textContent = "Wave " + (round + 1);
    delete call.dataset.result;
    $("gy-frenzy-rule").textContent = rules[round];
    $("gy-frenzy-speed").textContent = bonus ? "Fast · 2×" : "Fast";
    $("gy-frenzy-speed").hidden = index % 2 === 0;
    const reply = outgoing ? pickleReturn(outgoing, "auto", "good", false) : {};
    return {...reply, origin:outgoing?.lane ?? 0, lane:Math.floor(Math.random() * 3) - 1,
      flightMs:flights[round][index]};
  }
  function judge(input) {
    attempts++;
    const timing = round === 0 || input?.perfect || (round === 1 && input?.play.quality === "great");
    const ok = input?.lane === lane && timing;
    if (ok) {
      hits++;
      if (bonus) doubles++;
      score += points;
      $("gy-frenzy-score").textContent = score + " pts";
    }
    call.dataset.result = ok ? "hit" : "miss";
    $("gy-frenzy-speed").hidden = true;
    let message = (bonus ? "Double! +" : "+") + points;
    if (!input) message = "Miss";
    else if (input.lane !== lane) message = "Aim " + lanes[lane + 1];
    else if (!timing) message = round === 1 ? "Need Great or better" : "Need Perfect";
    $("gy-frenzy-rule").textContent = message;
    if (input) sound.feedback(ok);
    else sound.point(false);
    return {complete:attempts === total};
  }
  function finish() {
    reset();
    target.hidden = true;
    const {best, improved, temporary} = save(score);
    $("gy-winner").textContent = score + " pts";
    $("gy-summary").textContent = "Rally Frenzy · " + hits + "/" + total + " scored · " + doubles + "/3 bonus shots";
    const note = document.createElement("strong");
    note.className = "gy-frenzy-best";
    note.textContent = (improved ? "New best!" : "Best " + best + " pts") + (temporary ? " · This tab only" : "");
    $("gy-summary").append(note);
    sound.point(hits > 0, true);
    return {attempts, improved};
  }
  return {begin, feed, judge, finish, reset, status:() => wave.textContent + " · " + score + " pts"};
}

"use strict";

// Practice one recorded ball on the local court. Only this attempt consumes
// the return, so a replay cannot start a rally or submit a hit to the room.
function pickleShotPractice(court, say, restore) {
  const $ = id => document.getElementById(id);
  const start = $("gy-practice-shot"), backButton = $("gy-shot-back");
  const shots = $("gy-shots"), feedback = $("gy-shot-feedback"), retry = $("gy-shot-again");
  const bar = $("gy-playback"), controls = $("gy-replay-controls");
  let pair, tries, perfect, timer;

  function offer(selection) {
    pair = selection;
    start.hidden = !pair;
    $("gy-replay-progress").hidden = !!pair;
  }
  function describe(ball) {
    if (!ball) return "Miss";
    const grade = ball.quality;
    const aim = ["Left", "Center", "Right"][ball.lane + 1];
    return grade ? grade[0].toUpperCase() + grade.slice(1) + " · " + aim : aim;
  }
  function attempt() {
    const ball = pair.incoming;
    tries++;
    $("gy-shot-try").textContent = "Practice · Try " + tries;
    $("gy-shot-original").textContent = describe(pair.reply);
    feedback.hidden = true;
    shots.hidden = false;
    court.reset(ball.receiver_net, !!ball.kitchen);
    $("gy-frame").focus({preventScroll:true});
    say("Get ready", 900, true);
    timer = setTimeout(() => {
      court.launch({...ball, mine:true, elapsed:0, alreadyHit:false, practice:score});
    }, 900);
  }
  function score(input) {
    const ball = pair.incoming;
    say("");
    shots.hidden = true;
    feedback.hidden = false;
    let timing = "Aim as the ball reaches the ring";
    if (input) {
      if (input.perfect) perfect++;
      const ms = Math.round(Math.abs(input.delta));
      timing = ms ? ms + " ms " + (input.delta < 0 ? "early" : "late") : "Right on time";
      // Show where the new return goes. No opponent or scoring callback follows it.
      court.launch({...input.play, from:"bottom", origin:ball.lane, lane:input.lane,
        rally:ball.rally + 1, hitter:ball.receiver, receiver:ball.hitter,
        mine:false, alreadyHit:true, flightMs:720, practice:score});
    }
    feedback.dataset.grade = input?.play.quality || "miss";
    $("gy-shot-new").textContent = describe(input && {...input.play, lane:input.lane});
    $("gy-shot-offset").textContent = timing;
    $("gy-shot-perfect").textContent = perfect + " / " + tries + " Perfect";
    retry.focus({preventScroll:true});
  }
  start.onclick = () => {
    if (!pair) return;
    controls.hidden = start.hidden = true;
    controls.removeAttribute("data-paused");
    bar.classList.add("gy-practicing");
    backButton.hidden = false;
    tries = perfect = 0;
    attempt();
  };
  const active = () => !backButton.hidden;
  function close() {
    if (active()) {
      clearTimeout(timer);
      court.stop();
      say("");
      shots.hidden = feedback.hidden = backButton.hidden = true;
      bar.classList.remove("gy-practicing");
    }
    offer(null);
  }
  function back() {
    close();
    restore();
  }
  backButton.onclick = back;
  // A late aim press can reveal Try again directly under the same finger.
  // Require a fresh press, while keeping keyboard and assistive clicks.
  retry.onpointerdown = e => {
    if (e.isPrimary && e.button === 0) attempt();
  };
  retry.onclick = e => { if (e.detail === 0) attempt(); };
  return {offer, active, back, close};
}

"use strict";

// Keep the final point in this results screen only. Never write a practice
// attempt to the original match, coach, records or highlight history.
function pickleRetry() {
  const $ = id => document.getElementById(id);
  const play = $("gy-retry-play"), bar = $("gy-retry-bar"), sheet = $("gy-retry-result");
  const mark = $("gy-retry-mark");
  let restart, startEnergy, original, tries, missed;

  function reset() {
    play.hidden = bar.hidden = sheet.hidden = true;
    $("gy-end-solo").textContent = "Gym map";
    restart = missed = null;
  }
  function offer(game) {
    restart = game.restartPoint;
    startEnergy = game.startEnergy;
    original = game.rally / 2; // The last ball came from the companion.
    tries = 0;
    play.hidden = false;
  }
  function status() {
    return "Try " + tries + " · " + mark.textContent;
  }
  function begin() {
    tries++;
    missed = null;
    $("gy-result").hidden = sheet.hidden = true;
    $("gy-solo").textContent = "‹ Results";
    $("gy-end-solo").textContent = "Match results";
    $("gy-solo").hidden = $("gy-tactics").hidden = $("gy-shots").hidden = $("gy-hold").hidden = false;
    $("gy-retry-try").textContent = "Try " + tries;
    mark.textContent = original ? "Missed return " + (original + 1) : "Missed serve";
    bar.dataset.stage = "start";
    bar.hidden = false;
    return {retry:true, startEnergy, title:"Rally Retry", opponent:restart(), rally:0, returns:0, perfect:0};
  }
  function track(ball, returns) {
    if (ball.mine) missed = ball;
    if (returns === original && ball.mine) {
      bar.dataset.stage = "match";
      mark.textContent = original ? "Missed here" : "Missed serve";
    } else if (returns === original + 1 && !ball.mine) {
      bar.dataset.stage = "past";
      mark.textContent = "Past the miss!";
    }
  }
  function back() {
    sheet.hidden = true;
    $("gy-rally").textContent = original * 2;
    $("gy-result").hidden = false;
    play.focus({preventScroll:true});
  }
  function advice() {
    if (missed.spin === "back") return "Backspin slows the bounce. Wait for the gold ring.";
    if (missed.spin === "top") return "Topspin kicks forward. Be ready just after the bounce.";
    if (missed.spin === "side") return "Follow the curve and swing at the ring.";
    if (missed.style === "dink" && !missed.receiver_net) return "Choose Net before your previous shot to cover the dink.";
    if (missed.style === "lob" && missed.receiver_net) return "Choose Back before your previous shot to cover the lob.";
    if (missed.style === "smash") return "Try a low dink instead of giving up a high ball.";
    return "Choose your corner early. Tap once as the ring turns gold.";
  }
  function finish(game, won) {
    bar.hidden = $("gy-solo").hidden = $("gy-tactics").hidden = $("gy-shots").hidden = $("gy-hold").hidden = true;
    $("gy-end-solo").textContent = "Gym map";
    if (won === undefined) { back(); return; }
    sheet.dataset.won = String(won);
    $("gy-retry-number").textContent = "Rally Retry · Try " + tries;
    $("gy-retry-title").textContent = won ? "Point won!" :
      game.returns > original ? "Past the miss!" : game.returns === original ? "Same spot" : "Try another shot";
    $("gy-retry-original").textContent = original;
    $("gy-retry-returns").textContent = game.returns;
    $("gy-retry-perfect").textContent = game.perfect;
    $("gy-retry-tip").textContent = won ? "You turned the point around. Your match record stays the same." : advice();
    sheet.hidden = false;
    $(won ? "gy-retry-back" : "gy-retry-again").focus({preventScroll:true});
  }
  return {reset, offer, begin, track, status, finish, back};
}

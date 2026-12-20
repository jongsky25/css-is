"use strict";

// Both paddles stay at the kitchen line. The incoming height determines
// the stroke, leaving the player free to aim and time a single press.
function pickleKitchenShot(ball, quality) {
  const weak = quality === "weak" || quality === "save";
  // A live feed carries the action assigned to this receiver by the room.
  if (typeof ball.kitchen === "string") {
    const action = ball.kitchen;
    const pop = weak || (action === "reach" && quality === "good");
    const attack = action === "smash" || action === "drive";
    const style = pop || action === "block" ? "normal" : attack ? action : "dink";
    return {style, quality, source:ball.target, target:pop ? "pop" : attack ? "volley" : "short",
      net:true, receiver_net:true};
  }
  const overhead = ball.target === "pop";
  const block = ball.target === "volley";
  const style = weak || block ? "normal" : overhead ? "smash" : "dink";
  return {kitchen:true, style, quality, source:ball.target, target:weak ? "pop" : overhead ? "volley" : "short",
    net:true, receiver_net:true, flightMs:weak ? 780 : overhead ? 480 : 640,
    signature:weak ? "Pop-up" : block ? "Block" : ""};
}

function pickleKitchen(account, start) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-kitchen"), guide = $("gy-kitchen-guide");
  const save = pickleArcadeRecord("office.gym.kitchen.v1." + account, $("gy-kitchen-record"));
  let corner, last, points;
  function reset() {
    dialog.close();
    guide.hidden = true;
  }
  function cue(action, lane, charge, fallback = "Either corner") {
    guide.hidden = false;
    guide.dataset.charge = charge;
    guide.dataset.lane = lane;
    $("gy-kitchen-call").textContent = action;
    $("gy-kitchen-aim").textContent = lane === 1 ? "Right →" : lane === -1 ? "← Left" : fallback;
  }
  // Use the same pace for an immediate local animation, the room echo and replays.
  function flight(ball, state, local = false) {
    const {style, target, rally, lane, quality} = ball;
    const angled = local ? lane && lane === state.open : state.angled;
    const extra = quality === "perfect" ? 0 : quality === "great" ? 40 : 80;
    const flightMs = !rally ? 1300 : target === "pop" ? 1050 : style === "smash" ?
      (angled ? 640 : 790) + extra : style === "drive" ? 760 + extra :
      Math.max(800, 1090 - rally * 22) + extra;
    const signature = target === "pop" ? "Pop-up" : style === "normal" ? "Block" : "";
    return {kitchen:state.action, flightMs, signature};
  }
  function live(m, me) {
    const {action, corner, other, open} = m.kitchen;
    if (m.turn !== me) {
      if (action === "reach") cue("Forced reach", 0, 2, "Get ready");
      else if (action === "smash" || action === "drive") cue("Get ready", 0, 0, "Block next");
      else if (other) cue("Dink placed", -other, 1);
      else cue("Get ready", 0, 0, "At the net");
      return;
    }
    if (action === "reach") cue("Reach!", 0, 0, "Great or Perfect");
    else if (action === "smash") cue("Smash!", open, 2);
    else if (action === "drive") cue("Drive!", 0, 2);
    else if (action === "block") cue("Block!", 0, 0, "Any lane");
    else cue(corner ? "Switch" : "Dink", -corner, corner ? 1 : 0);
  }
  function serve() {
    corner = 0;
    last = null;
    cue("Dink", 0, 0);
    return feed("dink", "short", 1300);
  }
  function feed(style, target, flightMs) {
    const lane = last?.origin ? -last.origin : Math.random() < .5 ? -1 : 1;
    return {style, target, flightMs, kitchen:true, lane, origin:last?.lane ?? 0,
      source:last?.target ?? "volley", net:true, receiver_net:true,
      cover:target === "pop" ? last.lane : 0, signature:target === "pop" ? "Pop-up" : last?.style === "smash" ? "Blocked" : ""};
  }
  function chase(ball) {
    // The defender is stranded on the second corner. A smash to the
    // open side wins. A smash back at the paddle can be blocked.
    const winner = ball.style === "smash" && ball.lane === -corner;
    last = ball;
    return {reaction:95, required:winner ? 820 : 385};
  }
  function reply() {
    const {lane, style, target, rally} = last;
    const pace = Math.max(790, 1200 - points * 55 - rally * 24);
    if (target === "pop") {
      corner = 0;
      cue("Block the smash", 0, 0, "Any lane");
      return feed("smash", "volley", 650);
    }
    if (style === "dink" && corner && lane === -corner) {
      corner = lane;
      cue("Smash", -corner, 2);
      return feed("normal", "pop", 1040);
    }
    if (style === "dink" && (!lane || lane === corner)) {
      corner = 0;
      cue("Block the drive", 0, 0, "Any lane");
      return feed("drive", "volley", 760);
    }
    corner = style === "dink" ? lane : 0;
    cue(corner ? "Switch" : "Dink", -corner, corner ? 1 : 0);
    return feed("dink", "short", pace);
  }
  function play() {
    points = 0;
    start({opponent, title:"Kitchen Battles", goal:3, restartArcade:play,
      me:0, pet:0, best:0, rally:0, returns:0, perfect:0});
  }
  function point() {
    points++;
    guide.hidden = true;
  }
  function finish(game, won) {
    const {improved, best, temporary} = save(game.best);
    $("gy-winner").textContent = won ? "Kitchen victory!" : game.opponentName + " wins!";
    $("gy-summary").textContent = "Kitchen Battles · " + game.me + "–" + game.pet +
      " · " + (improved ? "New best rally " : "Best rally ") + best + (temporary ? " · This tab only" : "");
  }
  $("gy-kitchen-open").onclick = () => dialog.showModal();
  $("gy-kitchen-play").onclick = play;
  const opponent = {reset, serve, chase, reply, point, finish, live, flight};
  return opponent;
}

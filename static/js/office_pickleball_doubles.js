"use strict";

// The near player guards one sideline and the middle. Both far defenders
// shade toward the last shot, so moving them first opens the opposite corner.
function picklePair(half, difficulty) {
  const pace = [1.2, 1, .94, .88][difficulty];
  const extra = difficulty === 0 ? 90 : 0;
  const defender = lane => lane < 0 ? "top" : "wing";
  let ball, covered, previous, chain, humanNet, shade;
  const totals = {saves:0, partner:0, best:0, misses:0};
  function serve(point) {
    covered = humanNet = false;
    previous = null;
    chain = shade = 0;
    const lane = point % 2 ? 0 : half;
    const origin = point % 2 ? half : -half;
    ball = {from:"top", hitter:defender(origin), receiver:"bottom", lane, origin, rally:0,
      mine:true, pace, extra, style:"serve", target:"deep", net:false};
    return ball;
  }
  function hit(outgoing, hitter = "bottom") {
    const {lane, target, rally} = outgoing;
    const saved = hitter === "partner" && ball.mine;
    if (saved) {
      covered = true;
      totals.saves++;
      previous = null;
      chain = 0;
    } else {
      chain = previous && previous !== hitter ? chain + 1 : 1;
      previous = hitter;
      if (chain >= 2) totals.best = Math.max(totals.best, chain);
    }
    if (hitter === "partner") totals.partner++;
    else humanNet = outgoing.net;
    const receiver = defender(lane || shade || -half);
    const front = target === "short" || target === "volley";
    const reaction = 360 - difficulty * 50;
    const stretch = lane && shade && lane !== shade ? 350 : 0;
    const travel = front ? 360 : lane ? 160 : 220;
    const required = reaction + travel + stretch + 175 + rally * 28;
    shade = lane || (receiver === "top" ? -1 : 1);
    ball = {...outgoing, from:"bottom", hitter, receiver, alreadyHit:hitter === "bottom",
      chase:{reaction, required}, signature:saved ? "Partner save!" : ""};
    return ball;
  }
  function assist() {
    // A normal poach aims through the seam. A late rescue floats high.
    const shot = pickleReturn(ball, "auto", "good", false);
    if (ball.mine) Object.assign(shot, {style:"normal", quality:"save", target:"high"});
    return hit({...shot, origin:ball.lane, lane:0, rally:ball.rally + 1}, "partner");
  }
  function miss() {
    totals.misses++;
    if (!covered && ball.lane === 0) return assist();
    return null;
  }
  function next(scrambling) {
    if (ball.from === "top") return assist();
    const hitter = ball.receiver;
    const attack = ball.target === "high";
    // Give the player the next shot after every assist, including a save.
    const partner = ball.hitter === "bottom" && !attack && (ball.rally === 1 || Math.random() < .55);
    const lane = partner ? -half : ball.hitter === "partner" && !covered ? 0 : half;
    const quality = scrambling ? "weak" : hitter === "top" ? "perfect" : "good";
    const choice = hitter === "wing" && !attack && !scrambling ? "lob" : "auto";
    const shot = pickleReturn({...ball, net:!partner && humanNet}, choice, quality, false);
    ball = {...shot, from:"top", hitter, receiver:partner ? "partner" : "bottom", mine:!partner,
      origin:ball.lane, lane, rally:ball.rally + 1, pace, extra};
    return ball;
  }
  return {serve, hit, miss, next, totals, get chain() { return chain; }, get covered() { return covered; }};
}

function pickleDoubles(court, start, art) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-doubles"), setup = $("gy-setup"), name = $("gym").dataset.pet;
  const sides = [...$("gy-halves").children], level = $("gy-pair-level");
  const hud = $("gy-pair-hud");
  const calls = {bottom:"Your ball", partner:name + "’s ball", top:"Ember’s ball", wing:"Astra’s ball"};
  let half = -1;
  function choose(side) {
    half = side;
    for (const button of sides) button.setAttribute("aria-pressed", String(Number(button.value) === half));
    $("gy-pair-plan").textContent = "Cover the " + (half < 0 ? "left" : "right") + " and middle. " +
      name + " takes the " + (half < 0 ? "right" : "left") + " and saves one middle miss per point.";
  }
  for (const button of sides) button.onclick = () => choose(Number(button.value));
  for (const label of $("gy-levels").children) {
    level.add(new Option(label.querySelector("strong").textContent, label.querySelector("input").value));
  }
  function open() {
    choose(half);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  $("gy-doubles-open").onclick = () => {
    level.value = setup.querySelector("input[name=level]:checked").value;
    setup.close();
    open();
  };
  $("gy-doubles-close").onclick = () => dialog.close();
  function play() {
    dialog.close();
    start({team:picklePair(half, level.selectedIndex), title:"Doubles · " + level.selectedOptions[0].textContent,
      me:0, pet:0, best:0, rally:0, returns:0, perfect:0});
  }
  $("gy-doubles-play").onclick = play;
  function mount() {
    court.doubles(half);
    court.player("partner", $("gym").dataset.kind, art);
    for (const [id, kind] of [["top","fox"], ["wing","owl"]]) {
      court.player(id, "boss", dialog.querySelector('[data-boss="' + kind + '"] svg').outerHTML);
      $("gy-player-" + id).dataset.boss = kind;
    }
  }
  function reset() {
    dialog.close();
    hud.hidden = true;
    delete $("gy-player-top").dataset.boss;
    court.doubles(0);
  }
  function update(team, ball) {
    hud.hidden = false;
    $("gy-pair-call").textContent = calls[ball.receiver];
    hud.dataset.turn = ball.receiver;
    $("gy-cover").textContent = team.covered ? "Save used" : "1 save";
    $("gy-pair-chain").textContent = "Team ×" + team.chain;
    $("gy-pair-chain").hidden = team.chain < 2;
  }
  function finish(game, won) {
    hud.hidden = true;
    const {saves, partner, best} = game.team.totals;
    $("gy-winner").textContent = won ? "Team win!" : "Crowns win!";
    $("gy-summary").textContent = game.me + "–" + game.pet + " · Best rally " + game.best +
      " · " + partner + " partner " + (partner === 1 ? "hit" : "hits") + " · " + saves +
      (saves === 1 ? " save" : " saves") + (best ? " · Team ×" + best : "");
    $("gy-again").textContent = "Rematch";
    $("gy-again").onclick = play;
    $("gy-reselect").textContent = "Doubles setup";
    $("gy-reselect").onclick = open;
  }
  return {mount, reset, update, finish};
}

"use strict";
/* Local match decisions. History belongs to one match and survives between points. */
function pickleOpponent(level, random = Math.random) {
  // Reaction and running times in milliseconds. Only incoming balls get a pace adjustment.
  const profile = {
    beginner:     {reaction:420, run:630, pace:1.24, extra:90, read:0},
    intermediate: {reaction:230, run:400, pace:1,    extra:0,  read:0},
    advanced:     {reaction:190, run:385, pace:.94,  extra:0,  read:.48},
    champion:     {reaction:130, run:345, pace:.87,  extra:0,  read:.78},
  }[level];
  let previous, last, waiting = 0, feeds = 0;
  const easy = level === "beginner", expert = level === "champion";
  const pace = {pace:profile.pace, extra:profile.extra};
  function serve() {
    waiting = 0;
    return {lane:easy ? 0 : random() < .5 ? -1 : 1, ...pace};
  }
  function chase(ball) {
    // The companion has already committed to its recovery position. A change of
    // direction costs time. A repeated shot can be anticipated on the next turn.
    const lateral = Math.abs(ball.lane - waiting);
    const depth = ball.receiver_net !== (ball.target === "short" || ball.target === "volley");
    // A beginner can take a step in on the predictable first short return.
    const depthRun = easy && ball.rally === 1 ? 1.08 : 1.45;
    const travel = Math.hypot(lateral, depth ? depthRun : 0) * profile.run;
    const reaction = profile.reaction + (1 - random()) * 250;
    const setup = ball.style === "smash" ? 105 : ball.style === "drive" ? 85 : 55;
    const required = reaction + travel + setup + ball.rally * 12;
    previous = last;
    last = ball;
    return {reaction, required};
  }
  function reply(scrambling = false) {
    const open = last.origin > 0 ? -1 : 1;
    const aim = random(), roll = random();
    const attackOpen = expert ? .87 : profile.read ? .73 : .5;
    const lane = easy ? [0,-1,0,1][feeds++ % 4] : !last.origin ? Math.floor(aim * 3)-1 :
      aim < attackOpen ? open : aim < (1 + attackOpen)/2 ? 0 : last.origin;
    let choice = "auto", forward = false;
    if (!easy && last.target !== "high") {
      if (profile.read) {
        // Vary the counter. A short ball tests a deep defender, and a lob
        // makes a net player retreat. Champion also attacks a repeated stance.
        const predictable = previous && previous.net === last.net;
        const attack = expert ? (predictable ? .82 : .68) : .55;
        if (roll < attack) choice = last.net ? "lob" : "dink";
        forward = last.style === "dink" || (choice !== "lob" && aim > (expert ? .32 : .58));
      } else {
        choice = roll < (last.net ? .42 : .18) ? "lob" : roll < .58 ? "dink" : "auto";
        forward = choice === "dink" || (choice === "auto" && roll > .82);
      }
    }
    const repeat = previous && previous.lane === last.lane;
    const cover = repeat ? last.lane * profile.read : 0;
    waiting = last.lane * .45 + cover * .55;
    const drive = !easy && (expert || (profile.read ? aim < .74 : last.lane !== 0));
    // A last-second reach can keep the point alive but sit up for a smash.
    const quality = scrambling ? "weak" : drive ? "perfect" : "good";
    return {...pickleReturn(last, scrambling ? "auto" : choice, quality, forward), origin:last.lane, lane, cover, ...pace};
  }
  return {serve, chase, reply};
}

// Each drill feeds independent balls. The objective applies only to that ball.
function pickleDrill(kind) {
  const total = 8, lanes = [0, -1, 1, 0, 1, -1, -1, 1];
  let attempts = 0, hits = 0, streak = 0, best = 0;
  function feed() {
    const odd = attempts % 2 === 1;
    const goal = {
      timing:"Perfect hit", aim:odd ? "Aim right" : "Aim left",
      touch:odd ? "Dink" : "Lob", smash:"Smash",
    }[kind];
    return {goal, number:attempts + 1, total, hits, target:kind === "aim" ? (odd ? 1 : -1) : 0,
      ball:{lane:lanes[attempts], style:kind === "smash" ? "lob" : "normal",
        target:kind === "smash" ? "high" : "deep", pace:1.09, extra:60}};
  }
  function judge(input) {
    const {goal, target} = feed();
    const ok = !!input && (kind === "timing" ? input.perfect :
      kind === "aim" ? input.lane === target : input.play.style === goal.toLowerCase());
    attempts++;
    if (ok) { hits++; streak++; } else streak = 0;
    best = Math.max(best, streak);
    const hint = !input ? "Tap when the ring lights up" :
      kind === "aim" ? target === 1 ? "Target was right" : "Target was left" :
      kind === "smash" ? "Leave Lob and Dink off" : "Select " + goal + " before aiming";
    const message = kind === "timing" && input ?
      (ok ? "Perfect" : Math.round(Math.abs(input.delta)) + " ms " + (input.delta < 0 ? "early" : "late")) :
      ok ? "On target!" : hint;
    return {ok, hits, total, best, complete:attempts === total, message};
  }
  return {feed, judge};
}

function pickleSoloMenu(start) {
  "use strict";
  const $ = id => document.getElementById(id);
  const setup = $("gy-setup"), form = setup.querySelector("form");
  let level = "intermediate", drill = "timing", training = false;
  const selection = (name, value) => [...form.elements[name]].find(el => el.value === value);
  const title = (name, value) => selection(name, value).parentElement.querySelector("strong").textContent;
  const key = "office.gym.level.v1";
  try {
    const saved = localStorage.getItem(key);
    if (selection("level", saved)) level = saved;
  } catch { /* This tab still remembers the selection. */ }
  function display() {
    $("gy-level").querySelector("span").textContent = title("level", level);
    $("gy-level").setAttribute("aria-label", "Solo level, " + title("level", level));
  }
  function open(practice) {
    training = practice;
    $("gy-mode-title").textContent = training ? "Practice" : "Solo match";
    $("gy-mode-help").textContent = training ? "Eight balls per drill. Follow the prompt above the court." :
      "Choose how your companion plays. First to " + $("gym").dataset.win + " wins.";
    $("gy-begin").textContent = training ? "Start drill" : "Play solo";
    $("gy-levels").hidden = training;
    $("gy-drills").hidden = !training;
    const input = training ? selection("drill", drill) : selection("level", level);
    input.checked = true;
    setup.showModal();
    input.focus({preventScroll:true});
  }
  form.onsubmit = e => {
    e.preventDefault();
    setup.close();
    if (e.submitter?.value === "cancel") return;
    if (training) drill = form.elements.drill.value;
    else {
      level = form.elements.level.value;
      try { localStorage.setItem(key, level); } catch { /* Tab only. */ }
      display();
    }
    start(training);
  };
  $("gy-level").onclick = () => open(false);
  $("gy-practice").onclick = () => open(true);
  display();
  return {
    open,
    match:() => ({title:title("level", level), opponent:pickleOpponent(level)}),
    practice:() => ({title:title("drill", drill), drill:pickleDrill(drill)}),
  };
}

// Keep only court inputs in this tab. Playback runs the same trajectories without
// entering the scoring, opponent, input deadline or network paths.
function pickleHighlights(court, sound) {
  const $ = id => document.getElementById(id);
  const bar = $("gy-playback"), result = $("gy-result"), skip = $("gy-skip");
  const progress = $("gy-replay-progress");
  const bestButton = $("gy-replay-best"), lastButton = $("gy-replay-last");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let current = [], best = [], last = [], hold, returnFocus, celebrate;

  function record(ball) {
    // A reconnect can reissue the same flight. A gap starts a new visible clip.
    const prior = current.at(-1);
    if (prior && ball.rally === prior.rally) current.pop();
    else if (prior && ball.rally !== prior.rally + 1) current = [];
    const receiver = $("gy-player-" + (ball.from === "top" ? "bottom" : "top"));
    current.push({...ball, previous:parseFloat(receiver.style.left)});
    if (current.length > 64) current.shift();
  }
  function point() {
    last = current;
    current = [];
    if (last.at(-1)?.rally > (best.at(-1)?.rally || 0)) best = last;
  }
  function stop() {
    if (bar.hidden) return;
    clearTimeout(hold);
    court.stop();
    bar.hidden = true;
    $("gy-finish").hidden = true;
    result.hidden = false;
    $("gy-rally").textContent = last.at(-1)?.rally ?? 0;
    if (celebrate) celebrate();
    celebrate = null;
    if (returnFocus && !returnFocus.hidden) returnFocus.focus({preventScroll:true});
    else $("gy-done").focus({preventScroll:true});
  }
  function reset() {
    celebrate = null;
    stop();
    current = [];
    best = [];
    last = [];
    bestButton.hidden = lastButton.hidden = true;
  }
  function play(clip, title, focus) {
    if (!clip.length || !bar.hidden) return;
    returnFocus = focus;
    result.hidden = true;
    bar.hidden = false;
    $("gy-replay-title").textContent = title;
    skip.focus({preventScroll:true});
    court.reset();
    let index = 0;
    function next() {
      if (index === clip.length) {
        const finish = $("gy-finish");
        finish.textContent = clip === best && best !== last ? "Point!" : "Game!";
        finish.hidden = false;
        hold = setTimeout(stop, 620);
        return;
      }
      const ball = clip[index++];
      progress.value = index - 1;
      court.launch({...ball, mine:false, elapsed:0, alreadyHit:false,
        playback:{next, last:index === clip.length, previous:ball.previous,
          update:t => { progress.value = index - 1 + t; }}});
    }
    progress.max = clip.length;
    next();
  }
  function finish(won, focus) {
    point();
    const winner = last.at(-1);
    lastButton.hidden = !winner?.rally;
    bestButton.hidden = !best.length;
    if (winner?.rally && !reduced.matches && !document.hidden) {
      celebrate = () => sound.point(won, true);
      play([winner], "Winning shot", focus);
    } else sound.point(won, true);
  }
  bestButton.onclick = () => play(best, best[0].rally ? "Best rally · final shots" : "Best rally", bestButton);
  lastButton.onclick = () => play([last.at(-1)], "Winning shot", lastButton);
  skip.onclick = stop;
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !bar.hidden) stop(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  return {record, point, reset, finish, stop, active:() => !bar.hidden};
}

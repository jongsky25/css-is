"use strict";
/* Local match decisions. History belongs to one match and survives between points. */
function pickleOpponent(level, random = Math.random, style = "balanced", history = {}) {
  // Reaction and running times in milliseconds. Only incoming balls get a pace adjustment.
  const profile = {
    beginner:     {reaction:420, run:630, pace:1.24, extra:90, read:0},
    intermediate: {reaction:230, run:400, pace:1,    extra:0,  read:0},
    advanced:     {reaction:190, run:385, pace:.94,  extra:0,  read:.48},
    champion:     {reaction:130, run:345, pace:.87,  extra:0,  read:.78},
  }[level];
  let previous, waiting = 0, tip = "", draw = random;
  let {last, feeds = 0, lastTouch} = history;
  const recentSpins = [...(history.spins ?? [])];

  // Save only the decisions for this point. A fresh opponent for each retry
  // starts with the same reads, then reacts to the shots actually played.
  function checkpoint() {
    const state = {last, feeds, lastTouch, spins:recentSpins.slice()};
    const rolls = [];
    function sequence() {
      let i = 0;
      return () => {
        if (i === rolls.length) rolls.push(random());
        return rolls[i++];
      };
    }
    draw = sequence();
    return () => pickleOpponent(level, sequence(), style, state);
  }

  const easy = level === "beginner", expert = level === "champion";
  const pace = {pace:profile.pace, extra:profile.extra};
  function serve() {
    waiting = 0;
    tip = "";
    return {lane:easy ? 0 : draw() < .5 ? -1 : 1, ...pace};
  }
  function chase(ball) {
    // The companion has already committed to its recovery position. A change of
    // direction costs time. A repeated shot can be anticipated on the next turn.
    const lateral = Math.abs(ball.lane - waiting);
    const depth = ball.receiver_net !== (ball.target === "short" || ball.target === "volley");
    // A beginner can take a step in on the predictable first short return.
    const depthRun = easy && ball.rally === 1 ? 1.08 : 1.45;
    const travel = Math.hypot(lateral, depth ? depthRun : 0) * profile.run;
    const reaction = profile.reaction + (1 - draw()) * 250;
    const setup = ball.style === "smash" ? 105 : ball.style === "drive" ? 85 : 55;
    // The Wall trades attacking power for a quicker recovery. Reaction time
    // and the player's timing window still come from the selected level.
    const required = reaction + travel * (style === "wall" ? .84 : 1) + setup + ball.rally * 12;
    tip = ""; // A winner ends the point before reply() can update the advice.
    previous = last;
    last = ball;
    return {reaction, required};
  }
  // Spin Master mixes the three flights, even across points. Never play the
  // same spin twice in a row or let one disappear for four controlled returns.
  function nextSpin(preferred, roll) {
    const spins = ["top", "back", "side"];
    const due = recentSpins.length === 3 && spins.find(s => !recentSpins.includes(s));
    const options = spins.filter(s => s !== recentSpins.at(-1));
    const spin = due || (options.includes(preferred) ? preferred : options[Math.floor(roll * options.length)]);
    recentSpins.push(spin);
    if (recentSpins.length > 3) recentSpins.shift();
    return spin;
  }
  function reply(scrambling = false) {
    const open = last.origin > 0 ? -1 : 1;
    const aim = draw(), roll = draw();
    const attackOpen = expert ? .87 : profile.read ? .73 : .5;
    let lane = easy ? [0,-1,0,1][feeds++ % 4] : !last.origin ? Math.floor(aim * 3)-1 :
      aim < attackOpen ? open : aim < (1 + attackOpen)/2 ? 0 : last.origin;
    let choice = "auto", forward = false, spin;
    if (style === "balanced" && !easy && last.target !== "high") {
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
    let cover = repeat ? last.lane * profile.read : 0;
    let drive = !easy && (expert || (profile.read ? aim < .74 : last.lane !== 0));
    // Preserve the default random sequence. A style may change a tactical
    // return, but never override a scramble or a high ball put-away.
    if (!scrambling && last.target !== "high" && style !== "balanced") {
      const corner = aim < .5 ? -1 : 1;
      switch (style) {
        case "banger":
          choice = roll < .12 ? "dink" : "auto";
          drive = true;
          forward = aim < .24;
          break;
        case "wall":
          choice = last.net && roll < .57 ? "lob" : "auto";
          lane = aim < .65 ? 0 : aim < .825 ? -1 : 1;
          forward = last.style === "dink";
          drive = false;
          break;
        case "trickster":
          // Switch depth most of the time. An occasional drive breaks the rhythm.
          choice = roll < .18 ? "auto" : lastTouch && roll < .8 ?
            (lastTouch === "dink" ? "lob" : "dink") : last.net ? "lob" : "dink";
          if (choice !== "auto") lastTouch = choice;
          forward = choice === "dink";
          drive = true;
          break;
        case "dinker":
          choice = roll < .8 ? "dink" : last.net ? "lob" : "auto";
          forward = true;
          drive = false;
          break;
        case "sniper":
          lane = !last.origin ? corner : aim < (easy ? .65 : expert ? .95 : .83) ? open : last.origin;
          choice = roll < .25 ? (last.net ? "lob" : "dink") : "auto";
          forward = choice === "dink";
          drive = roll > .55;
          break;
        case "spin": {
          // Favor a change of pace against repeated spin, or pull the
          // receiver wide after a repeated lane. Recovery commits now,
          // before the player chooses where to send the next shot.
          const repeatedSpin = last.spin && last.spin !== "flat" && last.spin === previous?.spin;
          const counter = repeatedSpin && (last.spin === "top" ? "back" : "top");
          spin = nextSpin(counter || (repeat ? "side" : null), roll);
          if (repeatedSpin) tip = "Vary your " + pickleSpinNames[last.spin].toLowerCase() + " returns";
          else if (repeat) tip = last.lane ? "Switch to the " + (last.lane > 0 ? "left" : "right") : "Try a corner";
          if (repeat) cover = last.lane * (easy ? .35 : expert ? .9 : .7);
          if (spin === "side" || repeatedSpin || repeat) lane = last.origin ? open : corner;
          if (spin === "back") choice = last.net ? "lob" : "dink";
          forward = choice === "dink";
          drive = !easy;
          break;
        }
        case "counter":
          // Commit to a repeated lane before the next ball is struck. Switching
          // sides then costs the companion more travel, just as it should.
          cover = repeat ? last.lane * (easy ? .45 : .9) : 0;
          if (repeat || last.style === "drive" || last.style === "smash") {
            lane = last.origin ? open : corner;
            choice = last.net ? "lob" : roll < .4 ? "dink" : "auto";
            drive = true;
          } else {
            lane = 0;
            choice = "auto";
            drive = false;
          }
          forward = choice === "dink";
          break;
      }
    }
    waiting = last.lane * .45 + cover * .55;
    // A last-second reach can keep the point alive but sit up for a smash.
    const quality = scrambling ? "weak" : drive ? "perfect" : "good";
    const shot = pickleReturn(last, scrambling ? "auto" : choice, quality, forward);
    if (spin) shot.spin = spin;
    return {...shot, origin:last.lane, lane, cover, ...pace};
  }
  return {serve, chase, reply, checkpoint, get tip() { return tip; }};
}

// The two arcade games keep independent bests per account in this browser.
function pickleArcadeRecord(key, label) {
  let temporary = 0;
  function record() {
    try {
      const n = Number(localStorage.getItem(key));
      if (Number.isSafeInteger(n) && n > 0) return Math.max(n, temporary);
    } catch { /* Keep playing in this tab. */ }
    return temporary;
  }
  function refresh() {
    label.textContent = "Best " + record() + (temporary ? " · tab only" : "");
  }
  refresh();
  window.addEventListener("storage", e => { if (!e.key || e.key === key) refresh(); });
  return score => {
    const improved = score > record();
    if (improved) {
      try {
        localStorage.setItem(key, String(score));
        temporary = 0;
      } catch { temporary = score; }
      refresh();
    }
    return {improved, best:record(), temporary};
  };
}

// Each drill feeds independent balls. The objective applies only to that ball.
function pickleDrill(kind) {
  const total = 8, lanes = [0, -1, 1, 0, 1, -1, -1, 1];
  const lab = kind === "lab" ? pickleSpinLab() : null;
  let attempts = 0, hits = 0, streak = 0, best = 0;
  function feed() {
    if (lab) return {...lab.shots[attempts], number:attempts + 1, total, hits};
    const odd = attempts % 2 === 1;
    const goal = {
      timing:"Perfect hit", aim:odd ? "Aim right" : "Aim left",
      touch:odd ? "Dink" : "Lob", smash:"Smash",
    }[kind];
    return {goal, number:attempts + 1, total, hits, target:kind === "aim" ? (odd ? 1 : -1) : 0,
      ball:{lane:lanes[attempts], style:kind === "smash" ? "lob" : "normal",
        target:kind === "smash" ? "high" : "deep", pace:1.09, extra:60}};
  }
  function assess(input) {
    if (lab) return lab.judge(attempts, input);
    const {goal, target} = feed();
    const ok = !!input && (kind === "timing" ? input.perfect :
      kind === "aim" ? input.lane === target : input.play.style === goal.toLowerCase());
    const hint = !input ? "Tap when the ring lights up" :
      kind === "aim" ? target === 1 ? "Target was right" : "Target was left" :
      kind === "smash" ? "Leave Lob and Dink off" : "Select " + goal + " before aiming";
    const message = kind === "timing" && input ?
      (ok ? "Perfect" : Math.round(Math.abs(input.delta)) + " ms " + (input.delta < 0 ? "early" : "late")) :
      ok ? "On target!" : hint;
    return {ok, message};
  }
  function judge(input) {
    const {ok, message} = assess(input);
    attempts++;
    if (ok) { hits++; streak++; } else streak = 0;
    best = Math.max(best, streak);
    return {ok, hits, total, best, complete:attempts === total, message};
  }
  return {feed, judge};
}

function pickleSoloMenu(start) {
  "use strict";
  const $ = id => document.getElementById(id);
  const setup = $("gy-setup"), form = setup.querySelector("form");
  const picker = $("gy-style");
  let level = "intermediate", style = "balanced", drill = "timing", training = false;
  const selection = (name, value) => [...form.elements[name]].find(el => el.value === value);
  const title = (name, value) => selection(name, value).parentElement.querySelector("strong").textContent;
  const key = "office.gym.level.v1", styleKey = "office.gym.style.v1";
  try {
    const saved = localStorage.getItem(key);
    if (selection("level", saved)) level = saved;
    const savedStyle = localStorage.getItem(styleKey);
    if ([...picker.options].some(option => option.value === savedStyle)) style = savedStyle;
  } catch { /* This tab still remembers the selection. */ }
  function describe() {
    const option = picker.selectedOptions[0];
    $("gy-style-hint").textContent = option.dataset.hint;
    $("gy-style-icon").setAttribute("d", option.dataset.icon);
    $("gy-opponent").dataset.style = option.value;
  }
  picker.onchange = describe;
  function cycle(direction) {
    const size = picker.options.length;
    picker.selectedIndex = (picker.selectedIndex + direction + size) % size;
    describe();
  }
  $("gy-style-prev").onclick = () => cycle(-1);
  $("gy-style-next").onclick = () => cycle(1);
  function display() {
    picker.value = style;
    describe();
    const levelName = title("level", level);
    const styleName = picker.selectedOptions[0].textContent;
    $("gy-level").querySelector("span").textContent = style === "balanced" ? levelName : styleName;
    $("gy-level").setAttribute("aria-label", "Solo level, " + levelName + ". Opponent style, " + styleName);
  }
  function open(practice, opponent = style, exercise = drill, difficulty = level) {
    training = practice;
    $("gy-mode-title").textContent = training ? "Practice" : "Solo match";
    $("gy-mode-help").textContent = training ? "Eight balls per drill. Follow the prompt above the court." :
      "First to " + $("gym").dataset.win + " wins. Pick your matchup.";
    $("gy-opponent").hidden = training;
    picker.value = opponent;
    describe();
    $("gy-begin").textContent = training ? "Start drill" : "Play solo";
    $("gy-levels").hidden = training;
    $("gy-drills").hidden = !training;
    const input = training ? selection("drill", exercise) : selection("level", difficulty);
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
      style = picker.value;
      try {
        localStorage.setItem(key, level);
        localStorage.setItem(styleKey, style);
      } catch { /* Tab only. */ }
      display();
    }
    start(training);
  };
  $("gy-level").onclick = () => open(false);
  $("gy-practice").onclick = () => open(true);
  display();
  return {
    open,
    match({style:opponentStyle = style, level:difficulty = level} = {}) {
      // A cup can use its own matchup without changing the regular solo picker.
      const option = [...picker.options].find(item => item.value === opponentStyle);
      const name = opponentStyle === "balanced" ? "" : option.textContent + " · ";
      return {style:opponentStyle, level:difficulty, title:name + title("level", difficulty), tip:option.dataset.tip,
        opponent:pickleOpponent(difficulty, Math.random, opponentStyle)};
    },
    practice:() => ({exercise:drill, title:title("drill", drill), drill:pickleDrill(drill)}),
  };
}

// Keep only court inputs in this tab. Playback runs the same trajectories without
// entering the scoring, opponent, input deadline or network paths.
function pickleHighlights(court, sound, say, recordSet) {
  const $ = id => document.getElementById(id);
  const bar = $("gy-playback"), result = $("gy-result"), skip = $("gy-skip");
  const progress = $("gy-replay-progress");
  const controls = $("gy-replay-controls"), toggle = $("gy-replay-toggle");
  const previous = $("gy-replay-prev"), next = $("gy-replay-next");
  let clip = [], cursor = 0, frameMs = 0;
  const practice = pickleShotPractice(court, say, showBoss, recordSet, training => {
    if (training) {
      stop();
      $("gy-coach-open").click();
      $("gy-training-start").focus({preventScroll:true});
      return;
    }
    controls.hidden = false;
    showShot(cursor, true, frameMs);
    toggle.focus({preventScroll:true});
  });
  const bestButton = $("gy-replay-best"), lastButton = $("gy-replay-last");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let current = [], best = [], last = [], hold, returnFocus, celebrate, shared = false;

  function record(ball) {
    // A team save follows a real return at the same count. A reconnect
    // reissues that same flight, including when the save is in the air.
    const prior = current.at(-1);
    // A live boss answers each player return at the same rally count.
    if (ball.battleShot != null && prior?.battleShot != null) {
      if (ball.battleShot === prior.battleShot || (ball.rally === prior.rally && ball.from === prior.from))
        current.pop();
      else if (ball.battleShot !== prior.battleShot + 1) current = [];
    } else if (prior && ball.rally === prior.rally && !!ball.teamSave === !!prior.teamSave) current.pop();
    else if (prior && ball.rally !== prior.rally + (ball.teamSave ? 0 : 1)) current = [];
    current.push({...ball, stances:court.stances()});
    if (current.length > 64) current.shift();
  }
  // Attach the call only to the confirmed feed. A fault never becomes a
  // successful return in the rally count, practice queue or career record.
  function verdict(last) {
    const ball = current.at(-1);
    if (ball && last) {
      ball.change = last.change;
      if (last.reason !== "miss") ball.fault = last;
    }
    return ball;
  }
  function point() {
    last = current;
    current = [];
    if (last.at(-1)?.rally > (best.at(-1)?.rally || 0)) best = last;
  }
  // A Boss Rush highlight can belong to an earlier opponent.
  function showBoss(boss) {
    if (!boss || $("gy-court-panel").dataset.boss === boss.kind) return;
    $("gy-court-panel").dataset.boss = boss.kind;
    court.player("top", "boss", boss.art);
  }
  function stop() {
    if (bar.hidden) return;
    practice.close();
    showBoss(last[0]?.boss);
    last[0]?.lineup?.();
    clearTimeout(hold);
    court.stop();
    bar.hidden = controls.hidden = true;
    controls.removeAttribute("data-paused");
    clip = [];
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
    shared = false;
    bestButton.hidden = lastButton.hidden = true;
  }
  function setPaused(paused) {
    controls.toggleAttribute("data-paused", paused);
    practice.offer(paused ? practicePair() : null);
    toggle.querySelector("span").textContent = paused ? "Play" : "Pause";
  }
  // A one-shot highlight still has its preceding feed in the final rally.
  function practicePair() {
    const rally = clip === best ? best : last;
    const index = clip === best ? cursor : last.length - 1;
    const feed = rally[index].from === "top" ? index : index - 1;
    if (rally[feed]?.from !== "top") return null;
    return {incoming:rally[feed], reply:rally[feed + 1]};
  }
  function showShot(index, paused = false, elapsed = 0) {
    const ball = clip[index];
    if (!ball) return;
    cursor = index;
    progress.value = index;
    if ((!index && document.activeElement === previous) ||
        (index === clip.length - 1 && document.activeElement === next)) toggle.focus({preventScroll:true});
    previous.disabled = !index;
    next.disabled = index === clip.length - 1;
    $("gy-replay-count").textContent = "Shot " + (index + 1) + " of " + clip.length;
    const grade = !ball.rally ? ball.kitchen ? "feed" : "serve" :
      ball.teamSave ? "save" : ball.quality || "feed";
    const label = $("gy-replay-grade");
    label.textContent = grade[0].toUpperCase() + grade.slice(1);
    label.dataset.grade = grade;
    setPaused(paused);
    if (paused) court.reset();
    frameMs = elapsed;
    court.launch({...ball, mine:false, elapsed, alreadyHit:false,
      playback:{next:advance, last:index === clip.length - 1, paused, atContact:paused && !elapsed,
        update:(t, ms) => { progress.value = index + t; frameMs = ms; }}});
  }
  function advance() {
    if (cursor + 1 < clip.length) { showShot(cursor + 1); return; }
    const finish = $("gy-finish");
    const end = clip.at(-1);
    if (end.fault) court.fault(end);
    finish.textContent = end.change ? (end.change === "second" ? "Server 2" : "Side out") : shared ? "Team rally!" :
      clip === best && best !== last ? "Point!" : "Game!";
    finish.hidden = false;
    controls.hidden = true;
    hold = setTimeout(stop, end.fault ? 1080 : 620);
  }
  function train(session) {
    if (!session.length || !bar.hidden) return;
    returnFocus = $("gy-coach-open");
    result.hidden = true;
    bar.hidden = false;
    practice.train(session);
  }
  function play(shots, title, focus) {
    if (!shots.length || !bar.hidden) return;
    clip = shots;
    returnFocus = focus;
    result.hidden = true;
    bar.hidden = controls.hidden = false;
    previous.hidden = next.hidden = clip.length === 1;
    showBoss(clip[0].boss);
    clip[0].lineup?.();
    $("gy-replay-title").textContent = title;
    progress.max = clip.length;
    toggle.focus({preventScroll:true});
    court.reset();
    showShot(0);
  }
  previous.onclick = () => showShot(cursor - 1, true);
  next.onclick = () => showShot(cursor + 1, true);
  toggle.onclick = () => {
    const pause = !controls.hasAttribute("data-paused");
    if (pause) court.pause();
    else court.resume();
    setPaused(pause);
  };
  function finish(won, focus, onReveal, outcome) {
    point();
    const winner = last.at(-1);
    lastButton.hidden = !winner?.rally && !winner?.fault;
    lastButton.textContent = winner?.fault ? "↻ Final rally" : "↻ Winning shot";
    bestButton.hidden = !best.length;
    const reveal = () => {
      sound.result(won, {...outcome, smash:winner?.style === "smash"});
      onReveal?.();
    };
    if ((winner?.rally || winner?.fault) && !reduced.matches && !document.hidden) {
      celebrate = reveal;
      play([winner], winner.fault ? "Final rally" : "Winning shot", focus);
    } else reveal();
  }
  bestButton.onclick = () => play(best, best[0].rally ? "Best rally · final shots" : "Best rally", bestButton);
  lastButton.onclick = () => play([last.at(-1)], last.at(-1).fault ? "Final rally" : "Winning shot", lastButton);
  skip.onclick = stop;
  document.addEventListener("keydown", e => {
    if (bar.hidden || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "Escape") {
      if (practice.active()) { e.preventDefault(); practice.back(); }
      else stop();
      return;
    }
    if (controls.hidden) return;
    const action = {ArrowLeft:previous, ArrowRight:next, Space:toggle}[e.code];
    if (!action || action.hidden || (e.code === "Space" && e.target.matches("button") && e.target !== toggle)) return;
    e.preventDefault();
    if (!e.repeat) action.click();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  function team() {
    point();
    shared = true;
    bestButton.hidden = !best.length;
    lastButton.hidden = true;
  }
  return {record, verdict, point, reset, finish, team, stop, train, latest:() => current.at(-1), active:() => !bar.hidden};
}

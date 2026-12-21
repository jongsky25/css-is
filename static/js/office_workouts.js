/* Each game uses one 30-second clock for poses, cues and scoring. Results stay in this tab. */
function officeWorkouts(activity, tone, myArt) {
  "use strict";
  const $ = id => document.getElementById(id);
  const stage = $("gy-stage"), actor = $("gy-athlete"), action = $("gy-tap"), start = $("gy-start");
  const running = $("gy-running"), pauseBtn = $("gy-pause"), band = $("gy-band");
  const markers = [...$("gy-track").querySelectorAll("i")];
  const choices = [...document.querySelectorAll('input[name="gy-workout"]')];
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const games = {
    treadmill:{title:"Treadmill", unit:"steps", total:40, interval:750, window:160,
      help:"Tap when a blue step enters the gold ring. Keep the rhythm to build a streak."},
    weights:{title:"Weights", unit:"reps", total:15, interval:1000, window:225,
      help:"Tap to lift at the gold diamond. Tap again on the way back to lower. Both make one rep."},
    stretch:{title:"Stretch", unit:"holds", total:6, interval:5000, window:330,
      help:"Hold until the bar reaches gold, then release. Alternate sides every five seconds."},
  };
  const duration = 30000, best = {};
  let kind, game, round, frame;
  $("gy-pet").innerHTML = myArt;

  // Avoid replacing text nodes (especially live regions) on every animation frame.
  function write(el, value) {
    if (el.textContent !== value) el.textContent = value;
  }
  function pose(n) {
    if (actor.dataset.pose !== String(n)) actor.dataset.pose = n;
  }
  function screen(mode) {
    $("gy-ready").hidden = mode !== "ready";
    $("gy-recap").hidden = mode !== "recap";
    running.hidden = action.hidden = pauseBtn.hidden = mode !== "running";
    start.hidden = !action.hidden;
    start.textContent = mode === "ready" ? "Start workout" : "Play again";
  }
  function select(value) {
    kind = value;
    game = games[kind];
    stage.dataset.workout = kind;
    choices.forEach(choice => { choice.checked = choice.value === kind; });
    $("gy-exercise").textContent = game.title;
    $("gy-clock").textContent = "0:30";
    $("gy-count-good").textContent = "0 / " + game.total;
    $("gy-instructions").textContent = $("gy-keys").textContent = game.help;
    $("gy-alternate").hidden = kind !== "stretch";
    pose(0);
    screen("ready");
  }
  choices.forEach(choice => choice.onchange = () => select(choice.value));
  $("gy-change").onclick = () => { select(kind); start.focus(); };

  function stop(report = true) {
    if (!round) return;
    cancelAnimationFrame(frame);
    round = null;
    if (report) activity("rest");
  }
  function finish() {
    const {hits, longest, perfect} = round;
    best[kind] = Math.max(best[kind] || 0, hits);
    stop();
    $("gy-clock").textContent = "0:00";
    $("gy-total").textContent = hits + " of " + game.total + " " + game.unit + " · " + perfect + " perfect";
    $("gy-best-run").textContent = "Best streak " + longest + " · Session best " + best[kind];
    pose(kind === "treadmill" ? 0 : kind === "stretch" ? 1 : 3);
    screen("recap");
    start.focus({preventScroll:true});
    tone(920, true);
  }
  function feedback(text, time) {
    round.feedback = text;
    round.until = time + (kind === "treadmill" ? 580 : 660);
  }
  function award(error, time) {
    const perfect = error <= game.window * .45;
    round.hits++;
    round.streak++;
    round.longest = Math.max(round.longest, round.streak);
    if (perfect) round.perfect++;
    feedback(perfect ? "Perfect!" : "Nice!", time);
    $("gy-count-good").textContent = round.hits + " / " + game.total;
    const buddy = $("gy-buddy");
    buddy.classList.remove("gy-cheering");
    void buddy.offsetWidth;
    buddy.classList.add("gy-cheering");
    tone(perfect ? 820 : 600, true);
  }
  function miss(text, time) {
    round.streak = 0;
    round.lift = null;
    feedback(text, time);
  }

  // The last strike has a full window before the clock ends. Each target can be consumed only once.
  function target(n) { return (n + .76) * game.interval; }
  const lastTarget = () => game.total * (kind === "weights" ? 2 : 1);
  function advance(time) {
    if (kind === "stretch") {
      const cycle = Math.floor(time / game.interval);
      if (round.next !== cycle) {
        if (!round.done) miss("Try again", time);
        round.next = cycle;
        round.hold = null;
        round.done = false;
      }
      if (round.hold !== null && time > round.hold + holdLength() + game.window) {
        miss("Too long", time);
        round.done = true;
        round.hold = null;
      }
      return;
    }
    while (round.next < lastTarget() && target(round.next) + game.window < time) {
      miss("Missed", time);
      round.next++;
    }
  }
  function strike(time) {
    const n = round.next;
    if (n >= lastTarget()) return;
    if (time < round.lock) {
      round.lock = time + 200;
      return;
    }
    const delta = time - target(n);
    if (delta < -game.window) {
      feedback("Wait for gold", time);
      round.lock = time + 250;
      return;
    }
    round.next++;
    round.lock = time + 260;
    if (kind === "treadmill") award(Math.abs(delta), time);
    else if (n % 2 === 0) {
      round.lift = {at:time, error:Math.abs(delta)};
      feedback("Lifted!", time);
      tone(510, true);
    } else if (round.lift) {
      award(Math.max(round.lift.error, Math.abs(delta)), time);
      round.lift = null;
      round.lower = time;
    } else miss("Lift first", time);
  }
  function holdLength() { return [1700, 2100, 2400][Math.floor(round.next / 2)]; }
  function stretch(time, release) {
    if (round.done) return;
    if (round.hold === null) {
      if (release) return;
      if (time % game.interval + holdLength() > game.interval) {
        feedback("Next side soon", time);
        return;
      }
      round.hold = time;
      round.until = 0;
      return;
    }
    if (!release && !round.toggle) return;
    const error = time - round.hold - holdLength();
    round.hold = null;
    round.done = true;
    if (error < -game.window) miss("Too soon", time);
    else award(Math.abs(error), time);
  }
  function input(release = false) {
    if (!round || round.paused !== null) return;
    const time = performance.now() - round.start;
    if (time >= duration) { finish(); return; }
    advance(time);
    if (kind === "stretch") stretch(time, release);
    else if (!release) strike(time);
    draw(time);
  }
  function marker(el, x) {
    const outside = x < 0 || x > 100;
    if (el.hidden !== outside) el.hidden = outside;
    if (!outside) el.style.left = x + "%";
  }
  function drawTrack(time) {
    const n = round.next, delta = time - target(n);
    const ready = n < lastTarget() && time >= round.lock && Math.abs(delta) <= game.window;
    if (kind === "treadmill") {
      // Surround the current beat with the preceding and following steps.
      markers.forEach((el, i) => {
        const k = n + i - 3;
        marker(el, k < 0 || k >= game.total ? -1 : 50 + 21 * (target(k) - time) / game.interval);
      });
      pose(reduced.matches ? 0 : Math.floor(time / (game.interval / 4)) % 4);
    } else {
      const cycle = Math.floor(time / game.interval - .26);
      const progress = (time / game.interval - .26) - cycle;
      // Slow near the diamond so its edges align with the input window.
      const sweep = 2 * (cycle % 2 ? 1 - progress : progress) - 1;
      marker(markers[0], 50 + 42 * sweep * (.2 + .8 * sweep * sweep));
      const movement = round.lift ? time - round.lift.at : 270 - (time - round.lower);
      pose(reduced.matches ? (round.lift ? 3 : 0) : Math.max(0, Math.min(3, Math.ceil(movement / 90))));
    }
    return ready;
  }
  function drawStretch(time) {
    const length = holdLength(), held = round.hold === null ? 0 : time - round.hold;
    const scale = 100 / (length + 650);
    band.style.left = length * scale + "%";
    band.style.width = 2 * game.window * scale + "%";
    const x = Math.min(100, held * scale);
    $("gy-fill").style.width = x + "%";
    marker(markers[0], x);
    pose(!held ? 0 : held < 320 ? 1 : 2 + round.next % 2);
    return Math.abs(held - length) <= game.window;
  }
  function draw(time) {
    const stretchGame = kind === "stretch";
    const ready = stretchGame ? drawStretch(time) : drawTrack(time);
    const label = stretchGame ? (round.done ? "Rest" : round.hold === null ?
      (round.toggle ? "Tap to start" : "Hold") : (round.toggle ? "Tap to release" : "Release")) :
      kind === "weights" ? (round.next % 2 ? "Lower" : "Lift") : "Tap";
    let cue = kind === "treadmill" ? "Find the beat" : kind === "weights" ? "Get ready" :
      round.done ? "Switch sides soon" : (round.next % 2 ? "Stretch right" : "Stretch left");
    if (ready) cue = stretchGame ? "Release now!" : label + " now!";
    else if (round.until > time) cue = round.feedback;
    else if (round.hold !== null) cue = "Keep holding";
    else if (kind === "treadmill" && round.streak) cue = "Keep it up!";
    if (ready !== round.ready) {
      round.ready = ready;
      running.dataset.cue = ready ? "now" : "wait";
      if (ready) tone(410);
    }
    write($("gy-clock"), "0:" + String(Math.ceil((duration - time) / 1000)).padStart(2, "0"));
    write($("gy-call"), cue);
    write(action, label);
    write($("gy-tally"), round.streak ? round.streak + " in a row" :
      stretchGame ? "Release on gold" : kind === "weights" ? "Lift · lower" : "Tap on the beat");
  }
  function update() {
    const time = performance.now() - round.start;
    if (time >= duration) { finish(); return; }
    advance(time);
    draw(time);
    frame = requestAnimationFrame(update);
  }
  start.onclick = () => {
    if (round) return;
    round = {start:performance.now(), paused:null, next:0, hits:0, perfect:0, longest:0,
      streak:0, lock:0, lower:-1000, lift:null, hold:null, done:false, until:0, toggle:$("gy-two-taps").checked};
    pauseBtn.textContent = "Pause";
    band.style.removeProperty("width");
    band.style.removeProperty("left");
    markers.forEach(el => { el.hidden = true; });
    $("gy-count-good").textContent = "0 / " + game.total;
    screen("running");
    action.disabled = false;
    action.focus({preventScroll:true});
    activity("workout:" + kind);
    update();
  };
  function pause() {
    if (!round || round.paused !== null) return;
    round.paused = performance.now();
    cancelAnimationFrame(frame);
    pauseBtn.textContent = "Resume";
    $("gy-call").textContent = "Paused";
    action.disabled = true;
  }
  pauseBtn.onclick = () => {
    if (!round) return;
    if (round.paused === null) { pause(); return; }
    // Restart an interrupted hold with its full five-second interval.
    if (round.hold !== null) {
      round.paused = round.start + round.next * game.interval;
      round.hold = null;
    }
    round.start += performance.now() - round.paused;
    round.paused = null;
    pauseBtn.textContent = "Pause";
    action.disabled = false;
    action.focus({preventScroll:true});
    update();
  };
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });

  // Capture the release even when the finger drifts off the button. Keyboard and
  // assistive clicks support the same actions, including the two-tap alternative.
  action.onpointerdown = event => {
    if (event.button !== 0 || !event.isPrimary || (kind === "stretch" && round?.toggle)) return;
    if (kind === "stretch" && event.pointerType === "mouse") action.setPointerCapture(event.pointerId);
    input();
  };
  action.onpointerup = event => {
    if (event.isPrimary && event.button === 0 && kind === "stretch" && !round?.toggle) input(true);
  };
  action.onpointercancel = pause;
  action.oncontextmenu = event => event.preventDefault();
  action.onclick = event => {
    // A screen reader may synthesize a click without a matching press/release.
    if (!round || (event.detail !== 0 && !(kind === "stretch" && round.toggle))) return;
    if (kind === "stretch") round.toggle = true;
    input();
  };
  action.onkeydown = event => {
    if (!["Space","Enter"].includes(event.code)) return;
    event.preventDefault();
    if (!event.repeat) input();
  };
  action.onkeyup = event => {
    if (!["Space","Enter"].includes(event.code)) return;
    event.preventDefault();
    if (kind === "stretch" && !round?.toggle) input(true);
  };
  return {select, pause, stop, active:() => !!round};
}

/* The room owns presence, match state and activities. Daily Boss shares completed scores. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const root = $("gym"), ME = Number(root.dataset.me), WIN = Number(root.dataset.win);
  const KITCHEN = Number(root.dataset.kitchenPoints);
  const people = new Map(), art = new Map();
  const myArt = $("gy-me-art").innerHTML;
  const activityNames = {rest:"Resting", watching:"Watching pickleball", court:"On the court", "workout:stretch":"Stretching",
    "workout:treadmill":"On the treadmill", "workout:weights":"Lifting weights"};
  const nameOf = id => id === ME ? "You" : people.get(id)?.pet || "Companion";
  let match = null, solo = null, invite = null;
  let serveTimer, statusTimer, inviteTimer, replayDrill = false;
  const sessionBest = new Map();
  const menu = pickleSoloMenu(startSolo);
  const league = pickleLeague(ME, startSolo);
  const career = pickleProgress(ME, menu, league);
  const cup = pickleCup(ME, startSolo);
  const clutch = pickleClutch(ME, challenge => startSolo(false, null, challenge));
  const players = m => m.teams ? m.teams.flat() : [m.a, m.b];
  const playing = () => match && players(match).includes(ME);
  function myPosition(m) {
    if (!playing()) return false;
    if (m.teams) return m.forward[ME];
    if (m.boss) return m.boss.forward[ME];
    return m.turn === ME ? m.receiver_net : m.net;
  }
  const sound = officeGymAudio();
  const combo = pickleCombos(ME, sound);
  const workshop = pickleWorkshop(ME, career, combo);
  const bosses = pickleBosses(career, sound, beginSolo);
  const weekly = pickleWeekly(career, () => dailyBoss.open());
  const dailyBoss = pickleDailyBoss(bosses.roster, beginSolo, weekly, career);
  const rush = pickleRush(ME, sound, finishArcade);
  const survival = pickleSurvival(ME, sound);
  const frenzy = pickleFrenzy(ME, sound);
  const signatureLab = pickleSignatureLab(ME, beginSolo);
  const kitchen = pickleKitchen(ME, beginSolo);
  const court = officeCourt(returnBall, arrival, say, sound);
  const doubles = pickleDoubles(court, beginSolo, myArt);
  const trophies = pickleTrophies(ME, {career, cup, league, doubles, combo, clutch, signatureLab,
    bosses, weekly, dailyBoss, menu});
  const medals = pickleMedals(ME);
  const cards = picklePlayerCards(ME, career, trophies, artFor, medals);
  const training = pickleTrainingHistory(ME, drill => beginSolo({title:"Aim for gold", drill, adaptive:true}));
  const highlights = pickleHighlights(court, sound, say, training.record);
  const coach = pickleCoach(menu, highlights.train);
  const review = pickleRallyReview(ME, nameOf);
  const victory = pickleVictory();
  const retry = pickleRetry();
  let localHit = null;

  function say(text, ms = 0, cue = false) {
    clearTimeout(statusTimer);
    $("gy-status").classList.toggle("gy-cue", cue);
    $("gy-status").textContent = text;
    if (ms) statusTimer = setTimeout(() => say(""), ms);
  }
  async function post(action, body = {}, retry = true) {
    const shot = action === "hit" || action === "miss";
    const current = () => match?.id === body.match && match.shot === body.shot && !match.away.length;
    try {
      const res = await fetch("/office/gym/" + action, {method:"POST", credentials:"same-origin", keepalive:action === "activity",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
      const reply = await res.json();
      if (!res.ok) {
        if (action === "plan") {
          if (current()) say("Automatic play · call closed", 900, true);
        } else if (!shot || current()) say(reply.error, 2600);
        return false;
      }
      return true;
    } catch {
      // The server can consume each numbered shot only once, even if just its reply was lost.
      if (shot) {
        if (retry) await new Promise(resolve => setTimeout(resolve, 150));
        if (!current()) return false;
        if (retry) return post(action, body, false);
      }
      say(shot ? "Connection lost. Waiting for the court…" : "Connection lost. Try again.", 2600);
      return false;
    }
  }
  const activity = value => post("activity", {activity:value, match:match?.id});
  const workouts = officeWorkouts(activity, sound.workout, myArt);
  const king = pickleKing(ME, nameOf, post);
  const tournament = pickleTournament(ME, nameOf, post, () => showMatch());
  const pairs = pickleLiveDoubles(ME, people, artFor, post);
  const blocked = id => king.blocked(id) || tournament.blocked(id) || pairs.blocked(id);
  $("gy-bracket-watch").onclick = tournament.open;
  const liveRivals = pickleLiveRivals(ME, WIN, people, artFor, id => {
    if (match || solo || workouts.active() || blocked(id)) return null;
    if (rematchId === id && !$("gy-rematch").hidden && !$("gy-rematch").disabled)
      return {classic:rematchMode.classic, series:rematchMode.showdown, clutch:rematchMode.clutch, kitchen:rematchMode.kitchen, play:() => $("gy-rematch").click()};
    if (root.dataset.view === "map") return {play:() => challenge(id)};
    return null;
  }, id => king.blocked(id) || tournament.blocked(id) ? null : pairs.together(id), () => {
    drawPeople();
    if (rematchId && !$("gy-rematch").disabled) offerRematch();
  });
  const awards = pickleMatchAwards(ME, people, nameOf, artFor);
  const rotation = pickleRoundRobin(ME, WIN, nameOf);
  let replayLineup;
  const showdown = pickleShowdown(ME, WIN, nameOf, drawPeople, pairs);
  const coop = pickleCoop(ME, nameOf, challenge, court, bosses);
  let inviteMode = {}, rematchMode = {};
  const singlesLabels = {classic:"Classic 11", singles:"Challenge", showdown:"Best of 3", clutch:"Clutch", kitchen:"Kitchen"};
  function singlesFlags(mode) {
    return {classic:!!mode.classic, kitchen:!!mode.kitchen, clutch:!!mode.clutch, showdown:!!(mode.showdown || mode.series)};
  }
  async function challenge(id, mode = "singles") {
    $("gy-frame").scrollIntoView();
    const payload = {to:id, coop:!Object.hasOwn(singlesLabels, mode)};
    if (["rush", "boss", "boss_rush", "showdown", "clutch", "kitchen", "classic"].includes(mode)) payload[mode] = true;
    if (await post("challenge", {...payload, card:cards.outgoing()})) say("Waiting for " + nameOf(id) + " to accept…", 4500);
  }
  $("gy-challenge").onclick = event => {
    if (pairs.blocked(ME)) {
      event.preventDefault();
      pairs.open();
    } else if (tournament.active() || tournament.entered(ME)) {
      event.preventDefault();
      tournament.open();
    } else if (king.queued(ME)) {
      event.preventDefault();
      king.open();
    }
  };
  function artFor(p) {
    if (p.id === ME) return Promise.resolve(myArt);
    const key = p.kind + "/" + p.stage;
    if (!art.has(key)) {
      art.set(key, fetch("/appearance/avatar/" + key).then(r => r.ok ? r.text() : "").catch(() => ""));
    }
    return art.get(key);
  }
  function drawPeople() {
    const busy = !!(solo || playing() || root.dataset.view === "workout");
    king.view(match, busy || tournament.blocked(ME) || pairs.blocked(ME));
    tournament.view(match, busy, king.blocked(ME) || pairs.blocked(ME));
    pairs.view(match, busy, king.blocked(ME) || tournament.blocked(ME));
    showdown.room(busy || !!match || blocked(ME));
    const format = showdown.selected();
    coop.room(people, busy || !!match || blocked(ME), blocked);
    liveRivals.refresh();
    const list = $("gy-people");
    list.replaceChildren();
    document.querySelectorAll(".gy-guest").forEach(el => el.replaceChildren());
    const stations = new Set(), bench = $("gy-bleachers");
    bench.replaceChildren();
    [...people.values()].sort((a,b) => a.id === ME ? -1 : b.id === ME ? 1 : a.pet.localeCompare(b.pet)).forEach(p => {
      const li = document.createElement("li");
      li.innerHTML = '<span class="gy-pic"></span><span class="gy-who"><strong></strong><small></small></span>';
      li.querySelector("strong").textContent = p.pet + (p.id === ME ? " (you)" : "");
      li.querySelector("small").textContent = king.queued(p.id) ? "In the queue" :
        pairs.entered(p.id) ? "Live Doubles" : tournament.entered(p.id) && p.activity !== "court" ? "In tournament" : activityNames[p.activity];
      artFor(p).then(svg => { li.firstChild.innerHTML = svg; });
      if (p.activity.startsWith("workout:") && !stations.has(p.activity)) {
        stations.add(p.activity);
        const guest = document.createElement("span");
        document.querySelector('[data-station="' + p.activity.slice(8) + '"] .gy-guest').append(guest);
        artFor(p).then(svg => { guest.innerHTML = svg; });
      }
      if (p.id !== ME) {
        const record = liveRivals.summary(p.id);
        if (record) {
          const line = document.createElement("small");
          line.className = "gy-live-record";
          line.textContent = record;
          li.querySelector(".gy-who").append(line);
        }
        const btn = document.createElement("button");
        btn.textContent = singlesLabels[format];
        btn.setAttribute("aria-label", btn.textContent + " " + p.pet);
        btn.disabled = !!(solo || match || workouts.active() || blocked(p.id));
        btn.onclick = () => challenge(p.id, format);
        li.append(btn);
        if (!btn.disabled && p.activity === "rest" && bench.childElementCount < 2) {
          const seat = document.createElement("button");
          seat.title = (format === "singles" ? "Play" : btn.textContent) + " against " + p.pet;
          seat.setAttribute("aria-label", seat.title);
          seat.onclick = btn.onclick;
          bench.append(seat);
          artFor(p).then(svg => { seat.innerHTML = svg; });
        }
      }
      list.append(li);
    });
    const count = [...people.values()].filter(p => p.activity === "watching").length;
    $("gy-watchers").textContent = count + " watching";
    $("gy-cheer").disabled = !!cheerTimer || people.get(ME)?.activity !== "watching";
    $("gy-count").textContent = people.size + " here";
    $("gy-nobody").hidden = people.size > 1;
    if (root.dataset.view === "map") {
      $("gy-modes").hidden = !!match;
      $("gy-solo").textContent = match ? "Watch" : pairs.entered(ME) ? "My team" : tournament.entered(ME) ? "My spot" : "Play solo";
      $("gy-challenge-label").textContent = pairs.blocked(ME) ? "Teams" : tournament.blocked(ME) ? "Bracket" :
        king.queued(ME) ? "My queue" : match ? "Room" : "Challenge";
    }
    $("gy-court-label").textContent = match ? "Watch live" : "Pickleball";
  }
  function view(which, keepRally = false) {
    review.close();
    training.close();
    victory.reset();
    if (!keepRally) {
      highlights.reset();
      coach.reset();
      review.reset();
      combo.reset();
    } else combo.breakRun();
    clearLive();
    court.star.sync(null);
    root.dataset.view = which;
    $("gy-court-panel").toggleAttribute("data-personal", which === "court" && !!(solo || playing()));
    $("gy-workshop").close();
    $("gy-records").close();
    $("gy-league").close();
    $("gy-cup").close();
    clutch.reset();
    delete $("gy-court-panel").dataset.liveClutch;
    bosses.reset();
    weekly.close();
    trophies.close();
    cards.close();
    if (solo?.drill !== dailyBoss) dailyBoss.reset();
    doubles.reset();
    rush.reset();
    survival.reset();
    frenzy.reset();
    signatureLab.reset();
    retry.reset();
    $("gy-lab-card").hidden = true;
    $("gy-lab-feed").onclick = null;
    $("gy-award").hidden = $("gy-rival-result").hidden = true;
    $("gy-map").hidden = which !== "map";
    $("gy-court-panel").hidden = which !== "court";
    $("gy-workout-panel").hidden = which !== "workout";
    if (which !== "map") {
      $("gy-mixer").close();
      $("gy-setup").close();
    }
    $("gy-resume").close();
    $("gy-hold").hidden = !solo;
    $("gy-progress").hidden = !solo?.drill || !!solo.restartArcade;
    $("gy-rally-label").hidden = !!(solo?.drill || solo?.boss);
    $("gy-target").hidden = true;
    $("gy-drill-bar").hidden = $("gy-progress").hidden;
    $("gy-court-panel").toggleAttribute("data-adaptive", !!solo?.adaptive);
    document.querySelector(".gy-score").hidden = !!(solo?.drill || solo?.bossRush);
    $("gy-reselect").hidden = true;
    sound.view(which);
    $("gy-guide").hidden = which === "workout";
    $("gy-exercise-guide").hidden = which !== "workout";
    $("gy-result").hidden = true;
    $("gy-solo").hidden = which !== "map" && !solo;
    $("gy-solo").className = solo ? "gy-pill" : "gy-gold";
    $("gy-solo").textContent = solo ? "‹ Stop" : match ? "Watch" : "Play solo";
    $("gy-forfeit").hidden = !match || !!solo;
    $("gy-forfeit").textContent = playing() ? match.series || match.rotation ? "Leave series" : "Leave" : "‹ Map";
    $("gy-shots").hidden = !(playing() || solo);
    $("gy-tactics").hidden = $("gy-shots").hidden || solo?.opponent === kitchen || !!(playing() && match.kitchen);
    say("");
    drawPeople();
    $("gy-frame").focus({preventScroll:true});
    window.scrollTo(0,0);
  }
  function score(top, bottom, a, b) {
    $("gy-top-name").textContent = top;
    $("gy-bottom-name").textContent = bottom;
    $("gy-top-score").textContent = a;
    $("gy-bottom-score").textContent = b;
  }
  function endFlight() {
    clearTimeout(serveTimer);
    clearPlan();
    court.stop();
  }
  function home() {
    if (solo || !$("gy-sideline").hidden) { solo = null; activity("rest"); }
    workouts.stop();
    endFlight();
    view("map");
  }

  // Only local play can wait for this tab. A live game follows the room clock.
  function soloDelay(callback, ms) {
    solo.next = {callback, due:performance.now() + ms};
    serveTimer = setTimeout(() => {
      solo.next = null;
      callback();
    }, ms);
  }
  function pauseSolo() {
    if (!solo) return;
    if (!solo.paused) {
      solo.paused = true;
      sound.pause(true);
      court.pause();
      if (solo.drill === rush) rush.pause();
      clearTimeout(serveTimer);
      if (solo.next) solo.next.remaining = Math.max(0, solo.next.due - performance.now());
      $("gy-paused-title").textContent = solo.drill || solo.retry ? "Practice paused" : "Match paused";
      const status = solo.bossRush ? bosses.status(solo) : solo.retry ? retry.status() :
        solo.drill ? solo.drill.status?.() ?? $("gy-ball-count").textContent :
        (solo.team ? "Us " : "You ") + solo.me + " – " + solo.pet + " " + solo.opponentName;
      $("gy-paused-note").textContent = solo.title + " · " + status;
    }
    if (invite === null && !$("gy-resume").open) $("gy-resume").showModal();
  }
  function resumeSolo() {
    if (!solo?.paused || invite !== null || document.hidden) return;
    $("gy-resume").close();
    solo.paused = false;
    if (solo.next) soloDelay(solo.next.callback, solo.next.remaining);
    sound.pause(false);
    court.resume();
    if (solo.drill === rush) rush.resume();
    const next = $("gy-lab-card").hidden ? $("gy-frame") : $("gy-lab-feed");
    next.focus({preventScroll:true});
  }
  $("gy-hold").onclick = pauseSolo;
  $("gy-continue").onclick = resumeSolo;
  $("gy-end-solo").onclick = () => solo?.retry ? endRetry() : home();
  $("gy-resume").oncancel = e => { e.preventDefault(); resumeSolo(); };
  document.addEventListener("visibilitychange", () => { if (document.hidden) pauseSolo(); });
  document.addEventListener("keydown", e => {
    if (e.code === "KeyP" && !e.repeat && !e.ctrlKey && !e.metaKey && !e.altKey) {
      if (solo?.paused) resumeSolo();
      else pauseSolo();
    }
  });

  // Match and practice share the same input, flight and cancellation paths.
  function drillHits(hits) {
    const unit = solo.drill === dailyBoss ? " pts" : solo.adaptive ? " Perfect" : hits === 1 ? " hit" : " hits";
    $("gy-hits").textContent = hits + unit;
  }
  function serveSurvival(message) {
    court.reset();
    solo.rally = 0;
    say(message);
    soloDelay(() => {
      say("");
      court.launch({...survival.feed(), from:"top", rally:0, mine:true});
    }, 1150);
  }
  function serveFrenzy(outgoing) {
    if (!outgoing) court.reset();
    solo.rally = outgoing ? outgoing.rally + 1 : 0;
    court.launch({...frenzy.feed(outgoing), from:"top", rally:solo.rally, mine:true});
  }
  function finishArcade() {
    endFlight();
    const {attempts, improved} = solo.drill.finish();
    coach.report({attempts});
    soloResults(improved);
  }
  function serveDrill() {
    if (solo.drill === rush) {
      court.reset();
      say("");
      court.launch({...rush.feed(), from:"top", rally:0, mine:true});
      return;
    }
    const shot = solo.drill.feed();
    const signature = solo.drill === signatureLab;
    court.reset(shot.startNet, !!shot.ball.kitchen);
    if (signature) court.star.sync(shot.attack ? 6 : null);
    const {ball, goal, number, total, hits, target} = shot;
    const progress = $("gy-progress");
    if (number === 1) progress.replaceChildren(...Array.from({length:total}, () => document.createElement("i")));
    progress.children[number-1].className = "gy-current";
    $("gy-ball-count").textContent = (signature ? "Try " : "Ball ") + number + "/" + total;
    $("gy-goal").textContent = goal;
    drillHits(hits);
    $("gy-target").hidden = !target;
    $("gy-target").dataset.lane = target;
    $("gy-target").style.left = (50 + target * 24) + "%";
    const lab = solo.exercise === "lab";
    function launch() {
      say("");
      court.launch({...ball, from:"top", rally:solo.adaptive ? ball.rally : 0, mine:true});
    }
    say(number === 1 && !lab && !signature ? solo.title : "");
    if (signature) signatureLab.lesson(launch);
    else if (lab && number <= 4) pickleLabLesson(shot, launch);
    else soloDelay(launch, lab ? 800 : number === 1 ? 1200 : 420);
  }
  function drillFeedback() {
    const result = solo.attempt;
    if (solo.drill === frenzy && solo.outgoing && !result.complete) {
      serveFrenzy(solo.outgoing);
      return;
    }
    court.stop();
    if (solo.drill === frenzy) {
      if (result.complete) soloDelay(finishArcade, 550);
      else soloDelay(serveFrenzy, 750);
      return;
    }
    if (solo.drill === rush) {
      say(result.message);
      sound.point(result.ok);
      soloDelay(serveDrill, 420);
      return;
    }
    $("gy-target").hidden = true;
    $("gy-progress").querySelector(".gy-current").className = result.mark || (result.ok ? "gy-good" : "gy-missed");
    drillHits(result.hits);
    say(result.message);
    sound.point(result.ok);
    soloDelay(() => {
      if (!result.complete) { serveDrill(); return; }
      if (solo.adaptive) { soloResults(result.hits === result.total); return; }
      if (solo.drill === signatureLab || solo.drill === dailyBoss) { soloResults(false); return; }
      $("gy-winner").textContent = result.hits === result.total ? "Clean sweep!" : "Drill complete";
      $("gy-summary").textContent = solo.title + " · " + result.hits + " of " + result.total +
        " on target · Best streak " + result.best;
      coach.report({attempts:result.total, exercise:solo.exercise, hits:result.hits});
      career.finish({hits:result.hits, exercise:solo.exercise});
      soloResults(result.hits === result.total);
    }, solo.exercise === "lab" || solo.drill === signatureLab ? 1500 : 1050);
  }
  function soloResults(stars) {
    say("");
    $("gy-hold").hidden = true;
    replayDrill = !!solo.drill;
    $("gy-stars").hidden = !stars;
    $("gy-reselect").hidden = !!solo.round;
    if (solo.adaptive) {
      training.finish(solo.drill);
    } else if (solo.drill === dailyBoss) {
      dailyBoss.finish();
    } else if (solo.drill === signatureLab) {
      coach.report({attempts:signatureLab.finish()});
    } else if (solo.team) {
      doubles.finish(solo, stars);
    } else if (solo.boss) {
      bosses.finish(solo, stars);
    } else if (solo.restartArcade) {
      $("gy-again").textContent = "Play again";
      $("gy-again").onclick = solo.restartArcade;
      $("gy-reselect").textContent = "Practice";
      $("gy-reselect").onclick = () => menu.open(true);
    } else if (solo.clutch) {
      clutch.finish(solo, stars);
    } else {
      const round = solo.round;
      $("gy-again").textContent = round?.league ? "View league" : round ? "View cup" :
        replayDrill ? "Repeat drill" : stars ? "Play again" : "Revenge match";
      $("gy-again").onclick = round?.league ? league.open : round ? () => cup.open(round.level) : () => startSolo(replayDrill);
      $("gy-reselect").textContent = replayDrill ? "Choose drill" : "Match setup";
      $("gy-reselect").onclick = () => menu.open(replayDrill);
    }
    if (solo.adaptive) combo.reset();
    else combo.finish(solo.drill || solo.restartArcade ? "drill" : solo.clutch ? "clutch" : "solo");
    workshop.refresh();
    $("gy-result").hidden = false;
    $("gy-again").focus({preventScroll:true});
    $("gy-solo").hidden = $("gy-tactics").hidden = $("gy-shots").hidden = true;
    solo = null;
    activity("rest");
  }
  function soloServe() {
    const atNet = solo.opponent === kitchen;
    court.reset(atNet, atNet);
    solo.rally = 0;
    const points = solo.me + solo.pet;
    sound.pressure(!solo.bossRush && Math.max(solo.me, solo.pet) === (solo.goal ?? WIN) - 1);
    let first = solo.clutch ? solo.me === solo.clutch.me : points === 0;
    if (first) sound.opening();
    if (atNet) {
      say(first ? "Kitchen Battles · first to " + solo.goal : "Dink to either corner");
    } else if (solo.team) {
      say(first ? (solo.pairCup?.stage ?? "Doubles") + " · first to " + WIN : "Switch corners after an assist");
    } else if (solo.boss) {
      const phase = solo.phase;
      say(bosses.prepare(solo, court));
      if (solo.bossRush) first = phase !== solo.phase;
    } else if (solo.clutch) {
      say(clutch.serve(solo), first ? 1250 : 800);
      sound.countdown(solo.me === WIN - 1 ? 1 : 2, true);
    } else if (first) {
      const intro = solo.round ? solo.round.stage + " · " + solo.title :
        career.isRevenge(solo) ? "Revenge match · " + solo.title : solo.title + " · first to " + WIN;
      say(intro, 1250);
    } else {
      const tips = ["Time it at the paddle", "Swipe up for a lob", "Swipe down for a dink", "Net covers dinks", "Stay back to smash lobs"];
      if (solo.tip) tips.unshift(solo.tip);
      say(solo.opponent.tip || tips[(points-1) % tips.length], 1250);
    }
    soloDelay(() => {
      say("");
      if (solo.team) { soloFlight(solo.team.serve(points)); return; }
      if (solo.canRetry) {
        solo.restartPoint = solo.opponent.checkpoint();
        solo.startEnergy = court.star.energy;
      }
      const serve = solo.boss ? bosses.serve(solo) : solo.opponent.serve();
      soloFlight({...serve, from:"top", rally:0, mine:true});
    }, first ? (solo.boss ? 2100 : 1400) : 850);
  }
  // Practice on the same court without clearing the original results,
  // Shot Coach or highlight clips. No retry enters match scoring.
  function startRetry() {
    solo = retry.begin();
    court.star.sync(solo.startEnergy);
    court.reset();
    combo.reset();
    activity("court");
    $("gy-frame").focus({preventScroll:true});
    say("Same serve · Practice only");
    soloDelay(() => {
      say("");
      soloFlight({...solo.opponent.serve(), from:"top", rally:0, mine:true});
    }, 1150);
  }
  function endRetry(won) {
    endFlight();
    combo.reset();
    say("");
    $("gy-resume").close();
    court.star.sync(null);
    const attempt = solo;
    solo = null;
    activity("rest");
    retry.finish(attempt, won);
    if (won !== undefined) sound.point(won, won);
  }
  $("gy-retry-play").onclick = $("gy-retry-again").onclick = startRetry;
  $("gy-retry-back").onclick = retry.back;

  function showReservation() {
    if (pairs.entered(ME)) pairs.open();
    else if (tournament.entered(ME)) tournament.open();
    else return false;
    return true;
  }
  function play() {
    if (solo?.retry) { endRetry(); return; }
    if (solo) { home(); return; }
    if (match && $("gy-result").hidden) { showMatch(); return; }
    if (showReservation()) return;
    startSolo(false);
  }
  function arcade(title, drill) {
    return function restartArcade() { beginSolo({title, drill, restartArcade}); };
  }
  $("gy-rush-play").onclick = arcade("Target Rush", rush);
  $("gy-frenzy-play").onclick = arcade("Rally Frenzy", frenzy);
  $("gy-survival-play").onclick = arcade("Survival", survival);
  function startSolo(practice, round, challenge) {
    beginSolo(practice ? menu.practice() : {...menu.match(round || challenge), round, clutch:challenge,
      singles:!challenge, canRetry:!round && !challenge,
      me:challenge?.me ?? 0, pet:challenge?.pet ?? 0, best:0, rally:0, returns:0, perfect:0});
  }
  function beginSolo(game) {
    if (showReservation()) return;
    solo = game;
    solo.opponentName = solo.team ? solo.pairCup?.name ?? "Crowns" : solo.boss?.name ?? root.dataset.pet;
    view("court");
    if (solo.singles || solo.bossRush) court.star.sync(0);
    if (solo.team) doubles.mount(solo.pairCup);
    else if (solo.boss) court.player("top", "boss", solo.boss.art);
    else court.player("top", root.dataset.kind, myArt);
    court.player("bottom", "cat", "");
    score(solo.opponentName, solo.team ? "Us" : "You", solo.pet ?? 0, solo.me ?? 0);
    activity("court");
    if (solo.restartArcade) solo.drill?.begin();
    if (solo.drill === survival) serveSurvival("5 Perfect hits in a row = +1 life");
    else if (solo.drill === frenzy) serveFrenzy();
    else if (solo.drill) serveDrill();
    else soloServe();
  }
  $("gy-solo").onclick = $("gy-pickle").onclick = play;
  $("gy-done").onclick = () => {
    if (!$("gy-pairs-next").hidden) pairs.pass();
    home();
  };
  function soloFlight(ball) {
    if (solo.team) {
      solo.rally = ball.rally;
      doubles.update(solo.team, ball);
    }
    if (solo.retry) retry.track(ball, solo.returns);
    else if (!solo.drill) highlights.record(solo.bossRush ? {...ball, boss:solo.boss} : ball);
    court.launch(ball);
  }
  function returnBall(input, rally, origin) {
    if (input) {
      const cue = {save:"Clutch save!", perfect:"Perfect!", great:"Great!", good:"Good!",
        weak:input.delta < 0 ? "Early" : "Late"}[input.play.quality];
      say(cue, 480, true);
    }
    if (solo) {
      if (solo.drill === rush && !rush.inTime()) { finishArcade(); return; }
      const run = solo.adaptive ? 0 : combo.contact(input);
      if (!solo.retry && !solo.adaptive) coach.record(input, solo.drill ? null : highlights.latest());
      if (solo.drill === survival) {
        if (!input) {
          const remaining = survival.miss();
          if (remaining) serveSurvival(remaining);
          else finishArcade();
          return;
        }
        if (survival.hit(run)) say("+1 life!", 700, true);
      } else if (solo.drill) {
        solo.attempt = solo.drill.judge(input);
        if (solo.drill === signatureLab) court.star.sync(null);
        if (!input) { solo.outgoing = null; drillFeedback(); return; }
      } else {
        if (!input) {
          const save = solo.team?.miss();
          if (save) soloFlight(save);
          else soloPoint(false);
          return;
        }
        court.star.credit(input, rally);
        solo.returns++;
        if (input.perfect) solo.perfect++;
      }
      solo.rally = rally + 1;
      const outgoing = {...input.play, origin, lane:input.lane, rally:solo.rally};
      if (solo.drill === survival || solo.drill === frenzy || solo.drill === signatureLab) solo.outgoing = outgoing;
      if (solo.team) { soloFlight(solo.team.hit(outgoing)); return; }
      const chase = solo.opponent?.chase(outgoing);
      soloFlight({...outgoing, from:"bottom", alreadyHit:true, chase,
        pace:solo.drill === rush ? .48 : solo.drill ? .65 : 1});
    } else if (playing()) {
      // Start the return at contact. The room still decides whether the hit counts.
      const fault = match.classic && input?.play.quality === "weak" && !input.play.special &&
        (input.choice === "dink" || input.choice === "drop" || (input.choice === "auto" && input.lane));
      if (input && !fault) {
        const ball = {...input.play, origin, lane:input.lane, rally:rally + 1};
        if (match.teams) {
          Object.assign(ball, pairs.predict(match, input.lane, input.play));
          // Only the team prediction knows whether contact spent a shared drive.
          if (ball.special === "sync") sound.release("sync", origin);
        }
        if (match.tempo != null) Object.assign(ball, pickleExchange(match, ball));
        if (match.classic) ball.cord = !!(input.choice === "dink" && !ball.special && ball.quality === "good" && match.fast);
        localHit = {input, ball:{id:match.id, shot:match.shot + 1, ...ball}};
        const timing = match.kitchen ? kitchen.flight(ball, match.kitchen, true) : {flightMs:match.boss?.return_ms};
        court.launch({...ball, from:"bottom", alreadyHit:true, ...timing});
      }
      post(input ? "hit" : "miss", {match:match.id, shot:match.shot, rally,
        lane:input?.lane ?? 0, fast:!!input?.perfect, quality:input?.play.quality,
        choice:input?.choice, spin:input?.play.spin, net:input?.play.net, powered:!!input?.play.special});
    }
  }
  function arrival(unreachable, scrambling, lane) {
    if (!solo) return; // live returns are driven by the room stream
    if (solo.drill === survival) {
      court.launch({...survival.feed(solo.outgoing), from:"top", rally:++solo.rally, mine:true});
      return;
    }
    if (solo.drill === signatureLab && solo.attempt.setup) {
      soloFlight(signatureLab.reply(solo.outgoing));
      return;
    }
    if (solo.drill) { drillFeedback(); return; }
    if (unreachable) { sound.miss(true, lane); soloPoint(true); return; }
    if (solo.team) { soloFlight(solo.team.next(scrambling)); return; }
    soloFlight({...solo.opponent.reply(scrambling), from:"top", rally:++solo.rally, mine:true});
  }
  function soloPoint(won) {
    if (solo.retry) { endRetry(won); return; }
    endFlight();
    if (solo.team) $("gy-pair-hud").hidden = true;
    if (solo.opponent === kitchen) kitchen.point();
    // Include Clutch's seeded score. Boss Rush uses lives instead of an opposing score.
    if (!solo.bossRush) solo.deficit = Math.max(solo.deficit || 0, solo.pet - solo.me);
    solo[won ? "me" : "pet"]++;
    solo.best = Math.max(solo.best, solo.rally);
    if (!solo.clutch && !solo.boss && !solo.team && !solo.restartArcade) sessionBest.set(solo.title, Math.max(sessionBest.get(solo.title) || 0, solo.best));
    score(solo.opponentName, solo.team ? "Us" : "You", solo.pet, solo.me);
    const final = solo.bossRush ? bosses.complete(solo) : Math.max(solo.me, solo.pet) >= (solo.goal ?? WIN);
    if (final) {
      const scoreline = solo.title + " · " + solo.me + "–" + solo.pet;
      coach.report({attempts:solo.returns + (solo.team?.totals.misses ?? solo.pet - (solo.clutch?.pet ?? 0)),
        lostToSpinMaster:!won && solo.style === "spin"});
      if (solo.opponent === kitchen) {
        kitchen.finish(solo, won);
      } else if (solo.clutch) {
        $("gy-summary").textContent = solo.clutch.name + " · " + scoreline;
      } else if (!solo.boss && !solo.team) {
        const result = solo.round ? (solo.round.league ? league : cup).finish(solo.round, solo.me, solo.pet) :
          won ? "You win!" : solo.opponentName + " wins!";
        $("gy-winner").textContent = result ?? "League already updated";
        $("gy-summary").textContent = scoreline + " · Best rally " + solo.best +
          " · Session best " + sessionBest.get(solo.title) +
          (solo.returns ? " · Perfect hits " + solo.perfect + "/" + solo.returns : "");
        const revenge = result && career.finish({won, style:solo.style, level:solo.level, score:[solo.me, solo.pet],
          returns:solo.returns, perfect:solo.perfect, best:solo.best});
        if (revenge && !solo.round) $("gy-winner").textContent = "Revenge win!";
      }
      if (!won && solo.restartPoint) retry.offer(solo);
      const game = solo;
      soloResults(won);
      // Doubles finalizes its draw inside soloResults. A league title can survive a final loss.
      const title = game.round?.champion || game.pairCup?.champion;
      highlights.finish(won, $("gy-again"), () => {
        if (won || title) victory.show(won ? game.deficit : 0, title);
      }, {title, deficit:won ? game.deficit : 0});
      return;
    }
    highlights.point();
    sound.point(won, false, solo.bossRush ? null : {scorer:won, a:solo.me, b:solo.pet});
    if (solo.bossRush) say(bosses.point(solo, won));
    else say(won ? (solo.team ? "Team point!" : "Point to you!") : "Late · point to " + solo.opponentName);
    soloDelay(soloServe, 1100);
  }

  // A shot number never resets between points. Keep a local reference clock for
  // spectators returning from the map without asking the server to replay a shot.
  const bottomId = () => playing() ? ME : match.b;
  let receivedAt = 0, rematchId = null, rematchTimer, applauseTimer, cheerTimer;
  function receive(m) {
    match = m;
    receivedAt = performance.now();
  }
  function classicScore() {
    const first = match.teams ? pairs.same(match, match.server, match.a) : match.server === match.a;
    return first ? [match.score[match.a], match.score[match.b]] : [match.score[match.b], match.score[match.a]];
  }
  function matchPoint() {
    if (match.classic) {
      const [serving, receiving] = classicScore();
      return serving >= 10 && serving > receiving;
    }
    return !match.coop && Math.max(match.score[match.a], match.score[match.b]) === (match.kitchen ? KITCHEN : WIN) - 1;
  }
  function liveLabel() {
    if (match.boss) {
      if (match.turn === null) return coop.opponent(match).name;
      if (playing()) return match.turn === ME ? "Your shot" : "Partner";
      return match.turn === match.a ? "Left" : "Right";
    }
    if (match.coop) return match.rush ? "RUSH" : "CO-OP";
    if (match.kitchen) return matchPoint() ? "MATCH POINT" : "KITCHEN";
    if (match.clutch) return "LIVE CLUTCH";
    if (matchPoint()) return "MATCH POINT";
    if (match.classic) return "CLASSIC";
    if (match.tournament) return match.tournament === 3 ? "FINAL" : "SEMI " + match.tournament;
    return match.king ? "KING · " + king.streak : "LIVE";
  }
  function liveScore() {
    const [a, b] = match.teams ? pairs.scores(match) :
      [bottomId() === match.a ? match.b : match.a, bottomId()];
    const label = id => match.king && id === king.holder ? "♛ " + nameOf(id) : nameOf(id);
    if (match.teams) score(pairs.name(match, a), pairs.name(match, b), match.score[a], match.score[b]);
    else if (match.coop) coop.live(match, a, b);
    else score(label(a), label(b), match.score[a], match.score[b]);
    if (match.rush) rush.shared(match, receivedAt, b, match.turn === ME ? "" : nameOf(match.turn));
    $("gy-on-air").textContent = match.rotation ? rotation.live(match) : match.series ? showdown.live(match, a, b) : liveLabel();
    if (match.teams) pairs.cue(match);
    if (match.classic) {
      const topServes = match.teams ? pairs.same(match, match.server, a) : match.server === a;
      $("gy-live").dataset.serving = topServes ? "top" : "bottom";
      const call = classicScore();
      if (match.teams) call.push(match.service);
      $("gy-games").hidden = false;
      $("gy-games").textContent = call.join("–");
      $("gy-games").setAttribute("aria-label", nameOf(match.server) + " serving · " + call.join(" – "));
    }
    if (match.kitchen && playing()) kitchen.live(match, ME);
    $("gy-live").classList.toggle("gy-decider", matchPoint());
    $("gy-cheers").textContent = match.cheers;
    $("gy-turn").textContent = (match.turn === null ? coop.opponent(match).name : nameOf(match.turn)) + " to return";
    $("gy-high").textContent = match.rush ? "Team best · " + match.previous_best + " pts" : "Best rally · " + match.longest;
  }
  function pauseLive(message) {
    combo.breakRun();
    endFlight();
    localHit = null;
    $("gy-countdown").hidden = true;
    if (match?.rush) rush.pause();
    $("gy-on-air").textContent = "PAUSED";
    $("gy-turn").textContent = "Match paused";
    say(message);
  }
  // Only use the space of inactive shot buttons. A call is optional and
  // applies to the next exchange, never to a receiver already in flight.
  const planBar = $("gy-plan");
  const serveTargets = ["wide", "body", "tee"];
  const signals = {middle:"Partner in", line:"You take middle", switch:"Switch sides"};
  let closeServe;
  function clearPlan() {
    clearTimeout(closeServe);
    planBar.hidden = true;
  }
  function renderPlan() {
    clearPlan();
    if (!playing() || match.tempo == null || match.away.length || $("gy-live").hidden) return;
    const left = -match.elapsed - (performance.now() - receivedAt);
    const serving = match.rally === 0 && match.server === ME && left > 250;
    if (!serving && !(match.teams && match.turn !== ME && pairs.same(match, match.turn, ME) &&
        !match.cover_locked)) return;
    const current = serving ? match.serve_aim : match.signal;
    planBar.setAttribute("aria-label", serving ? "Optional serve placement" : "Call your coverage for the next ball");
    for (const btn of planBar.children) {
      btn.hidden = serveTargets.includes(btn.dataset.plan) !== serving;
      btn.disabled = !!current;
      btn.setAttribute("aria-pressed", String(current === btn.dataset.plan));
    }
    planBar.hidden = false;
    if (serving) closeServe = setTimeout(clearPlan, left - 250);
  }
  for (const btn of planBar.children) btn.onclick = async () => {
    if (planBar.hidden || btn.hidden || !playing()) return;
    const {id, shot} = match;
    for (const item of planBar.children) item.disabled = true;
    if (!await post("plan", {match:id, shot, option:btn.dataset.plan}) &&
        match?.id === id && match.shot === shot) renderPlan();
  };
  let introducedMatch;
  function liveShot() {
    court.star.sync(match.energy?.[ME] ?? null);
    $("gy-rally").textContent = match.rally;
    if (match.away.length) {
      pauseLive("Waiting for " + match.away.map(nameOf).join(" and ") + " to reconnect…");
      return;
    }
    const {id, shot, rally, turn, origin, lane, style, source, target, net, receiver_net} = match;
    renderPlan();
    if (match.signal && turn === ME) say(signals[match.signal], 850, true);
    if (shot === 1 && id !== introducedMatch && match.elapsed + performance.now() < receivedAt) {
      introducedMatch = id;
      sound.opening();
    }
    sound.pressure(matchPoint());
    const boss = match.boss;
    const bottom = match.teams ? pairs.same(match, match.hitter, bottomId()) :
      boss ? turn === null : turn !== bottomId();
    const sign = boss || bottom ? 1 : -1;
    clearTimeout(serveTimer);
    const predicted = localHit?.ball, input = localHit?.input;
    localHit = null;
    // A matching echo must not restart the animation, bounce or contact sound.
    const own = bottom && (!match.teams || match.hitter === ME) && predicted?.id === id && predicted.shot === shot;
    const ball = {from:bottom ? "bottom" : "top", origin:origin * sign, lane:lane * sign,
      rally, style, quality:match.quality, spin:match.spin, special:match.special, source, target, net, receiver_net,
      teamSave:match.team_save};
    if (match.tempo != null) {
      Object.assign(ball, {tempo:match.tempo, running:match.running, soft_reset:match.soft_reset,
        cord:match.cord, drop:match.drop, serve_aim:match.serve_aim});
      if (!match.teams && !rally) court.serveStance(ball.from, ball.origin);
    }
    if (match.kitchen) Object.assign(ball, kitchen.flight(ball, match.kitchen));
    if (match.teams) {
      if (match.rotation || match.classic) ball.lineup = replayLineup;
      ball.hitter = pairs.role(match, match.hitter);
      ball.receiver = pairs.role(match, turn);
      ball.guard = match.guard;
      ball.supportNet = pairs.supportNet(match, match.hitter, match.guard);
    }
    if (boss) {
      const partner = boss.player === bottomId() ? "bottom" : "partner";
      Object.assign(ball, {battleShot:shot, boss:coop.opponent(match), hitter:bottom ? partner : "top", receiver:bottom ? "top" : partner,
        flightMs:bottom ? boss.return_ms : boss.flight_ms, signature:bottom ? "" : boss.attack});
    }
    // Record confirmed shots, including a local return whose animation already started.
    const incoming = highlights.latest();
    const liveServe = match.tempo != null && !rally;
    if (!liveServe) highlights.record(ball);
    if (own && match.teams && predicted.guard !== ball.guard) {
      court.confirmCoverage(ball.guard, ball.supportNet);
      Object.assign(predicted, {guard:ball.guard, supportNet:ball.supportNet});
    }
    const confirmed = match.teams ? {...match, hitter:ball.hitter, receiver:ball.receiver, supportNet:ball.supportNet} : match;
    if (own && Object.keys(predicted).every(key => predicted[key] === confirmed[key])) {
      if (match.special === "sync") Object.assign(input.play, {special:"sync", style:"drive"});
      if (match.soft_reset) input.play.soft_reset = true;
      coach.record(input, match.coop ? null : incoming);
      combo.contact(input);
      return;
    }
    // A return from a different tab cannot extend this tab's run.
    if (playing() && bottom && rally && (!match.teams || match.hitter === ME) && (!boss || boss.player === ME)) combo.breakRun();
    if (bottom && match.team_save) court.star.cancel();
    function launch() {
      if (match?.id !== id || match.shot !== shot || $("gy-live").hidden) return;
      const elapsed = match.elapsed + performance.now() - receivedAt;
      if (elapsed < -5) {
        if ((match.series?.length || match.rotation?.games.length) && elapsed < -1800) {
          if (match.rotation) rotation.intermission(match);
          else showdown.intermission(match, bottomId());
          serveTimer = setTimeout(launch, Math.ceil(-elapsed - 1800));
          return;
        }
        $("gy-countdown").removeAttribute("data-break");
        const step = Math.min(3, Math.ceil(-elapsed / 600));
        $("gy-countdown").hidden = false;
        $("gy-tick").textContent = step;
        $("gy-serve").textContent = rally ? "Resume rally" :
          boss ? coop.opponent(match).name + " serves" : match.server === ME ? "You serve" : nameOf(match.server) + " serves";
        sound.countdown(step, matchPoint() || match.series?.length === 2 || match.rotation?.games.length === 2);
        serveTimer = setTimeout(launch, Math.ceil(-elapsed - (step - 1)*600));
        return;
      }
      $("gy-countdown").hidden = true;
      if (liveServe) {
        // A placement can arrive during the countdown. Capture the actual serve once.
        ball.lane = match.lane * sign;
        ball.serve_aim = match.serve_aim;
        highlights.record(ball);
      }
      // The receiving device always gets a full local timing window.
      court.launch({...ball, mine:turn === ME, syncReady:!!match.teams && turn === ME && pairs.charged(match),
        elapsed:turn === ME ? 0 : Math.max(0, elapsed), alreadyHit:own});
    }
    launch();
  }
  function setLineup(m) {
    const half = (m.formation || m.teams)?.some(team => team[0] === bottomId()) ? -1 : 1;
    if (m.teams) court.doubles(half);
    if (m.boss) court.doubles(bottomId() === m.a ? -1 : 1, true);
    const seats = [];
    for (const id of players(m)) {
      const p = people.get(id);
      if (!p) continue;
      const side = m.teams ? pairs.role(m, id) : id === bottomId() ? "bottom" : m.boss ? "partner" : "top";
      court.player(side, p.kind, "");
      const seat = {side, kind:p.kind, art:""};
      seats.push(seat);
      artFor(p).then(svg => {
        seat.art = svg;
        if (match?.id === m.id && match.rotation?.games.length === m.rotation?.games.length &&
            (!m.formation || match.formation[0][0] === m.formation[0][0] && match.formation[1][0] === m.formation[1][0]))
          court.player(side, p.kind, svg);
      });
    }
    // A replay may come from a game with a different partner and court half.
    replayLineup = m.rotation || m.formation ? () => {
      court.doubles(half);
      for (const seat of seats) court.player(seat.side, seat.kind, seat.art);
    } : null;
  }
  function showMatch(keepRally = false) {
    endFlight();
    solo = null;
    workouts.stop(false);
    const m = match;
    view("court", keepRally);
    if (m.clutch) $("gy-court-panel").dataset.liveClutch = "";
    if (m.coop) document.querySelector(".gy-score").hidden = true;
    setLineup(m);
    $("gy-live").hidden = false;
    $("gy-sideline").hidden = !!playing();
    $("gy-bracket-watch").hidden = !m.tournament;
    $("gy-king-watch").hidden = !!(m.tournament || m.teams);
    if (!playing()) activity("watching");
    liveScore();
    if (m.rotation && m.elapsed < 0) say(rotation.partner(m), 1700);
    else if (m.shot === 1 && m.elapsed + performance.now() - receivedAt < 0) {
      if (m.classic) say("Serve to score · Win by two", 1300);
      else if (m.teams) say(m.series ? "Doubles Showdown · Best of 3" : "Live Doubles · First to " + WIN, 1300);
      else if (m.boss) say("Take turns · Perfect hits deal 2!", 1600);
      else if (m.rush) say(m.previous_best ? "Beat " + m.previous_best + " pts together!" : "Aim for the glowing target!", 1600);
      else if (m.coop) say("Keep the rally going together!", 1400);
      else if (m.tournament) say((m.tournament === 3 ? "Final" : "Semifinal " + m.tournament) + " · First to " + WIN, 1400);
      else if (m.series) say("Showdown · First to two games", 1400);
      else if (m.kitchen) say("Kitchen Battles · First to " + KITCHEN, 1300);
      else if (m.clutch) say("One rally wins!", 1300);
      else say(playing() ? "First to " + WIN + " · watch the ring" : nameOf(m.a) + " and " + nameOf(m.b) + " are playing.", 1400);
    }
    court.reset(myPosition(m), !!m.kitchen);
    liveShot();
  }
  $("gy-forfeit").onclick = () => playing() ? post("forfeit", {match:match.id}) : home();
  $("gy-cheer").onclick = () => {
    if (!match || playing()) return;
    $("gy-cheer").disabled = true;
    post("cheer", {match:match.id});
    cheerTimer = setTimeout(() => { cheerTimer = null; $("gy-cheer").disabled = false; }, 3200);
  };
  function clearLive() {
    clearPlan();
    kitchen.reset();
    showdown.clear();
    delete $("gy-live").dataset.serving;
    $("gy-games").removeAttribute("aria-label");
    rotation.clear();
    liveRivals.clear();
    medals.close();
    awards.clear();
    pairs.clear();
    $("gy-bracket-next").hidden = true;
    localHit = null;
    $("gy-stats").hidden = $("gy-countdown").hidden = true;
    clearTimeout(cheerTimer);
    clearTimeout(applauseTimer);
    clearTimeout(rematchTimer);
    cheerTimer = null;
    $("gy-live").hidden = $("gy-sideline").hidden = $("gy-applause").hidden = true;
    $("gy-king-next").hidden = $("gy-rematch").hidden = $("gy-finals").hidden = true;
    $("gy-again").hidden = false;
    rematchId = null;
    rematchMode = {};
    coop.clear();
  }
  function offerRematch() {
    const btn = $("gy-rematch");
    btn.hidden = !rematchId || !people.has(rematchId) || !!match || blocked(rematchId);
    btn.disabled = false;
    btn.textContent = rematchMode.coop ? "Team up again" : liveRivals.decider(rematchId) ? "Play the decider" :
      rematchMode.showdown ? "New series" :
      rematchMode.classic ? "Classic rematch" : rematchMode.kitchen ? "Kitchen rematch" : rematchMode.clutch ? "Clutch rematch" : "Rematch";
  }
  $("gy-rematch").onclick = async () => {
    const id = rematchId;
    if (!id || match) return;
    $("gy-rematch").disabled = true;
    $("gy-rematch").textContent = "Waiting for reply…";
    const sent = await post("challenge", {to:id, ...rematchMode, card:cards.outgoing()});
    if (rematchId !== id) return;
    if (!sent) { offerRematch(); return; }
    rematchTimer = setTimeout(() => {
      offerRematch();
      say("Rematch invitation expired.", 2200);
    }, 60000);
  };
  function showResults(ev) {
    endFlight();
    clearLive();
    combo.breakRun();
    const m = ev.match;
    const other = ev.winner === m.a ? m.b : m.a;
    const won = m.rotation ? ev.reason === "points" && m.rotation.standings.some(row => row.id === ME && row.rank === 1) :
      m.teams ? pairs.same(m, ME, ev.winner) : ME === ev.winner;
    const lost = m.rotation ? players(m).includes(ME) && !won : m.teams ? pairs.same(m, ME, other) : ME === other;
    $("gy-tactics").hidden = $("gy-shots").hidden = $("gy-forfeit").hidden = $("gy-again").hidden = true;
    $("gy-stars").hidden = ev.reason !== "points" || lost;
    $("gy-result").hidden = false;
    say("");
    if (!m.king && !m.tournament && !m.teams && ev.reason !== "left" && [m.a,m.b].includes(ME)) rematchId = ME === m.a ? m.b : m.a;
    rematchMode = {...singlesFlags(m), coop:m.coop, rush:!!m.rush,
      boss:!!m.boss && !m.boss.stage, boss_rush:!!m.boss?.stage};
    offerRematch();
    if (m.coop) {
      if (m.rush) {
        rush.reset();
        $("gy-target").hidden = true;
        $("gy-rally-label").hidden = false;
      }
      const record = coop.finish(m, ev.reason);
      if (m.boss && ev.reason === "defeated" && [m.a, m.b].includes(ME)) victory.show();
      ($("gy-rematch").hidden ? $("gy-done") : $("gy-rematch")).focus({preventScroll:true});
      highlights.team();
      sound.point(record);
      return;
    }
    const [top, bottom] = m.teams ? pairs.scores(m) : ME === m.a ? [m.b, m.a] : [m.a, m.b];
    const label = id => m.teams ? pairs.name(m, id) : nameOf(id);
    score(label(top), label(bottom), m.score[top], m.score[bottom]);
    const title = nameOf(ev.winner) + (ev.winner === ME ? " won!" : " wins!");
    $("gy-winner").textContent = title;
    const finals = $("gy-finals");
    finals.hidden = false;
    finals.firstElementChild.textContent = label(top);
    finals.querySelector("strong").textContent = m.score[top] + " – " + m.score[bottom];
    finals.lastElementChild.textContent = label(bottom);
    if (m.kitchen) {
      $("gy-winner").textContent = ev.reason !== "points" ? "Kitchen Battle ended" :
        won ? "Kitchen victory!" : nameOf(ev.winner) + " wins at the net!";
    }
    if (m.clutch) {
      $("gy-winner").textContent = ev.reason !== "points" ? "Live Clutch ended" :
        won ? "Clutch win!" : nameOf(ev.winner) + " wins Clutch!";
    }
    if (m.series) showdown.result(ev, top, bottom);
    const stats = $("gy-stats");
    const count = (id, key) => key === "total" ? Object.values(m.stats[id]).reduce((a,b) => a+b, 0) : m.stats[id][key];
    function total(id, key) {
      if (key === "sync") return m.chemistry?.[id].drives ?? 0;
      if (!m.teams) return count(id, key);
      const team = m.teams[id === m.a ? 0 : 1];
      return team.reduce((sum, uid) => sum + count(uid, key), 0);
    }
    for (const row of stats.children) {
      const left = total(top, row.dataset.stat), right = total(bottom, row.dataset.stat);
      row.firstElementChild.textContent = left;
      row.lastElementChild.textContent = right;
      row.firstElementChild.classList.toggle("gy-lead", left > right);
      row.lastElementChild.classList.toggle("gy-lead", right > left);
      row.hidden = row.dataset.stat !== "total" && !(left || right);
    }
    stats.hidden = !m.longest;
    const reason = ev.reason === "points" ? "" : ev.reason === "left" ? "Player disconnected · " : "Forfeit · ";
    $("gy-summary").textContent = reason + "Best rally " + m.longest + " · " +
      m.cheers + (m.cheers === 1 ? " cheer" : " cheers");
    if (m.king) {
      $("gy-king-next").hidden = false;
      const n = ev.king.streak;
      $("gy-summary").textContent = reason + "King of the Court · " + n + (n === 1 ? " win" : " wins");
    }

    if (m.tournament) {
      $("gy-bracket-next").hidden = false;
      $("gy-result").dataset.series = "";
      const final = m.tournament === 3;
      if (final) $("gy-winner").textContent = ev.reason !== "points" ? "Final cancelled" :
        ev.winner === ME ? "Court Crown champion!" : nameOf(ev.winner) + " wins the Crown!";
      $("gy-summary").textContent = reason + (final ? "Final" : "Semifinal " + m.tournament) + " · Best rally " + m.longest;
    }
    if (m.teams) {
      $("gy-pairs-next").hidden = false;
      pairs.refill.view(false);
      $("gy-result").dataset.series = "";
      if (m.rotation) rotation.result(m, ev.reason === "points");
      else if (!m.series) $("gy-winner").textContent = label(ev.winner) + " wins!";
      const contribution = !players(m).includes(ME) ? "Live Doubles" :
        ev.reason === "points" && !count(ME, "total") && !m.misses[ME] ? "No balls came your way" :
        "You returned " + count(ME, "total");
      $("gy-summary").textContent = reason + contribution + " · Best rally " + m.longest;
    }
    if (ev.reason === "points" && m.classic && m.last.reason !== "miss") {
      $("gy-summary").prepend((m.last.reason === "net" ? "Net" : "Out") + " · ");
    }
    const focus = !$("gy-refill-open").hidden ? $("gy-refill-open") :
      m.teams ? $("gy-pairs-next") : m.tournament ? $("gy-bracket-next") :
      m.king ? $("gy-king-next") : $("gy-rematch").hidden ? $("gy-done") : $("gy-rematch");
    focus.focus({preventScroll:true});
    if (ev.reason === "points") {
      awards.show(m.awards);
      liveRivals.result(ev);
      if (players(m).includes(ME)) {
        combo.finish("live");
        const returns = count(ME, "total");
        const rival = ME === m.a ? m.b : m.a;
        // Both sides start Live Clutch one point from winning. Only the final miss counts.
        const misses = m.tactics ? m.tactics[ME].misses : m.clutch ? Number(lost) : m.teams ? m.misses[ME] :
          (m.series || [m.score]).reduce((n, game) => n + game[rival], 0);
        coach.report({attempts:returns + misses, returns, defense:m.tactics?.[ME]});
        if (!m.clutch && !m.kitchen) {
          career.finish({liveId:ev.result_id, liveCup:m.tournament === 3, won, returns,
            noOpportunity:!!m.teams && returns === 0 && misses === 0,
            perfect:m.perfect?.[ME] ?? 0, best:m.longest});
          workshop.refresh();
        }
      }
      const title = !!(m.rotation || m.series || m.tournament === 3);
      const deficit = m.rotation ? 0 : m.deficit?.[ev.winner];
      const partner = won && !m.rotation && m.teams?.flat().find(id => id !== ME && pairs.same(m, id, ME));
      highlights.finish(!lost, focus, () => {
        if (won && m.clutch) $("gy-clutch-sparks").hidden = false;
        if (won) victory.show(deficit, m.tournament === 3 ? "live" : title, partner && people.has(partner) && artFor(people.get(partner)));
      }, {title:!lost && title, deficit});
    }
  }
  function closeInvite() {
    clearTimeout(inviteTimer);
    $("gy-invite").hidden = true;
    cards.clear();
    invite = null;
    if (solo?.paused) pauseSolo();
  }
  $("gy-accept").onclick = () => {
    if (invite !== null) post("accept", {from:invite, ...inviteMode});
    closeInvite();
  };
  $("gy-decline").onclick = () => {
    if (invite !== null) post("decline", {from:invite});
    closeInvite();
  };
  function best(b) {
    const el = $("gy-best");
    el.hidden = !b?.rally || b.day !== root.dataset.today;
    if (!el.hidden) el.textContent = "Longest rally today · " + b.rally + " (" + b.by.map(nameOf).join(" and ") + ")";
  }
  const handlers = {
    records_changed(ev) {
      liveRivals.sync(ev.archive);
      drawPeople();
      if (rematchId && !$("gy-rematch").disabled) offerRematch();
    },
    snapshot(ev) {
      liveRivals.sync(ev.archive);
      people.clear();
      ev.people.forEach(p => people.set(p.id, p));
      const wasLive = !$("gy-live").hidden;
      if (ev.match) closeInvite();
      const stayedOnMap = match && root.dataset.view === "map";
      const sameMatch = wasLive && match?.id === ev.match?.id;
      receive(ev.match);
      king.sync(ev.king);
      tournament.sync(ev.tournament);
      pairs.sync(ev.pairs);
      coop.record(ev.coop_best);
      best(ev.best);
      if (match && (playing() || wasLive || (root.dataset.view === "map" && !stayedOnMap))) showMatch(sameMatch);
      else if (wasLive) home();
      else drawPeople();
    },
    partner(ev) {
      if (!match && !solo && invite === null && !workouts.active()) pairs.promptPartner(ev);
    },
    pairs(ev) {
      pairs.sync(ev.pairs, ev.departed);
      if (invite !== null && pairs.blocked(invite)) closeInvite();
      if (pairs.called()) { review.close(); liveRivals.close(); highlights.stop(); }
      if (rematchId && !$("gy-result").hidden) offerRematch();
      drawPeople();
    },
    tournament(ev) {
      tournament.sync(ev.tournament);
      if (invite !== null && tournament.blocked(invite)) closeInvite();
      if (tournament.called()) highlights.stop();
      if (rematchId && !$("gy-result").hidden) offerRematch();
      drawPeople();
    },
    king(ev) {
      if (invite !== null && (ev.king.call || ev.king.line.includes(ME) || ev.king.line.includes(invite))) closeInvite();
      if (ev.king.call && ev.king.line.slice(0, 2).includes(ME)) highlights.stop();
      king.sync(ev.king, ev.expired);
      if (rematchId && !$("gy-result").hidden && (blocked(rematchId) || $("gy-rematch").hidden)) {
        clearTimeout(rematchTimer);
        offerRematch();
      }
      drawPeople();
    },
    enter(ev) { people.set(ev.person.id, ev.person); drawPeople(); },
    exit(ev) {
      people.delete(ev.id);
      if (invite === ev.id) closeInvite();
      if (rematchId === ev.id) {
        clearTimeout(rematchTimer);
        offerRematch();
      }
      drawPeople();
    },
    activity(ev) {
      const p = people.get(ev.id);
      if (p) { p.activity = ev.activity; drawPeople(); }
    },
    challenge(ev) {
      if (ev.to !== ME || match) return;
      training.close();
      king.close();
      tournament.close();
      pairs.close();
      coop.close();
      $("gy-mixer").close();
      $("gy-setup").close();
      $("gy-records").close();
      $("gy-league").close();
      $("gy-cup").close();
      $("gy-clutch").close();
      $("gy-bosses").close();
      $("gy-dboss").close();
      weekly.close();
      liveRivals.close();
      medals.close();
      $("gy-awards").close();
      trophies.close();
      cards.close();
      $("gy-doubles").close();
      $("gy-frenzy").close();
      $("gy-kitchen").close();
      $("gy-signature-lab").close();
      $("gy-workshop").close();
      review.close();
      $("gy-coach").close();
      highlights.stop();
      workouts.pause();
      invite = ev.from;
      inviteMode = {...singlesFlags(ev), coop:!!ev.coop, rush:!!ev.rush, boss:!!ev.boss, boss_rush:!!ev.boss_rush};
      $("gy-resume").close();
      pauseSolo();
      $("gy-accept").textContent = ev.coop ? "Team up" : ev.classic ? "Play Classic 11" : ev.kitchen ? "Play Kitchen" :
        ev.clutch ? "Play Clutch" : ev.showdown ? "Play best of 3" : "Play";
      $("gy-invite-text").textContent = nameOf(invite) + (ev.classic ?
        " challenges you to Classic 11. Serve to score, win by two. Weak sideline hits go out and weak soft shots hit the net." : ev.kitchen ?
        " challenges you to a Kitchen Battle. First to " + KITCHEN + ". Switch corners to set up a smash." : ev.clutch ?
        " challenges you to Live Clutch at " + showdown.tie + ". One rally wins. You receive." : ev.showdown ?
        " challenges you to a Showdown. Win two games to " + WIN + " points." : ev.boss_rush ?
        " invites you to Co-op Boss Rush. Beat Ember, Pip and Astra with three shared lives!" : ev.boss ?
        " invites you to Co-op Boss Battle. Take turns against Ember with three shared lives!" : ev.rush ?
        " invites you to Co-op Target Rush. Hit glowing targets together for 60 seconds!" : ev.coop ?
        " invites you to Co-op Rally Challenge. Share three lives and beat the room record together!" :
        invite === rematchId && !Object.values(rematchMode).some(Boolean) ? " wants a rematch." : " challenges you to pickleball.");
      cards.receive(ev.card, people.get(invite));
      $("gy-invite").hidden = false;
      $("gy-accept").focus();
      clearTimeout(inviteTimer);
      inviteTimer = setTimeout(closeInvite, 60000);
    },
    declined(ev) {
      if (ev.from !== ME) return;
      if (rematchId === ev.to) {
        clearTimeout(rematchTimer);
        offerRematch();
      }
      say(nameOf(ev.to) + " can't play right now.", 2500);
    },
    match(ev) {
      king.close();
      tournament.close();
      pairs.close();
      coop.close();
      closeInvite();
      receive(ev.match);
      if (playing() && !match.coop) review.start(match);
      for (const id of players(match)) if (people.has(id)) people.get(id).activity = "court";
      const soloResult = (!$("gy-result").hidden || !$("gy-retry-result").hidden || highlights.active()) && !$("gy-again").hidden;
      if (!playing() && (root.dataset.view === "workout" || solo || soloResult)) drawPeople();
      else showMatch();
    },
    connection(ev) {
      if (ev.match.id !== match?.id) return;
      receive(ev.match);
      if ($("gy-live").hidden) return;
      say("");
      liveScore();
      court.reset(myPosition(match), !!match.kitchen);
      liveShot();
    },
    plan(ev) {
      if (ev.match !== match?.id || ev.shot !== match.shot || match.away.length) return;
      if (serveTargets.includes(ev.option)) {
        match.serve_aim = ev.option;
        match.lane = ev.lane;
      } else {
        match.signal = ev.option;
        if (match.turn === ME && !$("gy-live").hidden) say(signals[ev.option], 850, true);
      }
      renderPlan();
    },
    cheer(ev) {
      if (ev.match !== match?.id) return;
      match.cheers = ev.cheers;
      if ($("gy-live").hidden) return;
      $("gy-cheers").textContent = ev.cheers;
      const toast = $("gy-applause");
      toast.textContent = nameOf(ev.by);
      toast.hidden = false;
      sound.crowd();
      clearTimeout(applauseTimer);
      applauseTimer = setTimeout(() => { toast.hidden = true; }, 1300);
    },
    hit(ev) {
      if (ev.match.coop) coop.record(ev.coop_best);
      best(ev.best);
      updateShot(ev.match);
    },
    point(ev) { updateShot(ev.match, ev.to); },
    match_end(ev) {
      if (ev.match.id !== match?.id) return;
      if (playing() && !ev.match.coop) review.finish(ev);
      if (ev.reason === "points" && players(ev.match).includes(ME)) {
        if (ev.match.shot === match.shot && ev.match.turn === ME) coach.record(null, highlights.latest());
        medals.record(ev.result_id, ev.match.awards);
        liveRivals.record(ev);
      }
      if (ev.reason === "points" && ev.match.shot === match.shot) highlights.verdict(ev.match.last);
      match = null;
      king.sync(ev.king);
      for (const p of people.values()) {
        if (p.activity === "watching" || players(ev.match).includes(p.id)) p.activity = "rest";
      }
      drawPeople();
      if (!$("gy-live").hidden) showResults(ev);
      if (ev.records_error) say("Match finished, but account sync failed.", 4500);
    },
  };
  function updateShot(m, scorer) {
    if (m.id !== match?.id || m.shot <= match.shot) return;
    // A point confirms the previous receiver missed. Never attribute a gap
    // in the stream or a partner's miss to this player's training session.
    if (scorer != null && match.turn === ME && m.shot === match.shot + 1) {
      coach.record(null, highlights.latest());
    }
    const lastBall = scorer != null && m.shot === match.shot + 1 ? highlights.verdict(m.last) : null;
    const rotated = m.rotation?.games.length > match.rotation?.games.length;
    const newGame = m.series?.length > match.series?.length;
    const ourPoint = m.teams ? pairs.same(match, scorer, ME) : scorer === ME;
    const defeated = m.boss?.stage > match.boss?.stage ? coop.opponent(match) : null;
    const phaseUp = m.boss && m.boss.phase > match.boss.phase;
    const armed = m.coop && !m.rush && !m.boss && m.sync > match.sync && coop.charged(m);
    receive(m);
    if (m.tournament && scorer !== undefined) tournament.score(m);
    if ($("gy-live").hidden) return;
    if (rotated) {
      highlights.point();
      sound.point(!playing() || ourPoint);
      showMatch(true);
      return;
    }
    liveScore();
    if (phaseUp) sound.countdown(4 - m.boss.phase, true);
    if (armed || m.rush?.earned >= 1000) sound.combo(3);
    if (m.team_save) sound.combo(2);
    if (scorer !== undefined) {
      if (newGame || (!defeated && !ourPoint)) combo.breakRun();
      highlights.point();
      if (m.formation && m.last.scored) setLineup(m);
      court.reset(!!m.kitchen, !!m.kitchen);
      if (lastBall?.fault) court.fault(lastBall);
      const board = m.coop || newGame ? null : {scorer, a:m.score[m.a], b:m.score[m.b]};
      if (m.classic && !m.last.scored) sound.sideOut();
      else sound.point(!!defeated || (!m.coop && (!playing() || ourPoint)), false, board);
      if (m.classic) {
        const reason = {out:"Out · ", net:"Net · ", miss:""}[m.last.reason];
        const change = m.last.scored ? "Point to " + (m.teams ? pairs.name(m, scorer) : nameOf(scorer)) :
          m.last.change === "second" ? "Second server" : "Side out";
        say(reason + change, 1350);
      } else if (newGame) say(m.series.length === 2 ? "Deciding game · Winner takes all" : "Game 2 · Opening serve switches", 1600);
      else if (defeated) say(defeated.name + " defeated! Next up · " + coop.opponent(m).name, 1600);
      else if (m.rush) say("Miss · multiplier reset", 1100);
      else if (m.coop) say(m.lives === 1 ? "Last life · keep it going!" : m.lives + " lives left", 1100);
      else if (m.teams) say("Point to " + pairs.name(m, scorer) + "!", 1000);
      else say("Point to " + nameOf(scorer) + ".", 1000);
    }
    liveShot();
  }
  let source;
  function reconnect() {
    source?.close();
    source = new EventSource("/office/gym/stream");
    source.onmessage = e => {
      let ev;
      try { ev = JSON.parse(e.data); } catch { return; }
      if (Object.hasOwn(handlers, ev.type)) handlers[ev.type](ev);
    };
    source.onerror = () => {
      if (!$("gy-live").hidden) pauseLive("Reconnecting to the gym…");
      else say("Reconnecting to the gym…", 2500);
    };
  }
  reconnect();
  window.addEventListener("pagehide", () => { source.close(); highlights.reset(); rush.reset(); endFlight(); workouts.stop(false); });
  window.addEventListener("pageshow", e => { if (e.persisted) { home(); reconnect(); } });

  document.querySelectorAll("[data-station]").forEach(btn => btn.onclick = () => {
    if (showReservation()) return;
    if (king.queued(ME)) post("king", {action:"leave"});
    view("workout");
    workouts.select(btn.dataset.station);
  });
  $("gy-back").onclick = home;
})();

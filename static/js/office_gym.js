/* The room owns presence, match state and activities. Solo points stay in this tab. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const root = $("gym"), ME = Number(root.dataset.me), WIN = Number(root.dataset.win);
  const people = new Map(), art = new Map();
  const myArt = $("gy-me-art").innerHTML;
  const activityNames = {rest:"Resting", court:"On the court", "workout:stretch":"Stretching",
    "workout:treadmill":"On the treadmill", "workout:weights":"Lifting weights"};
  const nameOf = id => id === ME ? "You" : people.get(id)?.pet || "Companion";
  let match = null, solo = null, workout = null, invite = null;
  let serveTimer, statusTimer, inviteTimer, sessionBest = 0;
  const playing = () => match && [match.a, match.b].includes(ME);
  const court = officeCourt(returnBall, arrival, say);

  function say(text, ms = 0) {
    clearTimeout(statusTimer);
    $("gy-status").textContent = text;
    if (ms) statusTimer = setTimeout(() => say(""), ms);
  }
  async function post(action, body = {}) {
    try {
      const res = await fetch("/office/gym/" + action, {method:"POST", credentials:"same-origin",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
      const reply = await res.json();
      if (!res.ok) { say(reply.error, 2600); return false; }
      return true;
    } catch {
      say("Connection lost. Try again.", 2600);
      return false;
    }
  }
  const activity = value => post("activity", {activity:value});
  function artFor(p) {
    if (p.id === ME) return Promise.resolve(myArt);
    const key = p.kind + "/" + p.stage;
    if (!art.has(key)) {
      art.set(key, fetch("/appearance/avatar/" + key).then(r => r.ok ? r.text() : "").catch(() => ""));
    }
    return art.get(key);
  }
  function drawPeople() {
    const list = $("gy-people");
    list.replaceChildren();
    document.querySelectorAll(".gy-guest").forEach(el => el.replaceChildren());
    const stations = new Set(), bench = $("gy-bleachers");
    bench.replaceChildren();
    [...people.values()].sort((a,b) => a.id === ME ? -1 : b.id === ME ? 1 : a.pet.localeCompare(b.pet)).forEach(p => {
      const li = document.createElement("li");
      li.innerHTML = '<span class="gy-pic"></span><span class="gy-who"><strong></strong><small></small></span>';
      li.querySelector("strong").textContent = p.pet + (p.id === ME ? " (you)" : "");
      li.querySelector("small").textContent = activityNames[p.activity];
      artFor(p).then(svg => { li.firstChild.innerHTML = svg; });
      if (p.activity.startsWith("workout:") && !stations.has(p.activity)) {
        stations.add(p.activity);
        const guest = document.createElement("span");
        document.querySelector('[data-station="' + p.activity.slice(8) + '"] .gy-guest').append(guest);
        artFor(p).then(svg => { guest.innerHTML = svg; });
      }
      if (p.id !== ME) {
        const btn = document.createElement("button");
        btn.textContent = "Challenge";
        btn.setAttribute("aria-label", "Challenge " + p.pet);
        btn.disabled = !!(solo || match || workout);
        btn.onclick = async () => {
          $("gy-frame").scrollIntoView();
          if (await post("challenge", {to:p.id})) say("Waiting for " + p.pet + " to accept…", 4500);
        };
        li.append(btn);
        if (!btn.disabled && p.activity === "rest" && bench.childElementCount < 2) {
          const seat = document.createElement("button");
          seat.title = "Play against " + p.pet;
          seat.setAttribute("aria-label", seat.title);
          seat.onclick = btn.onclick;
          bench.append(seat);
          artFor(p).then(svg => { seat.innerHTML = svg; });
        }
      }
      list.append(li);
    });
    $("gy-count").textContent = people.size + " here";
    $("gy-nobody").hidden = people.size > 1;
    if (root.dataset.view === "map") {
      $("gy-solo").textContent = match ? "Watch" : "Play solo";
      $("gy-challenge-label").textContent = match ? "Room" : "Challenge";
    }
    $("gy-court-label").textContent = match ? "Watch live" : "Pickleball";
  }
  function view(which) {
    root.dataset.view = which;
    $("gy-map").hidden = which !== "map";
    $("gy-court-panel").hidden = which !== "court";
    $("gy-workout-panel").hidden = which !== "workout";
    $("gy-result").hidden = true;
    $("gy-solo").hidden = which !== "map" && !solo;
    $("gy-solo").className = solo ? "gy-pill" : "gy-gold";
    $("gy-solo").textContent = solo ? "‹ Stop" : match ? "Watch" : "Play solo";
    $("gy-forfeit").hidden = !match;
    $("gy-forfeit").textContent = playing() ? "Leave" : "‹ Map";
    $("gy-shots").hidden = !(playing() || solo);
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
    court.stop();
  }
  function home() {
    if (solo) { solo = null; activity("rest"); }
    if (workout) endWorkout();
    endFlight();
    view("map");
  }

  // Solo play. Wide shots force a longer run, especially after the opposite corner.
  function soloServe() {
    court.reset();
    solo.lastLane = 0;
    say(solo.me + solo.pet ? "Get ready!" : "First to " + WIN + " · watch the ring", 1250);
    serveTimer = setTimeout(() => {
      say("");
      court.launch({from:"top", lane:Math.random() < .5 ? -1 : 1, rally:0, mine:true});
    }, solo.me + solo.pet ? 650 : 1400);
  }
  function play() {
    if (solo) { home(); return; }
    if (match) { showMatch(match, 300); return; }
    solo = {me:0, pet:0, best:0, rally:0};
    view("court");
    court.player("top", root.dataset.kind, myArt);
    court.player("bottom", "cat", "");
    score(root.dataset.pet, "You", 0, 0);
    activity("court");
    soloServe();
  }
  $("gy-solo").onclick = $("gy-pickle").onclick = $("gy-again").onclick = play;
  $("gy-done").onclick = home;
  function returnBall(input, rally, origin) {
    if (input) say(input.perfect ? "Perfect!" : ["Left!", "Nice!", "Right!"][input.lane + 1], 480);
    if (solo) {
      if (!input) { soloPoint(false); return; }
      const distance = Math.abs(input.lane - solo.lastLane);
      const missChance = Math.min(.8, .055 + distance * .13 + (input.perfect ? .17 : 0) + rally * .021);
      solo.missed = Math.random() < missChance;
      solo.lastLane = input.lane;
      solo.rally = rally + 1;
      court.launch({from:"bottom", origin, lane:input.lane, rally:solo.rally, fast:input.perfect, unreachable:solo.missed});
    } else if (playing()) {
      const id = match.id;
      post(input ? "hit" : "miss", {match:id, rally, lane:input?.lane ?? 0}).then(ok => {
        if (!ok && match?.id === id && match.rally === rally && match.turn === ME) reconnect();
      });
    }
  }
  function arrival() {
    if (!solo) return; // live returns are driven by the room stream
    if (solo.missed) { soloPoint(true); return; }
    const lane = Math.floor(Math.random() * 3) - 1;
    court.launch({from:"top", origin:solo.lastLane, lane, rally:++solo.rally, mine:true, fast:solo.lastLane !== 0});
  }
  function soloPoint(won) {
    endFlight();
    solo[won ? "me" : "pet"]++;
    solo.best = Math.max(solo.best, solo.rally);
    sessionBest = Math.max(sessionBest, solo.best);
    score(root.dataset.pet, "You", solo.pet, solo.me);
    court.tone(won ? 970 : 230);
    if (Math.max(solo.me, solo.pet) >= WIN) {
      say("");
      $("gy-stars").hidden = !won;
      $("gy-winner").textContent = won ? "You win!" : root.dataset.pet + " wins!";
      $("gy-summary").textContent = solo.me + "–" + solo.pet + " · Best rally " + solo.best + " · Session best " + sessionBest;
      $("gy-result").hidden = false;
      $("gy-again").focus({preventScroll:true});
      $("gy-solo").hidden = true;
      $("gy-shots").hidden = true;
      solo = null;
      activity("rest");
      return;
    }
    say(won ? "Point to you!" : "Late · point to " + root.dataset.pet);
    serveTimer = setTimeout(soloServe, 1100);
  }

  // The hitter sends a lane relative to their own baseline. The far side faces us.
  const bottomId = () => playing() ? ME : match.b;
  function liveScore() {
    const b = bottomId(), a = b === match.a ? match.b : match.a;
    score(nameOf(a), nameOf(b), match.score[a], match.score[b]);
  }
  function liveShot(by, origin, lane) {
    const bottom = by === bottomId(), sign = bottom ? 1 : -1;
    court.launch({from:bottom ? "bottom" : "top", origin:origin * sign, lane:lane * sign,
      rally:match.rally, mine:match.turn === ME});
  }
  function serveLive(delay) {
    court.reset();
    serveTimer = setTimeout(() => {
      const by = match.turn === match.a ? match.b : match.a;
      liveShot(by, match.origin, match.lane);
    }, delay);
  }
  function showMatch(m, delay) {
    endFlight();
    solo = null;
    if (workout) endWorkout(false);
    match = m;
    view("court");
    liveScore();
    for (const id of [m.a,m.b]) {
      const p = people.get(id);
      if (!p) continue;
      const side = id === bottomId() ? "bottom" : "top";
      court.player(side, p.kind, "");
      artFor(p).then(svg => { if (match?.id === m.id) court.player(side, p.kind, svg); });
    }
    say(playing() ? "First to " + WIN + " · watch the ring" : nameOf(m.a) + " and " + nameOf(m.b) + " are playing.", 1600);
    serveLive(delay);
  }
  $("gy-forfeit").onclick = () => playing() ? post("forfeit") : home();
  function closeInvite() {
    clearTimeout(inviteTimer);
    $("gy-invite").hidden = true;
    invite = null;
  }
  $("gy-accept").onclick = () => {
    if (invite !== null) post("accept", {from:invite});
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
    snapshot(ev) {
      people.clear();
      ev.people.forEach(p => people.set(p.id, p));
      const wasLive = match && root.dataset.view === "court";
      match = ev.match;
      best(ev.best);
      if (match && (playing() || (!workout && !solo))) showMatch(match, 300);
      else if (wasLive) home();
      else drawPeople();
    },
    enter(ev) { people.set(ev.person.id, ev.person); drawPeople(); },
    exit(ev) { people.delete(ev.id); if (invite === ev.id) closeInvite(); drawPeople(); },
    activity(ev) {
      const p = people.get(ev.id);
      if (p) { p.activity = ev.activity; drawPeople(); }
    },
    challenge(ev) {
      if (ev.to !== ME || match) return;
      invite = ev.from;
      $("gy-invite-text").textContent = nameOf(invite) + " challenges you to pickleball.";
      $("gy-invite").hidden = false;
      $("gy-accept").focus();
      clearTimeout(inviteTimer);
      inviteTimer = setTimeout(closeInvite, 60000);
    },
    declined(ev) { if (ev.from === ME) say(nameOf(ev.to) + " can't play right now.", 2500); },
    match(ev) {
      closeInvite();
      match = ev.match;
      for (const id of [match.a,match.b]) if (people.has(id)) people.get(id).activity = "court";
      if (!playing() && (workout || solo)) drawPeople();
      else showMatch(match, 1050);
    },
    hit(ev) {
      if (ev.match !== match?.id) return;
      Object.assign(match, {rally:ev.rally, turn:ev.turn, lane:ev.lane, origin:ev.origin});
      best(ev.best);
      if (solo || root.dataset.view !== "court") return;
      clearTimeout(serveTimer);
      liveShot(ev.by, ev.origin, ev.lane);
    },
    point(ev) {
      match = ev.match;
      if (solo || root.dataset.view !== "court") return;
      endFlight(); liveScore();
      say("Point to " + nameOf(ev.to) + ".", 1000);
      serveLive(1150);
    },
    match_end(ev) {
      const m = ev.match;
      match = null;
      for (const id of [m.a,m.b]) if (people.has(id)) people.get(id).activity = "rest";
      drawPeople();
      if (solo || root.dataset.view !== "court") {
        if (root.dataset.view === "map") $("gy-solo").textContent = "Play solo";
        return;
      }
      endFlight();
      const other = ev.winner === m.a ? m.b : m.a;
      const bottom = m.a === ME ? ME : m.b, top = bottom === m.a ? m.b : m.a;
      score(nameOf(top), nameOf(bottom), m.score[top], m.score[bottom]);
      $("gy-shots").hidden = true;
      $("gy-forfeit").textContent = "‹ Map";
      say(nameOf(ev.winner) + (ev.winner === ME ? " won" : " wins") + " " +
        m.score[ev.winner] + "–" + m.score[other] + (ev.reason === "points" ? "!" : " · Match ended"));
    },
  };
  let source;
  function reconnect() {
    source?.close();
    source = new EventSource("/office/gym/stream");
    source.onmessage = e => {
      let ev;
      try { ev = JSON.parse(e.data); } catch { return; }
      if (Object.hasOwn(handlers, ev.type)) handlers[ev.type](ev);
    };
    source.onerror = () => say("Reconnecting to the gym…", 2500);
  }
  reconnect();
  window.addEventListener("pagehide", () => { source.close(); endFlight(); });
  window.addEventListener("pageshow", e => { if (e.persisted) { home(); reconnect(); } });

  // The map selects one of the existing 30-second workouts.
  const beats = {stretch:1000, treadmill:600, weights:900};
  const stage = $("gy-stage"), pet = $("gy-pet"), ring = $("gy-beat"), tally = $("gy-tally");
  const choices = [...document.querySelectorAll('input[name="gy-workout"]')];
  pet.innerHTML = myArt;
  document.querySelectorAll("[data-station]").forEach(btn => btn.onclick = () => {
    view("workout");
    stage.dataset.workout = btn.dataset.station;
    choices.forEach(r => { r.checked = r.value === btn.dataset.station; });
    tally.textContent = "30 seconds. Tap when the ring fills.";
  });
  choices.forEach(r => r.onchange = () => { stage.dataset.workout = r.value; });
  $("gy-back").onclick = home;
  function tap() {
    if (!workout) return;
    const elapsed = performance.now() - workout.start;
    const n = Math.round(elapsed / workout.beat);
    if (n > 0 && n <= workout.total && Math.abs(elapsed - n * workout.beat) <= 160 && !workout.hits.has(n)) {
      workout.hits.add(n);
      pet.classList.remove("gy-move"); void pet.offsetWidth; pet.classList.add("gy-move");
    }
    tally.textContent = workout.hits.size + " on the beat";
  }
  function endWorkout(rest = true) {
    clearInterval(workout.clock);
    clearTimeout(workout.timer);
    tally.textContent = "Done! " + workout.hits.size + " of " + workout.total + " on the beat.";
    stage.classList.remove("gy-going"); ring.classList.remove("gy-pulse");
    $("gy-tap").hidden = true;
    $("gy-start").hidden = false;
    choices.forEach(r => { r.disabled = false; });
    workout = null;
    if (rest) activity("rest");
  }
  $("gy-tap").onclick = tap;
  $("gy-start").onclick = () => {
    if (workout) return;
    const kind = stage.dataset.workout, beat = beats[kind];
    workout = {beat, start:performance.now(), total:Math.floor(30000/beat), hits:new Set()};
    stage.classList.add("gy-going");
    ring.style.animationDuration = beat + "ms";
    $("gy-tap").hidden = false;
    $("gy-tap").focus({preventScroll:true});
    $("gy-start").hidden = true;
    choices.forEach(r => { r.disabled = true; });
    tally.textContent = "Go! Tap when the ring fills.";
    activity("workout:" + kind);
    workout.clock = setInterval(() => {
      const elapsed = performance.now() - workout.start;
      ring.classList.toggle("gy-pulse", elapsed > beat - 160 && Math.abs(elapsed - Math.round(elapsed/beat)*beat) <= 160);
    }, 50);
    workout.timer = setTimeout(endWorkout, 30000);
  };
})();

/* The gym room (office_gym.py, docs/OFFICE_GYM_PLAN.md). Pickleball: each return is judged on the returning
   player's own device and relayed by the server; others in the room watch. Solo play against your own companion
   never leaves the browser. Workout: tap on the beat for 30 seconds. Nothing here earns points. */
(() => {
  "use strict";
  const root = document.getElementById("gym");
  if (!root) return;
  const ME = Number(root.dataset.me), WIN = Number(root.dataset.win) || 5, TODAY = root.dataset.today;
  const $ = id => document.getElementById(id);
  const people = new Map();                 // id -> {id, pet, kind, stage, activity}
  const art = new Map();                    // "kind/stage" -> svg markup
  const status = $("gy-status");
  let match = null;                         // the live match, as the server last described it
  let solo = null;                          // {score:{me,pet}, rally, turn:"me"|"pet"}
  let flight = null;                        // {from:"top"|"bottom", to, start, dur, mine, rally, judged}
  let raf = 0, pendingInvite = null;

  const ACTIVITY = {rest: "Resting", court: "On the court", "workout:stretch": "Stretching",
                    "workout:treadmill": "On the treadmill", "workout:weights": "Lifting weights"};
  const say = text => { status.textContent = text; };
  const post = (path, body) => fetch(path, {method: "POST", credentials: "same-origin",
    headers: {"Content-Type": "application/json"}, body: JSON.stringify(body || {})})
    .then(r => r.json().then(j => (r.ok ? j : Promise.reject(j)))).catch(e => { say((e && e.error) || "Connection lost. Try again."); throw e; });
  const nameOf = id => (id === ME ? "You" : (people.get(id) || {}).pet || "Someone");

  // ---- who is in the room ----
  async function artFor(p) {
    if (p.id === ME) return $("gy-me-art").innerHTML;
    const key = p.kind + "/" + p.stage;
    if (!art.has(key)) {
      art.set(key, fetch("/appearance/avatar/" + key, {credentials: "same-origin"})
        .then(r => (r.ok ? r.text() : "")).catch(() => ""));
    }
    return art.get(key);
  }
  function drawPeople() {
    const list = $("gy-people");
    list.textContent = "";
    [...people.values()].sort((a, b) => (a.id === ME ? -1 : b.id === ME ? 1 : a.pet.localeCompare(b.pet))).forEach(p => {
      const li = document.createElement("li");
      li.dataset.id = p.id;
      const pic = document.createElement("span");
      pic.className = "gy-pic";
      artFor(p).then(svg => { pic.innerHTML = svg; });
      const label = document.createElement("span");
      label.className = "gy-who";
      label.innerHTML = "<strong></strong><small></small>";
      label.querySelector("strong").textContent = p.id === ME ? p.pet + " (you)" : p.pet;
      label.querySelector("small").textContent = ACTIVITY[p.activity] || "";
      li.append(pic, label);
      list.appendChild(li);
    });
    $("gy-count").textContent = "· " + people.size;
    drawOpponents();
  }
  function drawOpponents() {
    const list = $("gy-opponents");
    list.textContent = "";
    const others = [...people.values()].filter(p => p.id !== ME);
    $("gy-nobody").hidden = others.length > 0;
    others.forEach(p => {
      const li = document.createElement("li");
      const b = document.createElement("button");
      b.type = "button"; b.className = "btn ghost small";
      b.textContent = "Challenge " + p.pet;
      b.disabled = !!match || !!solo;
      b.addEventListener("click", () => post("/office/gym/challenge", {to: p.id})
        .then(() => say("Challenge sent to " + p.pet + ". Waiting for them to accept.")).catch(() => {}));
      li.appendChild(b);
      list.appendChild(li);
    });
  }

  // ---- the court ----
  const court = $("gy-court"), ball = $("gy-ball"), zone = $("gy-window"), hitBtn = $("gy-hit");
  const duration = rally => Math.max(650, 1500 - rally * 45);
  function side(id) {                         // where a player stands on this screen
    if (solo) return id === "me" ? "bottom" : "top";
    if (!match) return "bottom";
    const mine = match.a === ME || match.b === ME;
    const bottom = mine ? ME : match.b;
    return id === bottom ? "bottom" : "top";
  }
  function setPlayers() {
    let top = "Opponent", bottom = "You", topScore = 0, bottomScore = 0, topArt = "", bottomArt = "";
    if (solo) {
      top = people.get(ME) ? people.get(ME).pet : "Companion"; topScore = solo.score.pet; bottomScore = solo.score.me;
      topArt = bottomArt = $("gy-me-art").innerHTML;
    } else if (match) {
      const topId = side(match.a) === "top" ? match.a : match.b, bottomId = topId === match.a ? match.b : match.a;
      top = nameOf(topId); bottom = nameOf(bottomId);
      topScore = match.score[String(topId)]; bottomScore = match.score[String(bottomId)];
      Promise.all([artFor(people.get(topId) || {id: topId, kind: "plant", stage: 1}),
                   artFor(people.get(bottomId) || {id: bottomId, kind: "plant", stage: 1})])
        .then(([t, b]) => { $("gy-player-top").innerHTML = t; $("gy-player-bottom").innerHTML = b; });
    }
    $("gy-top-name").textContent = top; $("gy-bottom-name").textContent = bottom;
    $("gy-top-score").textContent = topScore; $("gy-bottom-score").textContent = bottomScore;
    if (solo) { $("gy-player-top").innerHTML = topArt; $("gy-player-bottom").innerHTML = bottomArt; }
    $("gy-solo").hidden = !!match && (match.a === ME || match.b === ME);
    $("gy-solo").textContent = solo ? "Stop" : "Play " + (people.get(ME) ? people.get(ME).pet : "your companion");
    $("gy-forfeit").hidden = !(match && (match.a === ME || match.b === ME));
    drawOpponents();
  }
  function launch(from, rally, mine) {
    cancelAnimationFrame(raf);
    flight = {from, to: from === "top" ? "bottom" : "top", start: performance.now(), dur: duration(rally),
              mine, rally, judged: false};
    $("gy-rally").textContent = rally;
    ball.hidden = false;
    zone.hidden = !mine;
    zone.className = "gy-window gy-window-" + flight.to;
    hitBtn.disabled = !mine;
    if (mine) hitBtn.focus({preventScroll: true});
    raf = requestAnimationFrame(step);
  }
  function step(now) {
    if (!flight) return;
    const t = Math.min((now - flight.start) / flight.dur, 1.25);
    const y0 = flight.from === "top" ? 12 : 88, y1 = flight.from === "top" ? 88 : 12;
    const y = y0 + (y1 - y0) * Math.min(t, 1.1);
    const x = 50 + Math.sin((flight.rally + 1) * 1.7) * 22 * Math.min(t, 1);
    ball.style.top = y + "%"; ball.style.left = x + "%";
    ball.style.transform = "translate(-50%,-50%) scale(" + (1 + .35 * Math.sin(Math.PI * Math.min(t, 1))) + ")";
    if (flight.mine && !flight.judged && now - flight.start > flight.dur + 160) { judge(false); return; }
    if (!flight.mine && t >= 1.25) { ball.hidden = true; return; }
    raf = requestAnimationFrame(step);
  }
  function inWindow() {
    if (!flight || !flight.mine) return false;
    const left = flight.dur - (performance.now() - flight.start);
    return left <= flight.dur * .3 && left >= -160;
  }
  function judge(hit) {
    if (!flight || flight.judged) return;
    flight.judged = true;
    hitBtn.disabled = true; zone.hidden = true;
    if (solo) return soloResult(hit);
    const body = {match: match.id, rally: flight.rally};
    post(hit ? "/office/gym/hit" : "/office/gym/miss", body).catch(() => {});
  }
  function swing() {
    if (inWindow()) judge(true);
    else if (flight && flight.mine && !flight.judged) say("Too early. Wait for the glow.");
  }
  hitBtn.addEventListener("click", swing);
  document.addEventListener("keydown", e => {
    if (e.code !== "Space" || e.target.matches("input, textarea, select")) return;
    if (!$("gy-court-panel").hidden && flight && flight.mine) { e.preventDefault(); swing(); }
    else if (!$("gy-workout-panel").hidden && workout) { e.preventDefault(); tap(); }
  });

  // ---- solo against your own companion ----
  function soloServe() {                     // your companion serves every point; you return
    solo.rally = 0; solo.turn = "me";
    setTimeout(() => solo && launch("top", 0, true), 700);
  }
  function soloResult(hit) {
    if (!solo) return;
    if (solo.turn === "me") {
      if (!hit) return soloPoint("pet");
      solo.rally++; solo.turn = "pet"; launch("bottom", solo.rally, false);
      const returns = Math.random() < Math.max(.5, .96 - solo.rally * .03);
      setTimeout(() => {
        if (!solo) return;
        if (!returns) return soloPoint("me");
        solo.rally++; solo.turn = "me"; launch("top", solo.rally, true);
      }, duration(solo.rally));
    }
  }
  function soloPoint(to) {
    solo.score[to]++;
    setPlayers();
    if (solo.score[to] >= WIN) {
      say(to === "me" ? "You won " + solo.score.me + "–" + solo.score.pet + "!" : "Your companion won this time. Play again?");
      stopSolo();
      return;
    }
    say(to === "me" ? "Point to you." : "Point to your companion.");
    soloServe();
  }
  function stopSolo() {
    solo = null; flight = null; ball.hidden = true; zone.hidden = true; hitBtn.disabled = true;
    post("/office/gym/activity", {activity: "rest"}).catch(() => {});
    setPlayers();
  }
  $("gy-solo").addEventListener("click", () => {
    if (solo) { stopSolo(); return; }
    if (match) { say("The court is in use. Watch, or wait for the match to end."); return; }
    solo = {score: {me: 0, pet: 0}, rally: 0, turn: "me"};
    post("/office/gym/activity", {activity: "court"}).catch(() => {});
    setPlayers(); say("First to " + WIN + ". Here comes the serve.");
    soloServe();
  });
  $("gy-forfeit").addEventListener("click", () => post("/office/gym/forfeit").catch(() => {}));

  // ---- live matches ----
  function serveLive(delay) {
    const mine = match.turn === ME;
    setTimeout(() => match && launch(side(match.server), 0, mine), delay);
  }
  $("gy-accept").addEventListener("click", () => {
    if (!pendingInvite) return;
    post("/office/gym/accept", {from: pendingInvite}).catch(() => {});
    $("gy-invite").hidden = true; pendingInvite = null;
  });
  $("gy-decline").addEventListener("click", () => {
    if (!pendingInvite) return;
    post("/office/gym/decline", {from: pendingInvite}).catch(() => {});
    $("gy-invite").hidden = true; pendingInvite = null;
  });

  const handlers = {
    snapshot(ev) {
      people.clear(); ev.people.forEach(p => people.set(p.id, p));
      match = ev.match; drawPeople(); setPlayers(); best(ev.best);
      if (match) { say("Watching " + nameOf(match.a) + " and " + nameOf(match.b) + "."); serveLive(300); }
    },
    enter(ev) { people.set(ev.person.id, ev.person); drawPeople(); },
    exit(ev) { people.delete(ev.id); drawPeople(); },
    activity(ev) { const p = people.get(ev.id); if (p) { p.activity = ev.activity; drawPeople(); } },
    challenge(ev) {
      if (ev.to !== ME) return;
      pendingInvite = ev.from;
      $("gy-invite-text").textContent = nameOf(ev.from) + " challenges you to pickleball.";
      $("gy-invite").hidden = false;
      $("gy-accept").focus({preventScroll: true});
    },
    declined(ev) { if (ev.from === ME) say(nameOf(ev.to) + " can't play right now."); },
    match(ev) {
      if (solo) stopSolo();
      match = ev.match;
      [match.a, match.b].forEach(id => { const p = people.get(id); if (p) p.activity = "court"; });
      drawPeople(); setPlayers();
      const playing = match.a === ME || match.b === ME;
      say(playing ? "Match on: you vs " + nameOf(match.a === ME ? match.b : match.a) + ". First to " + WIN + "."
                  : nameOf(match.a) + " and " + nameOf(match.b) + " are playing. Watch the rally.");
      document.querySelector("#gy-tab-court").click();
      serveLive(900);
    },
    hit(ev) {
      if (!match || ev.match !== match.id) return;
      match.rally = ev.rally; match.turn = ev.turn;
      launch(side(ev.by), ev.rally, ev.turn === ME);
      best(ev.best);
    },
    point(ev) {
      match = ev.match; setPlayers(); flight = null; ball.hidden = true; zone.hidden = true; hitBtn.disabled = true;
      say("Point to " + nameOf(ev.to) + ".");
      serveLive(1000);
    },
    match_end(ev) {
      const m = ev.match;
      flight = null; ball.hidden = true; zone.hidden = true; hitBtn.disabled = true; match = null;
      [m.a, m.b].forEach(id => { const p = people.get(id); if (p) p.activity = "rest"; });
      drawPeople();
      const why = ev.reason === "left" ? " (the other player left)" : ev.reason === "forfeit" ? " (match ended early)" : "";
      say(nameOf(ev.winner) + (ev.winner === ME ? " won" : " wins") + " " +
          m.score[String(ev.winner)] + "–" + m.score[String(ev.winner === m.a ? m.b : m.a)] + why + ".");
      setPlayers();
    },
  };
  function best(b) {
    const el = $("gy-best");
    if (!b || !b.rally || b.day !== TODAY) { el.hidden = true; return; }
    el.hidden = false;
    el.textContent = "Longest rally today: " + b.rally + " (" + b.by.map(nameOf).join(" and ") + ")";
  }

  let source = null;
  function connect() {
    source = new EventSource("/office/gym/stream");
    source.onmessage = e => {
      let ev; try { ev = JSON.parse(e.data); } catch (_) { return; }
      if (handlers[ev.type]) handlers[ev.type](ev);
    };
    source.onerror = () => say("Reconnecting to the gym…");
    source.onopen = () => { if (status.textContent.startsWith("Reconnecting")) say(""); };
  }
  connect();
  window.addEventListener("pagehide", () => source && source.close());

  // ---- tabs ----
  document.querySelectorAll('.gy-tabs [role="tab"]').forEach(tab => tab.addEventListener("click", () => {
    document.querySelectorAll('.gy-tabs [role="tab"]').forEach(t => {
      const on = t === tab;
      t.setAttribute("aria-selected", on ? "true" : "false");
      $(t.getAttribute("aria-controls")).hidden = !on;
    });
  }));

  // ---- workout: tap on the beat for 30 seconds ----
  const BEAT = {stretch: 1000, treadmill: 600, weights: 900};
  let workout = null;
  const stage = $("gy-stage"), pet = $("gy-pet"), ring = $("gy-beat"), tapBtn = $("gy-tap"), tally = $("gy-tally");
  pet.innerHTML = $("gy-me-art").innerHTML;
  document.querySelectorAll('input[name="gy-workout"]').forEach(r => r.addEventListener("change", () => {
    stage.dataset.workout = r.value;
  }));
  function tap() {
    if (!workout) return;
    const since = (performance.now() - workout.start) % workout.beat;
    const off = Math.min(since, workout.beat - since);
    const beatNo = Math.round((performance.now() - workout.start) / workout.beat);
    if (off <= 160 && !workout.hits.has(beatNo)) {
      workout.hits.add(beatNo);
      pet.classList.remove("gy-move"); void pet.offsetWidth; pet.classList.add("gy-move");
    }
    tally.textContent = workout.hits.size + " on the beat";
  }
  tapBtn.addEventListener("click", tap);
  $("gy-start").addEventListener("click", () => {
    if (workout) return;
    const kind = document.querySelector('input[name="gy-workout"]:checked').value;
    const beat = BEAT[kind];
    workout = {kind, beat, start: performance.now(), hits: new Set()};
    stage.dataset.workout = kind; stage.classList.add("gy-going");
    ring.style.animationDuration = beat + "ms";
    tapBtn.disabled = false; tapBtn.focus({preventScroll: true});
    $("gy-start").disabled = true;
    tally.textContent = "Go! Tap when the ring fills.";
    post("/office/gym/activity", {activity: "workout:" + kind}).catch(() => {});
    setTimeout(() => {
      const total = Math.floor(30000 / beat), got = workout.hits.size;
      tally.textContent = "Done: " + got + " of " + total + " on the beat. " + (got >= total * .8 ? "Great rhythm!" : "Nice work. Go again?");
      stage.classList.remove("gy-going"); tapBtn.disabled = true; $("gy-start").disabled = false;
      workout = null;
      post("/office/gym/activity", {activity: "rest"}).catch(() => {});
    }, 30000);
  });
})();

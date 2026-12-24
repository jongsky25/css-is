// A recovery choice takes effect after contact. Mirror the live rules in office_gym.hit
// for solo play and immediate feedback while a live shot is travelling to the server.
function pickleStretched({style, receiver_net, running}) {
  return !!running || (style === "lob" && receiver_net) || (style === "dink" && !receiver_net);
}

function pickleReturn(incoming, choice, quality, net) {
  const {target, rally} = incoming;
  if (choice === "drop") {
    const low = quality === "perfect" || quality === "great";
    return {drop:true, style:low ? "dink" : "normal", quality, source:target,
      target:low ? "short" : "high", net, receiver_net:incoming.net};
  }
  const outgoing = choice !== "auto" ? choice : target === "high" ? "smash" :
    quality === "perfect" && !pickleStretched(incoming) ? "drive" : "normal";
  const forward = incoming.net;
  let landing = "deep";
  if (outgoing === "dink") landing = "short";
  else if (rally >= 1) {
    const popUp = outgoing === "normal" && (quality === "weak" || quality === "save");
    if ((outgoing === "lob" && !forward) || popUp) landing = "high";
    else if (forward && outgoing !== "lob") landing = "volley";
  }
  return {style:outgoing, quality, source:target, target:landing, net, receiver_net:forward};
}

// Match office_gym._live_exchange for the immediate outgoing animation.
// The room supplies the open lanes and confirms each result.
function pickleExchange(m, ball) {
  const {style, target, quality, lane} = ball;
  const soft_reset = style === "normal" && quality === "perfect" && pickleStretched(m);
  const relief = style === "dink" ? 5 : style === "lob" || soft_reset ? 3 : 0;
  const tempo = relief ? Math.max(0, m.tempo - relief) : Math.min(16, m.tempo + 1);
  const quick = style === "drive" || style === "smash" ||
    (style === "normal" && (target === "volley" || tempo >= 8));
  return {tempo, soft_reset, running:quick && !soft_reset && target !== "high" && m.exposed.includes(lane)};
}

// Grade the accepted press, even when it was queued before the ball arrived.
function pickleQuality(delta, perfect, lead, late) {
  if (Math.abs(delta) <= perfect) return "perfect";
  if (Math.abs(delta) <= perfect + 40) return "great";
  return delta < -lead || delta > late - 30 ? "weak" : "good";
}

function pickleHeat(rally) {
  return rally >= 30 ? "electric" : rally >= 20 ? "blue" : rally >= 15 ? "fire" :
    rally >= 10 ? "orange" : rally >= 5 ? "gold" : "";
}

/* Aim uses three screen-relative lanes. A placed serve can land between or just outside their centers. */
function officeCourt(onReturn, onArrival, say, sound) {
  "use strict";
  const $ = id => document.getElementById(id);
  const root = $("gy-court-panel"), court = $("gy-court"), ball = $("gy-ball"), zone = $("gy-window");
  const shadow = $("gy-shadow"), trail = $("gy-trail"), spark = $("gy-spark");
  const shots = [...document.querySelectorAll("[data-shot]")];
  const players = {top:$("gy-player-top"), bottom:$("gy-player-bottom"),
    partner:$("gy-player-partner"), wing:$("gy-player-wing")};
  const teammate = {top:"wing", wing:"top", bottom:"partner", partner:"bottom"};
  let formation;
  function doubles(side, singleOpponent = false) {
    formation = side ? {bottom:side, partner:-side, top:singleOpponent ? 0 : -1, wing:1} : null;
    root.toggleAttribute("data-team-boss", !!side && singleOpponent);
    root.toggleAttribute("data-doubles", !!formation);
  }
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const clamp = n => Math.max(0, Math.min(n, 1));
  const position = (el, x, y) => { el.style.left = x + "%"; el.style.top = y + "%"; };
  const splash = $("gy-bounce"), mark = $("gy-mark"), gap = $("gy-gap");
  function stamp(label, x, y) {
    position(mark, x, y);
    mark.textContent = label;
    mark.dataset.call = label;
    mark.dataset.edge = x > 50 ? "right" : "left";
    mark.hidden = false;
  }
  let flightError;
  function fault(feed) {
    // The failed return travels in the receiver's frame, opposite the feed.
    const far = feed.from === "bottom", net = feed.fault.reason === "net";
    const lane = feed.fault.lane * (far ? -1 : 1);
    const side = far ? "top" : "bottom";
    const x = contactX(side, feed.lane, feed.target), y = contactY(side, feed.target);
    // At the near baseline the sidelines run off-screen. Show the exit
    // at the edge and keep the call itself inside the viewport.
    const endX = net ? (x + 50 + 28*lane)/2 : 50 + lane*(far ? 49 : 41);
    const endY = net ? 48 : far ? 61 : 36;
    ball.hidden = shadow.hidden = trail.hidden = gap.hidden = true;
    stamp(net ? "NET" : "OUT", Math.max(9, Math.min(91, endX)), endY);
    if (!reduced.matches) {
      ball.hidden = false;
      const duration = net ? 220 : 360;
      flightError = ball.animate([
        {left:x + "%", top:y + "%", opacity:1},
        {left:(x+endX)/2 + "%", top:((y+endY)/2-3) + "%", opacity:1},
        {left:endX + "%", top:endY + "%", opacity:0}
      ], {duration, fill:"forwards"});
      mark.animate([{opacity:0}, {opacity:1}], {duration:100, delay:duration-100, fill:"backwards"});
    }
    if (net) sound.tape(lane);
  }
  const grace = 55, late = 180, perfect = 88;
  let flight, frame, deadline, choice = "auto", net = false;
  const options = [...$("gy-tactics").querySelectorAll("[data-choice],[data-position]")];
  // The spin picker detaches this label while it is open. Keep the node itself.
  const touchName = $("gy-touch-name");
  const picker = pickleSpinPicker();
  const star = pickleStar(picker);
  $("gy-star").onclick = () => {
    star.toggle();
    controls();
    $("gy-frame").focus({preventScroll:true});
  };
  const labels = {drive:"Drive", lob:"Lob", dink:"Dink", smash:"Smash"};
  const high = depth => depth === "high" || depth === "pop";
  const canDrop = () => flight?.mine && flight.tempo != null && !flight.practice &&
    flight.rally === 1 && flight.target === "deep" && !star.selected;
  function controls() {
    for (const btn of options) {
      const selected = btn.dataset.choice ? choice === btn.dataset.choice :
        btn.dataset.position === (net ? "net" : "back");
      btn.setAttribute("aria-pressed", String(selected));
    }
    const before = star.selected;
    star.draw(choice);
    touchName.textContent = canDrop() ? "Drop" : "Dink";
    if (star.selected !== before) sound.arm(star.selected);
    const overhead = !star.selected && flight?.mine && high(flight.target) && choice === "auto";
    const sync = flight?.mine && flight.syncReady && !star.selected && !overhead && choice === "auto";
    root.classList.toggle("gy-overhead", !!overhead);
    root.classList.toggle("gy-sync-ready", !!sync);
    $("gy-hit").textContent = flight?.kitchen ? "Center" : overhead ? "Smash" : sync ? "Sync" : "Hit";
  }
  function select(value) {
    if (value === "net" || value === "back") net = value === "net";
    else choice = choice === value ? "auto" : value;
    controls();
    $("gy-frame").focus({preventScroll:true});
  }
  for (const btn of options) btn.onclick = () => select(btn.dataset.choice || btn.dataset.position);

  // A vertical swipe on the court arms the next shot without delaying an aim press.
  let drag;
  court.onpointerdown = e => {
    if (!e.isPrimary || e.button !== 0 || $("gy-tactics").hidden) return;
    drag = {id:e.pointerId, x:e.clientX, y:e.clientY};
    court.setPointerCapture(e.pointerId);
  };
  court.onpointercancel = () => { drag = null; };
  court.onpointerup = e => {
    if (drag?.id !== e.pointerId) return;
    const dy = e.clientY - drag.y, dx = e.clientX - drag.x;
    drag = null;
    if (Math.abs(dy) < 30 || Math.abs(dy) < Math.abs(dx)*1.3) return;
    picker.close();
    choice = dy < 0 ? "lob" : "dink";
    controls();
  };

  function player(side, kind, art) {
    const node = players[side];
    node.dataset.art = ["cat", "rabbit"].includes(kind) ? kind : "other";
    node.innerHTML = node.dataset.art === "other" ? art : "";
  }
  function animate(el, cls) {
    el.classList.remove(cls);
    void el.offsetWidth;
    el.classList.add(cls);
  }
  for (const el of Object.values(players)) {
    el.onanimationend = () => el.classList.remove("gy-swing", "gy-smashing", "gy-saving");
  }
  function clearImpact() {
    court.classList.remove("gy-kick");
    spark.classList.remove("gy-flash");
  }
  reduced.addEventListener("change", clearImpact);
  function stop() {
    sound.quiet();
    clearFlight();
    clearImpact();
  }
  function clearFlight() {
    sound.endFlight();
    mark.hidden = gap.hidden = true;
    flightError?.cancel();
    flightError = null;
    for (const animation of mark.getAnimations()) animation.cancel();
    cancelAnimationFrame(frame); clearTimeout(deadline);
    court.removeAttribute("data-slow");
    if (flight?.playback || flight?.practice) {
      clearImpact();
      splash.classList.remove("gy-ripple");
      for (const el of Object.values(players)) el.classList.remove("gy-swing", "gy-smashing", "gy-saving");
    }
    if (flight?.tempo != null) players[flight.receiver].style.rotate = "";
    flight = drag = null;
    $("gy-flight-label").hidden = true;
    delete root.dataset.flight;
    delete root.dataset.reach;
    delete root.dataset.special;
    delete root.dataset.heat;
    delete root.dataset.teamSave;
    delete root.dataset.battleTurn;
    delete root.dataset.quality;
    delete root.dataset.spin;
    controls();
    root.classList.remove("gy-ready", "gy-perfect", "gy-rescue");
    ball.hidden = shadow.hidden = trail.hidden = zone.hidden = true;
    shots.forEach(btn => { btn.disabled = true; btn.classList.remove("gy-aim"); });
  }
  function reset(forward = false, bothAtNet = false) {
    star.cancel();
    choice = "auto";
    picker.take();
    net = forward;
    stop();
    players.top.style.left = "42%";
    players.bottom.style.left = "37%";
    for (const el of Object.values(players)) {
      el.style.transform = "";
      el.style.top = "";
      el.style.scale = "";
      el.classList.remove("gy-swing", "gy-smashing", "gy-saving");
    }
    if (bothAtNet) {
      move("top", 40, 1);
      move("bottom", 40, 1);
    }
    if (formation) {
      for (const [id, half] of Object.entries(formation)) {
        const side = id === "top" || id === "wing" ? "top" : "bottom";
        move(side, base(id), 0, 0, id);
        face(players[id], -half);
      }
    }
    $("gy-rally").textContent = "0";
  }
  // The court narrows towards the far baseline. Offset each body so the paddle meets the shot.
  const close = depth => depth === "short" || depth === "volley" || depth === "pop";
  const groundY = (side, depth) => side === "top" ? (close(depth) ? 44 : 35) : (close(depth) ? 69 : 85);
  const heightAt = (side, depth) => (side === "top" ? 6 : 9) + (high(depth) ? 7 : 0);
  const contactY = (side, depth) => groundY(side, depth) - heightAt(side, depth);
  const contactX = (side, lane, depth) => 50 + lane * (close(depth) ? 27 : side === "top" ? 24 : 31);
  const stance = (side, lane, depth) => contactX(side, lane, depth) - (lane < 0 ? -1 : 1) *
    (close(depth) ? 10 : side === "top" ? 8 : 13);
  // On the middle line the two teammates reach inward from opposite sides.
  const base = id => 50 + formation[id] * (id === "top" || id === "wing" ? 20 : 25);
  const facing = (id, lane) => !lane && formation ? -formation[id] || 1 : Math.sign(lane);
  const reach = (side, lane, depth, id) => formation ?
    contactX(side, lane, depth) - facing(id, lane) * (side === "top" ? 6 : 9) : stance(side, lane, depth);
  function move(side, x, forward, rise = 0, id = side) {
    const top = side === "top", el = players[id];
    el.style.left = x + "%";
    el.style.top = ((top ? 29 : 77) + forward * (top ? 9 : -16) - rise) + "%";
    el.style.scale = 1 + (top ? .16 : -.14)*forward;
  }
  function face(el, lane) {
    el.style.transform = "translate(-50%,-50%) scaleX(" + (lane < 0 ? -1 : 1) + ")";
  }
  function serveStance(from, origin) {
    const to = from === "top" ? "bottom" : "top";
    move(from, stance(from, origin, "deep"), 0);
    move(to, stance(to, -origin, "deep"), 0);
    face(players[from], origin);
    face(players[to], -origin);
  }
  function contact(side, lane, source, style, local, quality, id = side, special, live, drop) {
    const player = players[id];
    const block = live && (source === "short" || source === "volley") && style !== "smash";
    const backhand = facing(id, lane) * (side === "top" ? -1 : 1) < 0;
    if (live) player.dataset.stroke = quality === "save" ? "reach" : style === "smash" ? "overhead" :
      block ? "block" : backhand ? "backhand" : "forehand";
    else delete player.dataset.stroke;
    player.style.setProperty("--reach", facing(id, lane) < 0 ? "-1" : "1");
    player.classList.remove("gy-swing", "gy-smashing", "gy-saving");
    animate(player, quality === "save" ? "gy-saving" : style === "smash" ? "gy-smashing" : "gy-swing");
    position(spark, contactX(side, lane, source), contactY(side, source));
    spark.dataset.quality = quality;
    spark.toggleAttribute("data-bottom", id === "bottom");
    spark.toggleAttribute("data-local", local);
    // Contact also runs on the local press, before the room echoes it.
    // Reuse the spark's animation restart so the court kicks only once.
    const smash = style === "smash";
    spark.toggleAttribute("data-smash", smash);
    court.classList.remove("gy-kick");
    animate(spark, "gy-flash");
    if (smash && !reduced.matches) court.classList.add("gy-kick");
    sound.impact(style, side === "top", local, lane, quality, special, drop ? "drop" : block ? "block" : null);
  }
  // A jump can skip the flight that moved a doubles partner into position.
  function stances() {
    const seats = formation ? Object.keys(players) : ["top", "bottom"];
    return seats.map(id => {
      const {left, transform} = players[id].style;
      return {id, left, transform};
    });
  }
  function launch({from, origin = 0, lane, rally, mine, style = "serve", source = "deep", target = "deep",
                   net:forward = false, receiver_net = false, elapsed = 0, alreadyHit = false,
                   chase = null, cover = 0, pace = 1, extra = 0, quality = "good", flightMs, signature, kitchen = false,
                   tempo, cord = false, fault:failed, running = false, soft_reset = false, serve_aim, drop, guard, supportNet,
                   spin:rotation = "flat", special, teamSave = false, syncReady = false,
                   hitter = from, receiver, playback = null, practice = null, stances:setup}) {
    clearFlight();
    if (setup) {
      for (const {id, left, transform} of setup) {
        Object.assign(players[id].style, {left, transform});
      }
    }
    const to = from === "top" ? "bottom" : "top";
    receiver ??= to;
    if (root.hasAttribute("data-team-boss") && to === "bottom") root.dataset.battleTurn = receiver;
    const wide = Math.abs(lane - origin);
    const speed = {serve:0, normal:0, drive:-170, smash:-450, lob:365, dink:60}[style];
    const volley = target === "volley", airborne = volley || high(target);
    // Keep the original minimum reaction time for perfect shots. Other grades
    // still give the receiver more time even at the fastest rally pace.
    const timing = {perfect:0, great:40, good:85, weak:245, save:315}[quality];
    const minimum = style === "smash" ? 640 : 740;
    const fastest = Math.max(minimum,
      1495 - (tempo ?? rally) * 51 + Math.min(0, speed) - (volley ? 180 : 0));
    const spin = pickleSpin(rotation, quality, lane, from, airborne, target === "short");
    if (special) {
      root.dataset.special = special;
      pickleSpecialFlight(special, spin, receiver_net, quality);
    }
    const placement = serve_aim === "body" ? -100 : serve_aim === "wide" ? 65 : 0;
    const baseTime = fastest + Math.max(0, speed) + (rally ? wide * 32 : 0) + (soft_reset ? 90 : 0) + placement + (cord ? 170 : 0);
    const dur = flightMs ?? Math.round(pace * (Math.max(minimum, baseTime + spin.time) + timing));
    if (chase && spin.adjustment) chase = {...chase, required:chase.required + spin.adjustment};
    const serveBounce = tempo != null && style === "serve" ? .78 : .69;
    const bounce = cord ? .86 : airborne ? 1 : ({smash:.74, drive:.735, lob:.76, dink:.79}[style] ?? serveBounce) + wide*.008 - spin.drop;
    const arc = (drop && target === "short" ? 56 : {smash:25, drive:44, lob:102, dink:40}[style] ?? 58) + wide * 2 + spin.arc;
    // Keep the cue readable on fast volleys and close to contact on slow lobs.
    const lead = Math.max(150, Math.min(245, dur * .14));
    const start = performance.now() - elapsed;
    const unreachable = (playback?.last && !failed) || (!!chase && chase.required > dur);
    // A final, defensive reach only on smashes and wrong-footed returns.
    const rescue = style === "smash" || pickleStretched({style, receiver_net, running}) ? 100 : 0;
    flight = {from, to, kitchen, hitter, receiver, syncReady, spin, start, dur, lead, mine, rally, lane,
      tempo, cord, drop, failed, running, soft_reset, guard, supportNet, unreachable, recover:0, bounce, arc, airborne,
      style, special, source, target, net:forward, receiver_net, origin, chase, cover, extra, rescue, playback, practice,
      ground0:groundY(from, source), ground1:groundY(to, target),
      x0:contactX(from, origin, source), x1:contactX(to, lane, target), previous:parseFloat(players[receiver].style.left)};
    if (cord) {
      // Locate the tape on this particular path, including perspective,
      // spin and the difference between a volley and a baseline contact.
      let lo = 0, hi = bounce;
      for (let i = 0; i < 12; ++i) {
        const mid = (lo + hi)/2;
        if ((picklePath(flight, mid).ground < 54) === (from === "top")) lo = mid;
        else hi = mid;
      }
      flight.clip = hi;
    }
    if (formation) {
      flight.coverStart = parseFloat(players[teammate[receiver]].style.left);
      flight.restStart = parseFloat(players[teammate[hitter]].style.left);
      const startY = parseFloat(players[teammate[hitter]].style.top);
      flight.restDepth = from === "top" ? (startY-29)/9 : (77-startY)/16;
    }
    const label = $("gy-flight-label");
    root.dataset.flight = style;
    if (running) root.dataset.reach = lane < 0 ? "left" : "right";
    root.dataset.quality = quality;
    const heat = pickleHeat(rally);
    if (heat) root.dataset.heat = heat;
    flight.trailLength = heat ? {gold:27, orange:30, fire:33, blue:36, electric:39}[heat] : 24;
    // Single-shot practice holds the last frame indefinitely. Only a
    // continuous rally owns sustained audio.
    if (!playback && !practice) sound.rally(heat, style);
    if (teamSave) root.dataset.teamSave = "";
    label.textContent = soft_reset ? "Soft reset" : teamSave ? "Team save!" : pickleSpecials[special]?.name || signature || (quality === "save" && !alreadyHit ? "Clutch save" : target === "high" && style === "normal" ? "Pop-up" :
      labels[style] || (volley ? "Volley" : ""));
    if (serve_aim) label.textContent = {wide:"Wide serve", body:"Body serve", tee:"Down the T"}[serve_aim];
    if (drop) label.textContent = target === "short" ? "Third-shot drop" : "Drop · Pop-up";
    if (rotation !== "flat") {
      root.dataset.spin = rotation;
      const badge = document.createElement("strong");
      badge.textContent = pickleSpinNames[rotation];
      if (label.textContent) label.append(" ");
      label.append(badge);
    }
    label.hidden = !label.textContent;
    move(from, reach(from, origin, source, hitter), Number(close(source)), 0, hitter);
    face(players[hitter], facing(hitter, origin));
    if (!playback?.paused && elapsed < 100 && !alreadyHit) contact(from, origin, source, style, false, quality, hitter, special, tempo != null, drop);
    if (special === "sync" && elapsed < 100 && !reduced.matches) animate(players[teammate[hitter]], "gy-swing");
    flight.bounced = airborne || elapsed >= bounce * dur;
    flight.stretch = running || close(target) !== receiver_net ||
      Math.abs(reach(to, lane, target, receiver) - flight.previous) > 20;
    controls();
    $("gy-rally").textContent = rally;
    trail.toggleAttribute("data-bottom", hitter === "bottom");
    trail.style.width = "0";
    ball.hidden = shadow.hidden = trail.hidden = false;
    zone.hidden = !mine;
    position(zone, flight.x1, contactY(to, target));
    zone.style.removeProperty("--approach");
    shots.forEach(btn => { btn.disabled = !mine; });
    if (mine) deadline = setTimeout(miss, dur + late + extra + rescue - elapsed);
    if (playback?.paused) {
      // Seeking and returning from practice both draw a silent, stationary frame.
      step(start + elapsed);
      pause(start + elapsed);
    } else frame = requestAnimationFrame(step);
  }
  // A parabola to the bounce, then the shorter rise to the receiver's paddle.
  function step(now) {
    const f = flight;
    // Scale the playback clock only. Preserve chase timing, bounces and trajectory.
    const elapsed = (now - f.start) / f.dur;
    let t = clamp(elapsed);
    if (f.playback && !reduced.matches) {
      t = f.playback.last ? clamp(elapsed - .5 * Math.max(0, elapsed - .56)) : clamp(elapsed * 1.45);
    }
    if (f.playback) {
      // The spotlight starts at the existing half-speed cut, including after a seek.
      court.toggleAttribute("data-slow", f.playback.last && !reduced.matches && elapsed >= .56);
      f.playback.update(t, now - f.start);
    }
    const {from, to, lane, spin, bounce} = f;
    const {x, ground, near} = picklePath(f, t);
    const u = t <= bounce ? t / bounce : (t - bounce) / (1 - bounce);
    const h0 = heightAt(from, f.source), h1 = heightAt(to, f.target);
    const arc = f.style === "lob" ? 78 : f.target === "pop" ? 46 : 21;
    let height = f.airborne ? h0*(1-t) + h1*t + (arc + spin.arc)*t*(1-t) :
      t < bounce ? h0*(1-u) + f.arc*u*(1-u) : pickleRebound(f, u, h1);
    if (f.cord && t < bounce) {
      const v = t < f.clip ? t/f.clip : (t-f.clip)/(bounce-f.clip);
      height = t < f.clip ? h0*(1-v) + 7.5*v + 15*v*(1-v) : 7.5*(1-v) + 11*v*(1-v);
      if (t >= f.clip && !f.clipped) {
        f.clipped = true;
        $("gy-flight-label").textContent = "Net cord · Play on";
        if (!f.playback?.paused && t - f.clip < .08) sound.tape((x-50)/31);
      }
    }
    if (f.tempo != null && f.playback?.last && !f.failed && t >= .56) {
      // Mark the space between the defender's starting lane and contact.
      const start = f.previous, finish = f.x1;
      if (Math.abs(start - finish) > 12 && gap.hidden) {
        position(gap, Math.min(start, finish), Math.min(72, f.ground1));
        gap.style.width = Math.abs(start - finish) + "%";
        gap.dataset.direction = start > finish ? "left" : "right";
        gap.hidden = false;
      }
    }
    shadow.style.opacity = Math.max(.13, 1 - height / 30);
    shadow.style.scale = 1 - height / 56;
    const y = ground - height;
    position(ball, x, y);
    position(shadow, x, ground);
    ball.style.transform = "scale(" + (.68 + .5 * near) + ") rotate(" + (reduced.matches ? 0 : t * spin.rotation) + "deg)";
    if (f.last && !reduced.matches) {
      const dx = (f.last.x - x) * court.clientWidth, dy = (f.last.y - y) * court.clientHeight;
      position(trail, x, y);
      trail.style.transform = "translateY(-50%) rotate(" + Math.atan2(dy, dx) + "rad)";
      trail.style.width = (t < 1 ? Math.min(f.trailLength, t * 90) : 0) + "%";
    }
    f.last = {x,y};
    if (!f.playback?.paused) sound.track(t, x, near, f.style, t >= bounce);
    if (!f.bounced && t >= bounce) {
      f.bounced = true;
      if (t < .9 && !f.playback?.paused) {
        const impact = picklePath(f, bounce);
        position(splash, impact.x, impact.ground);
        if (f.tempo != null) stamp(Math.abs(f.lane) >= .9 ? "IN" : "", impact.x, impact.ground);
        animate(splash, "gy-ripple");
        sound.bounce(to === "top", (impact.x - 50) / 31, f.style);
      }
    }
    const live = f.tempo != null;
    const split = live ? Math.min(.19, 155 / f.dur) : .13;
    const run = f.chase ? clamp((t*f.dur - f.chase.reaction) / (f.chase.required - f.chase.reaction)) :
      clamp((t - split) / ((f.running ? .97 : .85) - split));
    const travel = run * run * (3 - 2 * run);
    const progress = reduced.matches ? Number(run > .55) : travel;
    // Leave a visible gap between the paddle and a ball the companion misses.
    const end = reach(to, lane, f.target, f.receiver) - (f.unreachable ? (lane < 0 ? -9 : 9) : 0);
    if (run > .3) face(players[f.receiver], facing(f.receiver, lane));
    const jump = !f.unreachable && high(f.target) && !reduced.matches ? 6*clamp((t-.85)/.15) : 0;
    // Split at contact, push off toward the ball and plant before the swing.
    // Derive the pose from flight time so a replay seek never queues an animation.
    const moving = live && !reduced.matches;
    const hop = moving && t < split ? Math.sin(Math.PI*t/split)*1.05 : 0;
    const plant = moving && f.stretch ? Math.sin(Math.PI*clamp((run-.65)/.35)) : 0;
    if (moving && f.stretch) {
      const lean = Math.sign(end - f.previous) * plant * (f.running ? 11 : 5);
      players[f.receiver].style.rotate = lean + "deg";
    }
    // A wide recovery carries a little momentum past the plant foot.
    // The brake returns to zero before contact, including on a seek.
    const brake = moving && f.stretch ? Math.sin(Math.PI*clamp((run-.77)/.23)) : 0;
    const runnerX = f.previous + (end - f.previous)*progress + Math.sign(end-f.previous)*brake*1.35;
    // Trigger on distance travelled, even with reduced visual motion.
    // A seek, late spectator join or skipped frame cannot queue old steps.
    if (f.stretch && !f.playback?.paused && t < .9) {
      const landing = run >= .73;
      const crossing = landing ? .73 : .22;
      if (f.lastRun < crossing && run >= crossing && run - crossing < .15) {
        const footX = f.previous + (end - f.previous)*travel;
        sound.footstep(to === "top", (footX - 50)/31, landing);
      }
      f.lastRun = run;
    }
    move(to, runnerX,
      Number(f.receiver_net)*(1-progress) + Number(close(f.target))*progress, jump + hop - plant*.85, f.receiver);
    // Recover toward center after the follow-through. The receiver has to cover
    // the actual depth of this ball before recovering on their own turn.
    const recovering = clamp((t-.22)/.55);
    const recover = reduced.matches ? Number(t > .5) :
      live ? recovering*recovering*(3-2*recovering) : recovering;
    const startX = reach(from, f.origin, f.source, f.hitter);
    const rest = f.net ? "volley" : "deep";
    const recoveryX = formation ? base(f.guard === "switch" ? teammate[f.hitter] : f.hitter) : live ? 50 :
      stance(from, 0, rest) + f.cover * (from === "top" ? 24 : 31);
    const soft = f.soft_reset || f.style === "lob" || f.style === "dink";
    const recovery = formation ? 1 : live && soft ? .9 : .55;
    move(from, startX + (recoveryX - startX)*recover*recovery,
      Number(close(f.source))*(1-recover) + Number(f.net)*recover, moving && Math.abs(recoveryX-startX) > 10 ? .7*Math.sin(Math.PI*recover) : 0, f.hitter);
    if (formation) {
      // Slide toward the play on defense, then return to the assigned half.
      const helper = teammate[f.receiver], resting = teammate[f.hitter];
      // When the partner crosses to take a wide return, clear the landing spot.
      const crossed = lane && lane === formation[helper] && formation[f.receiver] === -lane;
      const helpX = crossed ? base(f.receiver) :
        base(helper) + (lane || -formation[helper]) * (to === "top" ? 6 : 4);
      players[helper].style.left = (f.coverStart + (helpX - f.coverStart)*progress) + "%";
      const restX = f.guard === "switch" ? base(f.hitter) : f.guard === "middle" ?
        50 + formation[resting] * 9 : base(resting);
      const supportX = f.restStart + (restX - f.restStart)*recover;
      if (f.supportNet != null && Number.isFinite(f.restDepth)) {
        move(from, supportX, f.restDepth*(1-recover) + Number(f.supportNet)*recover, 0, resting);
      } else players[resting].style.left = supportX + "%";
    }
    const remaining = f.start + f.dur - now;
    if (f.mine && !reduced.matches && remaining < 550) {
      zone.style.setProperty("--approach", clamp(remaining / 550));
    }
    if (f.mine && !f.input && remaining <= f.lead && now >= f.recover && !f.ready) {
      f.ready = true;
      root.classList.add("gy-ready");
      say(root.classList.contains("gy-overhead") ? "Smash!" : "Hit now!", f.lead + late + f.extra, true);
    }
    if (f.mine && !f.input) {
      if (f.rescue && remaining < -late - f.extra && !root.classList.contains("gy-rescue")) {
        root.classList.add("gy-rescue");
        say("Save!", f.rescue, true);
      }
      root.classList.toggle("gy-perfect", Math.abs(remaining) <= perfect + f.extra/2);
    }
    // Keep the ring in sync during the late grace period, when the ball has stopped.
    if (t < 1 || (f.mine && !f.input)) frame = requestAnimationFrame(step);
    else if (f.playback) f.playback.next();
    else if (f.input) finish(f.input);
    else if (!f.mine && !f.practice) onArrival(f.unreachable, f.chase && f.dur - f.chase.required < 80, f.lane);
  }
  function miss() {
    const f = flight;
    if (f.input) { finish(f.input); return; }
    // In doubles the partner may still reach this ball.
    if (formation) sound.swish();
    else sound.miss(false, f.lane);
    picker.take();
    stop();
    (f.practice ?? onReturn)(null, f.rally, f.lane);
  }
  function finish(input) {
    const f = flight;
    clearFlight();
    // Give local feedback at contact even if a live echo takes a round trip.
    contact("bottom", f.lane, f.target, input.play.style, true, input.play.quality, f.receiver, input.play.special, f.tempo != null, input.play.drop);
    (f.practice ?? onReturn)(input, f.rally, f.lane);
  }
  function swing(lane) {
    const f = flight, now = performance.now();
    if (!f || !f.mine || f.input || f.pausedAt !== undefined) return;
    const delta = now - f.start - f.dur;
    if (delta > late + f.extra + f.rescue) { miss(); return; }
    if (now < f.recover) return;
    if (delta < -f.lead - grace) {
      // A second early tap cannot extend the lock past the perfect window.
      f.recover = Math.min(now + 155, f.start + f.dur - perfect - f.extra/2);
      animate(players.bottom, "gy-swing");
      sound.swish();
      say("Early", 300, true);
      return;
    }
    const saving = delta > late + f.extra;
    const quality = saving ? "save" : pickleQuality(delta, perfect + f.extra/2, f.lead, late + f.extra);
    const shot = saving ? "auto" : choice === "dink" && canDrop() ? "drop" : choice;
    const spin = picker.take();
    const special = !saving && star.selected;
    const play = f.kitchen ? pickleKitchenShot(f, quality) :
      pickleReturn(f, pickleSpecials[special]?.style ?? shot, quality, net);
    if (special) play.special = special;
    star.cancel();
    play.spin = saving ? "flat" : spin;
    f.input = {lane, choice:shot, delta, perfect:quality === "perfect", play};
    choice = "auto";
    shots[lane + 1].classList.add("gy-aim");
    if (delta >= 0) finish(f.input);
  }
  for (const btn of shots) {
    const fire = () => swing(Number(btn.dataset.shot));
    btn.onpointerdown = e => {
      if (e.isPrimary && e.button === 0) fire();
    };
    // Preserve keyboard and assistive clicks without replaying a pointer release.
    btn.onclick = e => { if (e.detail === 0) fire(); };
  }
  document.addEventListener("keydown", e => {
    if (root.hidden || $("gy-resume").open || !$("gy-invite").hidden || $("gy-shots").hidden || e.repeat || e.altKey || e.metaKey || e.ctrlKey) return;
    if (e.code === "KeyE" && !$("gy-tactics").hidden && !$("gy-star").hidden) {
      e.preventDefault();
      $("gy-star").click();
      return;
    }
    if (!$("gy-tactics").hidden && picker.key(e.code)) { e.preventDefault(); return; }
    const tactic = {ArrowUp:"lob", ArrowDown:"dink", KeyW:"net", KeyS:"back"}[e.code];
    if (tactic && !$("gy-tactics").hidden) { e.preventDefault(); picker.close(); select(tactic); return; }
    if (!flight?.mine) return;
    if (e.code === "Space" && e.target.matches("button:not([data-shot])")) return;
    const lane = {ArrowLeft:-1, Space:0, ArrowRight:1}[e.code];
    if (lane !== undefined) { e.preventDefault(); swing(lane); }
  });
  function pause(now = performance.now()) {
    if (!flight || flight.pausedAt !== undefined) return;
    flight.pausedAt = now;
    if (flight.playback) sound.quiet();
    else clearImpact();
    cancelAnimationFrame(frame);
    clearTimeout(deadline);
    drag = null;
  }
  function resume() {
    if (flight?.pausedAt === undefined) return;
    const gap = performance.now() - flight.pausedAt;
    delete flight.pausedAt;
    if (flight.playback) flight.playback.paused = false;
    flight.start += gap;
    if (flight.playback?.atContact) {
      flight.playback.atContact = false;
      contact(flight.from, flight.origin, flight.source, flight.style, false, root.dataset.quality, flight.hitter, flight.special, flight.tempo != null, flight.drop);
    }
    flight.recover = 0;
    if (flight.mine && !flight.input) {
      // Give a returning player time to find the ball again, even mid-swing.
      flight.start = Math.max(flight.start, performance.now() + 550 - flight.dur);
      flight.last = null;
      flight.ready = false;
      root.classList.remove("gy-ready", "gy-perfect", "gy-rescue");
      say("");
    }
    if (flight.mine) {
      deadline = setTimeout(miss, flight.start + flight.dur + late + flight.extra + flight.rescue - performance.now());
    }
    frame = requestAnimationFrame(step);
  }
  function confirmCoverage(guard, supportNet) {
    // The partner's call may cross the local hit in transit. Adjust the recovery
    // without replaying contact, restarting the ball or changing its receiver.
    if (flight && formation && !flight.playback) Object.assign(flight, {guard, supportNet});
  }
  return {player, launch, stop, reset, fault, pause, resume, doubles, star, stances, serveStance, confirmCoverage};
}

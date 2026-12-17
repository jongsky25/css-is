/* One flight at a time. Lanes are screen-relative, in [-1,0,1]. The room owns scoring and network events. */
function officeCourt(onReturn, onArrival, say, sound) {
  "use strict";
  const $ = id => document.getElementById(id);
  const root = $("gy-court-panel"), court = $("gy-court"), ball = $("gy-ball"), zone = $("gy-window");
  const shadow = $("gy-shadow"), trail = $("gy-trail"), spark = $("gy-spark");
  const shots = [...document.querySelectorAll("[data-shot]")];
  const players = {top: $("gy-player-top"), bottom: $("gy-player-bottom")};
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const clamp = n => Math.max(0, Math.min(n, 1));
  const position = (el, x, y) => { el.style.left = x + "%"; el.style.top = y + "%"; };
  const splash = $("gy-bounce");
  const grace = 55, late = 180, perfect = 88;
  let flight, frame, deadline;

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
    el.onanimationend = () => el.classList.remove("gy-swing");
  }
  function stop() {
    cancelAnimationFrame(frame); clearTimeout(deadline);
    flight = null;
    root.classList.remove("gy-ready");
    ball.hidden = shadow.hidden = trail.hidden = zone.hidden = true;
    shots.forEach(btn => { btn.disabled = true; btn.classList.remove("gy-aim"); });
  }
  function reset() {
    stop();
    players.top.style.left = "42%";
    players.bottom.style.left = "37%";
    for (const el of Object.values(players)) {
      el.style.transform = "";
      el.classList.remove("gy-swing");
    }
    $("gy-rally").textContent = "0";
  }
  // The court narrows towards the far baseline. Offset each body so the paddle meets the shot.
  const contactX = (side, lane) => 50 + lane * (side === "top" ? 24 : 31);
  const contactY = side => side === "top" ? 29 : 76;
  const stance = (side, lane) => contactX(side, lane) - (lane < 0 ? -1 : 1) * (side === "top" ? 8 : 13);
  function face(el, lane) {
    el.style.transform = "translate(-50%,-50%) scaleX(" + (lane < 0 ? -1 : 1) + ")";
  }
  function contact(side, lane, fast, local) {
    animate(players[side], "gy-swing");
    position(spark, contactX(side, lane), contactY(side));
    animate(spark, "gy-flash");
    sound.impact(fast, side === "top", local);
  }
  function launch({from, origin = 0, lane, rally, mine, fast = false, unreachable = false, elapsed = 0,
                   alreadyHit = false}) {
    stop();
    const to = from === "top" ? "bottom" : "top";
    // Cross-court shots travel farther. Use the same clock from either player's perspective.
    const wide = Math.abs(lane - origin);
    const dur = Math.max(740, 1580 - rally * 51 - (fast ? 170 : 0)) + (rally ? wide * 32 : 0);
    const bounce = (fast ? .735 : .69) + wide * .008;
    const arc = (fast ? 44 : 58) + wide * 2;
    const start = performance.now() - elapsed;
    flight = {from, to, start, dur, mine, rally, lane, unreachable, recover: 0, bounce, arc,
      x0:contactX(from, origin), x1:contactX(to, lane), previous:parseFloat(players[to].style.left)};
    const hitter = players[from];
    hitter.style.left = stance(from, origin) + "%";
    face(hitter, origin);
    if (elapsed < 100 && !alreadyHit) contact(from, origin, fast, false);
    flight.bounced = elapsed >= bounce * dur;
    flight.squeak = elapsed < .48 * dur && Math.abs(stance(to, lane) - flight.previous) > 20;
    if (rally && rally % 6 === 0 && elapsed < 100) sound.crowd();
    $("gy-rally").textContent = rally;
    ball.hidden = shadow.hidden = trail.hidden = false;
    zone.hidden = !mine;
    position(zone, flight.x1, contactY(to));
    shots.forEach(btn => { btn.disabled = !mine; });
    if (mine) deadline = setTimeout(miss, dur + late - elapsed);
    frame = requestAnimationFrame(step);
  }
  // A parabola to the bounce, then the shorter rise to the receiver's paddle.
  function step(now) {
    const f = flight;
    const t = clamp((now - f.start) / f.dur);
    const {from, to, lane, x0, x1, bounce} = f;
    // The floor takes some forward speed out of the ball. Keep both segments
    // continuous at the bounce, and keep the shadow on the court throughout.
    const distance = (Math.min(t, bounce) + .76 * Math.max(0, t - bounce)) / (bounce + .76 * (1 - bounce));
    // The far baseline is narrower. Project depth before interpolating both axes
    // so the first bounce stays clear of the receiving paddle's target.
    const depth = from === "top" ? distance : 1 - distance;
    const near = depth / (1.55 - .55 * depth);
    const x = x0 + (x1 - x0) * (from === "top" ? near : 1 - near);
    const ground = 35 + 50 * near;
    const u = t < bounce ? t / bounce : (t - bounce) / (1 - bounce);
    const height = t < bounce ? (from === "top" ? 6 : 9) * (1-u) + f.arc*u*(1-u)
                              : (to === "top" ? 6 : 9)*u*(2-u);
    shadow.style.opacity = 1 - height / 26;
    shadow.style.scale = 1 - height / 55;
    const y = ground - height;
    position(ball, x, y);
    position(shadow, x, ground);
    ball.style.transform = "scale(" + (.68 + .5 * near) + ") rotate(" + (reduced.matches ? 0 : t * 480) + "deg)";
    if (f.last && !reduced.matches) {
      const dx = (f.last.x - x) * court.clientWidth, dy = (f.last.y - y) * court.clientHeight;
      position(trail, x, y);
      trail.style.transform = "translateY(-50%) rotate(" + Math.atan2(dy, dx) + "rad)";
      trail.style.width = (t < 1 ? Math.min(24, t * 90) : 0) + "%";
    }
    f.last = {x,y};
    if (f.squeak && t >= .48) {
      f.squeak = false;
      if (t < bounce) sound.squeak();
    }
    if (!f.bounced && t >= bounce) {
      f.bounced = true;
      if (t < .9) {
        position(splash, x, ground);
        animate(splash, "gy-ripple");
        sound.bounce(to === "top");
      }
    }
    const run = clamp((t - .13) / .72);
    const progress = reduced.matches ? Number(run > .55) : run * run * (3 - 2 * run);
    const end = stance(to, lane) - (f.unreachable ? (lane < 0 ? -12 : 12) : 0);
    if (run > .3) face(players[to], lane);
    players[to].style.left = f.previous + (end - f.previous) * progress + "%";
    if (f.mine && !f.input && t >= .86 && now >= f.recover && !f.ready) {
      f.ready = true;
      root.classList.add("gy-ready");
      say("Hit now!", 430, true);
    }
    if (t < 1) frame = requestAnimationFrame(step);
    else if (f.input) finish(f.input);
    else if (!f.mine) onArrival();
  }
  function miss() {
    const f = flight;
    if (f.input) { finish(f.input); return; }
    sound.swish();
    stop();
    onReturn(null, f.rally, f.lane);
  }
  function finish(input) {
    const f = flight;
    stop();
    // Give local feedback at contact even if a live echo takes a round trip.
    contact("bottom", f.lane, input.perfect, true);
    onReturn(input, f.rally, f.lane);
  }
  function swing(lane) {
    const f = flight, now = performance.now();
    if (!f || !f.mine || f.input) return;
    const delta = now - f.start - f.dur;
    if (delta > late) { miss(); return; }
    if (now < f.recover) return;
    if (delta < -.14 * f.dur - grace) {
      // A second early tap cannot extend the lock past the perfect window.
      f.recover = Math.min(now + 155, f.start + f.dur - perfect);
      animate(players.bottom, "gy-swing");
      sound.swish();
      say("Early", 300, true);
      return;
    }
    f.input = {lane, perfect:Math.abs(delta) <= perfect};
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
    if (root.hidden || !flight?.mine || e.repeat || e.altKey || e.metaKey || e.ctrlKey) return;
    if (e.code === "Space" && e.target.matches("button:not([data-shot])")) return;
    const lane = {ArrowLeft:-1, Space:0, ArrowRight:1}[e.code];
    if (lane !== undefined) { e.preventDefault(); swing(lane); }
  });
  return {player, launch, stop, reset};
}

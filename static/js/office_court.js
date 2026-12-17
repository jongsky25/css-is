/* One flight at a time. Lanes are screen-relative, in [-1,0,1]. The room owns scoring and network events. */
function officeCourt(onReturn, onArrival, say) {
  "use strict";
  const $ = id => document.getElementById(id);
  const root = $("gy-court-panel"), court = $("gy-court"), ball = $("gy-ball"), zone = $("gy-window");
  const shadow = $("gy-shadow"), trail = $("gy-trail"), spark = $("gy-spark");
  const shots = [...document.querySelectorAll("[data-shot]")];
  const players = {top: $("gy-player-top"), bottom: $("gy-player-bottom")};
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const clamp = n => Math.max(0, Math.min(n, 1));
  const position = (el, x, y) => { el.style.left = x + "%"; el.style.top = y + "%"; };
  let flight, frame, deadline, audio, sound = false;
  const audioButtons = [$("gy-audio"), $("gy-music")];
  function toggleSound() {
    sound = !sound;
    if (sound && window.AudioContext) {
      audio ??= new AudioContext();
      audio.resume();
    }
    for (const button of audioButtons) {
      button.textContent = sound ? "Sound on" : "Sound off";
      button.setAttribute("aria-pressed", String(sound));
    }
    tone(510);
  }
  audioButtons.forEach(btn => { btn.onclick = toggleSound; });
  function tone(hz, vibrate = false) {
    if (!sound) return;
    if (vibrate && navigator.vibrate) navigator.vibrate(16);
    if (!audio) return;
    const osc = audio.createOscillator(), volume = audio.createGain(), t = audio.currentTime;
    osc.frequency.setValueAtTime(hz, t);
    osc.frequency.exponentialRampToValueAtTime(hz * .5, t + .075);
    volume.gain.setValueAtTime(.095, t);
    volume.gain.exponentialRampToValueAtTime(.001, t + .09);
    osc.connect(volume).connect(audio.destination);
    osc.start(t); osc.stop(t + .1);
  }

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
    shots.forEach(btn => { btn.disabled = true; });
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
  function launch({from, origin = 0, lane, rally, mine, fast = false, unreachable = false, elapsed = 0}) {
    stop();
    const to = from === "top" ? "bottom" : "top";
    const dur = Math.max(740, 1580 - rally * 51 - (fast ? 170 : 0));
    const start = performance.now() - elapsed;
    flight = {from, to, start, dur, mine, rally, lane, unreachable, recover: 0,
      x0:contactX(from, origin), x1:contactX(to, lane), previous:parseFloat(players[to].style.left)};
    const hitter = players[from];
    hitter.style.left = stance(from, origin) + "%";
    face(hitter, origin);
    if (elapsed < 100) {
      animate(hitter, "gy-swing");
      position(spark, flight.x0, contactY(from));
      animate(spark, "gy-flash");
      tone(fast ? 820 : 575, from === "bottom");
    }
    flight.bounced = elapsed >= .69 * dur;
    $("gy-rally").textContent = rally;
    ball.hidden = shadow.hidden = trail.hidden = false;
    zone.hidden = !mine;
    position(zone, flight.x1, contactY(to));
    shots.forEach(btn => { btn.disabled = !mine; });
    if (mine) deadline = setTimeout(miss, dur + 180 - elapsed);
    frame = requestAnimationFrame(step);
  }
  // A parabola to the bounce, then the shorter rise to the receiver's paddle.
  function step(now) {
    const f = flight;
    const t = clamp((now - f.start) / f.dur);
    const {from, to, lane, x0, x1} = f;
    const x = x0 + (x1 - x0) * t;
    const near = from === "top" ? t : 1 - t;
    const ground = 35 + 50 * near;
    const bounce = .69, u = t < bounce ? t / bounce : (t - bounce) / (1 - bounce);
    const height = t < bounce ? (from === "top" ? 6 : 9) * (1-u) + 37*u*(1-u)
                              : (to === "top" ? 6 : 9)*u*(2-u);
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
    if (!f.bounced && t >= bounce) { f.bounced = true; tone(320); }
    const run = clamp((t - .13) / .72);
    const progress = reduced.matches ? Number(run > .55) : run * run * (3 - 2 * run);
    const end = stance(to, lane) - (f.unreachable ? (lane < 0 ? -12 : 12) : 0);
    if (run > .3) face(players[to], lane);
    players[to].style.left = f.previous + (end - f.previous) * progress + "%";
    if (f.mine && !f.input && t >= .86 && now >= f.recover && !f.ready) {
      f.ready = true;
      root.classList.add("gy-ready");
      say("Hit now!", 430);
    }
    if (t < 1) frame = requestAnimationFrame(step);
    else if (f.input) finish(f.input);
    else if (!f.mine) onArrival();
  }
  function miss() {
    const f = flight;
    if (f.input) { finish(f.input); return; }
    stop();
    onReturn(null, f.rally, f.lane);
  }
  function finish(input) {
    const f = flight;
    stop();
    onReturn(input, f.rally, f.lane);
  }
  function swing(lane) {
    const f = flight, now = performance.now();
    if (!f || !f.mine || f.input) return;
    if (now < f.recover) {
      f.recover = now + 300;
      return;
    }
    const delta = now - f.start - f.dur;
    if (delta > 180) { miss(); return; }
    if (delta < -.14 * f.dur) {
      f.recover = now + 400;
      animate(players.bottom, "gy-swing");
      say("Early · wait for the ring", 380);
      return;
    }
    f.input = {lane, perfect:Math.abs(delta) <= 88};
    if (delta >= 0) finish(f.input);
  }
  shots.forEach(btn => { btn.onclick = () => swing(Number(btn.dataset.shot)); });
  document.addEventListener("keydown", e => {
    if (root.hidden || !flight?.mine || e.repeat || e.altKey || e.metaKey || e.ctrlKey) return;
    const lane = {ArrowLeft:-1, Space:0, ArrowRight:1}[e.code];
    if (lane !== undefined) { e.preventDefault(); swing(lane); }
  });
  return {player, launch, stop, reset, tone};
}

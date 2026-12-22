"use strict";

const pickleSpinNames = {top:"Topspin", back:"Backspin", side:"Sidespin", flat:"Flat"};

// The hitter chooses a lane, so the curve must finish at that paddle.
// Both clients derive the same trajectory from the confirmed timing grade.
function pickleSpin(spin, quality, lane, from, airborne, short) {
  const power = {perfect:1, great:.75, good:.5, weak:.25, save:0}[quality];
  const top = spin === "top" ? power : 0;
  const back = spin === "back" ? power : 0;
  const side = spin === "side" ? power : 0;
  const roll = top - back;
  // A center shot breaks to the hitter's right. Outer lanes curve wide.
  const direction = lane || (from === "bottom" ? 1 : -1);
  return {
    // Forward rotation dips earlier and retains more speed off the floor.
    time:140 * back - 105 * top,
    drop:.065 * roll,
    arc:-13 * roll,
    retention:.76 + .21 * top - .33 * back,
    lift:14 * top - 10 * back,
    bend:-direction * side,
    rotation:480 + 550 * top - 1150 * back + 390 * side,
    // Defenders need an extra step for a wide break or a low, short slice.
    adjustment:side * (lane ? 115 : 60) + (short ? 215 * back : 0),
    kick:airborne ? 0 : .12 * side
  };
}

// Project the two segments together so both the shadow and the ball follow
// the same continuous path, including the change of speed at the bounce.
function picklePath(f, t) {
  const {bounce, spin, from, x0, x1} = f;
  // A perforated ball loses speed in flight. Integrate a gently decreasing
  // speed on both sides of impact and normalize to the intended contact.
  const drag = f.tempo == null ? 0 : f.style === "lob" ? .19 : .12;
  const travel = time => time * (1 - drag*time);
  const impact = travel(bounce);
  const distance = (travel(Math.min(t, bounce)) + spin.retention * (travel(Math.max(t, bounce)) - impact)) /
    (impact + spin.retention * (travel(1) - impact));
  const depth = from === "top" ? distance : 1 - distance;
  const near = depth / (1.55 - .55 * depth);
  const fraction = from === "top" ? near : 1 - near;
  // The mirrored bow vanishes at both ends. The second term adds a small
  // change of direction at impact without moving the receiving ring.
  const shift = spin.bend * (40 * distance * (1 - distance) +
    100 * spin.kick * Math.min(t * (1 - bounce), bounce * (1 - t)));
  const x = x0 + (x1 - x0) * fraction + shift;
  const ground = f.ground0 + (f.ground1 - f.ground0) * fraction;
  return {x, ground, near};
}

// A soft ball rises, peaks and starts descending before contact. A drive
// stays low. Both arrive at the same paddle height, including after a slice.
function pickleRebound(f, u, paddle) {
  if (f.tempo == null) return paddle*u*(2-u) + f.spin.lift*u*(1-u);
  const lift = f.style === "dink" ? 1.85 : f.style === "drive" || f.style === "smash" ? .7 : 1.35;
  const curvature = Math.max(.2*paddle, lift*paddle + .55*f.spin.lift);
  return paddle*u + curvature*u*(1-u);
}

// Swap the two pairs of tactic buttons in place, leaving aim available.
function pickleSpinPicker() {
  const $ = id => document.getElementById(id);
  const toggle = $("gy-spin"), row = $("gy-tactics");
  const tactics = [...row.querySelectorAll("[role=group]")];
  const choices = [...$("gy-spin-choices").content.children];
  const buttons = choices.flatMap(group => [...group.children]);
  let open = false, selected = "flat";

  function render() {
    const name = pickleSpinNames[selected];
    toggle.querySelector("span").textContent = open ? "Close" : selected === "flat" ? "Spin" : name;
    toggle.setAttribute("aria-label", open ? "Close spin options" : "Next shot spin, " + name);
  }
  function show(value) {
    if (open === value) return;
    open = value;
    for (let i = 0; i < choices.length; i++) {
      if (open) tactics[i].replaceWith(choices[i]);
      else choices[i].replaceWith(tactics[i]);
    }
    toggle.setAttribute("aria-expanded", String(open));
    render();
  }
  function select(value, focus = false) {
    selected = value;
    if (open) show(false);
    else render();
    toggle.dataset.spin = value;
    for (const btn of buttons) btn.setAttribute("aria-pressed", String(btn.dataset.spin === value));
    if (focus) {
      const next = $("gy-lab-card").hidden ? $("gy-frame") : $("gy-lab-feed");
      next.focus({preventScroll:true});
    }
  }
  toggle.onclick = () => show(!open);
  for (const btn of buttons) btn.onclick = () => select(btn.dataset.spin, true);
  function lock(spin) {
    if (spin && (selected !== spin || open)) select(spin);
    if (!spin && toggle.disabled) select("flat");
    toggle.disabled = !!spin;
  }
  function key(code) {
    if (toggle.disabled) return false;
    if (open && code === "Escape") {
      show(false);
      toggle.focus({preventScroll:true});
      return true;
    }
    const value = {KeyT:"top", KeyB:"back", KeyC:"side", KeyF:"flat"}[code];
    if (!value) return false;
    select(value, true);
    return true;
  }
  function take() {
    const spin = selected;
    if (spin !== "flat" || open) select("flat");
    return spin;
  }
  select("flat");
  return {key, take, lock, close:() => show(false)};
}

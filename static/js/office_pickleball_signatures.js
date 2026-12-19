"use strict";

const pickleSpecials = {
  sync:{name:"Sync Drive", style:"drive"},
  comet:{name:"Comet", style:"drive", spin:"top"},
  frost:{name:"Frost", style:"dink", spin:"back"},
  orbit:{name:"Orbit", style:"lob", spin:"side"}
};

// Modify the same flight on both clients and during playback. A prepared
// defender has time to block a drive, lift a drop or smash a high lob.
function pickleSpecialFlight(id, spin, receiverNet, quality) {
  const power = {perfect:1, great:.85, good:.65, weak:.35}[quality];
  switch (id) {
    case "sync":
      // A flatter drive that keeps the player's spin and the court's minimum reaction time.
      spin.time -= (receiverNet ? 90 : 205) * power;
      spin.arc -= 5 * power;
      spin.retention += .12 * power;
      break;
    case "comet":
      spin.time += receiverNet ? 200 : -145 * power;
      spin.adjustment += receiverNet ? -45 : 100 * power;
      spin.drop += .035;
      break;
    case "frost":
      spin.time += receiverNet ? 60 : -75 * power;
      spin.adjustment = receiverNet ? 0 : spin.adjustment + 135 * power;
      spin.lift -= 11;
      spin.retention -= .14;
      break;
    case "orbit":
      spin.bend *= 1.6;
      spin.arc += 16;
      spin.time += receiverNet ? -170 * power : 120;
      spin.adjustment += receiverNet ? 265 * power : 0;
      break;
  }
}

// A full star is optional. Arming fixes the spin but leaves aim, timing
// and the player's recovery position under their control.
function pickleStar(picker) {
  const button = document.getElementById("gy-star"), text = button.querySelector("span");
  const full = 6;
  let energy = null, armed = false, selected;
  function draw(choice) {
    selected = armed ? {auto:"comet", lob:"orbit", dink:"frost"}[choice] : null;
    const info = pickleSpecials[selected];
    picker.lock(info?.spin);
    if (info) button.dataset.armed = selected;
    else delete button.dataset.armed;
    button.setAttribute("aria-pressed", String(armed));
    if (energy === null) return;
    text.textContent = info?.name ?? (energy === full ? "Ready" : energy + "/" + full);
    button.setAttribute("aria-label", "Signature shot · " + (info ? info.name + " armed" : text.textContent));
  }
  function sync(value) {
    if (value === energy) return;
    energy = value;
    button.hidden = energy === null;
    button.disabled = energy !== full;
    button.style.setProperty("--energy", 100 * energy / full + "%");
    armed = false;
    draw();
  }
  function toggle() {
    if (energy === full) armed = !armed;
  }
  function cancel() {
    if (!armed) return;
    armed = false;
    draw();
  }
  function credit(input, rally) {
    if (energy === null || input.play.quality === "save") return;
    const gain = (input.perfect ? 2 : 0) + (rally >= 4 ? 1 : 0);
    sync(input.play.special ? 0 : Math.min(full, energy + gain));
  }
  return {sync, toggle, cancel, credit, draw, get energy() { return energy; }, get selected() { return selected; }};
}

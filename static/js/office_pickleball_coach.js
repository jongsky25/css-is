"use strict";

// Keep totals and just the last six contacts in this tab. The game decides
// the quality, including the wider windows on Beginner and in practice.
function pickleCoach(menu) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-coach"), open = $("gy-coach-open"), practice = $("gy-coach-practice");
  const lanes = ["Left", "Center", "Right"];
  const styles = {normal:"Return", drive:"Drive", smash:"Smash", lob:"Lob", dink:"Dink"};
  const grades = {perfect:"Perfect", great:"Great", good:"Good", weak:"Weak", save:"Clutch save"};
  let timing, aim, recent, count, popups;

  function reset() {
    dialog.close();
    open.hidden = true;
    timing = {early:0, perfect:0, late:0, save:0};
    aim = [0, 0, 0];
    recent = [];
    count = popups = 0;
    $("gy-coach-shots").replaceChildren();
    $("gy-coach-detail").textContent = "";
  }

  function record({delta, lane, play}) {
    const {quality, style, target} = play;
    const grade = quality === "save" || quality === "perfect" ? quality : delta < 0 ? "early" : "late";
    timing[grade]++;
    aim[lane + 1]++;
    if (style === "normal" && target === "high" && quality === "weak") popups++;
    recent.push({number:++count, grade, delta, lane, quality, style, special:play.special, spin:play.spin});
    if (recent.length > 6) recent.shift();
  }

  function recommend(misses, retry, partial) {
    const {early, perfect, late, save} = timing;
    if (partial && !count) {
      return ["No timing recorded", "This tab has the score but no contact times. Try a timing drill to see how close you are to the gold window.", "timing"];
    }
    if (!count || (!partial && misses >= count)) {
      return ["Find the gold window", "Watch the ring at your paddle. Tap once as it turns gold, even if you aim straight ahead.", "timing"];
    }
    if (retry && retry !== "timing") {
      const tips = {
        lab:["Read the spin", "Swap topspin and backspin. Keep sidespin returns flat. Pick your spin before the bounce, then aim for the marked corner as the ring turns gold."],
        aim:["Follow the target", "Alternate left and right with the target. Choose your side before the ball arrives."],
        touch:["Change the depth", "Choose Lob or Dink as soon as the prompt appears, then tap an aim button at contact."],
        smash:["Take the overhead", "Leave Lob and Dink off. When Smash appears, use any aim button as the ring turns gold."],
      };
      return [...tips[retry], retry];
    }
    if (save >= 2 && save >= early + late) {
      return ["Recover sooner", "You needed several last-second saves. Move to Net to cover dinks and Back to receive lobs.", "touch"];
    }
    if (early + late && (retry === "timing" || perfect <= early + late)) {
      if (early > late) return ["Wait a little longer", "More taps came before the gold window. Pick a direction early, then wait for gold to swing.", "timing"];
      if (late > early) return ["Swing a little sooner", "More taps came after the gold window. Choose your aim before the bounce and tap as the ring turns gold.", "timing"];
      return ["Steady your timing", "Your taps fell on both sides of the gold window. Use the ring at your paddle as a consistent cue.", "timing"];
    }
    if (retry === "timing") return ["Keep the rhythm", "You hit the gold window on every return. Watch the next feed so you can reach every ball.", "timing"];
    if (popups) return ["Keep returns low", "A weak return floated up for a smash. Wait for the gold ring or use a dink to keep the ball low.", "touch"];
    const most = Math.max(...aim);
    if (count >= 3 && most >= count * .7) {
      const side = ["left", "down the center", "right"][aim.indexOf(most)];
      return ["Switch corners", most + " of your " + count + " returns went " + side + ". Draw your opponent wide, then aim for the open side.", "aim"];
    }
    if (count < 3) return ["Build a rhythm", "Try a few more returns. Aim for the gold ring before adding a lob or dink.", "timing"];
    return ["Attack the high ball", "Put that timing to work on an overhead. Stay back against lobs and aim away from your opponent.", "smash"];
  }

  function history() {
    const strip = $("gy-coach-shots");
    strip.replaceChildren();
    for (const shot of recent) {
      const btn = document.createElement("button");
      const ms = Math.round(Math.abs(shot.delta));
      const offset = ms ? ms + " ms " + (shot.delta < 0 ? "before" : "after") + " contact" : "At contact";
      const name = pickleSpecials[shot.special]?.name ?? styles[shot.style];
      const style = shot.spin && shot.spin !== "flat" ? name + " · " + pickleSpinNames[shot.spin] : name;
      const detail = [style, lanes[shot.lane + 1], grades[shot.quality], offset].join(" · ");
      btn.type = "button";
      btn.dataset.grade = shot.grade;
      btn.textContent = shot.number;
      btn.setAttribute("aria-label", "Return " + shot.number + ", " + detail);
      function select() {
        for (const item of strip.children) item.setAttribute("aria-pressed", String(item === btn));
        $("gy-coach-detail").textContent = detail;
      }
      btn.onclick = select;
      strip.append(btn);
      if (shot.number === count) select();
    }
  }

  function report({attempts, returns = count, exercise, hits, lostToSpinMaster}) {
    const misses = attempts - returns;
    const partial = count !== returns;
    $("gy-coach-sample").textContent = returns + (returns === 1 ? " return" : " returns") +
      " · " + misses + (misses === 1 ? " miss" : " misses") +
      (partial ? " · " + count + (count === 1 ? " return" : " returns") + " recorded in this tab" : "");
    for (const id of ["gy-coach-timing", "gy-coach-aim", "gy-coach-history"]) $(id).hidden = !count;
    for (const bar of dialog.querySelectorAll(".gy-coach-bar i")) {
      bar.style.width = (count ? 100 * timing[bar.dataset.grade] / count : 0) + "%";
    }
    for (const cell of dialog.querySelectorAll(".gy-coach-counts span")) {
      cell.querySelector("b").textContent = timing[cell.dataset.grade];
    }
    dialog.querySelectorAll(".gy-coach-court span").forEach((cell, i) => {
      cell.querySelector("b").textContent = aim[i];
      cell.classList.toggle("gy-favorite", aim[i] > count / 2);
    });
    history();
    const [focus, advice, drill] = lostToSpinMaster ?
      ["Read the bounce", "Topspin kicks forward. Wait a beat for backspin and follow the curve on sidespin. Try the three counters in Spin Lab.", "lab"] :
      recommend(misses, hits < attempts ? exercise : null, partial);
    $("gy-coach-focus").textContent = focus;
    $("gy-coach-advice").textContent = advice;
    const label = document.querySelector('#gy-drills input[value="' + drill + '"]').parentElement.querySelector("strong");
    practice.textContent = "Practice · " + label.textContent + " ›";
    practice.onclick = () => {
      dialog.close();
      menu.open(true, undefined, drill);
    };
    open.hidden = false;
  }

  $("gy-coach-close").onclick = () => dialog.close();
  open.onclick = () => {
    dialog.showModal();
    dialog.scrollTop = 0;
  };
  reset();
  return {record, report, reset};
}

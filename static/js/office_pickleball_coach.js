"use strict";

// Retain only five incoming flights in this tab, even in a long match.
// Lower grades come first. Break ties by distance from ideal contact.
function pickleGradeRank(quality) {
  return ["miss", "save", "weak", "good", "great", "perfect"].indexOf(quality ?? "miss");
}

function pickleTrainingPlan() {
  const toughest = [];
  function capture(incoming, input) {
    if (incoming?.from !== "top" || (incoming.receiver && incoming.receiver !== "bottom")) return;
    const reply = input && {lane:input.lane, quality:input.play.quality};
    toughest.unshift({incoming, reply, delta:input?.delta ?? 0});
    toughest.sort((a, b) => pickleGradeRank(a.reply?.quality) - pickleGradeRank(b.reply?.quality) ||
      Math.abs(b.delta) - Math.abs(a.delta));
    if (toughest.length > 5) toughest.pop();
  }
  function session() {
    if (!toughest.length) return [];
    const needsWork = toughest.filter(pair => pair.reply?.quality !== "perfect");
    const pool = needsWork.length ? needsWork : toughest;
    return Array.from({length:5}, (_, i) => pool[i % pool.length]);
  }
  return {capture, session, reset:() => { toughest.length = 0; }};
}

// Keep totals and the last six contacts for the report. The game decides
// the quality, including the wider windows on Beginner and in practice.
function pickleCoach(menu, train) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-coach"), open = $("gy-coach-open"), practice = $("gy-coach-practice");
  const lanes = ["Left", "Center", "Right"];
  const styles = {normal:"Return", drive:"Drive", smash:"Smash", lob:"Lob", dink:"Dink"};
  const grades = {perfect:"Perfect", great:"Great", good:"Good", weak:"Weak", save:"Clutch save"};
  const plan = pickleTrainingPlan(), training = $("gy-training");
  let timing, aim, recent, count, popups, wideMisses;

  function reset() {
    dialog.close();
    open.hidden = training.hidden = true;
    plan.reset();
    timing = {early:0, perfect:0, late:0, save:0};
    aim = [0, 0, 0];
    recent = [];
    count = popups = wideMisses = 0;
    $("gy-coach-shots").replaceChildren();
    $("gy-coach-detail").textContent = "";
  }

  function record(input, incoming) {
    plan.capture(incoming, input);
    if (!input && incoming?.running) wideMisses++;
    if (!input) return;
    const {delta, lane, play} = input;
    const {quality, style, target} = play;
    const grade = quality === "save" || quality === "perfect" ? quality : delta < 0 ? "early" : "late";
    timing[grade]++;
    aim[lane + 1]++;
    if (style === "normal" && target === "high" && quality === "weak") popups++;
    recent.push({number:++count, grade, delta, lane, quality, style, drop:play.drop,
      soft_reset:play.soft_reset, special:play.special, spin:play.spin});
    if (recent.length > 6) recent.shift();
  }

  function recommend(misses, retry, partial) {
    const {early, perfect, late, save} = timing;
    if (partial && !count) {
      return ["No timing recorded", "This tab has the score but no contact times. Try a timing drill to see how close you are to the gold window.", "timing"];
    }
    if (wideMisses >= 2 && !partial) {
      return ["Buy time to recover", "You missed " + wideMisses +
        " balls on the stretch. Try a dink or lob to slow the next exchange.", "touch"];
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
      const name = shot.drop ? (shot.style === "dink" ? "Third-shot drop" : "Drop · Pop-up") :
        shot.soft_reset ? "Soft reset" : pickleSpecials[shot.special]?.name ?? styles[shot.style];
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

  function preview() {
    const [first] = plan.session();
    training.hidden = !first;
    if (!first) return;
    const {incoming, reply, delta} = first;
    const name = !incoming.rally ? (incoming.kitchen ? "Feed" : "Serve") :
      incoming.signature || pickleSpecials[incoming.special]?.name || styles[incoming.style] || "Return";
    const spin = incoming.spin && incoming.spin !== "flat" ? " · " + pickleSpinNames[incoming.spin] : "";
    const grade = reply ? grades[reply.quality] : "Miss";
    $("gy-training-first").textContent = name + spin + " · " + grade;
    $("gy-training-note").textContent = !reply ? "Start with a ball you missed. Watch the ring at your paddle." :
      reply.quality === "perfect" ? "All recorded returns were Perfect. Repeat the closest calls." :
      "You tapped " + Math.round(Math.abs(delta)) + " ms " + (delta < 0 ? "early. Wait for gold." : "late. Aim sooner.");
  }
  $("gy-training-start").onclick = () => {
    dialog.close();
    train(plan.session());
  };

  function report({attempts, returns = count, exercise, hits, lostToSpinMaster, defense}) {
    const section = $("gy-defense");
    section.hidden = !defense || !(defense.wide || defense.net || defense.out);
    if (!section.hidden) {
      const {wide, recovered, left, right, net, out} = defense;
      section.querySelector("strong").textContent = wide ? "Wide shots · " + recovered + " of " + wide + " returned" : "Shot selection";
      const detail = [];
      if (wide > recovered) detail.push("Wide misses · " + left + " left, " + right + " right.");
      if (net || out) detail.push("Faults · " + net + " net, " + out + " out.");
      detail.push(out || net ? "When late, aim a normal return down the middle." :
        left !== right ? "Recover toward the " + (left > right ? "left" : "right") + " sooner after contact." :
        wide === recovered ? "You kept every wide ball in play. Keep recovering after contact." :
        "Try a lob to buy time to recover.");
      section.querySelector("p").textContent = detail.join(" ");
    }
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
    preview();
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

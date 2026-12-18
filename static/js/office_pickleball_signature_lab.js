"use strict";

function pickleSignatureLab(account, start) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-signature-lab");
  const medals = ["Unranked", "Bronze", "Silver", "Gold"];
  const lessons = {
    comet:{move:"★", tip:"Arm the star. Leave Lob and Dink off for a fast topspin drive.",
      counter:"Move up to block the drive before it kicks away."},
    frost:{move:"★ + Dink", tip:"Arm the star and choose Dink. Backspin keeps your drop low.",
      counter:"Move up early to lift the short drop after it bounces."},
    orbit:{move:"★ + Lob", tip:"Arm the star and choose Lob to send a high, curving shot.",
      counter:"Retreat before the lob. Leave Lob and Dink off to smash it."}
  };
  const prefix = "office.gym.signature.lab.v1." + account + ".";
  const temporary = {};
  let id, shot, number, attacks, defenses, perfect, attempts;

  function best(key) {
    let saved;
    try { saved = Number(localStorage.getItem(prefix + key)); } catch { /* Tab only. */ }
    return Math.max(temporary[key] || 0, Number.isInteger(saved) && medals[saved] ? saved : 0);
  }
  function refresh() {
    for (const button of dialog.querySelectorAll("[data-lesson]")) {
      const key = button.dataset.lesson;
      const rank = best(key);
      button.dataset.rank = rank;
      button.querySelector("b").textContent = medals[rank];
    }
    $("gy-signature-save").textContent = Object.keys(temporary).length ?
      "Storage unavailable. New medals last until reload." : "Best medals stay in this browser.";
  }
  function open() {
    refresh();
    dialog.showModal();
  }
  $("gy-signature-open").onclick = open;
  for (const button of dialog.querySelectorAll("[data-lesson]")) {
    button.onclick = () => {
      id = button.dataset.lesson;
      restart();
    };
  }
  function restart() {
    number = attacks = defenses = perfect = attempts = 0;
    start({title:pickleSpecials[id].name + " Lab", drill:api});
  }

  // Alternate independent attempts so a missed attack never skips defense.
  function feed() {
    number++;
    const attack = number % 2 === 1, first = number <= 2;
    const spec = pickleSpecials[id], lesson = lessons[id];
    const stance = id === "orbit" ? "Back" : "Net";
    const side = first ? "Left" : "Right";
    shot = {
      number, total:4, hits:attacks + defenses, attack, stance, startNet:!attack && id === "orbit",
      target:attack ? (first ? -1 : 1) : 0,
      ball:{lane:first ? 1 : -1, pace:first ? 1.25 : 1},
      goal:attack ? lesson.move + " → " + side : stance + " → Hit",
      title:(attack ? "Fire " : "Defend ") + spec.name,
      tip:attack ? lesson.tip : lesson.counter,
      action:attack ? lesson.move + " → " + side + " on gold" : stance + " → Hit, then " + (id === "orbit" ? "Smash" : "Hit again")
    };
    return shot;
  }
  function lesson(launch) {
    const card = $("gy-lab-card");
    card.dataset.lesson = pickleSpecials[id].spin;
    $("gy-lab-step").textContent = "Signature Lab · " + number + " of 4";
    $("gy-lab-title").textContent = shot.title;
    $("gy-lab-tip").textContent = shot.tip;
    $("gy-lab-action").textContent = shot.action;
    pickleLabPrompt("Send ball", launch);
  }

  function judge(input) {
    attempts++;
    let message;
    if (!input) message = "Missed · Tap on gold";
    else if (!shot.attack && !shot.prepared) {
      // Recovery is committed on the setup hit. Changing it as the
      // signature flies only affects the following shot.
      shot.prepared = input.play.net ? "Net" : "Back";
      return {setup:true};
    } else if (shot.attack && input.play.special !== id) message = "Try " + lessons[id].move;
    else if (shot.attack && input.lane !== shot.target) message = "Aim " + (shot.target < 0 ? "left" : "right");
    else if (!shot.attack && shot.prepared !== shot.stance) message = shot.stance + " before first hit";
    else if (!shot.attack && id === "orbit" && input.play.style !== "smash") message = "Leave Lob and Dink off";
    else if (["weak", "save"].includes(input.play.quality)) message = input.delta < 0 ? "Wait for gold" : "Tap sooner";
    const ok = !message;
    if (ok) {
      if (shot.attack) attacks++;
      else defenses++;
      if (input.perfect) perfect++;
      message = input.perfect ? "Perfect!" : shot.attack ? "On target!" : "Defended!";
    }
    return {ok, message, hits:attacks + defenses, complete:number === shot.total};
  }
  function reply(outgoing) {
    const spec = pickleSpecials[id];
    $("gy-goal").textContent = spec.name + " → " + (id === "orbit" && !outgoing.net ? "Smash" : "Hit");
    return {...pickleReturn(outgoing, spec.style, "perfect", false), spin:spec.spin, special:id,
      origin:outgoing.lane, lane:-shot.ball.lane, rally:outgoing.rally + 1, from:"top", mine:true,
      pace:number === 2 ? 1.2 : 1};
  }

  function finish() {
    const hits = attacks + defenses;
    const rank = hits === 4 && perfect >= 2 ? 3 : hits >= 3 ? 2 : attacks && defenses ? 1 : 0;
    if (rank > best(id)) {
      try {
        localStorage.setItem(prefix + id, String(rank));
        delete temporary[id];
      } catch { temporary[id] = rank; }
    }
    $("gy-winner").textContent = pickleSpecials[id].name + (rank ? " · " + medals[rank] : " practice");
    $("gy-summary").textContent = "Attack " + attacks + "/2 · Defense " + defenses + "/2 · " + perfect +
      " Perfect" + (temporary[id] ? " · Tab only" : "");
    $("gy-signature-medal").toggleAttribute("hidden", !rank);
    $("gy-signature-medal").dataset.rank = rank;
    $("gy-again").textContent = "Try again";
    $("gy-again").onclick = restart;
    $("gy-reselect").textContent = "Choose shot";
    $("gy-reselect").onclick = open;
    return attempts;
  }
  function reset() {
    dialog.close();
    $("gy-signature-medal").setAttribute("hidden", "");
    delete $("gy-signature-medal").dataset.rank;
  }
  const api = {feed, lesson, judge, reply, finish, reset, best, open};
  return api;
}

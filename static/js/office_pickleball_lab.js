"use strict";

// Deal once per drill. Reading a prompt twice (including at contact) must
// never change the spin, side or target the player saw.
function pickleSpinLab() {
  const spins = ["top", "back", "side"];
  const counter = {top:"back", back:"top", side:"flat"};
  function mix() {
    const bag = [...spins];
    return spins.map(() => bag.splice(Math.floor(Math.random() * bag.length), 1)[0]);
  }
  // Both corners appear in the mix. Test each spin once without hints at the end.
  const firstLane = Math.random() < .5 ? -1 : 1;
  const lanes = [-1, 1, -1, firstLane, -firstLane];
  const shots = [...spins, ...mix().slice(0, 2), ...mix()].map((spin, index) => {
    const lane = lanes[index] ?? (Math.random() < .5 ? -1 : 1);
    const side = lane < 0 ? "Right" : "Left";
    const reply = counter[spin];
    const answer = pickleSpinNames[reply] + " · " + side;
    return {
      ball:{style:"normal", spin, lane, quality:"perfect", pace:index < 3 ? 1.4 : index < 5 ? 1.25 : 1.1, extra:60},
      goal:index < 5 ? answer : "Aim " + side.toLowerCase(),
      target:-lane, reply, answer, side
    };
  });
  function judge(index, input) {
    const shot = shots[index];
    if (!input) return {ok:false, message:"Missed · Try " + shot.answer};
    if (input.play.spin !== shot.reply || input.lane !== shot.target) {
      return {ok:false, message:"Try " + shot.answer};
    }
    if (!["perfect", "great", "good"].includes(input.play.quality)) {
      return {ok:false, message:input.delta < 0 ? "Right counter! Wait for gold" : "Right counter! Tap sooner"};
    }
    return {ok:true, message:input.perfect ? "Perfect counter!" : "On target!"};
  }
  return {shots, judge};
}

function pickleLabLesson(shot, launch) {
  const $ = id => document.getElementById(id);
  const card = $("gy-lab-card");
  const spin = shot.ball.spin;
  const tips = {
    top:"The ball dips early and kicks forward. Slow the return with backspin.",
    back:"The ball slows after the bounce. Wait for the ring, then drive it with topspin.",
    side:"The ball curves left. Play it flat into the opposite corner."
  };
  const test = shot.number === 4;
  card.dataset.lesson = test ? "mix" : spin;
  $("gy-lab-step").textContent = test ? "Spin Lab · Final five" : "Spin Lab · Lesson " + shot.number + " of 3";
  $("gy-lab-title").textContent = test ? "Mix it up" : pickleSpinNames[spin];
  $("gy-lab-tip").textContent = test ?
    "Five balls, one at a time. Watch the spin label. The last three hide the counter." : tips[spin];
  $("gy-lab-action").textContent = test ? "Good or better · 3 XP per hit" :
    (shot.reply === "flat" ? "Stay flat" : "Spin › " + pickleSpinNames[shot.reply]) + "  →  " + shot.side;
  pickleLabPrompt(test ? "Start the mix" : "Send ball", launch);
}

function pickleLabPrompt(label, launch) {
  const $ = id => document.getElementById(id);
  const card = $("gy-lab-card"), send = $("gy-lab-feed");
  send.textContent = label;
  send.onclick = () => {
    card.hidden = true;
    $("gy-frame").focus({preventScroll:true});
    launch();
  };
  card.hidden = false;
  send.focus({preventScroll:true});
}

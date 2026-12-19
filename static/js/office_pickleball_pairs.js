"use strict";

function pickleLiveDoubles(me, people, artFor, post) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-pairs"), sections = [...$("gy-pairs-teams").children];
  const ready = $("gy-pairs-ready"), leave = $("gy-pairs-leave"), tip = $("gy-pairs-tip");
  const names = ["Tide", "Flare"];
  let state = {teams:[[], []], ready:[]}, timer, deadline, unavailable;
  const entered = id => state.teams.some(team => team.includes(id));
  const called = () => state.call && entered(me);
  function tick() {
    const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    const confirmed = state.ready.includes(me);
    ready.disabled = !seconds || confirmed;
    ready.textContent = (confirmed ? "Ready ✓" : "Ready") + " · " + seconds + "s";
  }
  function draw() {
    const count = state.teams.flat().length;
    const status = state.call ? state.ready.length + "/4 ready" : count + "/4 joined";
    $("gy-pairs-preview").textContent = "Choose your team · " + status;
    $("gy-pairs-status").textContent = status;
    sections.forEach((section, i) => {
      const team = state.teams[i], button = section.querySelector("button");
      button.disabled = unavailable || team.length === 2 || team.includes(me);
      button.textContent = team.includes(me) ? "Your team" : team.length === 2 ? "Full" :
        (entered(me) ? "Switch to " : "Join ") + names[i];
      section.querySelectorAll(".gy-pairs-seat").forEach((seat, j) => {
        const id = team[j], person = people.get(id), pic = seat.firstElementChild;
        const confirmed = state.ready.includes(id);
        seat.classList.toggle("gy-vacant", !id);
        seat.classList.toggle("gy-confirmed", confirmed);
        seat.querySelector("b").textContent = !id ? "Open" : id === me ? "You" : person?.pet || "Companion";
        seat.querySelector("small").textContent = (j ? "Right" : "Left") + (confirmed ? " ✓" : "");
        if (seat.uid !== id) {
          seat.uid = id;
          pic.textContent = id ? "" : "+";
          if (person) artFor(person).then(svg => { if (seat.uid === id) pic.innerHTML = svg; });
        }
      });
    });
    tip.textContent = called() ? "Tap Ready to play. Aim left or right, or hit center to switch defenders." :
      state.call ? "Both teams are full. Watch the match when it starts." :
      unavailable ? "Join when the court is free and you’re out of other queues." :
      entered(me) ? "Everyone gets 30 seconds to confirm once both teams fill up." :
      "Pick the same team as a friend. The first player covers left, the second covers right.";
    ready.hidden = !called();
    if (called()) tick();
    leave.hidden = !entered(me);
  }
  function open() {
    draw();
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    if (called() && !ready.disabled) ready.focus({preventScroll:true});
  }
  function sync(next) {
    const old = state.call;
    state = next;
    clearInterval(timer);
    deadline = performance.now() + state.remaining;
    if (called()) timer = setInterval(tick, 250);
    if (called() && old !== state.call) open();
    else draw();
  }
  function view(match, busy, reserved) {
    unavailable = !!match || busy || reserved;
    $("gy-pairs-open").disabled = unavailable && !entered(me);
    if (busy || match) dialog.close();
    draw();
  }
  async function act(action, side) {
    const call = state.call;
    if (!await post("pairs", {action, side, call}) && state.call === call)
      tip.textContent = "Couldn’t update the lineup. Check the teams and try again.";
  }
  for (const button of dialog.querySelectorAll("[data-pair-side]"))
    button.onclick = () => act("join", Number(button.dataset.pairSide));
  ready.onclick = () => act("ready");
  leave.onclick = () => act("leave");
  $("gy-pairs-open").onclick = $("gy-pairs-next").onclick = open;
  $("gy-pairs-close").onclick = () => dialog.close();

  // Each player sees their own team at the bottom, with left and right
  // reversed across the net. Spectators follow Flare from the near side.
  const near = m => m.teams[0].includes(me) ? 0 : 1;
  const index = (m, id) => m.teams.findIndex(team => team.includes(id));
  const same = (m, a, b) => index(m, a) === index(m, b);
  function role(m, id) {
    const team = index(m, id);
    if (team === near(m)) return id === me || (index(m, me) < 0 && id === m.b) ? "bottom" : "partner";
    return m.teams[team][0] === id ? "wing" : "top";
  }
  function scores(m) {
    const i = near(m);
    return [m.teams[1-i][0], m.teams[i][0]];
  }
  const name = (m, id) => names[index(m, id)];
  function predict(m, lane, play) {
    const opponents = m.teams[1 - near(m)];
    const receiver = lane ? opponents[lane > 0 ? 0 : 1] : opponents[1 - opponents.indexOf(m.hitter)];
    const contact = pickleReturn({...m, net:m.forward[receiver]}, play.style, play.quality, play.net);
    return {...contact, receiver:role(m, receiver), hitter:"bottom"};
  }
  function cue(m) {
    const panel = $("gy-court-panel");
    panel.dataset.pairs = role(m, m.turn);
    const mine = index(m, me) >= 0;
    $("gy-on-air").textContent = m.turn === me ? "Your shot" : mine && same(m, m.turn, me) ? "Partner" :
      (Math.max(m.score[m.a], m.score[m.b]) === Number($("gym").dataset.win) - 1 ? "Match point" : "Live 2v2");
    $("gy-top-name").dataset.team = names[1 - near(m)];
    $("gy-bottom-name").dataset.team = names[near(m)];
  }
  function clear() {
    delete $("gy-court-panel").dataset.pairs;
    delete $("gy-top-name").dataset.team;
    delete $("gy-bottom-name").dataset.team;
    $("gy-pairs-next").hidden = true;
  }
  return {sync, open, view, entered, called, role, scores, name, same, predict, cue, clear,
    close:() => dialog.close(), blocked:id => !!state.call || entered(me) || entered(id)};
}

"use strict";

function pickleLiveDoubles(me, people, artFor, post) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-pairs"), sections = [...$("gy-pairs-teams").children];
  const ready = $("gy-pairs-ready"), leave = $("gy-pairs-leave"), tip = $("gy-pairs-tip");
  const names = ["Tide", "Flare"];
  const formats = [...$("gy-pairs-format").querySelectorAll("button")];
  const goal = Number($("gym").dataset.win);
  let showdown = false;
  let state = {teams:[[], []], ready:[]}, timer, deadline, unavailable;
  const entered = id => state.teams.some(team => team.includes(id));
  const called = () => state.call && entered(me);
  for (const button of formats) button.onclick = () => {
    showdown = button === $("gy-pairs-showdown");
    draw();
  };
  function tick() {
    const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    const confirmed = state.ready.includes(me);
    ready.disabled = !seconds || confirmed;
    ready.textContent = (confirmed ? "Ready ✓" : "Ready") + " · " + seconds + "s";
  }
  function draw() {
    const count = state.teams.flat().length;
    const status = state.call ? state.ready.length + "/4 ready" : count + "/4 joined";
    for (const button of formats) {
      button.disabled = unavailable || count > 0;
      button.setAttribute("aria-pressed", String(showdown === (button === $("gy-pairs-showdown"))));
    }
    const rule = showdown ? "Win 2 games · First to " + goal : "2 vs 2 · First to " + goal;
    if ($("gy-pairs-rule").textContent !== rule) $("gy-pairs-rule").textContent = rule;
    $("gy-pairs-preview").textContent = count ?
      (state.showdown ? "Best of 3" : "One game") + " · " + status : "One game or Best of 3";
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
    tip.textContent = called() && showdown ? "Ready for the series? Leaving ends it for all four players." :
      called() ? "Tap Ready to play. Aim left or right, or hit center to switch defenders." :
      state.call ? "Both teams are full. Watch the match when it starts." :
      unavailable ? "Join when the court is free and you’re out of other queues." :
      entered(me) ? "Everyone gets 30 seconds to confirm once both teams fill up." :
      showdown ? "Keep your partner. Opening serve switches each game. At 1–1, play the gold decider." :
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
    // Keep the local choice through empty room updates. Unlock and reset
    // the selector when the last player leaves or the match starts.
    if (next.teams.some(team => team.length) || state.teams.some(team => team.length))
      showdown = next.showdown;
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
    if (!await post("pairs", {action, side, call, showdown}) && state.call === call)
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
  const charged = m => m.chemistry[m.teams[near(m)][0]].links.length === 2;
  function meter(position, m, id) {
    const node = $("gy-chem-" + position);
    const links = m.chemistry[id].links;
    node.hidden = false;
    node.dataset.team = name(m, id);
    node.setAttribute("aria-label", name(m, id) + " team chemistry");
    node.setAttribute("aria-valuenow", links.length);
    node.setAttribute("aria-valuetext", ["Empty", "One Perfect, partner next", "Sync Drive ready"][links.length]);
    node.toggleAttribute("data-fired", m.special === "sync" && same(m, id, m.hitter));
  }
  function predict(m, lane, play) {
    const opponents = m.teams[1 - near(m)];
    const receiver = lane ? opponents[lane > 0 ? 0 : 1] : opponents[1 - opponents.indexOf(m.hitter)];
    // Mirror the room's charge rule only for the immediate local flight.
    const fire = charged(m) && !play.special && ["normal","drive"].includes(play.style) &&
      !["weak","save"].includes(play.quality);
    const contact = pickleReturn({...m, net:m.forward[receiver]}, fire ? "drive" : play.style, play.quality, play.net);
    if (fire) contact.special = "sync";
    return {...contact, receiver:role(m, receiver), hitter:"bottom"};
  }
  function cue(m) {
    const panel = $("gy-court-panel");
    panel.dataset.pairs = role(m, m.turn);
    const [far, close] = scores(m);
    meter("top", m, far);
    meter("bottom", m, close);
    const mine = index(m, me) >= 0;
    if (m.turn === me) $("gy-on-air").textContent = "Your shot";
    else if (mine && same(m, m.turn, me)) $("gy-on-air").textContent = "Partner";
    else if (!m.series) $("gy-on-air").textContent =
      Math.max(m.score[m.a], m.score[m.b]) === goal - 1 ? "Match point" : "Live 2v2";
    $("gy-top-name").dataset.team = names[1 - near(m)];
    $("gy-bottom-name").dataset.team = names[near(m)];
  }
  function clear() {
    delete $("gy-court-panel").dataset.pairs;
    delete $("gy-top-name").dataset.team;
    delete $("gy-bottom-name").dataset.team;
    $("gy-chem-top").hidden = $("gy-chem-bottom").hidden = true;
    $("gy-pairs-next").hidden = true;
  }
  return {sync, open, view, entered, called, role, scores, name, same, charged, predict, cue, clear,
    close:() => dialog.close(), blocked:id => !!state.call || entered(me) || entered(id)};
}

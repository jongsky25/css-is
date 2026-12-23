"use strict";

function pickleLiveDoubles(me, people, artFor, post) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-pairs"), sections = [...$("gy-pairs-teams").children];
  const ready = $("gy-pairs-ready"), leave = $("gy-pairs-leave"), tip = $("gy-pairs-tip");
  const names = ["Tide", "Flare"];
  const formats = [...$("gy-pairs-format").querySelectorAll("button")];
  const goal = Number($("gym").dataset.win);
  const vote = pickleDoublesVote(me, people, artFor, post, open);
  const refill = pickleFindFourth(me, people, artFor, post, open);
  let format = "single";
  const formatOf = lineup => lineup.classic ? "classic" : lineup.round_robin ? "round" : lineup.showdown ? "showdown" : "single";
  let state = {teams:[[], []], ready:[]}, timer, deadline, unavailable;
  const entered = id => state.teams.some(team => team.includes(id));
  const called = () => state.call && entered(me);
  for (const button of formats) button.onclick = () => {
    format = button.dataset.format;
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
      button.setAttribute("aria-pressed", String(format === button.dataset.format));
    }
    const round = format === "round", showdown = format === "showdown";
    $("gy-rotation-tip").hidden = !round;
    $("gy-chem-tip").hidden = round;
    const rule = format === "classic" ? "Serve to score · Win by two" :
      round ? "3 games · First to " + goal : showdown ? "Win 2 games · First to " + goal : "2 vs 2 · First to " + goal;
    if ($("gy-pairs-rule").textContent !== rule) $("gy-pairs-rule").textContent = rule;
    $("gy-pairs-preview").textContent = vote.available() ? "Rematch vote open" :
      refill.available() ? refill.preview() : count ?
      (format === "classic" ? "Classic 11" : round ? "Round Robin" : showdown ? "Best of 3" : "One game") + " · " + status : "One game · Best of 3 · Round Robin";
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
    tip.textContent = format === "classic" ?
      "Start on server 2, then both partners serve. Weak sideline hits go out. Weak soft shots hit the net." :
      called() && round ? "Ready for all 3 games? Leaving ends the challenge." :
      called() && showdown ? "Ready for the series? Leaving ends it for all four players." :
      called() ? "Tap Ready to play. Aim left or right, or hit center to switch defenders." :
      state.call ? "Both teams are full. Watch the match when it starts." :
      unavailable ? "Join when the court is free and you’re out of other queues." :
      entered(me) ? "Everyone gets 30 seconds to confirm once both teams fill up." :
      round ? "Choose your first partner. Teams rotate after each game." :
      showdown ? "Keep your partner. Opening serve switches each game. At 1–1, play the gold decider." :
      "After two turns in a row, your partner covers the next return. Serves still rotate.";
    if (request) tip.textContent = people.get(request.from).pet + " wants to play with you. Join " +
      names[request.side] + " to team up, or close to pass.";
    ready.hidden = !called();
    $("gy-partner-open").hidden = !!called();
    if (called()) tick();
    leave.hidden = !entered(me);
  }
  function open() {
    draw();
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    if (called() && !ready.disabled) ready.focus({preventScroll:true});
  }
  let rejoin, request;
  function sync(next, departed) {
    const old = state.call;
    // A vote never books a seat. Offer the remaining players an explicit way back.
    if (departed != null && departed !== me && state.rematch?.keep.flat().includes(me)) {
      rejoin = {side:state.rematch.keep.findIndex(team => team.includes(me)), format:formatOf(state.rematch)};
    }
    // Keep the local choice through empty room updates. Unlock and reset
    // the selector when the last player leaves or the match starts.
    if (next.teams.some(team => team.length) || state.teams.some(team => team.length))
      format = formatOf(next);
    state = next;
    if (request && (entered(me) || state.teams[request.side].length !== 1 ||
        state.teams[request.side][0] !== request.from)) request = null;
    vote.sync(state.rematch);
    refill.sync(state.refill);
    if (rejoin && (state.rematch || entered(me) || state.teams[rejoin.side].length === 2 ||
        (state.teams.flat().length && format !== rejoin.format))) rejoin = null;
    if (rejoin) $("gy-pairs-next").textContent = "Rejoin " + names[rejoin.side];
    clearInterval(timer);
    deadline = performance.now() + state.remaining;
    if (called()) timer = setInterval(tick, 250);
    if (called() && old !== state.call) open();
    else draw();
  }
  function view(match, busy, reserved) {
    unavailable = !!match || busy || reserved;
    $("gy-pairs-open").disabled = unavailable && !entered(me);
    if (unavailable && rejoin) {
      rejoin = null;
      $("gy-pairs-next").textContent = "Teams";
    }
    if (unavailable || (request && !people.has(request.from))) request = null;
    if (busy || match) dialog.close();
    refill.view(unavailable);
    draw();
  }
  async function act(action, side, partner) {
    const call = state.call;
    const options = {classic:format === "classic", showdown:format === "showdown", round_robin:format === "round"};
    if (!await post("pairs", {action, side, call, partner, ...options}) && state.call === call)
      tip.textContent = "Couldn’t update the lineup. Check the teams and try again.";
  }
  // A prompt is a suggestion only. The server checks the named player
  // still occupies the open side when the recipient chooses Join.
  function promptPartner({from, side}) {
    if (unavailable || entered(me) || !people.has(from) ||
        state.teams[side]?.length !== 1 || state.teams[side][0] !== from) return;
    request = {from, side};
    open();
  }
  function together(id) {
    if (unavailable || !people.has(id)) return null;
    if (state.rematch) {
      if (!vote.available()) return null;
      const option = ["keep", "shuffle"].find(key =>
        state.rematch[key].some(team => team.includes(me) && team.includes(id)));
      if (!option) return null;
      return {label:option === "keep" ? "Review same teams" : "Review shuffled teams", play() {
        vote.open();
        $("gy-vote").querySelector('[data-lineup="' + option + '"]').focus();
      }};
    }
    if (entered(me) || !["rest", "watching"].includes(people.get(id).activity)) return null;
    const waiting = state.teams.findIndex(team => team.includes(id));
    const side = waiting >= 0 ? waiting : state.teams.findIndex(team => !team.length);
    if (side < 0 || state.teams[side].length === 2) return null;
    return {label:waiting >= 0 ? "Join " + names[side] + " together" : "Invite to play together", play() {
      if (!state.teams.flat().length) format = "single";
      open();
      act(waiting >= 0 ? "join_partner" : "team_up", side, id);
    }};
  }
  for (const button of dialog.querySelectorAll("[data-pair-side]"))
    button.onclick = () => {
      const side = Number(button.dataset.pairSide);
      if (request?.side === side) act("join_partner", side, request.from);
      else act("join", side);
    };
  dialog.onclose = () => { request = null; };
  ready.onclick = () => act("ready");
  leave.onclick = () => act("leave");
  $("gy-pairs-open").onclick = () => refill.available() ? refill.open() : vote.open();
  $("gy-pairs-next").onclick = () => {
    if (!rejoin) return vote.open();
    const {side, format:previous} = rejoin;
    rejoin = null;
    $("gy-pairs-next").textContent = "Teams";
    format = previous;
    open();
    act("join", side);
  };
  $("gy-pairs-close").onclick = () => dialog.close();

  // Each player sees their own team at the bottom, with left and right
  // reversed across the net. Spectators follow Flare from the near side.
  const near = m => m.teams[0].includes(me) ? 0 : 1;
  const index = (m, id) => m.teams.findIndex(team => team.includes(id));
  const same = (m, a, b) => index(m, a) === index(m, b);
  function role(m, id) {
    const team = index(m, id);
    if (team === near(m)) return id === me || (index(m, me) < 0 && id === m.b) ? "bottom" : "partner";
    return (m.formation || m.teams)[team][0] === id ? "wing" : "top";
  }
  function scores(m) {
    const i = near(m);
    return [m.teams[1-i][0], m.teams[i][0]];
  }
  const name = (m, id) => names[index(m, id)];
  const charged = m => m.chemistry[m.teams[near(m)][0]].links.length === 2;
  function supportNet(m, hitter, guard) {
    const helper = m.teams[index(m, hitter)].find(id => id !== hitter);
    return guard === "middle" || (guard !== "line" && m.forward[helper]);
  }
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
    const receiver = m.receivers[lane + 1];
    // Mirror the room's charge rule only for the immediate local flight.
    const fire = charged(m) && !play.special && !play.drop && ["normal","drive"].includes(play.style) &&
      !["weak","save"].includes(play.quality);
    const contact = pickleReturn({...m, net:m.forward[receiver]},
      play.drop ? "drop" : fire ? "drive" : play.style, play.quality, play.net);
    if (fire) contact.special = "sync";
    return {...contact, receiver:role(m, receiver), hitter:"bottom", guard:m.signal,
      supportNet:supportNet(m, me, m.signal)};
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
    else if (!m.series && !m.rotation && !m.classic) $("gy-on-air").textContent =
      Math.max(m.score[m.a], m.score[m.b]) === goal - 1 ? "Match point" : "Live 2v2";
    $("gy-top-name").dataset.team = names[1 - near(m)];
    $("gy-bottom-name").dataset.team = names[near(m)];
  }
  function clear() {
    delete $("gy-court-panel").dataset.pairs;
    delete $("gy-top-name").dataset.team;
    delete $("gy-bottom-name").dataset.team;
    $("gy-chem-top").hidden = $("gy-chem-bottom").hidden = true;
    $("gy-pairs-next").hidden = $("gy-refill-open").hidden = true;
  }
  return {sync, open, view, refill, together, promptPartner, entered, called, role, scores, name, same, charged, predict, supportNet, cue, clear, pass:vote.pass,
    close() { dialog.close(); refill.close(); }, blocked:id => !!state.call || entered(me) || entered(id)};
}

// Everyone sees the exact same proposed partners. Voting never reserves the court.
function pickleDoublesVote(me, people, artFor, post, openTeams) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-vote"), tip = $("gy-vote-tip"), next = $("gy-pairs-next");
  const buttons = [...dialog.querySelectorAll("[data-lineup]")];
  let ballot, deadline, timer, pending = false;
  function tick() {
    const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    $("gy-vote-clock").textContent = seconds + "s";
    for (const button of buttons) button.disabled = pending || !seconds;
  }
  function draw() {
    if (!ballot) return;
    const votes = Object.values(ballot.votes), mine = ballot.votes[me];
    $("gy-vote-format").textContent = ballot.classic ? "Classic 11" : ballot.round_robin ? "Round Robin" : ballot.showdown ? "Best of 3" : "One game";
    for (const button of buttons) {
      const choice = button.dataset.lineup;
      const count = votes.filter(vote => vote === choice).length;
      button.setAttribute("aria-pressed", String(mine === choice));
      button.querySelector("strong").textContent = count + "/4";
      if (choice === "either") continue;
      const ids = ballot[choice].flat();
      button.querySelectorAll(".gy-vote-player").forEach((slot, i) => {
        const id = ids[i], person = people.get(id);
        if (id === slot.uid || !person) return;
        slot.uid = id;
        slot.lastElementChild.textContent = me === id ? "You" : person.pet || "Companion";
        slot.firstElementChild.replaceChildren();
        artFor(person).then(svg => { if (slot.uid === id) slot.firstElementChild.innerHTML = svg; });
      });
    }
    const split = votes.includes("keep") && votes.includes("shuffle");
    tip.textContent = split ? "Split vote. Switch to Either if both lineups work for you." :
      mine ? votes.length + "/4 voted. Tap again to undo. Four Either votes keep teams." :
      ballot.round_robin ? "Choose opening teams. Four Either votes keep the first lineup." :
      "All four must agree. Four Either votes keep teams.";
    $("gy-vote-back").textContent = mine ? "Withdraw" : "Back";
    tick();
  }
  function sync(offer) {
    ballot = offer?.keep.flat().includes(me) ? offer : null;
    clearInterval(timer);
    if (!ballot) {
      next.textContent = "Teams";
      dialog.close();
      return;
    }
    const n = Object.keys(ballot.votes).length;
    next.textContent = n ? "Vote · " + n + "/4" : "Rematch";
    deadline = performance.now() + ballot.remaining;
    if (dialog.open) {
      draw();
      timer = setInterval(tick, 250);
    }
  }
  function open() {
    if (!ballot) return openTeams();
    draw();
    dialog.showModal();
    clearInterval(timer);
    timer = setInterval(tick, 250);
  }
  async function vote(action) {
    if (!ballot || pending) return false;
    const call = ballot.call;
    pending = true;
    tick();
    const ok = await post("pairs", {action, call});
    pending = false;
    if (ballot?.call === call) {
      tick();
      if (!ok) tip.textContent = "Couldn’t update the vote. Try again.";
    }
    return ok;
  }
  for (const button of buttons) button.onclick = () => {
    const choice = button.dataset.lineup;
    vote(ballot?.votes[me] === choice ? "undo" : choice);
  };
  function back() {
    if (pending) return;
    if (ballot?.votes[me]) vote("undo").then(ok => { if (ok) dialog.close(); });
    else dialog.close();
  }
  const pass = () => vote("pass");
  dialog.oncancel = event => { event.preventDefault(); back(); };
  dialog.onclose = () => clearInterval(timer);
  $("gy-vote-close").onclick = $("gy-vote-back").onclick = back;
  $("gy-vote-new").onclick = async () => {
    if (await pass()) {
      dialog.close();
      openTeams();
    }
  };
  return {sync, open, pass, available:() => !!ballot};
}

// Opt in to the old positions first. Only a complete group gets a fresh Ready call.
function pickleFindFourth(me, people, artFor, post, openTeams) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-refill"), join = $("gy-refill-join"), next = $("gy-refill-open");
  const slots = [...$("gy-refill-teams").querySelectorAll("section > div")];
  let offer, timer, deadline, pending = false;
  const original = () => offer?.original.includes(me);
  const available = () => !!offer && (original() || (offer.joined.length > 0 && (!offer.fourth || offer.fourth === me)));
  function preview() {
    return (original() || offer.fourth ? "Find a fourth" : "Open seat") + " · " + offer.joined.length + "/4 joined";
  }
  function tick() {
    const seconds = Math.max(0, Math.ceil((deadline - performance.now())/1000));
    $("gy-refill-clock").textContent = seconds + "s";
    join.disabled = pending || !seconds;
  }
  function draw() {
    $("gy-refill-format").textContent = offer.classic ? "Classic 11" : offer.round_robin ? "Round Robin" :
      offer.showdown ? "Best of 3" : "One game";
    slots.forEach((slot, index) => {
      const id = offer.original[index] ?? offer.fourth, person = people.get(id);
      const joined = offer.joined.includes(id), pic = slot.querySelector("i");
      slot.dataset.state = !id ? "open" : joined ? "joined" : "waiting";
      slot.querySelector("b").textContent = !id ? "Open" : id === me ? "You" : person?.pet || "Companion";
      slot.querySelector("small").textContent = joined ? "✓ Joined" : id ? "Waiting" : "Fourth player";
      if (slot.uid === id) return;
      slot.uid = id;
      pic.textContent = id ? "" : "+";
      if (person) artFor(person).then(svg => { if (slot.uid === id) pic.innerHTML = svg; });
    });
    const mine = offer.joined.includes(me);
    join.textContent = mine ? "Withdraw" : original() ? "Keep my seat" : "Join open seat";
    join.setAttribute("aria-pressed", String(mine));
    $("gy-refill-note").textContent = offer.joined.length + "/4 joined · " +
      (!offer.joined.length ? "Keep your seat to show the opening in Live Doubles." :
        mine ? "You can close this while you wait." : "Join this lineup before time runs out.");
    tick();
  }
  function view(busy) {
    const teams = $("gy-pairs-next");
    next.hidden = busy || !original() || teams.hidden;
    teams.className = next.hidden ? "gy-gold" : "gy-pill";
    if (busy || !available()) dialog.close();
  }
  function sync(proposal) {
    offer = proposal;
    if (!available()) { dialog.close(); return; }
    deadline = performance.now() + offer.remaining;
    if (dialog.open) draw();
  }
  function open() {
    if (!available()) return openTeams();
    draw();
    if (!dialog.open) dialog.showModal();
    clearInterval(timer);
    timer = setInterval(tick, 250);
  }
  join.onclick = async () => {
    if (pending || !available()) return;
    const call = offer.call;
    pending = true;
    tick();
    const action = offer.joined.includes(me) ? "unjoin" : "refill";
    const ok = await post("pairs", {action, call});
    pending = false;
    if (offer?.call === call) {
      tick();
      if (!ok) $("gy-refill-note").textContent = "Lineup changed. Check who’s here and try again.";
    }
  };
  next.onclick = open;
  $("gy-refill-close").onclick = () => dialog.close();
  $("gy-refill-other").onclick = () => { dialog.close(); openTeams(); };
  dialog.onclose = () => clearInterval(timer);
  return {view, sync, open, available, preview, close:() => dialog.close()};
}

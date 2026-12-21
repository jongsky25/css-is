"use strict";

function pickleTournament(me, nameOf, post, watch) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-tournament"), rounds = [...$("gy-draw").children];
  const join = $("gy-draw-join"), ready = $("gy-draw-ready"), leave = $("gy-draw-leave");
  const note = $("gy-draw-note"), status = $("gy-draw-status");
  const stages = ["Semifinal 1", "Semifinal 2", "Final"];
  let state = {seeds:[], games:[], pair:[], withdrawn:[], ready:[], status:"lobby"};
  let match, busy, blocked, deadline, timer;
  const active = () => state.status === "playing" || state.status === "ready";
  const entered = id => (active() || state.status === "lobby") && state.seeds.includes(id) &&
    !state.withdrawn.includes(id) && !state.games.some(game => game.loser === id);
  const called = () => state.call && state.pair.includes(me) && entered(me);
  const name = id => id === me ? "You" : state.names[id] || nameOf(id);
  function tick() {
    const seconds = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    ready.disabled = !seconds || state.ready.includes(me);
    ready.textContent = (state.ready.includes(me) ? "Ready ✓" : "Ready") + " · " + seconds + "s";
  }
  function draw() {
    const {games, seeds, pair} = state;
    const stage = stages[games.length];
    const finished = state.status === "finished", cancelled = state.status === "cancelled";
    const next = finished ? name(games[2].winner) + " · Champion" : cancelled ? "No champion" :
      active() ? stage + (state.call ? " · Ready check" : " · Live") : seeds.length + "/4 joined";
    $("gy-tournament-preview").textContent = next;
    for (const [i, round] of rounds.entries()) {
      const game = games[i], current = active() && games.length === i;
      const ids = i === 2 ? [games[0]?.winner, games[1]?.winner] : seeds.slice(i*2, i*2 + 2);
      round.classList.toggle("gy-draw-now", current);
      round.querySelector("small").textContent = game ? game.reason === "points" ? "Done" : "Walkover" :
        current ? state.call ? "Next" : "Live" : "";
      round.querySelectorAll("div").forEach((row, j) => {
        const id = ids[j];
        row.classList.toggle("gy-draw-won", game?.winner === id && !!id);
        row.classList.toggle("gy-draw-empty", !id);
        row.querySelector("i").textContent = i === 2 ? "★" : i*2+j+1;
        row.querySelector("span").textContent = id ? name(id) : i === 2 ? "Winner " + (j+1) : "Open slot";
        row.querySelector("b").textContent = game ? game.reason === "points" ? (j ? game.right : game.left) :
          game.winner === id ? "✓" : "–" : state.withdrawn.includes(id) ? "Out" : current && state.call ?
          state.ready.includes(id) ? "✓" : "…" : current && match?.tournament ? match.score[id] : "";
      });
    }
    status.textContent = next;
    note.textContent = finished ? games[2].winner === me ?
      "You won the Court Crown! Pin it in the Trophy Room." : "Join again to start a fresh bracket." :
      cancelled ? "Tournament ended without a played final. Start a new bracket." :
      called() ? "Confirm your spot against " + name(pair.find(id => id !== me)) + "." :
      active() ? entered(me) ? "You’re still in. Watch for your ready check." : "Follow the bracket and cheer from the sidelines." :
      "Players pair in join order. Tap Ready within 30 seconds when called.";
    leave.hidden = !entered(me);
    ready.hidden = !called();
    if (called()) tick();
    join.hidden = active() || entered(me);
    join.disabled = !state.draw || !!match || busy || blocked;
    join.textContent = finished || cancelled ? "Start new bracket" : "Join tournament";
    if (!join.hidden && join.disabled) note.textContent = "Join when the court is free and you’re out of the queue.";
    $("gy-draw-watch").hidden = !match?.tournament || busy;
  }
  function close() { dialog.close(); }
  function open() {
    draw();
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    if (called() && !ready.disabled) ready.focus({preventScroll:true});
  }
  function sync(next) {
    const previous = state.call;
    state = next;
    deadline = performance.now() + state.remaining;
    clearInterval(timer);
    if (called()) timer = setInterval(tick, 250);
    if (called() && previous !== state.call) open();
    else draw();
  }
  function view(current, unavailable, queued) {
    match = current;
    busy = unavailable;
    blocked = queued;
    $("gy-tournament-open").disabled = busy;
    if (busy && !called()) close();
    draw();
  }
  function score(current) {
    match = current;
    if (dialog.open) draw();
  }
  async function act(action) {
    const {call, draw} = state;
    if (!await post("tournament", {action, call, draw}) && call === state.call)
      note.textContent = "Couldn’t update your place. Check the bracket and try again.";
  }
  join.onclick = () => act("join");
  ready.onclick = () => act("ready");
  leave.onclick = () => act("leave");
  $("gy-draw-watch").onclick = () => { close(); watch(); };
  $("gy-tournament-open").onclick = $("gy-bracket-next").onclick = open;
  $("gy-draw-close").onclick = close;
  return {open, close, sync, view, entered, active, score, called,
    blocked:id => active() || entered(me) || entered(id)};
}

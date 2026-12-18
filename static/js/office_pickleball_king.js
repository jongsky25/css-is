"use strict";

// The room owns the queue and clock. The countdown here only displays
// time left on the current pairing, including after a fresh snapshot.
function pickleKing(me, nameOf, post) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-king"), join = $("gy-king-join"), leave = $("gy-king-leave");
  const ready = $("gy-king-ready"), timer = $("gy-king-time"), note = $("gy-king-note");
  let state = {line:[], ready:[], best:{}}, match, deadline, interval, missed = false;
  const queued = id => state.line.includes(id);
  const called = () => state.call && state.line.slice(0, 2).includes(me);
  const wins = n => n + (n === 1 ? " win" : " wins");
  function tick() {
    const secs = Math.max(0, Math.ceil((deadline - performance.now()) / 1000));
    timer.textContent = secs + "s";
    if (!secs) ready.disabled = true;
  }
  function draw() {
    const {holder, streak, line, best} = state;
    const position = line.indexOf(me) + 1, defending = holder === me;
    const live = match?.king;
    const leader = holder ? nameOf(holder) + " · " + wins(streak) : live ? "Crown in play" : "Open crown";
    const place = defending ? "Defending · " + wins(streak) : "Queue #" + position;
    $("gy-king-preview").textContent = position ? place : leader + " · " + line.length + " waiting";
    $("gy-king-watch").textContent = position ? "#" + position : "Queue";
    $("gy-king-next").textContent = called() ? "Ready check" : position ? place : "Join queue";
    $("gy-king-holder").textContent = leader;
    $("gy-king-record").textContent = best.wins ? "Room best · " + best.pet + " · " + wins(best.wins) : "Set the first streak";
    $("gy-king-count").textContent = line.length;
    const list = $("gy-king-list");
    list.replaceChildren(...line.map((id, i) => {
      const row = document.createElement("li");
      row.classList.toggle("gy-mine", id === me);
      const name = document.createElement("span"), badge = document.createElement("b");
      name.textContent = nameOf(id);
      badge.textContent = state.ready.includes(id) ? "Ready" : holder === id ? "Defender" :
        state.call && i < 2 ? "Up now" : "Waiting";
      row.append(name, badge);
      return row;
    }));
    if (!line.length) {
      const empty = document.createElement("li");
      empty.textContent = "No one waiting yet";
      list.append(empty);
    }
    join.hidden = !!position;
    leave.hidden = !position;
    leave.textContent = defending ? "Step down" : "Leave queue";
    ready.hidden = timer.hidden = !called();
    ready.disabled = state.ready.includes(me);
    ready.textContent = ready.disabled ? "Ready ✓" : "Ready to play";
    if (called()) {
      const other = line[0] === me ? line[1] : line[0];
      note.textContent = (ready.disabled ? "Waiting for " : "Play against ") + nameOf(other);
      tick();
    } else if (missed) note.textContent = "Time ran out. Rejoin when ready.";
    else if (position) note.textContent = defending ? "You hold the court. Waiting for a challenger." :
      match ? "You’re #" + position + ". Watch for the ready check." : position === 1 ?
        "Waiting for a second player." : "You’re #" + position + " in line.";
    else note.textContent = "Tap Ready within 20 seconds when called.";
  }
  function open() {
    draw();
    if (!dialog.open) dialog.showModal();
    const action = called() ? ready : queued(me) ? leave : join;
    if (!action.disabled) action.focus({preventScroll:true});
  }
  function sync(next, expired) {
    const previous = state.call;
    missed = expired && called() && !next.line.includes(me);
    state = next;
    deadline = performance.now() + state.remaining;
    clearInterval(interval);
    if (called()) interval = setInterval(tick, 250);
    draw();
    if (called() && previous !== state.call) open();
  }
  function view(current, busy) {
    match = current;
    $("gy-king-open").disabled = busy;
    if (busy) dialog.close();
    draw();
  }
  async function act(action) {
    const call = state.call;
    if (!await post("king", {action, call}) && call === state.call) {
      note.textContent = "Couldn’t update your spot. Check the queue and try again.";
    }
  }
  join.onclick = () => act("join");
  ready.onclick = () => act("ready");
  leave.onclick = () => { act("leave"); dialog.close(); };
  $("gy-king-open").onclick = $("gy-king-watch").onclick = $("gy-king-next").onclick = open;
  $("gy-king-close").onclick = () => dialog.close();
  return {sync, view, open, queued, close:() => dialog.close(),
    blocked:id => !!state.call || queued(me) || queued(id),
    get streak() { return state.streak; }, get holder() { return state.holder; }};
}

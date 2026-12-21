"use strict";

// One private record per opponent account, independent of companion names and solo rivals.
function pickleLiveRivals(me, goal, people, artFor, invitation) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.live-rivals.v1." + me;
  const dialog = $("gy-live-rivals"), shortcut = $("gy-live-rival-result");
  const picker = $("gy-live-opponent"), play = $("gy-live-challenge");
  const formats = {single:"Singles", kitchen:"Kitchen", clutch:"Live Clutch", series:"Showdown", king:"King of the Court", cup:"Tournament"};
  const records = new Map();
  const count = n => Number.isSafeInteger(n) && n >= 0;
  const name = id => people.get(id)?.pet || records.get(id)?.pet || "Companion";
  let temporary = false;

  function validScore(score) {
    if (!score || !Object.hasOwn(formats, score.mode) || !count(score.mine) || !count(score.theirs)) return false;
    const target = score.mode === "kitchen" ? Number($("gym").dataset.kitchenPoints) : score.mode === "series" ? 2 : goal;
    return Math.max(score.mine, score.theirs) === target && score.mine !== score.theirs;
  }
  function load() {
    if (temporary) return;
    let rows;
    try { rows = JSON.parse(localStorage.getItem(key)); }
    catch (error) {
      if (!(error instanceof SyntaxError)) { temporary = true; return; }
    }
    records.clear();
    if (!Array.isArray(rows)) return;
    for (const row of rows) {
      if (!count(row?.id) || row.id === me || typeof row.pet !== "string" || !row.pet ||
          !count(row.wins) || !count(row.losses) || !Number.isSafeInteger(row.run) ||
          !row.run || row.run > row.wins || -row.run > row.losses || !Array.isArray(row.recent)) continue;
      const recent = row.recent.slice(0, 5).filter(validScore);
      if (!recent.length || (recent[0].mine > recent[0].theirs) !== (row.run > 0)) continue;
      records.set(row.id, {...row, recent});
    }
  }
  function opponent(m) {
    if (m.teams || m.coop) return null;
    return m.a === me ? m.b : m.b === me ? m.a : null;
  }
  function record({match:m, result_id, winner, reason}) {
    const id = opponent(m);
    if (!id || !result_id || reason !== "points" || (winner !== me && winner !== id)) return;
    const mode = m.kitchen ? "kitchen" : m.clutch ? "clutch" : m.series ? "series" : m.king ? "king" : m.tournament ? "cup" : "single";
    const score = uid => m.series ? m.series.filter(game => game[uid] === goal).length : m.score[uid];
    const line = {mode, mine:score(me), theirs:score(id)};
    if (!validScore(line) || (winner === me) !== (line.mine > line.theirs)) return;
    // All open tabs see the finish. A series contributes one result even after a reconnect.
    load();
    const row = records.get(id) || {id, wins:0, losses:0, run:0, recent:[]};
    if (row.last === result_id) return;
    row.pet = people.get(id)?.pet || row.pet || "Companion";
    const won = winner === me;
    line.revenge = won && row.run < 0;
    row[won ? "wins" : "losses"]++;
    row.run = won ? Math.max(0, row.run) + 1 : Math.min(0, row.run) - 1;
    row.last = result_id;
    row.recent = [line, ...row.recent.slice(0, 4)];
    records.delete(id);
    records.set(id, row);
    try { localStorage.setItem(key, JSON.stringify([...records.values()])); }
    catch { temporary = true; }
  }
  function summary(id) {
    const row = records.get(id);
    return row ? "Your record · " + row.wins + "–" + row.losses : "";
  }
  function result({match:m, result_id}) {
    const id = opponent(m), row = records.get(id);
    if (!row || row.last !== result_id) return;
    const revenge = row.recent[0].revenge;
    shortcut.classList.toggle("gy-revenge-win", revenge);
    shortcut.textContent = (revenge ? "Revenge win!" : "Rivals " + row.wins + "–" + row.losses) + " ›";
    shortcut.onclick = () => open(id);
    shortcut.hidden = false;
  }
  function portrait(slot, id) {
    const pic = document.createElement("i");
    pic.setAttribute("aria-hidden", "true");
    slot.replaceWith(pic);
    const person = people.get(id);
    if (person) artFor(person).then(svg => { pic.innerHTML = svg; });
    else pic.textContent = Array.from(name(id))[0];
  }
  function draw() {
    const id = Number(picker.value), row = records.get(id);
    if (!row) return;
    $("gy-live-name").textContent = name(id);
    $("gy-live-wins").textContent = row.wins;
    $("gy-live-losses").textContent = row.losses;
    const [mine, theirs] = dialog.querySelectorAll(".gy-live-versus i");
    portrait(mine, me);
    portrait(theirs, id);
    const run = Math.abs(row.run);
    $("gy-live-streak").textContent = row.recent[0].revenge ? "Revenge win!" :
      (row.run > 0 ? "You won " : "You lost ") + (run === 1 ? "last time" : run + " straight");
    $("gy-live-history").replaceChildren(...row.recent.map(score => {
      const item = document.createElement("li");
      const won = score.mine > score.theirs;
      item.dataset.won = String(won);
      const outcome = document.createElement("b");
      outcome.textContent = score.revenge ? "Revenge" : won ? "Win" : "Loss";
      const value = document.createElement("strong");
      value.textContent = score.mine + "–" + score.theirs;
      item.append(outcome, formats[score.mode], value);
      return item;
    }));
    const here = people.has(id), action = here && invitation(id);
    play.disabled = !action;
    play.textContent = !here ? "Out of the gym" : !action ? "Challenge unavailable" :
      action.kitchen ? "Kitchen rematch" : action.clutch ? "Clutch rematch" : action.series ? row.run < 0 ? "Revenge series" : "New series" :
      row.run < 0 ? "Revenge match" : "Challenge again";
  }
  function refresh(id = Number(picker.value)) {
    if (!dialog.open) return;
    $("gy-live-rivals-empty").hidden = !!records.size;
    $("gy-live-rivals-body").hidden = !records.size;
    $("gy-live-rivals-note").textContent = temporary ? "Storage unavailable. Changes last until reload." :
      "Private to this account in this browser.";
    picker.replaceChildren(...[...records.keys()].reverse().map(uid => new Option(name(uid), uid)));
    if (records.has(id)) picker.value = id;
    draw();
  }
  function open(id) {
    load();
    dialog.showModal();
    refresh(id ?? 0);
    dialog.scrollTop = 0;
  }
  function close() { dialog.close(); }
  picker.onchange = draw;
  play.onclick = () => {
    const id = Number(picker.value);
    const action = people.has(id) && invitation(id);
    if (!action) { draw(); return; }
    close();
    $("gy-records").close();
    action.play();
  };
  $("gy-live-rivals-open").onclick = () => open();
  $("gy-live-rivals-close").onclick = close;
  window.addEventListener("storage", event => {
    if (event.key === key || !event.key) { load(); refresh(); }
  });
  load();
  return {record, summary, result, refresh, close, clear() { close(); shortcut.hidden = true; }};
}

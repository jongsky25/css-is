"use strict";

// One private record per opponent account, independent of companion names and solo rivals.
function pickleLiveRivals(me, goal, people, artFor, invitation, together, onReset) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.live-rivals.v1." + me;
  const dialog = $("gy-live-rivals"), shortcut = $("gy-live-rival-result");
  const picker = $("gy-live-opponent"), play = $("gy-live-challenge");
  const formats = {classic:"Classic 11", single:"Singles", kitchen:"Kitchen", clutch:"Live Clutch", series:"Showdown", king:"King of the Court", cup:"Tournament"};
  const records = new Map();
  const count = n => Number.isSafeInteger(n) && n >= 0;
  const name = id => people.get(id)?.pet || records.get(id)?.pet || "Companion";
  let temporary = false, doubles = false, recordLabel;
  // Monday in office time, even on a phone in a different time zone.
  const clock = pickleOfficeClock(() => {
    if (currentWeek === week()) return;
    currentWeek = week();
    if (!shortcut.hidden) shortcut.textContent = recordLabel + " ›";
    refresh();
    onReset?.();
  });
  const week = () => Math.floor((clock.day() + 3) / 7);
  let currentWeek = week();
  const partners = picklePartners(me, goal, people, together, portrait, week);
  let account = null, device = false;
  const privacy = picklePrivatePlay(() => {
    const id = Number((doubles ? $("gy-partner-select") : picker).value);
    return {id, mode:doubles ? "partners" : "singles", name:doubles ? partners.name(id) : name(id)};
  }, (id, mode) => mode === "partners" ? partners.name(id) : name(id), () => {
    localStorage.removeItem(key);
    localStorage.removeItem(partners.key);
    if (!account || device) {
      records.clear();
      partners.clear();
      shortcut.hidden = true;
      refresh();
      onReset?.();
    }
  }, () => {
    device = !device;
    records.clear();
    partners.clear();
    load();
    refresh();
  });
  function sync(next) {
    if (!next && !account) return;
    const changed = account?.generation !== next?.generation;
    account = next;
    if (changed) {
      device = false;
      records.clear();
      partners.clear();
      shortcut.hidden = true;
    }
    load();
    privacy.sync(account, device);
    refresh();
  }
  function race(row) {
    const r = row?.race;
    if (r?.week === week() && count(r.mine) && count(r.theirs) &&
        Math.max(r.mine, r.theirs) <= 3 && Math.min(r.mine, r.theirs) < 3) return r;
    return {week:week(), mine:0, theirs:0};
  }
  function decider(id) {
    const r = race(records.get(id));
    return r.mine === 2 && r.theirs === 2;
  }

  function validScore(score) {
    if (!score || !Object.hasOwn(formats, score.mode) || !count(score.mine) || !count(score.theirs)) return false;
    if (score.mode === "classic") return Math.max(score.mine, score.theirs) === Math.max(11, Math.min(score.mine, score.theirs) + 2);
    const target = score.mode === "kitchen" ? Number($("gym").dataset.kitchenPoints) : score.mode === "series" ? 2 : goal;
    return Math.max(score.mine, score.theirs) === target && score.mine !== score.theirs;
  }
  function load() {
    const archive = !device && account;
    partners.load(archive);
    if (archive) {
      records.clear();
      for (const row of archive.singles) records.set(row.id, row);
      return;
    }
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
  function record(event) {
    if (event.records_error) {
      privacy.failed();
      return;
    }
    if (Object.hasOwn(event, "archive")) {
      sync(event.archive);
      return;
    }
    if (account) return;
    const {match:m, result_id, winner, reason} = event;
    if (m.teams) return partners.record(event);
    const id = opponent(m);
    if (!id || !result_id || reason !== "points" || (winner !== me && winner !== id)) return;
    const mode = m.classic ? "classic" : m.kitchen ? "kitchen" : m.clutch ? "clutch" : m.series ? "series" : m.king ? "king" : m.tournament ? "cup" : "single";
    const score = uid => m.series ? m.series.filter(game => game[uid] === goal).length : m.score[uid];
    const line = {mode, mine:score(me), theirs:score(id)};
    if (!validScore(line) || (winner === me) !== (line.mine > line.theirs)) return;
    // All open tabs see the finish. A series contributes one result even after a reconnect.
    load();
    const row = records.get(id) || {id, wins:0, losses:0, run:0, recent:[]};
    if (row.last === result_id || row.recent.some(score => score.result === result_id)) return;
    line.result = result_id;
    row.pet = people.get(id)?.pet || row.pet || "Companion";
    const won = winner === me;
    // Count completed matches, including one whole Showdown, until someone wins three.
    row.race = race(row);
    if (Math.max(row.race.mine, row.race.theirs) < 3) {
      const side = won ? "mine" : "theirs";
      if (++row.race[side] === 3) row.race.finish = result_id;
    }
    line.revenge = won && row.run < 0;
    row[won ? "wins" : "losses"]++;
    row.run = won ? Math.max(0, row.run) + 1 : Math.min(0, row.run) - 1;
    row.last = result_id;
    row.best = Math.max(count(row.best) ? row.best : 0, count(m.longest) ? m.longest : 0);
    row.recent = [line, ...row.recent.slice(0, 4)];
    records.delete(id);
    records.set(id, row);
    try { localStorage.setItem(key, JSON.stringify([...records.values()])); }
    catch { temporary = true; }
  }
  function summary(id) {
    const row = records.get(id);
    return [row && "Your record · " + row.wins + "–" + row.losses,
      decider(id) && "Week tied 2–2", partners.summary(id), partners.nudge(id)].filter(Boolean).join(" · ");
  }
  function result({match:m, result_id}) {
    if (m.teams) {
      const partner = m.teams.find(team => team.includes(me))?.find(uid => uid !== me);
      if (!partner || !result_id || partners.last(partner) !== result_id) return;
      shortcut.classList.remove("gy-revenge-win");
      recordLabel = m.rotation ? "3 partners" : partners.summary(partner);
      shortcut.textContent = (!m.rotation && partners.nudge(partner) || recordLabel) + " ›";
      shortcut.onclick = () => open(partner, true);
      shortcut.hidden = false;
      return;
    }
    const id = opponent(m), row = records.get(id);
    if (!row || row.last !== result_id) return;
    const revenge = row.recent[0].revenge;
    shortcut.classList.toggle("gy-revenge-win", revenge);
    const r = race(row);
    const clinched = r.finish === result_id;
    recordLabel = revenge ? "Revenge win!" : "Rivals " + row.wins + "–" + row.losses;
    shortcut.textContent = (decider(id) ? "Week tied 2–2" :
      clinched ? (r.mine === 3 ? "Week won!" : "Week lost") : recordLabel) + " ›";
    shortcut.onclick = () => open(id);
    shortcut.hidden = false;
  }
  function portrait(slot, id, fallback = name(id)) {
    const pic = document.createElement("i");
    pic.setAttribute("aria-hidden", "true");
    slot.replaceWith(pic);
    const person = people.get(id);
    if (person) artFor(person).then(svg => { pic.innerHTML = svg; });
    else pic.textContent = Array.from(fallback)[0];
  }
  function draw() {
    const id = Number(picker.value), row = records.get(id);
    if (!row) return;
    $("gy-live-name").textContent = name(id);
    $("gy-live-wins").textContent = row.wins;
    const best = count(row.best) ? row.best : 0;
    const targets = [5, 10, 20], earned = targets.filter(n => best >= n).length;
    $("gy-live-best").textContent = "Best rally " + best + " · " +
      (earned === targets.length ? "All 3 stars earned" : "Next star at " + targets[earned]);
    $("gy-live-best").hidden = !best;
    $("gy-live-best").dataset.stars = "★".repeat(earned);
    $("gy-live-losses").textContent = row.losses;
    const [mine, theirs] = dialog.querySelectorAll(".gy-live-versus i");
    portrait(mine, me);
    portrait(theirs, id);
    const r = race(row), weekly = $("gy-week-race");
    weekly.querySelector("strong").textContent = r.mine + "–" + r.theirs;
    weekly.querySelector("small").textContent = r.mine === 3 ? "You won this week" :
      r.theirs === 3 ? "Rival won this week" : decider(id) ? "Next match decides it" : "First to 3 match wins";
    weekly.dataset.close = String(decider(id));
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
      decider(id) ? "Play the decider" : action.classic ? "Classic rematch" : action.kitchen ? "Kitchen rematch" : action.clutch ? "Clutch rematch" : action.series ? row.run < 0 ? "Revenge series" : "New series" :
      row.run < 0 ? "Revenge match" : "Challenge again";
  }
  function refresh(id) {
    if (!dialog.open) return;
    $("gy-rival-singles").setAttribute("aria-pressed", String(!doubles));
    $("gy-rival-partners").setAttribute("aria-pressed", String(doubles));
    $("gy-partners").hidden = !doubles;
    $("gy-live-rivals-empty").hidden = doubles || !!records.size;
    $("gy-live-rivals-body").hidden = doubles || !records.size;
    privacy.sync(account, device);
    $("gy-live-rivals-note").textContent = account && !device ?
      "Private to your account. Weekly goals reset Monday on the office clock." : (doubles ? partners.temporary() : temporary) ? "Storage unavailable. Changes last until reload." :
      "Private to this account in this browser. Weekly goals reset Monday on the office clock.";
    if (doubles) return partners.refresh(id);
    id ??= Number(picker.value);
    picker.replaceChildren(...[...records.keys()].reverse().map(uid => new Option(name(uid), uid)));
    if (records.has(id)) picker.value = id;
    draw();
  }
  function open(id, team = false) {
    doubles = team;
    load();
    dialog.showModal();
    refresh(id ?? 0);
    dialog.scrollTop = 0;
  }
  function close() {
    privacy.close();
    dialog.close();
    if (device) {
      device = false;
      load();
      privacy.sync(account, device);
      onReset?.();
    }
  }
  dialog.oncancel = event => { event.preventDefault(); close(); };
  picker.onchange = draw;
  play.onclick = () => {
    const id = Number(picker.value);
    const action = people.has(id) && invitation(id);
    if (!action) { draw(); return; }
    close();
    $("gy-records").close();
    action.play();
  };
  $("gy-rival-singles").onclick = () => { doubles = false; refresh(); };
  $("gy-rival-partners").onclick = () => { doubles = true; refresh(); };
  $("gy-partner-play").onclick = () => {
    const action = partners.action();
    if (!action) return refresh();
    close();
    $("gy-records").close();
    action.play();
  };
  $("gy-partner-open").onclick = () => open(null, true);
  $("gy-live-rivals-open").onclick = () => open();
  $("gy-live-rivals-close").onclick = close;
  window.addEventListener("storage", event => {
    if (event.key !== key && event.key !== partners.key && event.key) return;
    if (account && !device) return;
    load();
    refresh();
    if (event.newValue === null) {
      shortcut.hidden = true;
      onReset?.();
    }
  });
  load();
  return {record, summary, result, refresh, decider, close, sync, clear() { close(); shortcut.hidden = true; }};
}

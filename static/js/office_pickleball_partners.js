"use strict";

// Only a points finish can add a line. Each Round Robin lineup has its
// own scores and chemistry, while a fixed pair plays a whole series.
function picklePartners(me, goal, people, together, portrait, week) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.partners.v1." + me;
  const rows = new Map(), picker = $("gy-partner-select"), play = $("gy-partner-play");
  const count = n => Number.isSafeInteger(n) && n >= 0;
  const name = id => people.get(id)?.pet || rows.get(id)?.pet || "Companion";
  const modes = {classic:"Classic 11", single:"One game", series:"Best of 3", round:"Round Robin"};
  let temporary = false;

  function covers(row) {
    return row?.week === week() && count(row.weekCovers) ? Math.min(3, row.weekCovers) : 0;
  }
  function nudge(id) {
    const n = covers(rows.get(id));
    return n === 2 ? "2/3 covers · One more" : n === 3 ? "3/3 covers ★" : "";
  }
  function valid(line) {
    return line && typeof line.result === "string" && !!line.result && Object.hasOwn(modes, line.mode) &&
      [line.mine, line.theirs, line.best, line.covers, line.drives].every(count) &&
      Math.max(line.mine, line.theirs) === (line.mode === "classic" ? Math.max(11, Math.min(line.mine, line.theirs) + 2) :
        line.mode === "series" ? 2 : goal) && line.mine !== line.theirs &&
      typeof line.opponents === "string" && typeof line.pair === "string";
  }
  function load(archive) {
    if (archive) {
      rows.clear();
      for (const row of archive.partners) rows.set(row.id, row);
      return;
    }
    if (temporary) return;
    let saved;
    try { saved = JSON.parse(localStorage.getItem(key)); }
    catch (error) {
      if (!(error instanceof SyntaxError)) { temporary = true; return; }
    }
    rows.clear();
    if (!Array.isArray(saved)) return;
    for (const r of saved) {
      if (!r || r.id === me || typeof r.pet !== "string" ||
          ![r.id, r.wins, r.losses, r.best, r.covers, r.drives].every(count) ||
          !Array.isArray(r.recent) || !r.recent.length || r.recent.length > 5 || !r.recent.every(valid)) continue;
      rows.set(r.id, r);
    }
  }
  function record({match:m, reason, result_id}) {
    if (reason !== "points" || !result_id || !m.teams || m.coop || !m.partnerships) return;
    const mode = m.classic ? "classic" : m.rotation ? "round" : m.series ? "series" : "single";
    const games = m.rotation?.games || [{teams:m.teams, scores:m.teams.map(([id]) =>
      m.series ? m.series.filter(game => game[id] === goal).length : m.score[id])}];
    if (games.length !== (m.rotation ? 3 : 1) || games.length !== m.partnerships.length) return;
    const lines = [];
    for (const [i, {teams, scores}] of games.entries()) {
      const side = teams.findIndex(team => team.includes(me));
      if (side < 0) return;
      const id = teams[side].find(uid => uid !== me), other = teams[1-side];
      const stats = m.partnerships[i];
      const line = {mode, result:result_id, mine:scores[side], theirs:scores[1-side], best:stats.best,
        covers:stats.covers[side], drives:stats.drives[side], pair:[...other].sort((a,b) => a-b).join("-"),
        opponents:other.map(name).join(" + ")};
      if (!valid(line) || !count(id)) return;
      lines.push({id, line});
    }
    load();
    for (const {id, line} of lines) {
      const row = rows.get(id) || {id, wins:0, losses:0, best:0, covers:0, drives:0, recent:[]};
      if (row.recent.some(game => game.result === result_id)) continue;
      row.pet = name(id);
      row[line.mine > line.theirs ? "wins" : "losses"]++;
      row.best = Math.max(row.best, line.best);
      row.weekCovers = Math.min(3, covers(row) + line.covers);
      row.week = week();
      row.covers += line.covers;
      row.drives += line.drives;
      row.recent = [line, ...row.recent.slice(0, 4)];
      rows.delete(id);
      rows.set(id, row);
    }
    try { localStorage.setItem(key, JSON.stringify([...rows.values()])); }
    catch { temporary = true; }
  }

  function action(id) {
    return people.has(id) && together?.(id);
  }
  function draw() {
    const id = Number(picker.value), row = rows.get(id);
    if (!row) return;
    const [mine, theirs] = $("gy-partner-card").querySelectorAll("i");
    portrait(mine, me);
    portrait(theirs, id, name(id));
    $("gy-partner-name").textContent = "You + " + name(id);
    $("gy-partner-record").textContent = row.wins + "W · " + row.losses + "L";
    const weekly = $("gy-week-covers"), total = covers(row);
    weekly.querySelector("strong").textContent = total + "/3";
    weekly.querySelector("small").textContent = total === 3 ? "Goal reached together!" :
      total === 2 ? "One more wide cover" : "Return a ball on your partner’s side";
    weekly.querySelector("progress").value = total;
    weekly.dataset.close = String(total >= 2);
    const badges = [["best", 10], ["covers", 3], ["drives", 5]];
    let earned = 0;
    for (const [stat, target] of badges) {
      const badge = $("gy-partner-" + stat);
      const done = row[stat] >= target;
      if (done) earned++;
      badge.classList.toggle("gy-earned", done);
      badge.querySelector("b").textContent = row[stat];
      badge.querySelector("small").textContent = done ? "★ Earned" : (target - row[stat]) + " to go";
    }
    $("gy-partner-stars").textContent = earned === 3 ? "★ All 3 earned" : earned + " of 3 stars";
    const last = row.recent[0];
    const series = row.recent.filter(game => game.pair === last.pair);
    const wins = series.filter(game => game.mine > game.theirs).length;
    $("gy-partner-versus").textContent = series.length > 1 ?
      "Against " + last.opponents + " · " + wins + "–" + (series.length-wins) + " in this list" :
      "Newest first · Your score on the left";
    $("gy-partner-history").replaceChildren(...row.recent.map(game => {
      const item = document.createElement("li"), won = game.mine > game.theirs;
      item.dataset.won = String(won);
      const result = document.createElement("b"), opponents = document.createElement("span");
      const format = document.createElement("small"), score = document.createElement("strong");
      result.textContent = won ? "W" : "L";
      opponents.textContent = game.opponents;
      format.textContent = modes[game.mode] + " · Rally " + game.best;
      opponents.append(format);
      score.textContent = game.mine + "–" + game.theirs;
      item.append(result, opponents, score);
      return item;
    }));
    const next = action(id);
    play.disabled = !next;
    play.textContent = next?.label || (people.has(id) ? "Team unavailable" : "Out of the gym");
  }
  function refresh(id = Number(picker.value)) {
    $("gy-partner-empty").hidden = !!rows.size;
    $("gy-partner-body").hidden = !rows.size;
    picker.replaceChildren(...[...rows.keys()].reverse().map(uid => new Option(name(uid), uid)));
    if (rows.has(id)) picker.value = id;
    draw();
  }
  picker.onchange = draw;
  function summary(id) {
    const row = rows.get(id);
    return row ? "Together " + row.wins + "–" + row.losses : "";
  }
  return {load, record, refresh, summary, nudge, name, key, clear:() => rows.clear(), temporary:() => temporary,
    last:id => rows.get(id)?.recent[0].result, action:() => action(Number(picker.value))};
}

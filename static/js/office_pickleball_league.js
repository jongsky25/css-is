"use strict";

// Nine players, nine rounds. Each player sits out once. The human's bye
// is last, so the final four computer matches settle with the eighth result.
function pickleLeagueTable(season, styles, win) {
  let seed = season.seed;
  function draw(limit) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return Math.floor(seed / 4294967296 * limit);
  }
  const entrants = styles.slice();
  for (let i = entrants.length - 1; i > 0; i--) {
    const j = draw(i + 1);
    [entrants[i], entrants[j]] = [entrants[j], entrants[i]];
  }
  const me = entrants.push("you") - 1, size = entrants.length;
  const offset = draw(size);
  const rows = entrants.map((id, i) => ({id, wins:0, losses:0, diff:0, scored:0, order:(i + offset) % size}));
  const schedule = [];
  function score(a, b, x, y) {
    rows[x > y ? a : b].wins++;
    rows[x > y ? b : a].losses++;
    rows[a].scored += x;
    rows[b].scored += y;
    rows[a].diff += x - y;
    rows[b].diff += y - x;
  }
  for (let day = 0; day < size; day++) {
    for (let distance = 1; distance <= me / 2; distance++) {
      const a = (day + distance) % size, b = (day - distance + size) % size;
      if (a === me || b === me) {
        const opponent = a === me ? b : a;
        schedule.push(entrants[opponent]);
        if (season.scores[day]) score(me, opponent, ...season.scores[day]);
      } else if (day < season.scores.length || season.scores.length === me) {
        // Recreate the same results on reload, independent of player scores.
        const loser = draw(win);
        if (draw(2)) score(a, b, win, loser);
        else score(a, b, loser, win);
      }
    }
  }
  rows.sort((a, b) => b.wins - a.wins || b.diff - a.diff || b.scored - a.scored || a.order - b.order);
  const rank = rows.findIndex(row => row.id === "you") + 1;
  const next = Math.max(0, Math.min(3, season.division + (rank <= 2 ? 1 : rank >= size - 1 ? -1 : 0)));
  return {schedule, rows, rank, next, complete:season.scores.length === me};
}

function pickleLeague(account, start) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-league"), play = $("gy-league-play");
  const divisions = [...$("gy-league-rewards").children];
  const styles = new Map([...$("gy-style").options].map(option => [option.value, option]));
  const roster = [...styles.keys()];
  const name = id => id === "you" ? "You" : styles.get(id).textContent;
  const win = Number($("gym").dataset.win);
  const key = "office.gym.league.v1." + account;
  const table = season => pickleLeagueTable(season, roster, win);
  const tabs = [...$("gy-league-tabs").children];
  const division = i => divisions[i].dataset.name;
  let season, shown, temporary = false;

  function validScore(pair) {
    return Array.isArray(pair) && pair.length === 2 && pair[0] !== pair[1] &&
      pair.every(n => Number.isInteger(n) && n >= 0) && Math.max(...pair) === win;
  }
  function valid(s) {
    return Number.isInteger(s?.seed) && s.seed >= 0 && s.seed <= 0xffffffff &&
      Number.isSafeInteger(s.number) && s.number > 0 &&
      Number.isInteger(s.division) && s.division >= 0 && s.division < divisions.length &&
      Array.isArray(s.scores) && s.scores.length <= roster.length && s.scores.every(validScore) &&
      Array.isArray(s.titles) && s.titles.length === divisions.length &&
      s.titles.every(n => Number.isSafeInteger(n) && n >= 0) &&
      s.titles.reduce((sum, n) => sum + n, 0) <= s.number;
  }
  function load() {
    if (temporary) return;
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      season = valid(saved) ? saved : null;
    } catch (error) {
      if (error instanceof SyntaxError) season = null;
      else temporary = true;
    }
  }
  function save() {
    if (temporary) return;
    try { localStorage.setItem(key, JSON.stringify(season)); }
    catch { temporary = true; }
  }
  function newSeason(index) {
    season = {seed:crypto.getRandomValues(new Uint32Array(1))[0], number:(season?.number ?? 0) + 1,
      division:index, scores:[], titles:season?.titles ?? divisions.map(() => 0)};
    save();
  }
  function current(round) {
    return season && round && round.seed === season.seed && round.number === season.number &&
      round.index === season.scores.length;
  }
  function select(tab) {
    for (const btn of tabs) {
      btn.setAttribute("aria-pressed", String(btn === tab));
      $(btn.getAttribute("aria-controls")).hidden = btn !== tab;
    }
  }
  function renderRows(body, entries) {
    body.replaceChildren(...entries.map(({id, cells, state}) => {
      const row = document.createElement("tr");
      row.dataset.state = state;
      row.dataset.style = id;
      for (const [i, value] of cells.entries()) {
        const cell = document.createElement(i === 1 ? "th" : "td");
        if (i === 1) cell.scope = "row";
        cell.textContent = value;
        row.append(cell);
      }
      return row;
    }));
  }
  function display() {
    const {rank, rows, schedule, next, complete} = table(season);
    const {division:d, scores, titles} = season, index = scores.length;
    shown = {seed:season.seed, number:season.number, index};
    dialog.dataset.divisionLevel = d;
    $("gy-league-season").textContent = "Season " + season.number;
    $("gy-league-name").textContent = division(d) + " division";
    $("gy-league-rank").textContent = index ? "#" + rank + " of " + rows.length : "8 matches";
    $("gy-league-count").textContent = index + " / " + roster.length + " played";
    $("gy-league-meter").value = index;
    const change = next > d ? "Promoted to " : next < d ? "Relegated to " : "Stay in ";
    const rule = ["Top 2 move up", "Top 2 move up · Bottom 2 drop", "Top 2 move up · Bottom 2 drop", "Bottom 2 drop"][d];
    $("gy-league-goal").textContent = complete ? change + division(next) : rule;
    const note = $("gy-league-note");
    if (!complete) {
      note.textContent = (styles.get(schedule[index]).dataset.tip || "Mix up your aim to keep them moving") + ".";
    } else if (rank === 1) {
      note.textContent = titles[d] === 1 ? "Champion! " + divisions[d].dataset.reward + " court unlocked." :
        "Champion! " + titles[d] + " " + division(d) + " titles.";
    } else {
      note.textContent = "Season complete · Finished #" + rank;
    }
    play.textContent = complete ? "Start " + division(next) + " season" : "Play " + name(schedule[index]);
    $("gy-league-save").textContent = temporary ? "Storage blocked. Reloading resets the league." : "Saved in this browser · First to " + win;
    renderRows($("gy-league-rows"), rows.map((row, i) => ({
      id:row.id, cells:[index ? i + 1 : "–", name(row.id), row.wins, row.losses, row.diff > 0 ? "+" + row.diff : row.diff],
      state:!index ? "" : i < 2 && d < 3 ? "up" : i >= rows.length - 2 && d > 0 ? "down" : ""
    })));
    renderRows($("gy-league-games"), schedule.map((id, i) => {
      const pair = scores[i];
      const state = pair ? pair[0] === win ? "Won" : "Lost" : i === index ? "Next" : "";
      return {id, state, cells:[i + 1, name(id), state, pair ? pair.join("–") : "—"]};
    }));
    divisions.forEach((btn, i) => {
      const equipped = $("gy-court").dataset.court === btn.dataset.reward.toLowerCase();
      btn.disabled = !titles[i] || equipped;
      btn.querySelector("small").textContent = !titles[i] ? "Finish first" :
        titles[i] + (titles[i] === 1 ? " title" : " titles");
      btn.querySelector("b").textContent = !titles[i] ? "Locked" : equipped ? "Equipped" : "Equip";
    });
  }
  function open() {
    load();
    if (!season) newSeason(0);
    select(tabs[0]);
    display();
    $("gy-cup").close();
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  $("gy-league-open").onclick = open;
  $("gy-league-close").onclick = () => dialog.close();
  for (const btn of tabs) btn.onclick = () => select(btn);
  divisions.forEach((btn, i) => {
    btn.onclick = () => {
      $("gy-courts").querySelector('[data-league="' + i + '"]').click();
      display();
    };
  });
  play.onclick = () => {
    load();
    if (!current(shown)) { open(); return; }
    const {schedule, complete, next} = table(season);
    if (complete) {
      newSeason(next);
      select(tabs[0]);
      display();
      return;
    }
    const index = shown.index;
    dialog.close();
    start(false, {...shown, league:true, level:divisions[season.division].dataset.level,
      style:schedule[index], stage:"League " + (index + 1) + "/" + roster.length});
  };
  function finish(round, me, other) {
    load();
    if (!current(round) || round.index >= roster.length || !validScore([me, other]) ||
        round.level !== divisions[season.division].dataset.level ||
        table(season).schedule[round.index] !== round.style) return null;
    season.scores.push([me, other]);
    const {rank, next, complete} = table(season), d = season.division;
    if (complete && rank === 1) {
      season.titles[d]++;
      round.champion = true;
    }
    save();
    if (!complete) return (me === win ? "Win" : "Loss") + " · League #" + rank;
    if (rank === 1) return division(d) + " champion!";
    return (next > d ? "Promoted" : next < d ? "Relegated" : "Season complete") + " · #" + rank;
  }
  load();
  window.addEventListener("storage", event => {
    if (event.key !== key && event.key !== null) return;
    load();
    if (dialog.open && season) display();
  });
  function titles() {
    load();
    return divisions.map((_, i) => ({name:division(i), count:season?.titles[i] ?? 0}));
  }
  return {open, finish, key, titles, hasTitle:index => !!season?.titles[index]};
}

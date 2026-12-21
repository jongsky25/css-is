"use strict";

// Partner changes make team totals misleading. Follow each player across all three games.
function pickleRoundRobin(me, goal, nameOf) {
  const $ = id => document.getElementById(id);
  const table = $("gy-standings"), games = $("gy-games");
  const signed = n => n > 0 ? "+" + n : String(n);
  function partner(m) {
    const team = m.teams.find(pair => pair.includes(me));
    return team ? "Partner · " + nameOf(team.find(id => id !== me)) : "New partners";
  }
  function live(m) {
    const index = m.rotation.games.length;
    $("gy-court-panel").dataset.showdown = index === 2 ? "deciding" : "playing";
    games.hidden = false;
    const label = "Game " + (index + 1) + "/3";
    if (games.textContent !== label) games.textContent = label;
    return Math.max(m.score[m.a], m.score[m.b]) === goal - 1 ? "GAME POINT" : "ROUND ROBIN";
  }
  function intermission(m) {
    const game = m.rotation.games.at(-1);
    const side = game.teams.findIndex(team => team.includes(me));
    const winner = game.scores[0] > game.scores[1] ? 0 : 1;
    const msg = side < 0 ? ["Tide wins", "Flare wins"][winner] : side === winner ? "You won" : "You lost";
    $("gy-countdown").hidden = false;
    $("gy-countdown").setAttribute("data-break", "");
    $("gy-tick").textContent = msg;
    $("gy-serve").textContent = game.scores[winner] + "–" + game.scores[1-winner];
  }
  function result(m, finished) {
    const {standings, games} = m.rotation;
    const leaders = standings.filter(row => row.rank === 1);
    const winner = leaders[0].id;
    $("gy-winner").textContent = !finished ? "Round Robin stopped" :
      leaders.length > 1 ? "Shared title!" : winner === me ? "Round Robin champion!" : nameOf(winner) + " wins!";
    $("gy-stars").hidden = $("gy-finals").hidden = $("gy-stats").hidden = true;
    $("gy-result").dataset.rotation = "";
    table.hidden = false;
    table.tBodies[0].replaceChildren(...standings.map(row => {
      const tr = document.createElement("tr");
      tr.classList.toggle("gy-leader", finished && row.rank === 1);
      tr.classList.toggle("gy-mine", row.id === me);
      const cell = value => {
        const td = tr.insertCell();
        td.textContent = value;
        return td;
      };
      cell(row.rank);
      cell(nameOf(row.id));
      for (let i = 0; i < 3; i++) {
        const game = games[i];
        if (!game) { cell("–"); continue; }
        const side = game.teams[0].includes(row.id) ? 0 : 1;
        const own = game.scores[side], other = game.scores[1 - side];
        const score = cell(own + "–" + other);
        score.classList.toggle("gy-round-win", own > other);
        score.title = "With " + nameOf(game.teams[side].find(id => id !== row.id));
      }
      cell(row.wins);
      cell(signed(row.diff));
      return tr;
    }));
  }
  function clear() {
    table.hidden = true;
    delete $("gy-result").dataset.rotation;
  }
  return {partner, live, intermission, result, clear};
}

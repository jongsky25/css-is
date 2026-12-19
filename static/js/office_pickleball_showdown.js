"use strict";

// One live match owns the court. The server sends each completed game in order.
function pickleShowdown(me, goal, nameOf, redraw) {
  const $ = id => document.getElementById(id);
  const choices = [...$("gy-singles").querySelectorAll("button")];
  const panel = $("gy-court-panel"), games = $("gy-games"), lines = $("gy-lines");
  const selected = () => $("gy-showdown").getAttribute("aria-pressed") === "true";
  for (const button of choices) button.onclick = () => {
    for (const option of choices) option.setAttribute("aria-pressed", String(option === button));
    redraw();
  };
  function room(busy) {
    for (const option of choices) option.disabled = busy;
    $("gy-format").textContent = selected() ? "Showdown · Win two games to " + goal : "First to " + goal + " points";
  }
  function wins(m, id) {
    return m.series.filter(game => game[id] >= goal).length;
  }
  function live(m, top, bottom) {
    const deciding = m.series.length === 2;
    panel.dataset.showdown = deciding ? "deciding" : "playing";
    games.hidden = false;
    const tally = "Games " + wins(m, top) + "–" + wins(m, bottom);
    if (games.textContent !== tally) games.textContent = tally;
    const ready = [top, bottom].filter(id => m.score[id] === goal - 1);
    if (ready.some(id => wins(m, id))) return "SERIES POINT";
    if (ready.length) return "GAME POINT";
    return deciding ? "DECIDER" : "GAME " + (m.series.length + 1);
  }
  function intermission(m, bottom) {
    const top = bottom === m.a ? m.b : m.a;
    const last = m.series.at(-1);
    const winner = last[top] > last[bottom] ? top : bottom;
    $("gy-countdown").hidden = false;
    $("gy-countdown").setAttribute("data-break", "");
    $("gy-tick").textContent = last[top] + "–" + last[bottom];
    $("gy-serve").textContent = nameOf(winner) + " won Game " + m.series.length;
  }
  function result({match:m, winner, reason}, top, bottom) {
    const finished = reason === "points";
    $("gy-result").setAttribute("data-series", "");
    $("gy-winner").textContent = finished ? (winner === me ? "Showdown champion!" : nameOf(winner) + " wins the series!") :
      "Showdown ended";
    $("gy-finals").querySelector("strong").textContent = wins(m, top) + " – " + wins(m, bottom);
    lines.hidden = false;
    const scores = finished ? m.series : [...m.series, m.score];
    lines.replaceChildren(...scores.map((score, i) => {
      const cell = document.createElement("b");
      const partial = i === m.series.length;
      cell.textContent = (partial ? "Stopped" : "G" + (i + 1)) + " · " + score[top] + "–" + score[bottom];
      if (!partial && score[me] >= goal) cell.className = "gy-game-won";
      return cell;
    }));
  }
  function clear() {
    games.hidden = lines.hidden = true;
    delete panel.dataset.showdown;
    $("gy-result").removeAttribute("data-series");
    $("gy-countdown").removeAttribute("data-break");
  }
  return {selected, room, live, intermission, result, clear};
}

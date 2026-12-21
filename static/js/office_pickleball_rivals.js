"use strict";

// A series belongs to one solo style at one difficulty. Keep at most five
// scorelines for each series alongside the existing account's progress.
function pickleRivals(menu) {
  const $ = id => document.getElementById(id);
  const levels = $("gy-rival-level"), roster = $("gy-rival-roster");
  const options = [...$("gy-style").options];
  const win = Number($("gym").dataset.win);
  const key = (level, style) => level + "/" + style;
  const current = () => key(levels.value, selected.value);
  let selected, records, resultKey;

  for (const input of document.querySelectorAll("#gy-levels input")) {
    levels.add(new Option(input.parentElement.querySelector("strong").textContent, input.value));
  }
  const buttons = options.map(option => {
    const btn = $("gy-rival-choice").content.firstElementChild.cloneNode(true);
    btn.dataset.style = option.value;
    btn.querySelector("path").setAttribute("d", option.dataset.icon);
    btn.querySelector("span").textContent = option.textContent;
    btn.onclick = () => {
      selected = option;
      draw();
      $("gy-records").scrollTop = 0;
    };
    roster.append(btn);
    return btn;
  });

  function restore(saved) {
    const data = {};
    const valid = n => Number.isSafeInteger(n) && n >= 0;
    for (const level of levels.options) {
      for (const option of options) {
        const id = key(level.value, option.value), row = saved?.[id];
        if (!valid(row?.wins) || !valid(row.losses) || !Number.isSafeInteger(row.run) ||
            !row.run || row.run > row.wins || -row.run > row.losses || !Array.isArray(row.recent)) continue;
        const recent = row.recent.slice(-5).filter(score => Array.isArray(score) && score.length === 2 &&
          score.every(valid) && Math.max(...score) === win && Math.min(...score) < win);
        if (!recent.length || (recent.at(-1)[0] === win) !== (row.run > 0)) continue;
        data[id] = {wins:row.wins, losses:row.losses, run:row.run, recent};
        if (saved.last === id) data.last = id;
      }
    }
    return data;
  }

  function finish(data, {level, style, score}) {
    resultKey = data.last = key(level, style);
    const row = data[resultKey] ??= {wins:0, losses:0, run:0, recent:[]};
    const won = score[0] === win, revenge = won && row.run < 0;
    row[won ? "wins" : "losses"]++;
    row.run = won ? Math.max(0, row.run) + 1 : Math.min(0, row.run) - 1;
    row.recent.push(score);
    if (row.recent.length > 5) row.recent.shift();
    const shortcut = $("gy-rival-result");
    shortcut.querySelector("b").textContent = row.wins + "–" + row.losses;
    shortcut.setAttribute("aria-label", "Rivals, " + row.wins + " wins and " + row.losses + " losses");
    shortcut.hidden = false;
    return revenge;
  }

  function draw() {
    const row = records[current()], run = row?.run ?? 0;
    $("gy-rival-name").textContent = selected.textContent;
    $("gy-rival-wins").textContent = row?.wins ?? 0;
    $("gy-rival-losses").textContent = row?.losses ?? 0;
    const revenge = run === 1 && row.recent.at(-2)?.[1] === win;
    $("gy-rival-run").textContent = !run ? "First meeting" : revenge ? "Revenge win!" :
      (run > 0 ? "Won " : "Lost ") + (Math.abs(run) > 1 ? Math.abs(run) + " straight" : "last time");
    const history = $("gy-rival-history");
    history.replaceChildren();
    for (const [me, other] of row?.recent ?? []) {
      const score = document.createElement("span");
      score.dataset.won = me > other;
      score.textContent = (me > other ? "W " : "L ") + me + "–" + other;
      history.append(score);
    }
    $("gy-rival-caption").hidden = !row;
    $("gy-rival-tip").textContent = selected.dataset.tip ? selected.dataset.tip + "." : "Mix up your aim to keep them moving.";
    $("gy-rival-play").textContent = (run < 0 ? "Set up revenge match" : run ? "Set up rematch" : "Set up first match") + " ›";
    buttons.forEach((btn, i) => {
      const rival = records[key(levels.value, options[i].value)];
      btn.setAttribute("aria-pressed", String(selected === options[i]));
      btn.querySelector("small").textContent = rival ? rival.wins + "W · " + rival.losses + "L" : "Unplayed";
      btn.classList.toggle("gy-revenge", rival?.run < 0);
    });
  }
  function show(data, reset = false) {
    records = data;
    if ($("gy-rivals").hidden) return;
    if (reset || !selected) {
      const id = $("gy-rival-result").hidden ? data.last : resultKey;
      const [level, style] = id?.split("/") ?? ["intermediate", "balanced"];
      levels.value = level;
      selected = options.find(o => o.value === style);
    }
    draw();
  }
  levels.onchange = draw;
  $("gy-rival-play").onclick = () => {
    $("gy-records").close();
    menu.open(false, selected.value, undefined, levels.value);
  };
  function isRevenge({level, style}) {
    return records[key(level, style)]?.run < 0;
  }
  return {restore, finish, show, isRevenge};
}

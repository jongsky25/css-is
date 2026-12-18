"use strict";

function pickleWeekly(career, play) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-week"), reload = $("gy-week-reload"), status = $("gy-week-status");
  const rewards = [...dialog.querySelectorAll("[data-court]")].map(button => ({
    button, points:Number(button.dataset.points), name:button.querySelector("span").textContent,
    court:document.querySelector('#gy-courts [data-court="' + button.dataset.court + '"]')
  }));
  const date = new Intl.DateTimeFormat("en", {month:"short", day:"numeric", timeZone:"UTC"});
  let request = 0, timer;

  function equipment() {
    for (const {button, court, points} of rewards) {
      const equipped = court.getAttribute("aria-pressed") === "true";
      button.disabled = court.disabled;
      button.setAttribute("aria-pressed", String(equipped));
      button.querySelector("small").textContent = equipped ? "Equipped" : court.disabled ? points + " pts" : "Equip";
    }
  }
  for (const {button, court} of rewards) {
    button.onclick = () => { court.click(); equipment(); };
  }
  function draw(board) {
    career.updateWeekly(board.peak);
    const start = Date.parse(board.start + "T00:00:00Z");
    $("gy-week-range").textContent = date.format(start) + " – " + date.format(start + 6 * 86400000);
    $("gy-week-rank").textContent = board.rank ? "Rank #" + board.rank : "Unranked";
    $("gy-week-total").textContent = board.total + " / 168 pts";
    [...$("gy-week-days").children].forEach((li, i) => {
      if (i === board.today) li.setAttribute("aria-current", "date");
      else li.removeAttribute("aria-current");
      li.querySelector("b").textContent = board.bests[i] ?? "–";
    });
    const next = rewards.find(item => item.points > board.total);
    $("gy-week-next").textContent = next ?
      next.points - board.total + " pts to " + next.button.querySelector("strong").textContent + " this week" :
      "Gold this week!";
    equipment();
    const list = $("gy-week-board");
    list.replaceChildren(...board.leaders.map(row => {
      const li = document.createElement("li"), who = document.createElement("span");
      if (row.me) li.setAttribute("aria-current", "true");
      who.textContent = row.me ? "You" : row.pet;
      li.append("#" + row.rank, who, row.score + " pts");
      return li;
    }));
    if (!list.children.length) list.textContent = "Be first on the board!";
    $("gy-week-body").hidden = false;
    status.hidden = true;
    timer = setTimeout(() => { if (dialog.open) open(); }, board.reset_seconds * 1000 + 100);
  }
  async function open() {
    $("gy-records").close();
    clearTimeout(timer);
    const id = ++request;
    reload.hidden = $("gy-week-body").hidden = true;
    status.hidden = false;
    status.textContent = "Loading standings…";
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    try {
      const res = await fetch("/office/gym/weekly", {cache:"no-store", signal:AbortSignal.timeout(8000)});
      if (!res.ok) throw Error("Unavailable");
      const board = await res.json();
      if (dialog.open && id === request) draw(board);
    } catch {
      if (!dialog.open || id !== request) return;
      status.textContent = "Couldn’t load the weekly standings.";
      reload.hidden = false;
    }
  }
  function close() {
    request++;
    clearTimeout(timer);
    dialog.close();
  }
  function offer(credit) {
    career.updateWeekly(credit.peak);
    const button = $("gy-reselect");
    button.textContent = credit.unlocked ? credit.unlocked + " unlocked!" :
      "Weekly · " + credit.total + " pts" + (credit.gained ? " (+" + credit.gained + ")" : "");
    button.hidden = false;
    button.onclick = open;
  }
  $("gy-week-open").onclick = reload.onclick = open;
  $("gy-week-close").onclick = close;
  $("gy-week-play").onclick = () => { close(); play(); };
  return {close, offer};
}

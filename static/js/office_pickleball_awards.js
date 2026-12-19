"use strict";

function pickleMatchAwards(me, people, nameOf, artFor) {
  const $ = id => document.getElementById(id);
  const open = $("gy-awards-open"), dialog = $("gy-awards");
  const cards = [...$("gy-awards-list").children];
  const units = {mvp:"pt", perfect:"hit", defender:"defense"};
  open.onclick = () => {
    dialog.showModal();
    dialog.scrollTop = 0;
  };
  $("gy-awards-close").onclick = () => dialog.close();

  function winner(id) {
    const player = document.createElement("span");
    player.classList.toggle("gy-award-me", id === me);
    const pic = document.createElement("i");
    pic.setAttribute("aria-hidden", "true");
    const person = people.get(id);
    if (person) artFor(person).then(svg => { pic.innerHTML = svg; });
    player.append(pic, nameOf(id));
    return player;
  }
  function show(awards) {
    if (!awards?.mvp) return;
    let earned = 0;
    for (const card of cards) {
      const key = card.dataset.award, award = awards[key];
      card.hidden = !award;
      if (!award) continue;
      const {value, players} = award;
      if (players.includes(me)) earned++;
      card.querySelector("strong").textContent = key === "combo" ? "×" + value :
        value + " " + units[key] + (value === 1 ? "" : "s");
      card.querySelector(".gy-award-players").replaceChildren(...players.map(winner));
    }
    $("gy-awards-summary").textContent = earned ?
      "You earned " + earned + (earned === 1 ? " award" : " awards") : "Standout performances";
    open.setAttribute("aria-label", earned ? "Match awards, you earned " + earned : "Match awards");
    open.classList.toggle("gy-earned-medal", earned > 0);
    open.hidden = false;
  }
  function clear() {
    dialog.close();
    open.hidden = true;
    for (const card of cards) card.querySelector(".gy-award-players").replaceChildren();
  }
  return {show, clear};
}

"use strict";

// A Clutch win earns a star for the starting position and difficulty. Seeded
// points never enter the normal match records or the shot coach.
function pickleClutch(account, start) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-clutch"), levels = $("gy-clutch-level"), play = $("gy-clutch-play");
  const win = Number($("gym").dataset.win), key = "office.gym.clutch.v1." + account;
  const rounds = [...$("gy-clutch-rounds").children].map((btn, index) => {
    const option = [...$("gy-style").options].find(o => o.value === btn.dataset.style);
    const me = Math.max(0, win - 1 - Number(btn.dataset.deficit));
    return {btn, index, me, pet:win - 1, style:option.value, name:btn.querySelector("strong").textContent,
      opponent:option.textContent, tip:option.dataset.tip || "Pick your corner before you swing"};
  });
  for (const input of document.querySelectorAll("#gy-levels input")) {
    levels.add(new Option(input.parentElement.querySelector("strong").textContent, input.value));
  }
  const id = (level, round) => level + "/" + round.style;
  const keys = [...levels.options].flatMap(o => rounds.map(round => id(o.value, round)));
  let selected = rounds[0], stars = new Set(), temporary = false;

  function load() {
    if (temporary) return;
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      stars = new Set(keys.filter(k => Array.isArray(saved) && saved.includes(k)));
    } catch (error) {
      if (error instanceof SyntaxError) stars.clear();
      else temporary = true;
    }
  }
  function draw() {
    const level = levels.value;
    for (const round of rounds) {
      const {btn, me, pet, opponent} = round;
      const cleared = stars.has(id(level, round));
      btn.setAttribute("aria-pressed", String(selected === round));
      btn.classList.toggle("gy-cleared", cleared);
      btn.querySelector("b").textContent = me + "–" + pet;
      btn.querySelector("small").textContent = opponent + (cleared ? " · Won" : "");
    }
    $("gy-clutch-stars").textContent = "★ " + stars.size + " / " + keys.length + " stars";
    const left = win - selected.me;
    $("gy-clutch-goal").textContent = (left === 1 ? "Win one point. " : "Win " + left + " straight. ") + selected.tip + ".";
    play.textContent = "Play " + selected.name.toLowerCase();
    $("gy-clutch-save").textContent = temporary ? "Storage blocked. Stars reset on reload." :
      "Stars stay in this browser. No XP or rivalry changes.";
  }
  function open() {
    load();
    draw();
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  function begin(round, level = levels.value) {
    selected = round;
    levels.value = level;
    dialog.close();
    start({...round, level});
  }
  for (const round of rounds) round.btn.onclick = () => { selected = round; draw(); };
  levels.onchange = draw;
  play.onclick = () => begin(selected);
  $("gy-clutch-open").onclick = open;
  $("gy-clutch-close").onclick = () => dialog.close();

  function reset() {
    dialog.close();
    delete $("gy-court-panel").dataset.clutch;
    $("gy-clutch-run").hidden = $("gy-clutch-sparks").hidden = true;
  }
  function serve({clutch, me}) {
    const bar = $("gy-clutch-run"), left = win - me;
    $("gy-court-panel").dataset.clutch = left === 1 ? "decider" : "chase";
    bar.hidden = false;
    bar.replaceChildren(...Array.from({length:win - clutch.me}, (_, index) => {
      const mark = document.createElement("i");
      if (index < me - clutch.me) mark.className = "gy-saved";
      return mark;
    }));
    return left === 1 ? "Deciding point!" : "Match point · Win " + left + " straight";
  }
  function finish({clutch, me}, won) {
    reset();
    const next = rounds[clutch.index + 1], saved = me - clutch.me;
    let title = "Try again";
    if (won) {
      load();
      const token = id(clutch.level, clutch), fresh = !stars.has(token);
      stars.add(token);
      if (!temporary) {
        try { localStorage.setItem(key, JSON.stringify([...stars])); }
        catch { temporary = true; }
      }
      title = clutch.me === 0 ? "Comeback complete!" : "Clutch win!";
      $("gy-clutch-sparks").hidden = false;
      $("gy-summary").textContent += fresh ? " · Star earned!" : " · Star retained";
    } else {
      $("gy-summary").textContent += " · " + saved + " of " + (win - clutch.me) + " points won";
    }
    $("gy-winner").textContent = title;
    const again = $("gy-again");
    again.textContent = !won ? "Retry " + clutch.name.toLowerCase() : next ? "Next · " + next.name : "Play again";
    again.onclick = () => begin(won && next ? next : rounds[clutch.index], clutch.level);
    $("gy-reselect").textContent = "Clutch menu";
    $("gy-reselect").onclick = open;
  }
  function record() {
    load();
    return {stars:stars.size, total:keys.length};
  }
  return {reset, serve, finish, open, record};
}

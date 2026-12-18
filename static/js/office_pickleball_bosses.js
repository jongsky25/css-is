"use strict";

// A boss commits to the lane it just covered. Hitting behind that recovery
// costs it time, even in the final phase. Use normal shot and reach rules.
function pickleBossOpponent(kind, signature) {
  let phase, waiting, last, replies;
  const pace = () => [1.08, .98, .9][phase - 1];
  function serve(stage) {
    phase = stage;
    waiting = replies = 0;
    return {lane:phase === 1 ? 0 : Math.random() < .5 ? -1 : 1, pace:pace()};
  }
  function chase(ball) {
    const front = ball.target === "short" || ball.target === "volley";
    const distance = Math.hypot(ball.lane - waiting, front === ball.receiver_net ? 0 : 1.45);
    const reaction = 390 - phase * 50;
    last = ball;
    return {reaction, required:reaction + distance * (580 - 30 * phase) + 90 + ball.rally * 13};
  }
  function reply(scrambling) {
    const special = replies++ % (4 - phase) === 0 && last.target !== "high" && !scrambling;
    const choice = !special ? "auto" : kind === "frog" ? "dink" : kind === "owl" ? "lob" : "auto";
    const quality = scrambling ? "weak" : special && kind === "fox" ? "perfect" : "good";
    const lane = last.origin ? -last.origin : Math.random() < .5 ? -1 : 1;
    waiting = last.lane;
    const shot = pickleReturn(last, choice, quality, choice === "dink");
    return {...shot, origin:last.lane, lane, cover:waiting, pace:pace(),
      signature:special && shot.style !== "normal" ? signature : ""};
  }
  return {serve, chase, reply};
}

function pickleBosses(career, sound, start) {
  const $ = id => document.getElementById(id);
  const panel = $("gy-court-panel"), dialog = $("gy-bosses"), play = $("gy-boss-play");
  const intro = $("gy-boss-intro"), phase = $("gy-boss-phase"), equip = $("gy-boss-equip");
  const roster = [...$("gy-boss-options").children].map(button => {
    const {boss:kind, hint, reward} = button.dataset;
    const court = document.querySelector('#gy-courts [data-court="' + reward + '"]');
    return {button, kind, hint, reward, court, theme:court.querySelector("span").textContent,
      name:button.querySelector("strong").textContent, shot:button.querySelector("span").textContent,
      art:button.querySelector("svg").outerHTML};
  });
  let selected = roster[0];
  function select(boss) {
    selected = boss;
    for (const item of roster) {
      item.button.setAttribute("aria-pressed", String(item === boss));
      item.button.classList.toggle("gy-defeated", !item.court.disabled);
    }
    $("gy-boss-hint").textContent = boss.hint;
    $("gy-boss-info").dataset.court = boss.reward;
    $("gy-boss-prize").textContent = boss.theme + " court · " + (boss.court.disabled ? "Win to unlock" : "Unlocked");
    play.textContent = "Face " + boss.name;
  }
  function open() {
    $("gy-records").close();
    $("gy-cup").close();
    select(selected);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  $("gy-boss-open").onclick = $("gy-boss-link").onclick = open;
  $("gy-boss-close").onclick = () => dialog.close();
  for (const boss of roster) boss.button.onclick = () => select(boss);
  function battle(boss) {
    dialog.close();
    start({boss, title:boss.name, opponent:pickleBossOpponent(boss.kind, boss.shot),
      me:0, pet:0, best:0, rally:0, returns:0, perfect:0});
  }
  play.onclick = () => battle(selected);

  function reset() {
    dialog.close();
    delete panel.dataset.boss;
    intro.hidden = phase.hidden = equip.hidden = true;
  }
  function prepare(game) {
    const {boss, me, pet} = game;
    const stage = 1 + Math.floor(Math.max(me, pet) / 2);
    const changed = stage !== game.phase;
    game.phase = stage;
    phase.hidden = false;
    phase.textContent = "Phase " + stage;
    if (changed) sound.countdown(4 - stage, true);
    if (!me && !pet) {
      panel.dataset.boss = boss.kind;
      intro.querySelector("div").innerHTML = boss.art;
      intro.querySelector("strong").textContent = boss.name;
      intro.querySelector("b").textContent = boss.shot;
      intro.hidden = false;
    }
    return changed && stage > 1 ? "Phase " + stage + " · " + boss.shot : "";
  }
  function serve(game) {
    intro.hidden = true;
    return game.opponent.serve(game.phase);
  }
  function finish(game, won) {
    const {boss, me, pet} = game;
    const unlocked = won && career.beatBoss(boss.reward);
    phase.hidden = true;
    $("gy-winner").textContent = won ? boss.name + " defeated!" : boss.name + " wins!";
    $("gy-summary").textContent = me + "–" + pet + " · Best rally " + game.best + " · " +
      (unlocked ? boss.theme + " unlocked!" : won ? "Boss beaten" : boss.hint);
    $("gy-again").textContent = "Rematch";
    $("gy-again").onclick = () => battle(boss);
    $("gy-reselect").textContent = "Bosses";
    $("gy-reselect").onclick = open;
    if (won) {
      equip.hidden = false;
      equip.dataset.court = boss.reward;
      function update() {
        equip.disabled = boss.court.getAttribute("aria-pressed") === "true";
        equip.textContent = equip.disabled ? boss.theme + " equipped" : "Equip " + boss.theme + " court";
      }
      update();
      equip.onclick = () => { boss.court.click(); update(); };
    }
  }
  return {reset, prepare, serve, finish};
}

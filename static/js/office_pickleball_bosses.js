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
  const toggle = $("gy-boss-toggle"), bar = $("gy-boss-bar");
  const eclipse = {theme:"Eclipse", reward:"eclipse", court:document.querySelector("#gy-courts [data-boss-rush]")};
  const target = 3, lives = 3, total = target * roster.length;
  let selected = roster[0], rush = false;
  function chooseMode(enabled) {
    rush = enabled;
    dialog.toggleAttribute("data-rush", rush);
    $("gy-boss-title").textContent = rush ? "Boss Rush" : "Boss Battles";
    toggle.querySelector("span").textContent = rush ? "Single boss" : "Boss Rush";
    $("gy-boss-rules").hidden = $("gy-boss-note").hidden = rush;
    $("gy-boss-rush-rules").hidden = $("gy-boss-rush-best").hidden = !rush;
    $("gy-boss-options").setAttribute("aria-label", rush ? "Boss order" : "Choose a boss");
    for (const item of roster) item.button.disabled = rush;
    if (!rush) { select(selected); return; }
    const record = career.bossRush();
    for (const item of roster) {
      item.button.removeAttribute("aria-pressed");
      item.button.classList.remove("gy-defeated");
    }
    $("gy-boss-hint").textContent = "Each boss is faster. Your star charge carries over.";
    $("gy-boss-info").dataset.court = eclipse.reward;
    $("gy-boss-prize").textContent = record.best === total ? "Eclipse court · Unlocked" : "Clear to unlock Eclipse";
    $("gy-boss-rush-best").textContent = "Best " + record.best + "/" + total + " points" +
      (record.temporary ? " · Tab only" : " · Saved in this browser");
    play.textContent = "Start Boss Rush";
  }
  toggle.onclick = () => chooseMode(!rush);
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
  function open(enabled = false) {
    $("gy-records").close();
    $("gy-cup").close();
    chooseMode(enabled);
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  $("gy-boss-open").onclick = $("gy-boss-link").onclick = () => open();
  $("gy-boss-close").onclick = () => dialog.close();
  for (const boss of roster) boss.button.onclick = () => select(boss);
  function battle(boss, bossRush = false) {
    dialog.close();
    start({boss, bossRush, title:bossRush ? "Boss Rush" : boss.name, opponent:pickleBossOpponent(boss.kind, boss.shot),
      me:0, pet:0, best:0, rally:0, returns:0, perfect:0});
  }
  const startRush = () => battle(roster[0], true);
  play.onclick = () => rush ? startRush() : battle(selected);

  function reset() {
    dialog.close();
    delete panel.dataset.boss;
    intro.hidden = phase.hidden = equip.hidden = bar.hidden = true;
  }
  // Keep cumulative points and misses for Shot Coach. Change only the
  // opponent at a boundary, preserving lives, charge, combos and replays.
  function status(game) {
    const left = lives - game.pet;
    return (game.me === total ? "" : game.boss.name + " · ") + game.me + "/" + total + " points · " +
      left + (left === 1 ? " life" : " lives");
  }
  function update(game) {
    const left = lives - game.pet;
    $("gy-boss-name").textContent = game.boss.name;
    $("gy-boss-points").textContent = (game.me - target * (game.phase - 1)) + "/" + target + " points";
    const hearts = $("gy-boss-lives");
    hearts.setAttribute("aria-label", left + (left === 1 ? " life" : " lives"));
    [...hearts.children].forEach((heart, i) => heart.classList.toggle("gy-lost", i >= left));
    bar.hidden = false;
  }
  function point(game, won) {
    update(game);
    const left = lives - game.pet;
    if (!won) return left === 1 ? "Last life!" : left + " lives left";
    return game.me % target ? "Point to you!" : game.boss.name + " defeated!";
  }
  function prepare(game, court) {
    const {me, pet, bossRush} = game;
    const stage = 1 + (bossRush ? Math.floor(me / target) : Math.floor(Math.max(me, pet) / 2));
    const changed = stage !== game.phase;
    game.phase = stage;
    phase.hidden = false;
    if (bossRush && changed && stage > 1) {
      game.boss = roster[stage - 1];
      game.opponentName = game.boss.name;
      game.opponent = pickleBossOpponent(game.boss.kind, game.boss.shot);
      court.player("top", "boss", game.boss.art);
    }
    const {boss} = game;
    if (bossRush) update(game);
    phase.textContent = bossRush ? "Boss " + stage + "/" + roster.length : "Phase " + stage;
    if (changed) sound.countdown(4 - stage, true);
    if (bossRush ? changed : !me && !pet) {
      intro.querySelector("small").textContent = bossRush ? "Boss Rush · " + stage + "/" + roster.length : "Boss Battle";
      panel.dataset.boss = boss.kind;
      intro.querySelector("div").innerHTML = boss.art;
      intro.querySelector("strong").textContent = boss.name;
      intro.querySelector("b").textContent = boss.shot;
      intro.hidden = false;
    }
    return !bossRush && changed && stage > 1 ? "Phase " + stage + " · " + boss.shot : "";
  }
  function serve(game) {
    intro.hidden = true;
    return game.opponent.serve(game.phase);
  }
  function finish(game, won) {
    phase.hidden = bar.hidden = true;
    if (game.bossRush) {
      const record = career.bossRush(game.me);
      $("gy-winner").textContent = won ? "Boss Rush cleared!" : "Out of lives!";
      const prize = record.improved ? "Eclipse unlocked!" : "Eclipse unlocked";
      const recap = won ? prize : "Best " + record.best + "/" + total;
      $("gy-summary").textContent = status(game) + " · " + recap + (record.temporary ? " · Tab only" : "");
      $("gy-again").textContent = "Restart run";
      $("gy-again").onclick = startRush;
      $("gy-reselect").textContent = "Boss Rush";
      $("gy-reselect").onclick = () => open(true);
      if (won) offer(eclipse);
      return;
    }
    const {boss, me, pet} = game;
    const unlocked = won && career.beatBoss(boss.reward);
    $("gy-winner").textContent = won ? boss.name + " defeated!" : boss.name + " wins!";
    $("gy-summary").textContent = me + "–" + pet + " · Best rally " + game.best + " · " +
      (unlocked ? boss.theme + " unlocked!" : won ? "Boss beaten" : boss.hint);
    $("gy-again").textContent = "Rematch";
    $("gy-again").onclick = () => battle(boss);
    $("gy-reselect").textContent = "Bosses";
    $("gy-reselect").onclick = () => open();
    if (won) offer(boss);
  }
  function offerTeamCourt() {
    const {temporary} = career.clearTeamRush();
    offer({theme:"Trinity", reward:"trinity", court:document.querySelector("#gy-courts [data-team-rush]")});
    if (temporary) $("gy-summary").textContent += " · Tab only";
  }
  function offer(boss) {
    equip.hidden = false;
    equip.dataset.court = boss.reward;
    function updateEquip() {
      equip.disabled = boss.court.getAttribute("aria-pressed") === "true";
      equip.textContent = equip.disabled ? boss.theme + " equipped" : "Equip " + boss.theme + " court";
    }
    updateEquip();
    equip.onclick = () => { boss.court.click(); updateEquip(); };
  }
  const complete = game => game.me >= total || game.pet >= lives;
  return {open, reset, prepare, serve, finish, status, point, complete, roster, offerTeamCourt};
}

"use strict";

// The room counts accepted returns. A record belongs to both partners.
function pickleCoop(me, nameOf, invite, court, bosses) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-coop"), open = $("gy-coop-open"), partners = $("gy-coop-partners");
  const timed = $("gy-team-rush-open");
  const battle = $("gy-team-boss-open"), series = $("gy-team-series-open");
  const opponent = m => bosses.roster[(m.boss.stage || 1) - 1];
  let mode;
  const bar = $("gy-coop-bar"), result = $("gy-coop-result"), lives = $("gy-coop-lives");
  const meter = $("gy-sync"), cells = $("gy-sync-cells").children;
  const charged = m => m.sync === cells.length;
  const returns = n => n + (n === 1 ? " return" : " returns");
  function pick(game) {
    mode = game;
    const rush = game === "rush", boss = game === "boss";
    $("gy-team-series-guide").hidden = game !== "boss_rush";
    $("gy-team-boss-guide").hidden = !boss;
    $("gy-coop-title").textContent = game === "boss_rush" ? "Co-op Boss Rush" :
      boss ? "Co-op Boss Battle" : rush ? "Co-op Target Rush" : "Co-op Rally Challenge";
    $("gy-team-rush-guide").hidden = !rush;
    for (const id of ["gy-coop-board", "gy-coop-rules", "gy-coop-levels", "gy-sync-guide"]) $(id).hidden = game !== "rally";
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  open.onclick = () => pick("rally");
  timed.onclick = () => pick("rush");
  battle.onclick = () => pick("boss");
  series.onclick = () => pick("boss_rush");
  $("gy-coop-close").onclick = () => dialog.close();

  function record(best) {
    $("gy-coop-record").textContent = returns(best.rally);
    $("gy-coop-pair").textContent = best.pair || "Set the first record";
    $("gy-coop-preview").textContent = best.rally ? "Room best · " + returns(best.rally) : "Team up for a room record";
  }
  function room(people, busy, blocked) {
    series.disabled = battle.disabled = timed.disabled = open.disabled = busy;
    if (busy) dialog.close();
    const buttons = [];
    for (const p of people.values()) {
      if (p.id === me || blocked(p.id)) continue;
      const button = document.createElement("button");
      const label = document.createElement("span");
      label.textContent = nameOf(p.id);
      button.append(label, "Invite");
      button.setAttribute("aria-label", "Invite " + nameOf(p.id) + " to co-op");
      button.onclick = () => { dialog.close(); invite(p.id, mode); };
      buttons.push(button);
    }
    partners.replaceChildren(...buttons);
    $("gy-coop-hint").textContent = buttons.length ? "" : "Waiting for a partner to join the room or leave the queue.";
  }
  function bossLive(m) {
    const rival = opponent(m), panel = $("gy-court-panel");
    if (panel.dataset.boss !== rival.kind) {
      panel.dataset.boss = rival.kind;
      court.player("top", "boss", rival.art);
    }
    $("gy-boss-bar").hidden = $("gy-boss-phase").hidden = false;
    $("gy-rally-label").hidden = true;
    $("gy-boss-name").textContent = rival.name;
    $("gy-boss-phase").textContent = m.boss.stage ? "Boss " + m.boss.stage + "/" + bosses.roster.length :
      "Phase " + m.boss.phase;
    const hp = $("gy-boss-points");
    hp.textContent = m.boss.hp + " / " + m.boss.maximum + " HP";
    hp.style.setProperty("--hp", m.boss.hp / m.boss.maximum * 100 + "%");
    const hearts = $("gy-boss-lives");
    hearts.setAttribute("aria-label", m.lives + (m.lives === 1 ? " life left" : " lives left"));
    Array.from(hearts.children).forEach((heart, i) => heart.classList.toggle("gy-lost", i >= m.lives));
  }
  function live(m, top, bottom) {
    $("gy-court-panel").setAttribute("data-coop", "");
    if (m.boss) return bossLive(m);
    if (m.rush) return;
    bar.hidden = meter.hidden = false;
    const full = charged(m);
    meter.dataset.state = m.team_save ? "saved" : full ? "ready" : "charging";
    meter.setAttribute("aria-valuenow", m.sync);
    meter.setAttribute("aria-valuetext", m.team_save ? "Team save used" :
      full ? "Automatic save ready" : m.sync + " of " + cells.length + " Perfect returns");
    $("gy-sync-name").textContent = m.team_save ? "Saved!" : full ? "Save ready" : "Sync";
    Array.from(cells).forEach((cell, i) => cell.classList.toggle("filled", i < m.sync));
    $("gy-coop-top").textContent = nameOf(top);
    $("gy-coop-bottom").textContent = nameOf(bottom);
    lives.setAttribute("aria-label", m.lives + (m.lives === 1 ? " life left" : " lives left"));
    Array.from(lives.children).forEach((heart, i) => heart.classList.toggle("spent", i >= m.lives));
    $("gy-coop-target").textContent = m.longest > m.previous_best ? "Record · " + m.longest :
      m.previous_best ? "Beat " + m.previous_best : "Best · 0";
  }
  function finish(m, reason) {
    if (m.boss) return finishBoss(m, reason);
    const r = m.rush;
    const complete = reason === (r ? "time" : "rallies");
    const total = r ? r.score : m.longest;
    const record = (!r || complete) && total > m.previous_best;
    result.hidden = false;
    $("gy-court-panel").setAttribute("data-coop", "");
    $("gy-winner").textContent = r ? (record ? "New team best!" : complete ? "Time’s up!" : "Rush ended") :
      record ? "New room record!" : complete ? "Team rally complete" : "Team rally ended";
    $("gy-coop-category").textContent = r ? "CO-OP TARGET RUSH" : "BEST RALLY";
    $("gy-coop-total").textContent = r ? total + " pts" : returns(total);
    $("gy-sync-total").hidden = !m.team_saves;
    $("gy-sync-total").textContent = m.team_saves + (m.team_saves === 1 ? " team save" : " team saves");
    $("gy-coop-caption").textContent = r ? Object.values(r.hits).reduce((a,b) => a+b, 0) + "/" +
      r.attempts + " targets · Best streak " + r.best : "Returns across all rallies";
    contributions(m, id => r ? r.hits[id] : Object.values(m.stats[id]).reduce((sum, n) => sum + n, 0));
    const note = complete ? m.cheers + (m.cheers === 1 ? " cheer" : " cheers") :
      reason === "left" ? "Disconnected" : "Left early";
    const high = record ? total : m.previous_best;
    $("gy-summary").textContent = (r ? "Team best " + high + " pts" : "Room best " + high) + " · " + note;
    return record;
  }
  function contributions(m, count) {
    $("gy-coop-contributions").replaceChildren(...[m.a, m.b].map(id => {
      const cell = document.createElement("span");
      cell.textContent = nameOf(id) + " · " + count(id);
      return cell;
    }));
  }
  function finishBoss(m, reason) {
    const won = reason === "defeated", stage = m.boss.stage;
    $("gy-boss-bar").hidden = $("gy-boss-phase").hidden = $("gy-sync-total").hidden = true;
    $("gy-rally-label").hidden = false;
    result.hidden = false;
    $("gy-court-panel").setAttribute("data-coop", "");
    $("gy-winner").textContent = won ? (stage ? "Boss Rush cleared!" : "Ember defeated!") :
      reason === "out_of_lives" ? "Out of lives" : "Battle ended";
    $("gy-coop-category").textContent = stage ? "CO-OP BOSS RUSH" : "CO-OP BOSS BATTLE";
    $("gy-coop-total").textContent = won ? returns(Object.values(m.stats).flatMap(Object.values).reduce((a,b) => a+b, 0)) :
      m.boss.hp + " HP left";
    $("gy-coop-caption").textContent = "Damage dealt";
    contributions(m, id => m.boss.damage[id]);
    const note = reason === "left" ? "Disconnected" : reason === "forfeit" ? "Left early" :
      m.lives + (m.lives === 1 ? " life left" : " lives left");
    const progress = stage ? (won ? "3 bosses beaten" : opponent(m).name + " · " + stage + "/3") : "Phase " + m.boss.phase;
    $("gy-summary").textContent = progress + " · " + note;
    if (won && stage === bosses.roster.length && [m.a, m.b].includes(me)) bosses.offerTeamCourt();
    return won;
  }
  function clear() {
    bar.hidden = meter.hidden = result.hidden = true;
    $("gy-court-panel").removeAttribute("data-coop");
  }
  return {record, room, opponent, live, charged, finish, clear, close:() => dialog.close()};
}

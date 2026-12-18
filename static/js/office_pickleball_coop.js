"use strict";

// The room counts accepted returns. A record belongs to both partners.
function pickleCoop(me, nameOf, invite) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-coop"), open = $("gy-coop-open"), partners = $("gy-coop-partners");
  const timed = $("gy-team-rush-open");
  let isRush = false;
  const bar = $("gy-coop-bar"), result = $("gy-coop-result"), lives = $("gy-coop-lives");
  const meter = $("gy-sync"), cells = $("gy-sync-cells").children;
  const charged = m => m.sync === cells.length;
  const returns = n => n + (n === 1 ? " return" : " returns");
  function pick(rush) {
    isRush = rush;
    $("gy-coop-title").textContent = rush ? "Co-op Target Rush" : "Co-op Rally Challenge";
    $("gy-team-rush-guide").hidden = !rush;
    for (const id of ["gy-coop-board", "gy-coop-rules", "gy-coop-levels", "gy-sync-guide"]) $(id).hidden = rush;
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  open.onclick = () => pick(false);
  timed.onclick = () => pick(true);
  $("gy-coop-close").onclick = () => dialog.close();

  function record(best) {
    $("gy-coop-record").textContent = returns(best.rally);
    $("gy-coop-pair").textContent = best.pair || "Set the first record";
    $("gy-coop-preview").textContent = best.rally ? "Room best · " + returns(best.rally) : "Team up for a room record";
  }
  function room(people, busy, blocked) {
    timed.disabled = open.disabled = busy;
    if (busy) dialog.close();
    const buttons = [];
    for (const p of people.values()) {
      if (p.id === me || blocked(p.id)) continue;
      const button = document.createElement("button");
      const label = document.createElement("span");
      label.textContent = nameOf(p.id);
      button.append(label, "Invite");
      button.setAttribute("aria-label", "Invite " + nameOf(p.id) + " to co-op");
      button.onclick = () => { dialog.close(); invite(p.id, isRush); };
      buttons.push(button);
    }
    partners.replaceChildren(...buttons);
    $("gy-coop-hint").textContent = buttons.length ? "" : "Waiting for a partner to join the room or leave the queue.";
  }
  function live(m, top, bottom) {
    $("gy-court-panel").setAttribute("data-coop", "");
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
    $("gy-coop-contributions").replaceChildren(...[m.a, m.b].map(id => {
      const cell = document.createElement("span");
      const total = r ? r.hits[id] : Object.values(m.stats[id]).reduce((sum, n) => sum + n, 0);
      cell.textContent = nameOf(id) + " · " + total;
      return cell;
    }));
    const note = complete ? m.cheers + (m.cheers === 1 ? " cheer" : " cheers") :
      reason === "left" ? "Disconnected" : "Left early";
    const high = record ? total : m.previous_best;
    $("gy-summary").textContent = (r ? "Team best " + high + " pts" : "Room best " + high) + " · " + note;
    return record;
  }
  function clear() {
    bar.hidden = meter.hidden = result.hidden = true;
    $("gy-court-panel").removeAttribute("data-coop");
  }
  return {record, room, live, charged, finish, clear, close:() => dialog.close()};
}

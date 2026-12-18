"use strict";

// The room counts accepted returns. A record belongs to both partners.
function pickleCoop(me, nameOf, invite) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-coop"), open = $("gy-coop-open"), partners = $("gy-coop-partners");
  const bar = $("gy-coop-bar"), result = $("gy-coop-result"), lives = $("gy-coop-lives");
  const meter = $("gy-sync"), cells = $("gy-sync-cells").children;
  const charged = m => m.sync === cells.length;
  const returns = n => n + (n === 1 ? " return" : " returns");
  open.onclick = () => dialog.showModal();
  $("gy-coop-close").onclick = () => dialog.close();

  function record(best) {
    $("gy-coop-record").textContent = returns(best.rally);
    $("gy-coop-pair").textContent = best.pair || "Set the first record";
    $("gy-coop-preview").textContent = best.rally ? "Room best · " + returns(best.rally) : "Team up for a room record";
  }
  function room(people, busy, blocked) {
    open.disabled = busy;
    if (busy) dialog.close();
    const buttons = [];
    for (const p of people.values()) {
      if (p.id === me || blocked(p.id)) continue;
      const button = document.createElement("button");
      const label = document.createElement("span");
      label.textContent = nameOf(p.id);
      button.append(label, "Invite");
      button.setAttribute("aria-label", "Invite " + nameOf(p.id) + " to co-op");
      button.onclick = () => { dialog.close(); invite(p.id); };
      buttons.push(button);
    }
    partners.replaceChildren(...buttons);
    $("gy-coop-hint").textContent = buttons.length ? "" : "Waiting for a partner to join the room or leave the queue.";
  }
  function live(m, top, bottom) {
    bar.hidden = meter.hidden = false;
    const full = charged(m);
    meter.dataset.state = m.team_save ? "saved" : full ? "ready" : "charging";
    meter.setAttribute("aria-valuenow", m.sync);
    meter.setAttribute("aria-valuetext", m.team_save ? "Team save used" :
      full ? "Automatic save ready" : m.sync + " of " + cells.length + " Perfect returns");
    $("gy-sync-name").textContent = m.team_save ? "Saved!" : full ? "Save ready" : "Sync";
    Array.from(cells).forEach((cell, i) => cell.classList.toggle("filled", i < m.sync));
    $("gy-court-panel").setAttribute("data-coop", "");
    $("gy-coop-top").textContent = nameOf(top);
    $("gy-coop-bottom").textContent = nameOf(bottom);
    lives.setAttribute("aria-label", m.lives + (m.lives === 1 ? " life left" : " lives left"));
    Array.from(lives.children).forEach((heart, i) => heart.classList.toggle("spent", i >= m.lives));
    $("gy-coop-target").textContent = m.longest > m.previous_best ? "Record · " + m.longest :
      m.previous_best ? "Beat " + m.previous_best : "Best · 0";
  }
  function finish(m, reason) {
    const complete = reason === "rallies";
    const record = m.longest > m.previous_best;
    result.hidden = false;
    $("gy-court-panel").setAttribute("data-coop", "");
    $("gy-winner").textContent = record ? "New room record!" : complete ? "Team rally complete" : "Team rally ended";
    $("gy-coop-total").textContent = returns(m.longest);
    $("gy-sync-total").hidden = !m.team_saves;
    $("gy-sync-total").textContent = m.team_saves + (m.team_saves === 1 ? " team save" : " team saves");
    $("gy-coop-contributions").replaceChildren(...[m.a, m.b].map(id => {
      const cell = document.createElement("span");
      const total = Object.values(m.stats[id]).reduce((sum, n) => sum + n, 0);
      cell.textContent = nameOf(id) + " · " + total;
      return cell;
    }));
    const note = complete ? m.cheers + (m.cheers === 1 ? " cheer" : " cheers") :
      reason === "left" ? "Disconnected" : "Left early";
    $("gy-summary").textContent = "Room best " + Math.max(m.previous_best, m.longest) + " · " + note;
  }
  function clear() {
    bar.hidden = meter.hidden = result.hidden = true;
    $("gy-court-panel").removeAttribute("data-coop");
  }
  return {record, room, live, charged, finish, clear, close:() => dialog.close()};
}

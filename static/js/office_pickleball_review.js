"use strict";

// This playtest belongs to one browser account. Roster comparisons never leave this tab.
function picklePlaytest(me) {
  const $ = id => document.getElementById("gy-playtest-" + id);
  const key = "office.gym.playtest.v1." + me;
  const week = 7 * 86400000;
  const counters = ["singles", "doubles", "activeMs", "quick", "same", "shuffle", "replacement", "follow",
    "turns", "made", "zero", "gap", "openings", "misses", "exits"];
  let previous;
  const clock = pickleOfficeClock(() => { if (document.getElementById("gy-review").open) draw(); });
  function read() {
    try {
      const state = JSON.parse(localStorage.getItem(key));
      if (!state) return null;
      if (!Number.isSafeInteger(state.since) || !Array.isArray(state.days) || !Array.isArray(state.ids) ||
          !counters.every(k => Number.isSafeInteger(state[k]) && state[k] >= 0)) throw Error();
      return state;
    } catch {
      $("error").textContent = "Playtest data unavailable. Clear it or allow browser storage to try again.";
      return null;
    }
  }
  function save(state) {
    try {
      if (state) localStorage.setItem(key, JSON.stringify(state));
      else localStorage.removeItem(key);
      $("error").textContent = "";
      return true;
    } catch {
      $("error").textContent = "Unable to save changes in this browser.";
      return false;
    }
  }
  const active = state => state && Date.now() >= state.since && Date.now() < state.since + week;
  // Compare the team offered by Keep (the final Round Robin pairing) with the next opening team.
  const lineup = m => m.teams || [[m.a], [m.b]];
  function start(m) {
    const last = previous;
    previous = null;
    if (!last || m.king || m.tournament) return;
    const state = read(), elapsed = Date.now() - last.ended;
    if (!active(state) || state.ids[0] !== last.id || elapsed < 0 || elapsed > 90000 || state.rematched) return;
    const teams = lineup(m), players = teams.flat(), before = last.teams.flat();
    if (players.length !== before.length) return;
    const shared = players.filter(p => before.includes(p)).length;
    if (players.length === 2 && shared === 2) state.quick++;
    else if (players.length === 4 && shared === 3) state.replacement++;
    else if (players.length === 4 && shared === 4) {
      const pair = teams.find(t => t.includes(me));
      const old = last.teams.find(t => t.includes(me));
      if (pair.every(p => old.includes(p))) state.same++;
      else state.shuffle++;
    } else return;
    state.rematched = true;
    save(state);
  }
  function finish(ev) {
    const state = read();
    if (!active(state) || !ev.result_id || state.ids.includes(ev.result_id)) return;
    previous = null;
    state.ids = [ev.result_id, ...state.ids.slice(0, 4)];
    if (ev.reason !== "points") {
      state.exits++;
      save(state);
      return;
    }
    if (!ev.review) return;
    const now = Date.now(), day = clock.day();
    if (state.last != null && now >= state.last && now - state.last <= 600000) state.follow++;
    state.last = now;
    state.rematched = false;
    if (!state.days.includes(day)) state.days.push(day);
    state[ev.match.teams ? "doubles" : "singles"]++;
    state.activeMs += ev.review.active_ms;
    let turns = 0;
    for (const game of ev.review.games) {
      const row = game.players[me];
      turns += row.turns;
      state.made += row.made;
      state.gap = Math.max(row.gap, state.gap);
      state.openings += row.openings;
      state.misses += row.missed_openings;
    }
    state.turns += turns;
    if (ev.match.teams && !turns) state.zero++;
    if (save(state) && !ev.match.king && !ev.match.tournament)
      previous = {id:ev.result_id, ended:now, teams:lineup(ev.match)};
  }
  function draw() {
    const state = read(), stats = $("stats");
    stats.replaceChildren();
    $("start").hidden = !!state;
    $("stop").hidden = !state && !$("error").textContent;
    $("confirm").hidden = true;
    const hours = state && Math.ceil((state.since + week - Date.now()) / 3600000);
    $("note").textContent = !state ?
      "For seven days, count your live matches, quick rematches and turns. See whether you come back on another day. Starts with your next result." :
      active(state) ? "Counting live play · " + hours + (hours === 1 ? " hour left" : " hours left") :
      "Seven days complete. Counting has stopped. Clear these totals to start again.";
    if (!state) return;
    function section(title, lines) {
      const heading = document.createElement("h3");
      heading.textContent = title;
      stats.append(heading);
      for (const [label, value] of lines) {
        const row = document.createElement("div"), count = document.createElement("b");
        count.textContent = value;
        row.append(label, count);
        stats.append(row);
      }
    }
    const seconds = Math.round(state.activeMs / 1000);
    const duration = (seconds >= 60 ? Math.floor(seconds/60) + "m " : "") + seconds%60 + "s";
    section("Your time on court", [["1v1 finishes", state.singles], ["2v2 finishes", state.doubles],
      ["Days played", state.days.length], ["Active rally time", duration],
      ["Next finish within 10 min", state.follow], ["Games cut short", state.exits]]);
    section("Back within 90 seconds", [["Same rival", state.quick], ["Same teams", state.same],
      ["Shuffled teams", state.shuffle], ["One new player", state.replacement]]);
    section("Your turns", [["Returns made", state.made + "/" + state.turns],
      ["Opening balls missed", state.misses + "/" + state.openings],
      ["Doubles without a turn", state.zero], ["Most partner turns in a row", state.gap]]);
    const note = document.createElement("p");
    note.textContent = "Rematches count starts in the same tab, excluding brackets and King of the Court. Series and rotations count once. Rally time excludes breaks.";
    stats.append(note);
  }
  $("start").onclick = () => {
    if (!read()) {
      previous = null;
      save({since:Date.now(), ids:[], days:[], ...Object.fromEntries(counters.map(k => [k, 0]))});
    }
    draw();
  };
  $("stop").onclick = () => { $("stop").hidden = true; $("confirm").hidden = false; $("cancel").focus(); };
  $("erase").onclick = () => { previous = null; save(null); draw(); };
  $("cancel").onclick = () => { draw(); $("stop").focus(); };
  window.addEventListener("storage", e => {
    if (e.key && e.key !== key) return;
    if (!e.newValue) previous = null;
    if (document.getElementById("gy-review").open) draw();
  });
  return {start, finish, draw};
}

function pickleRallyReview(me, nameOf) {
  const $ = id => document.getElementById("gy-review-" + id);
  const panel = document.getElementById("gy-review"), test = document.getElementById("gy-playtest");
  const trial = picklePlaytest(me);
  let data, kitchen, selected;
  const mine = game => game.teams.findIndex(team => team.includes(me));
  const lost = (game, line) => game.teams[mine(game)].includes(line.receiver);
  const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  function diagram(line, near) {
    // Lane coordinates follow the hitter. Mirror the far end into the player's view.
    const sign = near ? -1 : 1;
    const x = lane => 62 + sign * 36 * lane;
    const depth = line.target === "short" ? 42 : line.target === "volley" ? 36 : 83;
    const forward = kitchen || ["short", "volley", "pop"].includes(line.source);
    const start = [x(line.origin), 120 + sign * (forward ? 41 : 85)];
    const end = [x(line.lane), 120 - sign * depth];
    const fault = line.fault !== "miss";
    const stop = line.fault === "out" ? [62 - sign * 54 * line.aim, 120 + sign * 68] :
      [62 - sign * 36 * line.aim, 120];
    $("flight").setAttribute("d", "M" + start + " L" + end);
    $("fault").setAttribute("d", fault ? "M" + end + " L" + stop : "");
    $("cross").setAttribute("transform", "translate(" + stop + ")");
    $("cross").style.display = fault ? "" : "none";
    for (const [node, [cx, cy]] of [[$("from"), start], [$("land"), end]]) {
      node.setAttribute("cx", cx);
      node.setAttribute("cy", cy);
    }
  }
  function participation(game) {
    const team = game.teams[mine(game)], pair = team.length === 2;
    const rows = $("turns").querySelector("div");
    const own = game.players[me];
    const total = team.reduce((n, id) => n + game.players[id].turns, 0);
    $("turns").querySelector("h3").textContent = "Game total · " + (pair ? plural(total, "team turn") : "Your returns");
    rows.replaceChildren();
    for (const id of [me, ...team.filter(p => p !== me)]) {
      const row = game.players[id], label = document.createElement("label");
      const player = document.createElement("span"), value = document.createElement("b");
      player.textContent = nameOf(id);
      value.textContent = row.made + " of " + row.turns + " returned";
      const bar = document.createElement("progress");
      bar.id = "gy-review-player-" + id;
      label.htmlFor = bar.id;
      bar.max = Math.max(1, total);
      bar.value = pair ? row.turns : row.made;
      bar.setAttribute("aria-label", nameOf(id) + (pair ? " · " + plural(row.turns, "turn") : " · successful returns"));
      label.append(player, value);
      rows.append(label, bar);
    }
    $("turns").querySelector("p").textContent = !own.turns ? "No balls came your way in this game." :
      pair ? "Longest wait · " + plural(own.gap, "partner turn") + ". Misses count as turns." :
      own.openings ? "Opening balls returned · " + (own.openings - own.missed_openings) + " of " + own.openings :
        "You had no opening balls to return.";
  }
  function select(index, focus = false) {
    selected = index;
    const line = data.recent[index], game = data.games[line.game], near = lost(game, line);
    const change = line.change === "second" ? "Second server" : line.change ? "Side out" : "";
    $("number").textContent = "Rally " + line.number + " of " + data.total;
    $("game").textContent = (data.games.length > 1 ? "Game " + (line.game + 1) + " · " : "") + plural(line.returns, "return");
    $("prev").disabled = !index;
    $("next").disabled = index === data.recent.length - 1;
    $("verdict").textContent = change || (near ? "They scored" : "Point for you");
    $("score").textContent = (mine(game) ? [...line.score].reverse() : line.score).join(" – ");
    const verb = nameOf(line.receiver);
    const shot = !line.returns ? (kitchen ? "feed" : ({wide:"wide serve",body:"body serve",tee:"T serve"}[line.serve_aim] || "serve")) :
      line.cord ? "net cord" : line.drop ? "drop" : line.style === "normal" ? "return" : line.style;
    $("reason").textContent = verb + (line.fault === "net" ? " hit the net on a soft shot." :
      line.fault === "out" ? " sent a sideline shot wide." : " missed the " + shot + ".");
    $("tip").textContent = line.fault !== "miss" ? "When late, aim a normal return down the middle." :
      line.cord ? "A net cord can drop short. Step in for the next ball." :
      !line.returns && !kitchen ? "Let the serve bounce. Aim deep to buy time to move up." :
      line.style === "lob" ? "Drop back early to get behind the lob." :
      line.target === "short" ? "Move forward for the short ball and keep the reply low." :
      line.style === "smash" || line.style === "drive" ? "Block a fast ball back through the middle." :
      "Recover toward the middle after a wide return.";
    $("serve").textContent = (kitchen ? "Feed" : "Server · " + nameOf(line.server)) + " · Your score first";
    diagram(line, near);
    participation(game);
    const strip = $("strip"), button = strip.children[index];
    for (const b of strip.children) b.setAttribute("aria-pressed", String(b === button));
    strip.scrollLeft = button.offsetLeft - strip.offsetLeft - (strip.clientWidth - button.offsetWidth) / 2;
    if (focus) button.focus({preventScroll:true});
  }
  function open(playtest, back) {
    $("title").textContent = playtest ? "My playtest" : "Rally review";
    test.hidden = !playtest;
    $("match").hidden = playtest;
    $("back").hidden = !back;
    if (!panel.open) panel.showModal();
    if (playtest) trial.draw();
    else select(selected);
    panel.scrollTop = 0;
    $("close").focus({preventScroll:true});
  }
  $("prev").onclick = () => select(selected - 1);
  $("next").onclick = () => select(selected + 1);
  $("strip").onkeydown = event => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    select(Math.max(0, Math.min(data.recent.length - 1, selected + (event.key === "ArrowLeft" ? -1 : 1))), true);
  };
  $("test").onclick = () => open(true, true);
  document.getElementById("gy-playtest-open").onclick = () => open(true, false);
  $("back").onclick = $("open").onclick = () => open(false, false);
  $("close").onclick = () => panel.close();
  function finish(ev) {
    trial.finish(ev);
    if (!ev.review) return;
    data = ev.review;
    kitchen = !!ev.match.kitchen;
    selected = data.recent.length - 1;
    $("open").hidden = false;
    $("open").querySelector("small").textContent = data.total + (data.total === 1 ? " rally" : " rallies");
    $("limit").hidden = data.recent.length === data.total;
    $("strip").replaceChildren(...data.recent.map((line, i) => {
      const button = document.createElement("button");
      button.type = "button";
      const against = lost(data.games[line.game], line);
      button.dataset.won = String(!against);
      button.setAttribute("aria-label", "Rally " + line.number + (against ? " lost" : " won"));
      button.textContent = line.number;
      button.onclick = () => select(i);
      return button;
    }));
  }
  return {finish, start:trial.start, close:() => panel.close(), reset() {
    data = null;
    $("strip").replaceChildren();
    $("open").hidden = true;
  }};
}

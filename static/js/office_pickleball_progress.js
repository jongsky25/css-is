"use strict";

// Personal records are local. Weekly unlocks use the account's best championship total.
function pickleProgress(account, menu, league) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.progress.v1." + account;
  const ranks = [
    [0, "Rookie"], [40, "Rising star"], [100, "Rally regular"], [180, "Challenger"],
    [300, "Contender"], [460, "All-star"], [660, "Ace"], [900, "Pro"],
    [1200, "Champion"], [1560, "Legend"],
  ];
  const styles = [...$("gy-style").querySelectorAll("[data-tour]")];
  const courts = [...$("gy-courts").querySelectorAll("button")];
  const bossCourts = courts.filter(btn => btn.dataset.bossName);
  const dialog = $("gy-records"), award = $("gy-award");
  let temporary = false, state;
  const rivals = pickleRivals(menu);
  const daily = pickleDaily(menu, styles, refresh);
  const level = () => ranks.filter(([xp]) => state.xp >= xp).length;
  let weeklyPeak = Number($("gym").dataset.weekPeak);
  let dailyPeak = Number($("gym").dataset.dailyPeak);
  const unlocked = btn => btn.dataset.weekly ? weeklyPeak >= Number(btn.dataset.weekly) : btn.dataset.level ? level() >= Number(btn.dataset.level) :
    btn.dataset.league ? league?.hasTitle(btn.dataset.league) :
    btn.hasAttribute("data-team-rush") ? state.teamRush :
    btn.hasAttribute("data-boss-rush") ? state.bossRush === 9 :
    btn.dataset.bossName ? state.bosses.includes(btn.dataset.court) : state.beaten.length === styles.length;

  function load() {
    if (temporary) {
      state.daily = daily.restore(state.daily);
      return;
    }
    let data;
    try {
      data = JSON.parse(localStorage.getItem(key));
    } catch (error) {
      if (!(error instanceof SyntaxError)) {
        temporary = true;
        if (state) {
          state.daily = daily.restore(state.daily);
          return;
        }
      }
    }
    const count = name => Number.isSafeInteger(data?.[name]) && data[name] >= 0 ? data[name] : 0;
    state = {
      xp:count("xp"), matches:count("matches"), wins:count("wins"), best:count("best"),
      perfect:count("perfect"), drills:count("drills"), drillBest:count("drillBest"),
      beaten:styles.map(option => option.value).filter(style => Array.isArray(data?.beaten) && data.beaten.includes(style)),
      bosses:bossCourts.map(btn => btn.dataset.court).filter(id => Array.isArray(data?.bosses) && data.bosses.includes(id)),
      teamRush:data?.teamRush === true,
      bossRush:count("bossRush") <= 9 ? count("bossRush") : 0,
      liveCups:count("liveCups"),
      lastLive:typeof data?.lastLive === "string" ? data.lastLive : "",
      court:"classic", daily:daily.restore(data?.daily), rivals:rivals.restore(data?.rivals),
    };
    if (courts.some(btn => btn.dataset.court === data?.court && unlocked(btn))) state.court = data.court;
  }
  function save() {
    if (!temporary) {
      try { localStorage.setItem(key, JSON.stringify(state)); }
      catch { temporary = true; }
    }
    draw();
  }

  // Keep buttons stable so keyboard focus survives an equip or another tab's update.
  const tour = styles.map(option => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.style = option.value;
    btn.textContent = option.textContent;
    btn.onclick = () => {
      dialog.close();
      menu.open(false, option.value);
    };
    $("gy-tour").append(btn);
    return btn;
  });
  for (const btn of courts) {
    btn.onclick = () => {
      load();
      if (!unlocked(btn)) return;
      state.court = btn.dataset.court;
      save();
    };
  }

  function draw() {
    daily.draw(state.daily);
    rivals.show(state.rivals);
    const rank = level(), [floor, title] = ranks[rank - 1], next = ranks[rank]?.[0];
    $("gy-court").dataset.court = state.court;
    $("gy-rank").textContent = "Level " + rank;
    $("gy-rank-title").textContent = "Level " + rank + " · " + title;
    $("gy-rank-total").textContent = state.xp + " XP";
    $("gy-rank-goal").textContent = next ? (next - state.xp) + " XP to level " + (rank + 1) : "Top level reached";
    for (const meter of [$("gy-map-xp"), $("gy-rank-xp"), $("gy-earned-xp")]) {
      meter.max = next ? next - floor : 1;
      meter.value = next ? state.xp - floor : 1;
    }
    for (const el of dialog.querySelectorAll("[data-record]")) el.textContent = state[el.dataset.record];
    $("gy-tour-count").textContent = state.beaten.length + "/" + styles.length;
    for (const btn of tour) {
      const won = state.beaten.includes(btn.dataset.style);
      btn.classList.toggle("gy-beaten", won);
      btn.setAttribute("aria-label", "Play " + btn.textContent + (won ? ", beaten" : ""));
    }
    for (const btn of courts) {
      const selected = btn.dataset.court === state.court;
      btn.disabled = !unlocked(btn);
      btn.setAttribute("aria-pressed", String(selected));
      btn.querySelector("small").textContent = selected ? "Equipped" : !btn.disabled ? "Equip" :
        btn.dataset.weekly ? btn.dataset.weekly + " weekly pts" :
        btn.hasAttribute("data-team-rush") ? "Clear Co-op Boss Rush" :
        btn.hasAttribute("data-boss-rush") ? "Clear Boss Rush" :
        btn.dataset.league ? "Win " + btn.dataset.title :
        btn.dataset.level ? "Level " + btn.dataset.level : btn.dataset.bossName ? "Beat " + btn.dataset.bossName : "Beat all six";
    }
    $("gy-record-storage").textContent = temporary ? "Storage unavailable. Local progress resets when you reload. Weekly rewards stay on your account." :
      "Weekly rewards stay on your account. Other progress and equipped courts stay in this browser.";
  }

  function finish(result) {
    const {hits, returns, perfect, best, won, style, liveId} = result;
    load();
    const practice = hits !== undefined;
    if (liveId && state.lastLive === liveId) return;
    // The sole zero-return award is base XP for a completed doubles match with no turns.
    const completion = liveId && result.noOpportunity && returns === 0;
    const revenge = result.score && rivals.finish(state.rivals, result);
    const old = level();
    let earned, milestone = "", gold = false;
    if (practice) {
      if (!hits) return;
      earned = hits * 3;
      state.drills++;
      if (hits > state.drillBest) milestone = "Drill best " + hits + "/8";
      state.drillBest = Math.max(state.drillBest, hits);
    } else {
      if (liveId && won && result.liveCup) {
        state.liveCups++;
        state.lastLive = liveId;
      }
      if (!returns && !completion) {
        if (result.score || result.liveCup) save();
        return;
      }
      if (liveId) state.lastLive = liveId;
      earned = completion ? 15 : 15 + (won ? 15 : 0) + Math.min(returns, 20) + 2 * Math.min(perfect, 10);
      state.matches++;
      if (won) state.wins++;
      state.perfect += perfect;
      if (completion) milestone = "Team completion";
      else {
        if (best > state.best) milestone = "Best rally " + best;
        state.best = Math.max(state.best, best);
      }
      if (won && styles.some(option => option.value === style) && !state.beaten.includes(style)) {
        state.beaten.push(style);
        gold = state.beaten.length === styles.length;
        milestone = "Opponent tour " + state.beaten.length + "/" + styles.length;
      }
    }
    const bonus = completion ? 0 : daily.credit(state.daily, result);
    earned += bonus;
    state.xp += earned;
    save();
    const rank = level();
    const rewards = courts.filter(btn => btn.dataset.level ?
      Number(btn.dataset.level) > old && Number(btn.dataset.level) <= rank : gold && btn.dataset.court === "gold");
    const names = rewards.map(btn => btn.querySelector("span").textContent);
    $("gy-earned").textContent = "+" + earned + " XP";
    $("gy-earned-level").textContent = (rank > old ? "Reached level " : "Level ") + rank;
    $("gy-earned-note").textContent = names.length ? names.join(" & ") +
      (names.length > 1 ? " unlocked" : " court unlocked") : milestone || $("gy-rank-goal").textContent;
    $("gy-earned-bonus").hidden = !bonus;
    $("gy-earned-bonus").textContent = bonus ? "Includes +" + bonus + " daily XP" : "";
    award.hidden = false;
    return revenge;
  }

  // One record for the full run. Individual boss courts and the Royal
  // paddle still require their own wins in single Boss Battles.
  function bossRush(points = 0) {
    load();
    const improved = points > state.bossRush;
    if (improved) {
      state.bossRush = points;
      save();
    }
    return {best:state.bossRush, improved, temporary};
  }

  function trophyRecords() {
    load();
    return {...skills(), liveCups:state.liveCups, weeklyPeak, dailyPeak, tour:state.beaten.length, opponents:styles.length,
      teamRush:state.teamRush, bossRush:state.bossRush};
  }

  function updateWeekly(peak, daily = 0) {
    dailyPeak = Math.max(dailyPeak, daily);
    if (peak > weeklyPeak) {
      weeklyPeak = peak;
      refresh();
    }
  }

  function clearTeamRush() {
    load();
    state.teamRush = true;
    save();
    return {temporary};
  }

  function beatBoss(id) {
    load();
    const btn = bossCourts.find(item => item.dataset.court === id);
    if (!btn || unlocked(btn)) return false;
    state.bosses.push(id);
    save();
    return true;
  }

  function refresh() {
    load();
    draw();
  }
  const views = [...dialog.querySelectorAll(".gy-progress-views button")];
  function select(view) {
    for (const button of views) {
      const active = button === view;
      $(button.getAttribute("aria-controls")).hidden = !active;
      button.setAttribute("aria-pressed", String(active));
    }
    if (view === $("gy-show-rivals")) rivals.show(state.rivals, true);
    dialog.scrollTop = 0;
  }
  function open(view) {
    refresh();
    select(view);
    dialog.showModal();
  }
  for (const view of views) view.onclick = () => select(view);
  $("gy-daily-open").onclick = () => open($("gy-show-daily"));
  $("gy-rival-result").onclick = () => open($("gy-show-rivals"));
  $("gy-rank-open").onclick = award.onclick = () => open($("gy-show-records"));
  $("gy-record-close").onclick = () => dialog.close();
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === league?.key || event.key === null) refresh();
  });
  refresh();
  function skills() {
    const {wins, best, drillBest, perfect, bosses} = state;
    return {wins, best, drillBest, perfect, bosses:bosses.length};
  }
  return {finish, beatBoss, bossRush, clearTeamRush, updateWeekly, trophyRecords, skills, isRevenge:rivals.isRevenge};
}

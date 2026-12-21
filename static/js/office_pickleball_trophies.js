"use strict";

// Read each game's validated records. Only the favorite needs its own save.
function pickleTrophies(account, {career, cup, league, doubles, combo, clutch, signatureLab,
                                  bosses, weekly, dailyBoss, menu}) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-trophies"), records = $("gy-records"), cabinet = $("gy-cabinet");
  const tabs = [...$("gy-trophy-tabs").children], pin = $("gy-trophy-pin"), play = $("gy-trophy-play");
  const key = "office.gym.trophy.v1." + account;
  const metals = ["Bronze", "Silver", "Gold", "Diamond"];
  const glyphs = {
    star:"M0-14 4-5 14-4 7 3 9 13 0 8-9 13-7 3-14-4-4-5Z",
    crown:"M-15-9-7-2 0-13 7-2 15-9 11 8H-11ZM-11 10H11V13H-11Z",
    bolt:"M1-15-12 3H-2L-6 16 13-5H3L9-15Z",
    diamond:"M-16-4-9-12H9L16-4 0 14ZM-8-3H8L0 8Z",
    target:"M0-15a15 15 0 1 0 .1 0ZM0-10a10 10 0 1 0 .1 0ZM0-5a5 5 0 1 0 .1 0Z",
    pair:"M-7-11a6 6 0 1 0 .1 0ZM7-11a6 6 0 1 0 .1 0ZM-15 10Q-15-4-1 3V10ZM15 10Q15-4 1 3V10Z",
    flame:"M-2-16Q18 0 9 10L3 14Q6 8 0 2Q-6 8-3 14Q-19 8-10-6L-7 0Q0-6-2-16Z"
  };
  let groups, selected, featured, temporary = false;
  function collect() {
    const r = career.trophyRecords(), streak = combo.record(), clutchRun = clutch.record();
    const cups = cup.titles(), leagues = league.titles(), pairs = doubles.titles();
    const titles = cups.map(({name, level, count}) => ({
      id:"cup-" + level, name:name + " Cup", icon:"cup", color:name, count,
      hint:"Win three Gym Cup rounds on " + level + ".", action:"Gym Cup", go:() => cup.open(level)
    }));
    titles.push({id:"duo", name:"Doubles Cup", icon:"duo", color:"Mint", count:pairs,
      hint:"Win the Doubles Cup with your partner.", action:"Doubles Cup", go:doubles.openCup});
    for (const {name, count} of leagues) titles.push({
      id:"league-" + name, name:name + " League", icon:"shield", color:name, count,
      hint:"Finish first in the " + name + " division.", action:"League", go:league.open
    });
    titles.push({id:"live-cup", name:"Court Crown", icon:"live", color:"Gold", count:r.liveCups,
      hint:"Win the final of a four-player Live Tournament.", action:"Tournament",
      go:() => $("gy-tournament-open").click()});
    const medals = [];
    for (const [kind, thresholds, best, mode, go] of [
      ["Weekly", [...$("gy-week-prizes").querySelectorAll("button")].map(b => Number(b.dataset.points)),
        r.weeklyPeak, "Standings", weekly.open],
      ["Daily", dailyBoss.thresholds, r.dailyPeak, "Daily Boss", dailyBoss.open]
    ]) {
      thresholds.forEach((target, i) => medals.push({
        id:kind + i, name:kind + " " + metals[i], icon:"medal", glyph:kind === "Weekly" ? "crown" : "bolt",
        color:metals[i], count:best >= target, account:true, action:mode, go,
        hint:"Earn " + target + " points in " + (kind === "Weekly" ? "one week" : "one Daily Boss run") +
          ". Best " + best + "."
      }));
    }
    for (const name of ["Comet", "Frost", "Orbit"]) {
      const grade = signatureLab.best(name.toLowerCase());
      medals.push({id:name, name, icon:"medal", glyph:"star", color:metals[grade - 1] || "Bronze",
        count:grade, hint:grade ? metals[grade - 1] + " in Signature Lab." : "Complete an attack and a defense in Signature Lab.",
        action:"Signature Lab", go:signatureLab.open});
    }
    const rare = [];
    function award(id, name, glyph, color, value, target, hint, action = "Solo match", go = () => menu.open(false)) {
      rare.push({id, name, glyph, color, icon:"badge", count:value >= target,
        hint:value >= target ? hint : hint + " " + value + "/" + target + ".", action, go});
    }
    award("rally", "Rally legend", "flame", "Gold", r.best, 20, "Reach a 20-shot rally.");
    award("combo", "Hot streak", "bolt", "Mint", streak, 8, "Chain 8 Perfect returns.");
    award("perfect", "Centurion", "target", "Diamond", r.perfect, 100, "Hit 100 Perfect returns in matches.");
    award("tour", "World tour", "diamond", "Silver", r.tour, r.opponents, "Beat every tour opponent.");
    award("drill", "Clean sweep", "target", "Mint", r.drillBest, 8, "Go 8 for 8 in a drill.", "Practice", () => menu.open(true));
    award("clutch", "Ice veins", "star", "Diamond", clutchRun.stars, clutchRun.total, "Collect every Clutch star.", "Clutch", clutch.open);
    award("boss", "Crown trio", "crown", "Gold", r.bosses, 3, "Beat all three single bosses.", "Boss Battles", () => bosses.open());
    award("rush", "Eclipse", "flame", "Amethyst", r.bossRush, 9, "Clear solo Boss Rush.", "Boss Rush", () => bosses.open(true));
    award("team", "Trinity", "pair", "Amethyst", Number(r.teamRush), 1, "Clear Co-op Boss Rush.", "Team up",
      () => $("gy-team-series-open").click());
    for (const item of titles) if (item.count) item.hint = item.count + (item.count === 1 ? " title won." : " titles won.");
    $("gy-trophy-wins").textContent = r.wins;
    $("gy-trophy-titles").textContent = titles.reduce((sum, item) => sum + item.count, 0);
    $("gy-trophy-rally").textContent = r.best;
    $("gy-trophy-combo").textContent = "×" + streak;
    groups = [titles, medals, rare];
    const all = groups.flat();
    const count = all.filter(item => item.count).length + "/" + all.length;
    $("gy-trophy-count").textContent = $("gy-trophy-total").textContent = count;
    tabs.forEach((tab, i) => tab.querySelector("small").textContent = groups[i].filter(item => item.count).length + "/" + groups[i].length);
    if (!temporary) {
      try { featured = localStorage.getItem(key); } catch { temporary = true; }
    }
    if (!all.some(item => item.id === featured && item.count)) featured = null;
    feature();
  }
  function feature() {
    const item = groups.flat().find(prize => prize.id === featured);
    $("gy-trophy-feature").textContent = item ? "★ " + item.name : "Titles, medals & rare feats";
    for (const button of cabinet.children) button.toggleAttribute("data-pinned", button.dataset.prize === featured);
  }
  function select(item) {
    selected = item;
    for (const button of cabinet.children)
      button.setAttribute("aria-pressed", String(button.dataset.prize === item.id));
    $("gy-trophy-name").textContent = item.name + (item.count ? " · Earned" : " · Locked");
    $("gy-trophy-hint").textContent = item.hint;
    $("gy-trophy-note").textContent = (item.account ? "Saved on your account" : "From this browser") +
      (temporary ? " · Pin lasts until reload" : "");
    play.textContent = item.id === "team" && $("gy-team-series-open").disabled ? "Court busy" : item.action + " ›";
    play.disabled = item.id === "team" && $("gy-team-series-open").disabled;
    pin.hidden = !item.count;
    pin.textContent = featured === item.id ? "Unpin" : "★ Pin";
    pin.setAttribute("aria-pressed", String(featured === item.id));
  }
  function drawPrize(node, item) {
    // Only local art identifiers and paths go into the inline SVG.
    const glyph = item.glyph ? '<path fill-rule="evenodd" transform="translate(40 ' +
      (item.icon === "medal" ? 48 : 37) + ')" d="' + glyphs[item.glyph] + '"/>' : "";
    node.innerHTML = '<svg viewBox="0 0 80 80" aria-hidden="true"><use href="#gy-prize-' + item.icon +
      '"/>' + glyph + '</svg><span></span>';
    node.querySelector("span").textContent = item.name;
  }
  function shelf(index) {
    const items = groups[index];
    tabs.forEach((tab, i) => tab.setAttribute("aria-pressed", String(i === index)));
    cabinet.replaceChildren(...items.map(item => {
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.prize = item.id;
      button.dataset.metal = item.color;
      button.toggleAttribute("data-locked", !item.count);
      button.setAttribute("aria-label", item.name + (item.count ? ", earned" : ", locked"));
      drawPrize(button, item);
      button.onclick = () => select(item);
      return button;
    }));
    feature();
    select(items.find(item => item.id === featured) || items.find(item => item.count) || items[0]);
  }
  function close() { dialog.close(); }
  tabs.forEach((tab, i) => tab.onclick = () => shelf(i));
  $("gy-trophy-open").onclick = () => {
    collect();
    const index = groups.findIndex(group => group.some(item => item.id === featured));
    shelf(index < 0 ? 0 : index);
    dialog.showModal();
    dialog.scrollTop = 0;
  };
  pin.onclick = () => {
    if (!selected.count) return;
    featured = featured === selected.id ? null : selected.id;
    try {
      if (featured) localStorage.setItem(key, featured);
      else localStorage.removeItem(key);
    } catch { temporary = true; }
    feature();
    select(selected);
  };
  new MutationObserver(() => {
    if (dialog.open && selected.id === "team") select(selected);
  }).observe($("gy-team-series-open"), {attributes:true, attributeFilter:["disabled"]});
  play.onclick = () => {
    close();
    records.close();
    selected.go();
  };
  $("gy-trophy-close").onclick = close;
  new MutationObserver(() => { if (records.open) collect(); }).observe(records, {attributes:true, attributeFilter:["open"]});
  function pinned() {
    collect();
    return featured;
  }
  function prize(id) {
    if (!groups) collect();
    return groups.flat().find(item => item.id === id);
  }
  return {close, pinned, prize, drawPrize};
}

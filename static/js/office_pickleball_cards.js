"use strict";

function picklePlayerCards(account, career, trophies, artFor, medals) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.card.v1." + account;
  const dialog = $("gy-card"), incoming = $("gy-invite-card"), nick = $("gy-card-name");
  const share = $("gy-card-share"), stats = $("gy-card-stats");
  const themes = [...$("gy-card-themes").children], names = [...nick.options];
  const labels = {wins:"wins", best:"shot rally", perfect:"Perfect hits"};
  let temporary = false, preferences = {};

  function load() {
    if (temporary) return;
    try { preferences = JSON.parse(localStorage.getItem(key)) || {}; }
    catch (error) {
      preferences = {};
      temporary = !(error instanceof SyntaxError);
    }
  }
  function settings() {
    const pin = trophies.pinned();
    const scores = career.skills();
    for (const opt of names) {
      const {title, stat, goal} = opt.dataset;
      opt.disabled = scores[stat] < Number(goal);
      const target = stat === "best" ? goal + "-shot rally" : goal === "1" ? "1 win" : goal + " " + labels[stat];
      opt.textContent = title + (opt.disabled ? " · " + target : "");
    }
    const name = names.find(o => !o.disabled && o.value === preferences.name) || names[0];
    const theme = themes.find(b => b.dataset.theme === preferences.theme) || themes[0];
    const card = {name:name.value, theme:theme.dataset.theme};
    if (pin) card.pin = pin;
    const featured = medals.featured();
    if (featured.length) card.medals = featured;
    if (preferences.share === true && preferences.stats === true) {
      const {wins, best, perfect} = scores;
      if (Math.max(wins, best, perfect) <= 999999) card.stats = {wins, best, perfect};
    }
    return card;
  }

  function draw(container, card, pet) {
    const node = $("gy-card-template").content.firstElementChild.cloneNode(true);
    node.dataset.theme = card.theme;
    node.querySelector("strong").textContent = pet;
    node.querySelector(".gy-card-info b").textContent = names.find(n => n.value === card.name)?.dataset.title || "Rookie";
    const prize = card.pin && trophies.prize(card.pin);
    if (prize) {
      const badge = node.querySelector(".gy-card-prize");
      trophies.drawPrize(badge, prize);
      badge.hidden = false;
    }
    if (card.medals) medals.draw(node.querySelector(".gy-card-medals"), card.medals);
    if (card.stats) {
      node.querySelector(".gy-card-stats").hidden = false;
      for (const stat of node.querySelectorAll("[data-stat]")) stat.textContent = card.stats[stat.dataset.stat];
    }
    container.replaceChildren(node);
    return node.querySelector(".gy-card-art");
  }
  function portrait(art, markup) {
    if (!art.isConnected) return;
    art.innerHTML = markup;
    const svg = art.querySelector("svg");
    if (!svg) return;
    const {x, y, width, height} = svg.getBBox();
    if (width && height) svg.setAttribute("viewBox", [x-3, y-3, width+6, height+6].join(" "));
  }
  function status() {
    $("gy-card-state").textContent = preferences.share !== true ? "Private" :
      preferences.stats === true ? "Sharing with stats" : "Sharing without stats";
  }
  function refresh() {
    status();
    if (!dialog.open) return;
    const card = settings();
    nick.value = card.name;
    for (const button of themes) button.setAttribute("aria-pressed", String(button.dataset.theme === card.theme));
    share.checked = preferences.share === true;
    stats.checked = !!card.stats;
    stats.disabled = !share.checked;
    $("gy-card-pin").textContent = card.pin ? "Change pinned trophy ›" : "Pin a trophy ›";
    const art = draw($("gy-card-preview"), card, $("gym").dataset.pet);
    portrait(art, $("gy-me-art").innerHTML);
    $("gy-card-note").textContent = (share.checked ?
      "Only your invitee sees this card, even on rematches." : "Your card stays private.") +
      (temporary ? " Changes last until reload." : " Saved in this browser.");
  }
  function save(theme = preferences.theme) {
    preferences = {theme, name:nick.value, share:share.checked, stats:share.checked && stats.checked};
    try { localStorage.setItem(key, JSON.stringify(preferences)); }
    catch { temporary = true; }
    refresh();
  }
  for (const button of themes) button.onclick = () => save(button.dataset.theme);
  nick.onchange = share.onchange = stats.onchange = () => save();
  function close() { dialog.close(); }
  $("gy-trophy-play").addEventListener("click", close);
  $("gy-card-open").onclick = () => {
    load();
    dialog.showModal();
    refresh();
    dialog.scrollTop = 0;
  };
  $("gy-card-close").onclick = close;
  $("gy-card-pin").onclick = () => $("gy-trophy-open").click();
  $("gy-trophies").addEventListener("close", refresh);
  $("gy-medals").addEventListener("close", refresh);
  window.addEventListener("storage", event => {
    if (event.key && !event.key.startsWith("office.gym.")) return;
    if (!event.key || event.key === key) load();
    refresh();
  });
  load();
  status();

  function outgoing() {
    load();
    if (preferences.share === true) return settings();
  }
  function clear() {
    incoming.hidden = true;
    incoming.replaceChildren();
  }
  function receive(card, person) {
    clear();
    if (!card || !person) return;
    const art = draw(incoming, card, person.pet);
    incoming.hidden = false;
    // Late artwork can only update the node for this invitation.
    artFor(person).then(svg => portrait(art, svg));
  }
  return {outgoing, receive, clear, close};
}

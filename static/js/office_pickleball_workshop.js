"use strict";

// Only preferences are stored. Eligibility comes from existing completed games.
function pickleWorkshop(account, career, combo) {
  const $ = id => document.getElementById(id);
  const key = "office.gym.workshop.v1." + account;
  const dialog = $("gy-workshop"), sample = $("gy-sample"), panel = $("gy-court-panel");
  const tabs = [...$("gy-shop-tabs").children], equip = $("gy-equip");
  const groups = tabs.map(tab => {
    const part = tab.dataset.part, list = $(tab.getAttribute("aria-controls"));
    const items = [...list.children].map(button => ({
      button, id:button.dataset[part], name:button.querySelector("strong").textContent,
      goal:Number(button.dataset.goal), stat:button.dataset.stat, tip:button.dataset.tip
    }));
    return {tab, part, list, items};
  });
  let preferences = {}, temporary = false, group = groups[0], selected;
  const fresh = new Set();
  function read() {
    if (temporary) return;
    try {
      preferences = JSON.parse(localStorage.getItem(key)) || {};
    } catch (error) {
      if (error instanceof SyntaxError) preferences = {};
      else temporary = true;
    }
  }
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  function motion() {
    sample.disabled = reduced.matches;
    sample.setAttribute("aria-label", reduced.matches ? "Shot preview" : "Replay shot preview");
  }
  reduced.addEventListener("change", motion);
  motion();
  function replay() {
    if (reduced.matches) return;
    for (const animation of sample.getAnimations({subtree:true})) {
      animation.currentTime = 0;
      animation.play();
    }
  }
  function show(item) {
    selected = item;
    for (const g of groups) {
      const active = g === group;
      g.list.hidden = !active;
      g.tab.setAttribute("aria-pressed", String(active));
      sample.dataset[g.part] = (active ? item : g.equipped).id;
      for (const option of g.items) {
        option.button.toggleAttribute("data-locked", !option.unlocked);
        option.button.setAttribute("aria-pressed", String(active && option === item));
        option.button.querySelector("small").textContent = option === g.equipped ? "Equipped" :
          !option.unlocked ? "Locked" : fresh.has(option) ? "New!" : "Ready";
      }
    }
    const current = item === group.equipped;
    $("gy-item-title").textContent = item.name;
    $("gy-item-count").textContent = item.goal ? item.value + " / " + item.goal : "Starter";
    $("gy-item-tip").textContent = item.tip || "Ready to use from your first game.";
    const meter = $("gy-item-progress");
    meter.hidden = !item.goal;
    meter.max = item.goal || 1;
    meter.value = item.value;
    equip.disabled = current || !item.unlocked;
    equip.textContent = current ? "✓ Equipped" : item.unlocked ? "Equip " + item.name : "Locked · Preview only";
    $("gy-shop-storage").textContent = temporary ? "Storage unavailable. Changes last until reload." :
      "Cosmetic only · Saved for your account in this browser";
  }
  function refresh() {
    read();
    const stats = {...career.skills(), combo:combo.record()};
    let count = 0;
    for (const g of groups) {
      for (const item of g.items) {
        item.value = item.goal ? Math.min(item.goal, stats[item.stat]) : 0;
        const unlocked = item.value === item.goal;
        if (unlocked && item.unlocked === false) fresh.add(item);
        if (!unlocked) fresh.delete(item);
        item.unlocked = unlocked;
        if (unlocked) count++;
      }
      g.equipped = g.items.find(item => item.unlocked && item.id === preferences[g.part]) || g.items[0];
      panel.dataset[g.part] = g.equipped.id;
    }
    $("gy-shop-open").dataset.paddle = panel.dataset.paddle;
    $("gy-shop-count").textContent = fresh.size ? fresh.size + " new" : count + " / " + dialog.querySelectorAll("[data-goal]").length;
    $("gy-rank-open").classList.toggle("gy-new-gear", fresh.size > 0);
    if (dialog.open) show(selected);
  }
  for (const g of groups) {
    g.tab.onclick = () => { group = g; show(g.equipped); replay(); };
    for (const item of g.items) item.button.onclick = () => { show(item); replay(); };
  }
  equip.onclick = () => {
    refresh();
    if (equip.disabled) return;
    preferences = Object.fromEntries(groups.map(g => [g.part, (g === group ? selected : g.equipped).id]));
    if (!temporary) {
      try { localStorage.setItem(key, JSON.stringify(preferences)); }
      catch { temporary = true; }
    }
    refresh();
  };
  $("gy-shop-open").onclick = () => {
    refresh();
    group = groups.find(g => g.items.some(item => fresh.has(item))) || groups[0];
    show(group.items.find(item => fresh.has(item)) || group.equipped);
    dialog.showModal();
    dialog.scrollTop = 0;
  };
  $("gy-shop-close").onclick = () => dialog.close();
  dialog.onclose = () => { fresh.clear(); refresh(); };
  sample.onclick = replay;
  window.addEventListener("storage", e => {
    if (!e.key || e.key.startsWith("office.gym.")) refresh();
  });
  refresh();
  return {refresh};
}

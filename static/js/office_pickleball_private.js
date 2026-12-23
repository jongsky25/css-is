"use strict";

// Account data arrives on the owner's room stream. A play time is a separate opt-in.
function picklePrivatePlay(selection, playerName, clearDevice, switchSource) {
  const $ = id => document.getElementById("gy-" + id);
  const panel = $("private"), picker = $("window-time"), offer = $("window-offer");
  const toggle = $("sync-toggle"), erase = $("device-erase"), confirm = $("erase-confirm");
  const syncMessage = $("sync-message"), status = $("window-message");
  let generation, deleting, choice, timer, pending = false, updating = false;
  const format = new Intl.DateTimeFormat("en-PH", {timeZone:"UTC", hour:"numeric", minute:"2-digit"});
  const day = new Intl.DateTimeFormat("en-PH", {timeZone:"UTC", weekday:"short", day:"numeric", month:"short"});
  const time = stamp => Date.parse(stamp + "Z");
  const label = stamp => day.format(stamp) + " · " + format.format(stamp);
  const range = item => label(time(item.start)) + " – " + format.format(time(item.end));
  const title = (mode, name) => (mode === "partners" ? "2v2 with " : "1v1 vs ") + name;

  async function send(path, body) {
    const response = await fetch("/office/gym/" + path, {method:"POST", credentials:"same-origin",
      headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
    if (!response.headers.get("content-type")?.includes("application/json")) throw Error("Reconnect to the gym and try again.");
    const data = await response.json();
    if (!response.ok) throw Error(data.error || "Please try again.");
    return data;
  }
  function drawTimes({now, offer:mine}) {
    const start = time(now), slot = 30 * 60000, previous = picker.value;
    const times = [new Option("Start now", "now")];
    for (let t = start - start % slot + slot; t <= start + 86400000; t += slot) {
      times.push(new Option(label(t), new Date(t).toISOString().slice(0, 19)));
    }
    picker.replaceChildren(...times);
    if (times.some(option => option.value === previous)) picker.value = previous;
    const samePlayer = mine?.peer === choice.id && mine.mode === choice.mode;
    $("window-label").textContent = samePlayer ? "Choose another time" : title(choice.mode, choice.name);
    $("window-save").textContent = mine ? "Replace my time" : "Save play time";
    $("window-clear").hidden = offer.hidden = !mine;
    if (!mine) return;
    offer.querySelector("strong").textContent = title(mine.mode, playerName(mine.peer, mine.mode));
    const same = mine.overlap?.start === mine.start && mine.overlap.end === mine.end;
    offer.querySelector("span").textContent = range(mine);
    offer.querySelector("b").textContent = !mine.overlap ? "No shared time yet" :
      same ? "Both free for 30 minutes" : "Both free · " +
        format.format(time(mine.overlap.start)) + " – " + format.format(time(mine.overlap.end));
  }
  async function update(action) {
    if (updating) return;
    updating = true;
    const buttons = [$("window-save"), $("window-clear")];
    buttons.forEach(b => { b.disabled = true; });
    try {
      const data = await send("window", action === "set" ?
        {action, peer:choice.id, mode:choice.mode, start:picker.value} : {action});
      drawTimes(data);
      status.textContent = action === "clear" ? "Play time removed." : "";
    } catch (err) {
      status.textContent = err instanceof TypeError ? "Couldn’t check your play time. Try again." : err.message;
    } finally {
      updating = false;
      buttons.forEach(b => { b.disabled = !picker.value; });
    }
  }
  function close() {
    clearInterval(timer);
    panel.close();
  }
  $("private-open").onclick = () => {
    choice = selection();
    $("window-picker").hidden = !choice.id;
    $("window-empty").hidden = !!choice.id;
    $("window-label").textContent = title(choice.mode, choice.name);
    picker.replaceChildren();
    offer.hidden = $("window-clear").hidden = true;
    status.textContent = "Checking play time…";
    ask(null);
    panel.showModal();
    panel.scrollTop = 0;
    update("check");
    timer = setInterval(() => { if (!document.hidden && document.activeElement !== picker) update("check"); }, 30000);
  };
  $("window-save").onclick = () => update("set");
  $("window-clear").onclick = () => update("clear");
  $("private-close").onclick = close;
  panel.oncancel = e => { e.preventDefault(); close(); };

  function ask(target) {
    deleting = target;
    confirm.hidden = !target;
    toggle.hidden = erase.hidden = !!target;
    $("sync-view").hidden = !!target || !generation;
    if (!target) return;
    $("erase-text").textContent = target === "account" ?
      "Turn off sync and permanently delete your account’s singles and partner records? Browser records and play times stay separate." :
      "Delete this account’s singles and partner records from this browser? Account records and play times stay separate.";
    $("erase-no").focus();
  }
  async function configure(action) {
    if (pending) return;
    pending = true;
    syncMessage.textContent = "";
    toggle.disabled = $("erase-yes").disabled = $("erase-no").disabled = true;
    try {
      if (action === "browser") {
        clearDevice();
        syncMessage.textContent = "Browser records cleared.";
      } else {
        await send("records", {action, generation});
      }
      ask(null);
    } catch (err) {
      syncMessage.textContent = err.name === "Error" ? err.message : "Couldn’t change records. Try again.";
    } finally {
      pending = false;
      toggle.disabled = $("erase-yes").disabled = $("erase-no").disabled = false;
    }
  }
  function sync(archive, device) {
    if (generation !== archive?.generation) {
      generation = archive?.generation;
      syncMessage.textContent = "";
      ask(null);
    }
    $("private-source").textContent = generation && !device ? "Account" : "This browser";
    $("sync-state").textContent = generation ? "Sync on" : "Sync off";
    $("sync-info").textContent = generation ?
      "New results sync across devices. Your earlier browser records stay separate." :
      "Sync future results, weekly goals and companion names across devices. Start fresh with up to 100 rivals and 100 partners. Browser history stays here.";
    $("sync-view").textContent = device ? "View account records" : "View local records";
    toggle.dataset.enable = String(!generation);
    toggle.textContent = generation ? "Turn off sync & delete records" : "Turn on account sync";
  }
  toggle.onclick = () => generation ? ask("account") : configure("enable");
  erase.onclick = () => ask("browser");
  $("erase-no").onclick = () => { ask(null); toggle.focus(); };
  $("erase-yes").onclick = () => configure(deleting === "account" ? "erase" : deleting);
  $("sync-view").onclick = () => { switchSource(); close(); };
  return {sync, close, failed() { syncMessage.textContent = "Last match couldn’t sync. Your score and awards still count."; }};
}

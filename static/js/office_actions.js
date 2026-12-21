// Office furniture opens the same authenticated workflows used by the standalone pages.
(() => {
  const panel = document.querySelector(".of-action-panel");
  if (!panel) return;
  const sections = [...panel.querySelectorAll("[data-panel]")];
  const section = name => sections.find(el => el.dataset.panel === name);
  const form = name => section(name).querySelector("form");
  const room = form("booking"), gym = form("wellness"), schedule = form("calendar");
  const status = panel.querySelector('[role="status"]');
  const week = panel.querySelector("#of-week");
  const agenda = panel.querySelector("#of-agenda");
  const titles = {booking:"Conference room", wellness:"Wellness gym", calendar:"Office calendar"};
  let active, reading, hours = [], wellness, items = [], saving = false;
  let selected = panel.dataset.today;
  const date = day => new Date(day + "T12:00:00Z");
  const shift = (day, n) => new Date(date(day).getTime() + n * 86400000).toISOString().slice(0, 10);
  const label = (day, opts) => date(day).toLocaleDateString(undefined, {...opts, timeZone:"UTC"});
  const options = (el, choices) => el.replaceChildren(...choices.map(([value, text]) => new Option(text, value)));

  async function json(url, init = {}) {
    const response = await fetch(url, {...init, headers:{Accept:"application/json"}});
    if (!response.headers.get("content-type")?.includes("application/json")) {
      throw new Error("Could not reach Office. Check your connection and sign-in.");
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "The request could not be completed.");
    return data;
  }

  function endTimes() {
    const start = hours.findIndex(h => String(h.id) === room.from_slot.value);
    const choices = [];
    for (let i = start; i >= 0 && i < hours.length && hours[i].state === "free"; i++) {
      choices.push([hours[i].id, hours[i].until]);
    }
    options(room.to_slot, choices);
  }

  function gymTimes() {
    const times = wellness?.slots[gym.break_date.value]?.[gym.hours.value] || [];
    options(gym.start_time, times.filter(t => t.ok).map(t => [t.time, t.time]));
    status.textContent = gym.start_time.length ? "" : (times[0]?.reason || "No start times available.");
  }

  function renderWeek() {
    const first = shift(selected, -((date(selected).getUTCDay() + 6) % 7));
    panel.querySelector("#of-month").textContent = label(selected, {month:"long", year:"numeric"});
    week.replaceChildren();
    agenda.replaceChildren();
    for (let i = 0; i < 7; i++) {
      const day = shift(first, i);
      const dayItems = items.filter(item => item.start <= day && (item.end || item.start) >= day);
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label(day, {weekday:"short"}) + "\n" + date(day).getUTCDate();
      button.setAttribute("aria-label", label(day, {dateStyle:"full"}) + ", " + dayItems.length + " activities");
      button.setAttribute("aria-pressed", String(day === selected));
      button.classList.toggle("has-events", !!dayItems.length);
      button.onclick = () => { selected = day; renderWeek(); };
      week.append(button);
      if (day !== selected) continue;
      schedule.start_date.value = day;
      for (const item of dayItems) {
        const li = document.createElement("li");
        li.textContent = (item.start_time || "All day") + " · " + item.title;
        agenda.append(li);
      }
      if (!dayItems.length) {
        const li = document.createElement("li");
        li.textContent = "No scheduled activities.";
        agenda.append(li);
      }
    }
  }

  async function load() {
    reading?.abort();
    reading = new AbortController();
    const signal = reading.signal;
    status.textContent = "Loading…";
    const body = section(active);
    const submit = body.querySelector(".btn");
    submit.disabled = true;
    let loaded = false;
    try {
      if (active === "booking") {
        options(room.from_slot, []);
        options(room.to_slot, []);
        const data = await json("/rooms/api/day?date=" + room.day.value, {signal});
        hours = data.hours.map(h => ({...h, until:data.slots.find(s => s.id === h.id)?.until}));
        options(room.from_slot, hours.filter(h => h.state === "free").map(h => [h.id, h.start]));
        endTimes();
        status.textContent = data.closed || (room.from_slot.length ? "" : "No free slots on this date.");
      } else if (active === "wellness") {
        wellness = await json("/wellness/apply", {signal});
        options(gym.activity, wellness.activities);
        options(gym.break_date, Object.keys(wellness.slots).map(day => [day, label(day, {dateStyle:"medium"})]));
        gym.activity_other.closest("label").hidden = true;
        gym.activity_other.required = false;
        gymTimes();
      } else {
        const first = shift(selected, -((date(selected).getUTCDay() + 6) % 7));
        const data = await json("/api/calendar?start=" + first + "&end=" + shift(first, 6), {signal});
        items = data.items;
        renderWeek();
        status.textContent = "";
      }
      loaded = true;
    } catch (error) {
      if (!signal.aborted) status.textContent = error.message;
    } finally {
      if (!signal.aborted) submit.disabled = !loaded;
    }
  }

  function open(name) {
    active = name;
    panel.querySelector("header button").textContent = "Close";
    panel.dataset.active = name;
    sections.forEach(el => { el.hidden = el.dataset.panel !== name; });
    panel.querySelector("h2").textContent = titles[name];
    panel.showModal();
    load();
  }
  document.querySelectorAll("[data-office-panel]").forEach(button => {
    button.onclick = event => {
      event.preventDefault();
      open(button.dataset.officePanel);
    };
  });
  document.addEventListener("office-wellness", () => open("wellness"));
  panel.addEventListener("close", () => reading?.abort());
  panel.addEventListener("cancel", event => { if (saving) event.preventDefault(); });
  // Tap outside closes, like the Office floor's other cards (UX telemetry, December 2026:
  // 34 taps beside this panel did nothing). Not while a request is saving.
  panel.addEventListener("click", event => {
    const r = panel.getBoundingClientRect();
    const outside = event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom;
    if (event.target === panel && outside && !saving) panel.close();
  });
  room.day.onchange = load;
  room.from_slot.onchange = endTimes;
  gym.hours.onchange = gym.break_date.onchange = gymTimes;
  gym.activity.onchange = () => {
    const other = gym.activity.value === "other";
    gym.activity_other.closest("label").hidden = !other;
    gym.activity_other.required = other;
  };
  panel.querySelectorAll("[data-week]").forEach(button => {
    button.onclick = () => { selected = shift(selected, Number(button.dataset.week) * 7); load(); };
  });
  panel.addEventListener("submit", async event => {
    const target = event.target;
    if (target.method === "dialog") return;
    event.preventDefault();
    if (saving) return;
    saving = true;
    panel.inert = true;
    status.textContent = "Saving…";
    try {
      const data = await json(target.action, {method:"POST", body:new URLSearchParams(new FormData(target))});
      if (active === "calendar") {
        target.reset();
        panel.querySelector("details").open = false;
        await load();
      } else {
        target.hidden = true;
        panel.querySelector("header button").textContent = "Done";
        panel.addEventListener("close", () => { target.hidden = false; target.reset(); }, {once:true});
      }
      status.textContent = data.message;
    } catch (error) {
      if (active === "booking") await load();
      status.textContent = error.message;
    } finally {
      saving = false;
      panel.inert = false;
      panel.querySelector("header button").focus();
    }
  });
})();

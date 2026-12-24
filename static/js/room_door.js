/* Refresh at the office minute boundary. The server owns both time and availability. */
(() => {
  let door = document.getElementById("door");
  const offline = document.getElementById("offline");
  let timer, pending = false, stopped = false;

  function schedule() {
    timer = setTimeout(refresh, (60 - Number(door.dataset.second)) * 1000);
  }

  async function refresh() {
    if (pending || stopped) return;
    clearTimeout(timer);
    pending = true;
    const abort = new AbortController();
    const deadline = setTimeout(() => abort.abort(), 10000);
    try {
      const response = await fetch(location.pathname, {cache:"no-store", signal:abort.signal});
      if ([401, 403, 404].includes(response.status) || response.redirected) {
        stopped = true;
        door.remove();
        offline.hidden = false;
        offline.querySelector("p").textContent = "Open the current display address or sign in again.";
        return;
      }
      if (!response.ok) throw new Error("Unavailable");
      const html = await response.text();
      const updated = new DOMParser().parseFromString(html, "text/html").getElementById("door");
      if (!updated) throw new Error("Missing schedule");
      const focused = door.contains(document.activeElement);
      offline.hidden = true;
      door.replaceWith(updated);
      door = updated;
      if (focused) door.querySelector("a").focus({preventScroll:true});
      schedule();
    } catch {
      door.hidden = true;
      offline.hidden = false;
      timer = setTimeout(refresh, 15000);
    } finally {
      clearTimeout(deadline);
      pending = false;
    }
  }

  schedule();
  window.addEventListener("online", refresh);
  window.addEventListener("pageshow", event => { if (event.persisted) refresh(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
})();

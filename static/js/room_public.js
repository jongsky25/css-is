/* The server also validates the range for guests without JavaScript and when availability changes. */
(() => {
  const start = document.getElementById("rp-from");
  if (!start) return;
  const end = document.getElementById("rp-to");
  const starts = Array.from(start.options);
  const ends = Array.from(end.options);
  const summary = document.querySelector(".gr-selection");
  const review = document.querySelector(".gr-review");
  const quick = document.querySelector(".gr-quick");

  function allowed(first, last) {
    return first > 0 && last >= first && starts.slice(first, last + 1).every(option => !option.disabled);
  }

  function update() {
    const first = start.selectedIndex;
    ends.forEach((option, i) => {
      if (i) option.disabled = first ? !allowed(first, i) : starts[i].disabled;
    });
    if (end.selectedIndex > 0 && ends[end.selectedIndex].disabled) end.value = "";
    const last = end.selectedIndex;
    if (!allowed(first, last)) {
      summary.textContent = first ? "Choose an end time for one continuous block." : "";
      review.textContent = "Check hours";
      return;
    }
    const count = last - first + 1;
    const range = starts[first].text + " – " + ends[last].text;
    const pending = starts.slice(first, last + 1).some(option => option.dataset.state === "requested");
    summary.textContent = range + " · " + count + (count === 1 ? " hour" : " hours") +
      (pending ? ". Another request overlaps." : "");
    review.textContent = range + " · Edit hours";
  }

  quick.querySelectorAll("button").forEach(button => {
    const first = starts.findIndex(option => option.dataset.time === button.dataset.from);
    const last = ends.findIndex(option => option.dataset.time === button.dataset.to);
    if (!allowed(first, last)) {
      button.hidden = true;
      return;
    }
    quick.hidden = false;
    button.addEventListener("click", () => {
      start.selectedIndex = first;
      end.selectedIndex = last;
      update();
    });
  });
  start.addEventListener("change", update);
  end.addEventListener("change", update);
  window.addEventListener("pageshow", update);
  update();
})();

(() => {
  const tools = document.querySelector("#rooms .rq-tools");
  if (!tools) return;

  const buttons = [...tools.querySelectorAll("[data-filter]")];
  const input = document.getElementById("rq-search");
  const results = document.getElementById("rq-results");
  const rows = [...document.querySelectorAll("#rooms .rq-item")].map(row => ({
    row, text: [...row.querySelectorAll("h3,.rq-person,code,time")]
      .map(el => el.textContent).join(" ").toLowerCase()
  }));

  function filter(group) {
    const query = input.value.trim().toLowerCase();
    let count = 0;
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.filter === group));
    for (const {row, text} of rows) {
      row.hidden = (group !== "all" && group !== row.dataset.group) || !text.includes(query);
      if (!row.hidden) count++;
    }
    results.textContent = !count ? "No matches. Try another filter or search." :
      count < rows.length ? `Showing ${count} of ${rows.length} requests` : "";
  }

  for (const button of buttons) button.addEventListener("click", () => filter(button.dataset.filter));
  input.addEventListener("input", () => filter(tools.querySelector('[aria-pressed="true"]').dataset.filter));

  // A competing meeting may be hidden by the current search.
  function revealTarget() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.matches("#rooms .rq-item")) return;
    if (target.hidden) {
      input.value = "";
      filter("all");
    }
    target.focus({preventScroll:true});
    target.scrollIntoView({block:"start"});
  }
  tools.addEventListener("keydown", event => {
    if (event.key === "Escape" && event.target === input) {
      input.value = "";
      filter("all");
    }
  });
  tools.hidden = false;
  window.addEventListener("hashchange", revealTarget);
  revealTarget();
})();

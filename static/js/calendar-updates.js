// Opening this page marks every entry seen. Filter the rendered list without a second request.
(function () {
  const group = document.querySelector(".cu-filters");
  const rows = document.querySelectorAll(".cu-list li");
  const buttons = group.querySelectorAll("button");
  group.hidden = false;
  buttons.forEach(button => button.addEventListener("click", () => {
    const kind = button.dataset.filter;
    buttons.forEach(option => option.setAttribute("aria-pressed", String(button === option)));
    let shown = 0;
    rows.forEach(row => {
      row.hidden = kind !== "all" && row.dataset.kind !== kind;
      if (!row.hidden) shown++;
    });
    document.getElementById("cu-count").textContent = `Showing ${shown} of ${rows.length} updates.`;
  }));
})();

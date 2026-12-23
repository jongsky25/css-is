(() => {
  const print = document.getElementById("qp-print");
  const copy = document.getElementById("qp-copy");
  const link = document.querySelector(".qp-url a");
  const status = document.querySelector(".qp-status");
  print.hidden = copy.hidden = false;
  print.addEventListener("click", () => window.print());
  document.getElementById("qp-manual").hidden = true;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(link.href);
      status.textContent = "Guest link copied.";
    } catch {
      status.textContent = "Copy the selected address below.";
      link.focus();
      window.getSelection().selectAllChildren(link);
    }
  });
})();

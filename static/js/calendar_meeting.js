/* The preview imports the article after page load. Only copy from the clicked event. */
(function () {
  "use strict";
  if (!navigator.clipboard || !navigator.clipboard.writeText) return;
  document.documentElement.classList.add("cal-copy-ready");
  document.addEventListener("click", async function (event) {
    var button = event.target.closest(".cal-meeting .cal-copy-link");
    if (!button) return;
    var row = button.closest(".cal-meeting");
    var status = row.querySelector('[role="status"]');
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(row.querySelector("a").href);
      status.textContent = "Meeting link copied.";
    } catch (_) {
      status.textContent = "Couldn’t copy automatically. Select the meeting link to copy it.";
    }
  });
})();

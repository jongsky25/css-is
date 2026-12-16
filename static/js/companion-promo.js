/* Year-end companion promotion notice (templates/dash_layout.html). Closing it, or following its link,
   records it on the account so it is not shown again. */
(function () {
  var box = document.getElementById("companion-promo");
  if (!box) return;
  function seen() {
    box.hidden = true;
    try { fetch("/companion-promo/seen", {method: "POST", credentials: "same-origin", keepalive: true}); } catch (_) {}
  }
  box.querySelectorAll("[data-promo-close]").forEach(function (el) { el.addEventListener("click", seen); });
}());

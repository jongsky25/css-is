/* Printable guides (templates/help_print.html): the Print button opens the browser's print dialog. */
(function () {
  var b = document.querySelector("[data-print]");
  if (b) b.addEventListener("click", function () { window.print(); });
})();

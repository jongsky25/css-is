/* The server accepts a form with no meals. Only selected lines need times and a headcount. */
(function () {
  var form = document.querySelector('.mf-editor');
  if (!form) return;
  var rows = form.querySelectorAll('.mf-row');
  var pax = form.elements.pax;
  var count = form.querySelector('.mf-count');
  var saved = document.querySelector('.mf-page .flash.ok');

  function update() {
    var total = 0;
    rows.forEach(function (row) {
      var wanted = row.querySelector('input[value="1"][type=radio]').checked;
      var time = row.querySelector('input[type=time]');
      time.disabled = !wanted;
      time.required = wanted;
      time.parentElement.hidden = !wanted;
      if (wanted) total++;
    });
    pax.required = total > 0;
    var people = pax.valueAsNumber;
    var summary = total + (total === 1 ? ' meal' : ' meals');
    if (total) summary += people > 0 ? ' · ' + people + (people === 1 ? ' person' : ' people') : ' · Enter headcount';
    else summary = 'No meals selected';
    if (form.dataset.retry === '1') summary += ' · Unsaved';
    if (summary !== count.textContent) count.textContent = summary;
  }
  form.addEventListener('input', function () {
    if (saved) saved.hidden = true;
    update();
  });
  window.addEventListener('pageshow', update);
  update();
})();

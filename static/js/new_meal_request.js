/* Keep the ordinary POST form usable without the selection summary. */
(function () {
  var form = document.querySelector('.nm-form');
  if (!form) return;
  var rows = form.querySelectorAll('.nm-row');
  var first = form.querySelector('input[type=checkbox]');
  var people = form.elements.pax;
  var summary = form.querySelector('.nm-count');

  function sync() {
    var selected = 0;
    rows.forEach(function (row) {
      var checked = row.querySelector('input[type=checkbox]').checked;
      var time = row.querySelector('input[type=time]');
      time.disabled = !checked;
      time.hidden = !checked;
      time.required = checked;
      if (checked) selected++;
    });
    first.setCustomValidity(selected ? '' : 'Select at least one meal.');
    var count = people.valueAsNumber;
    var message = selected ? selected + (selected === 1 ? ' meal' : ' meals') : '';
    if (selected && people.validity.valid) {
      message += ' · ' + count + (count === 1 ? ' person' : ' people');
    }
    if (summary.textContent !== message) summary.textContent = message;
  }

  var error = document.getElementById('nm-error');
  var invalid = form.querySelector('[aria-invalid=true]');
  form.addEventListener('input', function (event) {
    sync();
    if (!invalid || !error) return;
    var corrected = event.target === invalid && invalid.validity.valid;
    if (invalid === first) corrected = first.validity.valid;
    if (invalid.disabled || corrected) {
      invalid.removeAttribute('aria-invalid');
      invalid.setAttribute('aria-describedby', invalid.getAttribute('aria-describedby').replace('nm-error', '').trim());
      error.hidden = true;
      invalid = null;
    }
  });
  window.addEventListener('pageshow', sync);
  sync();
})();

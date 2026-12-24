// The server checks the final selection and permissions again on submission.
(function () {
  const form = document.querySelector('.cal-import');
  const rows = Array.from(form.querySelectorAll('.cal-review tr[id]'), tr => ({
    add: tr.querySelector('[name^="inc_"]'),
    owner: tr.querySelector('[name^="owner_"]'),
    start: tr.querySelector('[name^="start_"]'),
    clean: !!tr.closest('.cal-clean')
  }));
  const warning = document.getElementById('wi-warning');
  const count = document.getElementById('cal-sum');

  function updateLabels(select) {
    const tone = select.name.slice(4);
    const unit = select.selectedOptions[0].text.trim();
    const label = select.dataset.colour + (select.value ? ' (' + unit + ')' : '');
    select.closest('label').querySelector('.cal-unit span').textContent = label;
    form.querySelectorAll('option[value="' + tone + '"]').forEach(option => { option.text = label; });
    form.querySelectorAll('[data-use="' + tone + '"]').forEach(button => {
      button.closest('.cal-suggest').querySelector('b').textContent = label;
    });
  }

  // A unit can already belong to a colour outside this file. Show both
  // controls so the administrator can decide which assignment to keep.
  function checkAssignments() {
    const seen = new Map();
    const conflicts = [];
    const message = document.getElementById('wi-conflict');
    const maps = form.querySelectorAll('[data-colour]');
    maps.forEach(select => select.removeAttribute('aria-invalid'));
    maps.forEach(select => {
      if (!select.value) return;
      const other = seen.get(select.value);
      if (other) {
        conflicts.push(select.selectedOptions[0].text.trim() + ' has two colours. Choose either ' +
          other.dataset.colour + ' or ' + select.dataset.colour + '.');
        for (const field of [other, select]) {
          field.setAttribute('aria-invalid', 'true');
          const details = field.closest('details');
          if (details) details.open = true;
        }
      }
      seen.set(select.value, select);
    });
    message.hidden = !conflicts.length;
    message.textContent = conflicts.join(' ');
  }

  function refresh() {
    const selected = rows.filter(row => row.add.checked);
    const holidays = form.querySelectorAll('[name^="hol_"]:checked').length;
    const bureau = selected.filter(row => !form.elements['map_' + row.owner.value]?.value).length;
    const exceptions = form.elements.audience.value === 'unit' && bureau > 0;
    warning.hidden = !exceptions;
    warning.textContent = exceptions ? bureau + (bureau === 1 ? ' selected item has' : ' selected items have') +
      ' no assigned unit. Everyone in the bureau can see ' + (bureau === 1 ? 'it.' : 'them.') : '';
    count.textContent = selected.length + ' of ' + rows.length + ' selected' +
      (holidays ? ' + ' + holidays + (holidays === 1 ? ' holiday' : ' holidays') : '') +
      (exceptions ? ' · ' + bureau + ' bureau-wide' : '');
  }

  function use(button) {
    form.elements['owner_' + button.dataset.row].value = button.dataset.use;
    button.closest('.cal-suggest').hidden = true;
  }

  const actions = {
    all: () => rows.forEach(row => { row.add.checked = true; }),
    none: () => rows.forEach(row => { row.add.checked = false; }),
    clean: () => rows.forEach(row => { row.add.checked = row.clean; }),
    suggestions: () => form.querySelectorAll('.cal-suggest:not([hidden]) [data-use]').forEach(use),
    owner() {
      const owner = form.querySelector('[data-bulk-owner]').value;
      rows.forEach(row => { if (!row.owner.value) row.owner.value = owner; });
    },
    before() {
      const date = form.querySelector('[data-skip-before]').value;
      rows.forEach(row => { if (row.start.value && row.start.value < date) row.add.checked = false; });
    }
  };
  form.querySelectorAll('.wi-tools, [data-use]').forEach(control => { control.hidden = false; });
  form.addEventListener('click', event => {
    const button = event.target.closest('[data-bulk], [data-use]');
    if (!button) return;
    if (button.dataset.use) use(button);
    else actions[button.dataset.bulk]();
    refresh();
  });
  form.addEventListener('change', event => {
    if (event.target.matches('[data-colour]')) {
      updateLabels(event.target);
      checkAssignments();
    }
    refresh();
  });
  checkAssignments();
  window.addEventListener('pageshow', refresh);
  refresh();
})();

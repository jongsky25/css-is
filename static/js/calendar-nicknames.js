(function () {
  const form = document.querySelector('.nn-layout');
  const total = form.querySelector('.nn-total');
  if (!total) return;

  const ready = Array.from(form.querySelectorAll('#nn-ready [name=apply]'));
  const toggle = form.querySelector('.nn-toggle');
  const save = form.querySelector('[type=submit]');

  function update() {
    const added = ready.filter(box => box.checked).length;
    const replaced = form.querySelectorAll('#nn-replace [name=apply]:checked').length;
    if (toggle) {
      toggle.hidden = false;
      toggle.textContent = added === ready.length ? 'Clear new' : 'Select new';
    }
    total.hidden = false;
    total.querySelector('strong').textContent = (added + replaced) + ' selected';
    total.querySelector('span').textContent = replaced ?
      added + ' new · ' + replaced + (replaced === 1 ? ' replacement' : ' replacements') :
      (added ? 'New only' : 'Select a name');
    total.classList.toggle('nn-warn', replaced > 0);
    save.disabled = added + replaced === 0;
  }

  // Bulk changes apply only to accounts without a nickname.
  if (toggle) toggle.addEventListener('click', () => {
    const select = ready.some(box => !box.checked);
    ready.forEach(box => { box.checked = select; });
    update();
  });
  form.addEventListener('change', update);
  window.addEventListener('pageshow', update);
  update();
})();

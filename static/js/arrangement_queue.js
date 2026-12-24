(() => {
  const queue = document.querySelector('#awa');
  const tools = queue?.querySelector('.aq-tools');
  if (!tools) return;

  const items = [...queue.querySelectorAll('.aq-item')];
  const filters = tools.querySelectorAll('[data-filter]');
  const search = tools.querySelector('input');
  const period = tools.querySelector('select');
  const clear = tools.querySelector('.aq-clear');
  const results = queue.querySelector('.aq-results');
  let filter = 'all';

  function update() {
    const term = search.value.trim().toLowerCase();
    let count = 0;
    for (const item of items) {
      const person = item.querySelector('.aq-person').textContent.toLowerCase();
      item.hidden = (filter !== 'all' && !(filter in item.dataset)) ||
        (period.value && item.dataset.period !== period.value) || !person.includes(term);
      if (!item.hidden) count++;
    }
    for (const button of filters) {
      button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
    }
    clear.hidden = filter === 'all' && !term && !period.value;
    results.textContent = clear.hidden ? '' : count
      ? `Showing ${count} of ${items.length} requests`
      : 'No matching arrangements. Try another period or clear the filters.';
  }

  function reset() {
    filter = 'all';
    period.value = '';
    search.value = '';
    update();
  }

  for (const button of filters) {
    button.addEventListener('click', () => {
      filter = button.dataset.filter;
      update();
    });
  }
  period.addEventListener('change', update);
  search.addEventListener('input', update);
  clear.addEventListener('click', () => {
    reset();
    search.focus();
  });
  window.addEventListener('hashchange', () => {
    const item = document.getElementById(location.hash.slice(1));
    if (items.includes(item) && item.hidden) {
      reset();
      item.scrollIntoView();
    }
  });
  tools.hidden = false;
})();

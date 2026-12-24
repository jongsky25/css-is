(() => {
  const queue = document.querySelector('#wellness');
  const tools = queue?.querySelector('.wq-tools');
  if (!tools) return;

  const items = [...queue.querySelectorAll('.wq-item')];
  const filters = tools.querySelectorAll('[data-filter]');
  const search = tools.querySelector('input');
  const clear = tools.querySelector('.wq-clear');
  const results = queue.querySelector('.wq-results');
  let filter = 'all';

  function update() {
    const term = search.value.trim().toLowerCase();
    let count = 0;
    for (const item of items) {
      const person = item.querySelector('.wq-person').textContent.toLowerCase();
      item.hidden = (filter !== 'all' && !(filter in item.dataset)) || !person.includes(term);
      if (!item.hidden) count++;
    }
    for (const button of filters) {
      button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
    }
    clear.hidden = filter === 'all' && !term;
    results.textContent = clear.hidden ? '' : count
      ? `Showing ${count} of ${items.length} requests`
      : 'No matching breaks. Try another name or clear the filters.';
  }

  function reset() {
    filter = 'all';
    search.value = '';
    update();
  }

  for (const button of filters) {
    button.addEventListener('click', () => {
      filter = button.dataset.filter;
      update();
    });
  }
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

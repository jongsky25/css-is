(() => {
  const roster = document.querySelector('#ws-roster');
  const tools = roster?.querySelector('.ws-tools');
  if (!tools) return;

  const search = tools.querySelector('input');
  const status = tools.querySelector('select');
  const clear = tools.querySelector('button');
  const results = roster.querySelector('.ws-results');
  const rows = [...roster.querySelectorAll('[data-status]')].map(row => ({
    row,
    text: [...row.querySelectorAll('.ws-name, .ws-unit')]
      .map(cell => cell.innerText).join(' ').toLowerCase()
  }));

  function update() {
    const term = search.value.trim().toLowerCase();
    let count = 0;
    for (const {row, text} of rows) {
      row.hidden = (status.value !== '' && status.value !== row.dataset.status) || !text.includes(term);
      if (!row.hidden) count++;
    }
    clear.hidden = !status.value && !term;
    results.textContent = clear.hidden ? '' : count
      ? `Showing ${count} of ${rows.length} people`
      : 'No matches. Try a different name or clear the filters.';
  }

  search.addEventListener('input', update);
  status.addEventListener('change', update);
  clear.addEventListener('click', () => {
    status.value = '';
    search.value = '';
    update();
    search.focus();
  });
  tools.hidden = false;
  update();
})();

(() => {
  const root = document.querySelector('.wd');
  const search = root?.querySelector('#wd-search');
  if (!search) return;

  const filters = root.querySelectorAll('[data-filter]');
  const feedback = root.querySelector('.wd-feedback [role=status]');
  const reset = root.querySelector('.wd-feedback button');
  const normalize = text => text.trim().toLowerCase().replace(/\s+/g, ' ');
  const groups = [...root.querySelectorAll('[data-group]')].map(group => ({
    group,
    count: group.querySelector('h2 b'),
    people: [...group.querySelectorAll('li')].map(row => ({
      row, text: normalize(row.querySelector('.wd-who').innerText)
    }))
  }));
  let active = 'all';

  function update() {
    const term = normalize(search.value);
    let total = 0;
    for (const filter of filters) {
      filter.setAttribute('aria-pressed', String(filter.dataset.filter === active));
    }
    for (const {group, people, count} of groups) {
      let matches = 0;
      for (const {row, text} of people) {
        const included = active === 'missing' ? row.hasAttribute('data-missing')
          : active === 'all' || active === group.dataset.group;
        row.hidden = !included || !text.includes(term);
        if (!row.hidden) matches++;
      }
      count.textContent = matches;
      group.hidden = matches === 0;
      total += matches;
    }
    reset.hidden = !term && active === 'all';
    feedback.textContent = reset.hidden ? '' : total
      ? `Showing ${total} ${total === 1 ? 'person' : 'people'}`
      : 'No matches. Try another search or clear the filters.';
  }

  for (const filter of filters) {
    filter.disabled = false;
    filter.addEventListener('click', () => {
      active = filter.dataset.filter === active ? 'all' : filter.dataset.filter;
      update();
    });
  }
  search.addEventListener('input', update);
  reset.addEventListener('click', () => {
    search.value = '';
    active = 'all';
    update();
    search.focus();
  });
  search.parentElement.hidden = false;
  update();
})();

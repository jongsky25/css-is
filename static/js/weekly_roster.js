(() => {
  const board = document.querySelector('.wr-board');
  if (!board) return;
  const search = document.querySelector('#wr-search');
  const clear = document.querySelector('#wr-clear');
  const all = document.querySelector('#wr-all');
  const result = document.querySelector('.wr-feedback');
  const dayLink = document.querySelector('#wr-day-link');
  const periodLink = document.querySelector('#wr-period');
  const desktop = window.matchMedia('(min-width:68rem)');
  const normalize = value => value.trim().toLowerCase().replace(/\s+/g, ' ');
  const days = [...document.querySelectorAll('[data-weekday]')].map(link => {
    const section = document.getElementById(link.hash.slice(1));
    const groups = [...section.querySelectorAll('.wr-group')].map(group => ({
      group,
      count: group.querySelector('h3 b'),
      people: [...group.querySelectorAll('li')].map(row => ({
        row,
        full: normalize(row.querySelector('.wr-name').textContent),
        short: normalize(row.dataset.short)
      }))
    }));
    return {link, section, groups, date: link.dataset.weekday};
  });

  // Start on the requested date on phones. Searching always spans the week.
  const linked = days.find(day => day.link.hash === location.hash);
  let selected = linked?.date || board.dataset.selected;
  let mode = linked ? 'day' : 'auto';
  function render() {
    const term = normalize(search.value);
    const focus = !term && (mode === 'day' || (mode === 'auto' && !desktop.matches));
    let matchingDays = 0;
    for (const {link, section, groups, date} of days) {
      if (focus && date === selected) link.setAttribute('aria-current', 'date');
      else link.removeAttribute('aria-current');
      let matches = 0;
      for (const {group, count, people} of groups) {
        let visible = 0;
        for (const {row, full, short} of people) {
          row.hidden = !full.includes(term) && !short.includes(term);
          if (!row.hidden) visible++;
        }
        group.hidden = visible === 0;
        count.textContent = visible;
        matches += visible;
      }
      section.hidden = focus ? date !== selected : !!term && !matches;
      if (matches) matchingDays++;
    }
    board.classList.toggle('wr-focused', focus);
    dayLink.href = '/work-arrangement/day?day=' + selected;
    if (periodLink) {
      const period = days.find(day => day.date === selected).link.dataset.period;
      periodLink.href = '/work-arrangement/schedule?period=' + period;
    }
    for (const link of document.querySelectorAll('.wr-scope a, .wr header a[aria-current]')) {
      const url = new URL(link.href);
      url.searchParams.set('week', selected);
      link.href = url.href;
    }
    all.hidden = !focus;
    clear.hidden = !term;
    result.textContent = !term ? '' : matchingDays
      ? `Matches on ${matchingDays} ${matchingDays === 1 ? 'day' : 'days'}. On-site totals stay the same.`
      : 'No matching names this week. Try another name or clear the search.';
  }

  for (const {link, date} of days) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      selected = date;
      mode = 'day';
      search.value = '';
      render();
      document.querySelector('#wr-announcement').textContent = link.getAttribute('aria-label');
    });
  }
  all.addEventListener('click', () => {
    mode = 'all';
    render();
    days.find(day => day.date === selected).link.focus();
  });
  search.addEventListener('input', render);
  clear.addEventListener('click', () => {
    search.value = '';
    render();
    search.focus();
  });
  desktop.addEventListener('change', render);
  search.parentElement.hidden = false;
  render();
})();

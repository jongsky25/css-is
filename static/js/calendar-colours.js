// The directory, colour choices and Word guide also work without JavaScript.
(function () {
  const board = document.querySelector('.col-board');
  const search = board.querySelector('.col-search');
  if (search) {
    const query = search.querySelector('input');
    const clear = search.querySelector('button');
    const results = board.querySelector('.col-results');
    const rows = Array.from(board.querySelectorAll('.col-directory .col-row'), row => ({
      row,
      text: row.querySelector('.col-identity').textContent.replace(/\s+/g, ' ').toLowerCase()
    }));

    function filter() {
      const text = query.value.trim().toLowerCase();
      let count = 0;
      for (const item of rows) {
        item.row.hidden = !item.text.includes(text);
        if (!item.row.hidden) count++;
      }
      clear.hidden = !query.value;
      results.hidden = !text;
      results.textContent = count ? count + (count === 1 ? ' match' : ' matches') :
        'No matches. Try another unit or colour.';
    }

    search.hidden = false;
    query.addEventListener('input', filter);
    clear.addEventListener('click', () => {
      query.value = '';
      filter();
      query.focus();
    });
    window.addEventListener('pageshow', filter);
    filter();
  }

  // Keep the impact visible even if an administrator folds the default list.
  board.querySelectorAll('.col-editor').forEach(form => {
    const preview = form.querySelector('.col-preview');
    function describe() {
      const selection = form.querySelector('input:checked');
      preview.hidden = !selection;
      if (!selection) return;
      const { name, owner } = selection.dataset;
      preview.textContent = owner ? owner + ' will lose ' + name + ' when you save.' :
        'Selected ' + name + '.';
      preview.classList.toggle('col-warning', !!owner);
    }
    form.addEventListener('change', describe);
    window.addEventListener('pageshow', describe);
    describe();
  });
})();

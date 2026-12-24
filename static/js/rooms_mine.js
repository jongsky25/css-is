/* Search only the signed-in person's rendered reservations. Links still work without JS. */
(function () {
  var root = document.querySelector('.rv-page');
  if (!root) return;
  var search = root.querySelector('.rv-search');
  var field = search && search.querySelector('input');
  var sections = root.querySelectorAll('.rv-section');

  function filter() {
    var query = field.value.trim().toLowerCase(), count = 0;
    sections.forEach(function (section) {
      var matches = 0;
      section.querySelectorAll('.rv-item').forEach(function (row) {
        var text = row.querySelector('h3').textContent + ' ' + row.querySelector('code').textContent;
        row.hidden = !text.toLowerCase().includes(query);
        if (!row.hidden) matches++;
      });
      section.hidden = !!query && !matches;
      var jump = root.querySelector('a[href="#' + section.id + '"]');
      if (jump) {
        jump.hidden = section.hidden;
        jump.querySelector('b').textContent = matches;
      }
      count += matches;
    });
    search.querySelector('button').hidden = !field.value;
    root.querySelector('#rv-results').textContent = !query ? '' : count ?
      count + (count === 1 ? ' reservation found' : ' reservations found') : 'No matches. Try another title or reference.';
  }

  function clear() {
    field.value = '';
    filter();
  }
  if (search) {
    search.hidden = false;
    field.addEventListener('input', filter);
    search.querySelector('button').addEventListener('click', function () { clear(); field.focus(); });
    filter();
  }

  function focusRow() {
    var hash = location.hash;
    if (!/^#room-\d+$/.test(hash)) return;
    var row = document.getElementById(hash.slice(1));
    if (!row) return;
    if (field && row.hidden) clear();
    row.focus();
  }
  addEventListener('hashchange', focusRow);
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[href^="#room-"]');
    if (link && link.hash === location.hash) focusRow();
  });
  focusRow();
})();

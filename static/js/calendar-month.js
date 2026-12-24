/* Compact month. Native links still reach List without this script or in a new tab. */
(function () {
  'use strict';
  var grid = document.querySelector('.cal-mgrid');
  var panel = document.querySelector('.cal-month-preview');
  if (!grid || !panel) return;
  var dates = Array.from(grid.querySelectorAll('.cal-mlink'));
  var rows = panel.querySelectorAll('.cal-preview-row');
  var heading = panel.querySelector('h2');
  var add = panel.querySelector('[data-quick]');
  var current;

  function select(link) {
    var date = link.dataset.date;
    var count = Number(link.dataset.count);
    if (current) document.dispatchEvent(new CustomEvent('calendar:day', {detail: date}));
    current = link;
    dates.forEach(function (item) {
      item.parentElement.setAttribute('aria-selected', String(item === link));
      item.tabIndex = item === link ? 0 : -1;
    });
    var empty = true;
    rows.forEach(function (row) {
      row.hidden = date < row.dataset.from || date > row.dataset.until;
      if (!row.hidden) empty = false;
    });
    panel.querySelector('.cal-preview-empty').hidden = !empty;
    panel.querySelector('.cal-preview-list').href = link.href;
    add.dataset.date = date;
    add.setAttribute('aria-label', 'Add on ' + link.dataset.label);
    heading.textContent = link.dataset.label + ' · ' + count + (count === 1 ? ' item' : ' items');
    panel.hidden = false;
  }
  grid.addEventListener('click', function (event) {
    var link = event.target.closest('.cal-mlink');
    if (!link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    select(link);
  });
  grid.addEventListener('keydown', function (event) {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    var steps = {ArrowLeft:-1, ArrowRight:1, ArrowUp:-7, ArrowDown:7, ' ':0};
    if (!Object.prototype.hasOwnProperty.call(steps, event.key)) return;
    event.preventDefault();
    var next = dates[dates.indexOf(current) + steps[event.key]];
    if (next) { select(next); next.focus(); }
  });
  select(dates.find(function (link) { return link.dataset.date === panel.dataset.initial; }) || dates[0]);
})();

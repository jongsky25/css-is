/* Server-returned drafts: announce the error/decision before editing again. */
(function () {
  'use strict';
  var message = document.getElementById('cal-form-message');
  if (message) message.focus();
})();

/* End time an hour after the start, and a heads-up when the people ticked are already booked then. */
(function () {
  'use strict';
  var form = document.getElementById('cal-form');
  if (!form || !window.CalendarTimes) return;
  var id = (/\/calendar\/entries\/(\d+)\/edit/.exec(form.getAttribute('action') || '') || [])[1] || '';
  var wired = CalendarTimes.wire(form, function () { return id; });
  if (wired && form.elements.start_time.value && form.elements.end_time.value) wired.check();
})();

/* The people ticked, as chips above the list: one glance to see who is on it, one tap to take someone off. */
(function () {
  'use strict';
  var box = document.getElementById('people-chosen');
  var list = document.querySelector('.cf-people .cf-checks');
  if (!box || !list) return;
  function draw() {
    while (box.firstChild) box.removeChild(box.firstChild);
    var on = list.querySelectorAll('input[name=people]:checked');
    box.hidden = !on.length;
    Array.prototype.forEach.call(on, function (input) {
      var name = input.parentNode.textContent.trim();
      var chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'cf-chip';
      chip.textContent = name + ' ✕';
      chip.setAttribute('aria-label', 'Take ' + name + ' off');
      chip.addEventListener('click', function () {
        input.checked = false;
        input.dispatchEvent(new Event('change', { bubbles: true }));
      });
      box.appendChild(chip);
    });
  }
  list.addEventListener('change', draw);
  draw();
})();

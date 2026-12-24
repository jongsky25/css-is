/* On a phone the facts come first: the documents fold starts closed unless the visit is about them
   (a link to a document, or the answer to a document action). Without script it simply stays open. */
(function () {
  'use strict';
  var fold = document.querySelector('[data-docs-fold]');
  if (!fold || !window.matchMedia || !window.matchMedia('(max-width:1000px)').matches) return;
  var hash = location.hash ? location.hash.slice(1) : '';
  var target = hash ? document.getElementById(hash) : null;
  var about = target && (target === fold.parentNode || fold.contains(target));
  var answered = /[?&](ok|err)=/.test(location.search) || fold.querySelector('[role=alert]:not(:empty)');
  if (!about && !answered) fold.open = false;
  window.addEventListener('hashchange', function () {
    var t = document.getElementById(location.hash.slice(1));
    if (t && (t === fold.parentNode || fold.contains(t))) { fold.open = true; t.scrollIntoView(); }
  });
})();

/* Keep invitation text on the page if the organizer's name was missed. */
(function () {
  'use strict';
  var organizer = document.querySelector('.cal-outside');
  if (!organizer) return;
  function updateHost() {
    organizer.elements.host.required = organizer.elements.conducted_by.value === 'outside';
  }
  organizer.addEventListener('change', updateHost);
  updateHost();
})();

/* Review is local and read-only. Only the final submit uses the existing send route. */
(function () {
  'use strict';
  var form = document.querySelector('[data-notice-form]');
  if (!form) return;
  var preview = form.querySelector('[data-notice-preview]');
  var review = form.querySelector('[data-notice-review]');
  var edit = form.querySelector('[data-notice-edit]');
  var send = form.querySelector('[data-notice-send]');
  var agenda = form.elements.agenda;
  var extra = form.elements.extra;
  var error = form.querySelector('#extra-error');
  var participants = Array.from(preview.querySelectorAll('[data-email]'), function (item) {
    return item.dataset.email.toLowerCase();
  });
  var reviewed = false;
  review.hidden = false;
  function reset() {
    reviewed = false;
    preview.hidden = true;
    review.hidden = false;
  }
  agenda.addEventListener('input', reset);
  extra.addEventListener('input', function () {
    error.textContent = '';
    extra.removeAttribute('aria-invalid');
    reset();
  });
  edit.addEventListener('click', function () { reset(); agenda.focus(); });
  form.addEventListener('submit', function (event) {
    if (reviewed && event.submitter === send) {
      send.disabled = true;
      send.textContent = 'Sending…';
      form.setAttribute('aria-busy', 'true');
      return;
    }
    event.preventDefault();
    var addresses = extra.value.split(/[\n,;]+/).map(function (v) { return v.trim(); }).filter(Boolean);
    var invalid = addresses.find(function (v) { return !/^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$/.test(v) || v.length > 120; });
    var unique = Array.from(new Set(addresses.map(function (v) { return v.toLowerCase(); })));
    // Match parse_extra and queue: apply the limit before removing current participants.
    var added = unique.filter(function (address) { return !participants.includes(address); });
    var count = participants.length + added.length;
    if (invalid || unique.length > 20 || !count) {
      error.textContent = invalid ? 'Check the email address “' + invalid.slice(0, 60) + '”.' :
        unique.length > 20 ? 'Add at most 20 extra addresses.' :
        'Add at least one email address. No participants have an active email account.';
      extra.setAttribute('aria-invalid', 'true');
      extra.focus();
      return;
    }
    preview.querySelector('[data-review-count]').textContent = count + (count === 1 ? ' recipient' : ' recipients');
    preview.querySelector('[data-review-agenda]').textContent = agenda.value.replace(/\r/g, '').split('\n').map(function (v) { return v.trim().replace(/\s+/g, ' '); }).filter(Boolean).join('\n') || 'No agenda added.';
    preview.querySelector('[data-review-extra]').textContent = added.join('\n');
    reviewed = true;
    preview.hidden = false;
    review.hidden = true;
    preview.focus({preventScroll: true});
    preview.scrollIntoView({block: 'start'});
  });
})();

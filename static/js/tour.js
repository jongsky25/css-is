/* Guided page tours — coach-marks driven by window.PAGE_TOUR (steps for the
   current page) + window.PAGE_KEY. Single source is tours.py on the server.

   - Auto-shows ONCE per page per device (localStorage "css_tour_<key>"), unless
     the user has opted out of all tours ("css_tour_optout"), another modal is
     open, or there are no steps whose target exists on this page.
   - Replayable: the nav "?" button ([data-tour-replay]) or ?tour=1 force-starts;
     ?tour=1&step=N opens at step N (search's "Show me" links).
   - Spotlights each target (dim everything else via a big box-shadow), shows a
     card with Back / Next / Skip, traps focus, Esc skips. No dependencies. */
(function () {
  "use strict";
  // A step with no target is a centred card (the "What's new" tour); a step with
  // a `url` adds a "Show me" button that opens that page's tour.
  var steps = (window.PAGE_TOUR || []).filter(function (s) { return s && (s.target || s.title); });
  var pageKey = window.PAGE_KEY || "";
  // Home's once-per-account tours: "welcome" (first visit) or "whats_new" (after a
  // release with news). The server decides when one is due and what it marks.
  var kind = window.TOUR_KIND || "";
  var welcome = !!kind;

  // ---- per-device seen / opt-out flags (mirrors the snapshot popup pattern) ----
  function lsGet(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (_) {} }
  var SEEN_KEY = "css_tour_" + pageKey;
  var OPTOUT_KEY = "css_tour_optout";

  // ---- a tour must not land on top of another modal (snapshot popup, palette) ----
  function modalOpen() {
    var snap = document.getElementById("snapshot-bd");
    if (snap && !snap.hasAttribute("hidden")) return true;
    var cmdk = document.getElementById("cmdk");
    if (cmdk && !cmdk.hasAttribute("hidden")) return true;
    return false;
  }

  var backdrop, spot, card, idx = 0, live = null, lastFocus = null, releaseFocus = null;
  var PHONE = 640;                                  // px: at or below, the card docks to an edge (app.css)

  // A target may list several selectors ("menu bar, ☰ button"): the first match
  // that is on screen wins, so one step fits both a computer and a phone.
  function visible(sel) {
    var all = document.querySelectorAll(sel);
    for (var i = 0; i < all.length; i++) {
      var r = all[i].getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return all[i];
    }
    return null;                                    // skip hidden/role-absent
  }

  function build() {
    backdrop = document.createElement("div");
    backdrop.className = "tour-backdrop";
    backdrop.setAttribute("data-tap-area", "");   // a tap here skips the tour: an action, not a dead click (telemetry.js)
    backdrop.addEventListener("click", skip);   // click-off = skip

    spot = document.createElement("div");
    spot.className = "tour-spot";

    card = document.createElement("div");
    card.className = "tour-card";
    card.setAttribute("role", "dialog");
    card.setAttribute("aria-modal", "true");
    card.setAttribute("aria-labelledby", "tour-title");
    card.innerHTML =
      '<div class="tour-step" aria-hidden="true"></div>' +
      '<h2 id="tour-title" class="tour-h"></h2>' +
      '<p class="tour-body"></p>' +
      // Asked on the last step only. "No" may say what was unclear; that note
      // reaches the feedback inbox (POST /tour/rating).
      '<div class="tour-rate" hidden>' +
        '<span class="tour-rate-q">Was this tour helpful?</span>' +
        '<button type="button" class="tour-yes btn ghost small">Yes</button>' +
        '<button type="button" class="tour-no btn ghost small">No</button>' +
        '<div class="tour-why" hidden>' +
          '<label for="tour-why-text">What was unclear? (optional)</label>' +
          '<textarea id="tour-why-text" rows="2" maxlength="500"></textarea>' +
          '<button type="button" class="tour-send btn small">Send</button>' +
        '</div>' +
        '<p class="tour-thanks" role="status"></p>' +
      '</div>' +
      '<div class="tour-nav">' +
        '<div class="tour-options">' +
        '<button type="button" class="tour-skip">Skip</button>' +
        '<a class="tour-lang"></a>' +
        '<a class="tour-show btn ghost" hidden>Show me</a>' +
        '</div>' +
        '<div class="tour-actions">' +
        '<button type="button" class="tour-back btn ghost">Back</button>' +
        '<button type="button" class="tour-next btn">Next</button>' +
        '</div>' +
      '</div>';
    card.querySelector(".tour-skip").addEventListener("click", skip);
    card.querySelector(".tour-back").addEventListener("click", function () { go(idx - 1); });
    card.querySelector(".tour-next").addEventListener("click", function () { go(idx + 1); });
    card.querySelector(".tour-yes").addEventListener("click", function () { rate(true, ""); });
    card.querySelector(".tour-no").addEventListener("click", function () {
      card.querySelector(".tour-why").hidden = false;
      card.querySelector(".tour-yes").hidden = card.querySelector(".tour-no").hidden = true;
      card.querySelector("#tour-why-text").focus();
      rate(false, "");                          // counted now; the note is extra
    });
    card.querySelector(".tour-send").addEventListener("click", function () {
      rate(false, card.querySelector("#tour-why-text").value.trim());
    });
    // "Show me" leaves for that page's tour: this tour counts as seen first.
    card.querySelector(".tour-show").addEventListener("click", function () { teardown(true); });

    document.body.appendChild(backdrop);
    document.body.appendChild(spot);
    document.body.appendChild(card);
    if (window.OfficeA11y) releaseFocus = OfficeA11y.open(card, {allow:[backdrop,spot], onDismiss:skip, returnFocus:lastFocus});
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    document.addEventListener("keydown", onKey, true);
  }

  function teardown(markSeen) {
    if (markSeen) lsSet(SEEN_KEY, "1");
    if (markSeen && kind === "welcome") {
      // Recorded on the account, so no other device shows it again. Home's own
      // tour covers the same ground, so it does not follow on the next visit.
      lsSet("css_tour_home_page", "1");
      try { fetch("/tour/welcome/seen", { method: "POST", credentials: "same-origin", keepalive: true }); } catch (_) {}
    }
    if (markSeen && kind === "whats_new" && window.TOUR_MARK) {
      var form = new URLSearchParams();
      form.append("id", window.TOUR_MARK);
      try { fetch("/tour/whats-new/seen", { method: "POST", credentials: "same-origin", keepalive: true, body: form }); } catch (_) {}
    }
    window.removeEventListener("resize", place);
    window.removeEventListener("scroll", place, true);
    document.removeEventListener("keydown", onKey, true);
    [backdrop, spot, card].forEach(function (n) { if (n && n.parentNode) n.parentNode.removeChild(n); });
    backdrop = spot = card = live = null;
    if (releaseFocus) { releaseFocus(); releaseFocus = null; }
    else if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (_) {} }
  }

  function skip() { teardown(true); }

  var rated = false;
  function rate(helpful, note) {
    var form = new URLSearchParams();
    form.append("key", kind || pageKey);
    form.append("helpful", helpful ? "1" : "0");
    if (note) { form.append("note", note); form.append("page_url", location.pathname + location.search); }
    try { fetch("/tour/rating", { method: "POST", credentials: "same-origin", keepalive: true, body: form }); } catch (_) {}
    if (helpful || note) {
      rated = true;
      card.querySelector(".tour-why").hidden = true;
      card.querySelector(".tour-yes").hidden = card.querySelector(".tour-no").hidden = true;
      card.querySelector(".tour-rate-q").hidden = true;
      card.querySelector(".tour-thanks").textContent = note ? "Thank you. The team will read this." : "Thank you!";
      card.querySelector(".tour-next").focus();
    }
  }

  function go(n) {
    if (n < 0) return;
    if (n >= live.length) { teardown(true); return; }   // finished
    idx = n;
    var step = live[idx];
    card.querySelector(".tour-step").textContent = (idx + 1) + " of " + live.length;
    card.querySelector(".tour-h").textContent = step.title || "";
    card.querySelector(".tour-body").textContent = step.body || "";
    card.querySelector(".tour-back").style.visibility = idx === 0 ? "hidden" : "visible";
    card.querySelector(".tour-next").textContent = idx === live.length - 1 ? "Done" : "Next";
    card.querySelector(".tour-rate").hidden = rated || idx !== live.length - 1;
    // English ⇄ Filipino: the same tour, reopened at this step, in the other language.
    var other = window.TOUR_LANG === "fil" ? "en" : "fil";
    var q = location.search.replace(/^\?/, "").split("&").filter(function (p) {
      return p && !/^(tour|step|welcome|whatsnew)=/.test(p);
    });
    q.push(kind === "welcome" ? "welcome=1" : kind === "whats_new" ? "whatsnew=1" : "tour=1&step=" + step.at);
    var lang = card.querySelector(".tour-lang");
    lang.textContent = other === "fil" ? "Filipino" : "English";
    lang.setAttribute("lang", other);
    lang.href = "/help/language?to=" + other + "&next=" + encodeURIComponent(location.pathname + "?" + q.join("&"));
    var show = card.querySelector(".tour-show");
    if (step.url) { show.href = step.url; show.hidden = false; } else { show.removeAttribute("href"); show.hidden = true; }
    // Instant (not smooth) scroll so the target's rect is final synchronously —
    // a smooth scroll races place() against the still-moving viewport.
    if (step._el) step._el.scrollIntoView({ block: "center", inline: "nearest" });
    place();                                   // position against the settled rect
    requestAnimationFrame(place);              // re-measure once the card has laid out
    card.querySelector(".tour-next").focus();
  }

  function place() {
    if (!live || !card) return;
    var el = live[idx]._el;
    var vw = document.documentElement.clientWidth;
    var vh = document.documentElement.clientHeight;
    var cw = card.offsetWidth, ch = card.offsetHeight, gap = 12;
    if (!el) {                                      // no target: dim the page, centre the card
      spot.style.top = (vh / 2) + "px"; spot.style.left = (vw / 2) + "px";
      spot.style.width = "0px"; spot.style.height = "0px";
      card.style.top = Math.max(gap, (vh - ch) / 2) + "px";
      card.style.left = Math.max(vw <= PHONE ? gap / 1.5 : gap, (vw - cw) / 2) + "px";
      return;
    }
    var r = el.getBoundingClientRect();
    var pad = 6;
    spot.style.top = (r.top - pad) + "px";
    spot.style.left = (r.left - pad) + "px";
    spot.style.width = (r.width + pad * 2) + "px";
    spot.style.height = (r.height + pad * 2) + "px";

    if (vw <= PHONE) {
      // Phone: a full-width card on the edge away from the highlighted area.
      var middle = (Math.max(r.top, 0) + Math.min(r.bottom, vh)) / 2;
      card.style.left = gap / 1.5 + "px";
      card.style.top = (middle < vh / 2 ? vh - ch - gap / 1.5 : gap / 1.5) + "px";
      return;
    }
    var top = r.bottom + gap;                       // prefer below the target
    if (top + ch > vh - gap) top = r.top - ch - gap; // else above
    if (top < gap) top = Math.max(gap, (vh - ch) / 2);
    var left = Math.min(Math.max(gap, r.left), vw - cw - gap);
    card.style.top = top + "px";
    card.style.left = left + "px";
  }

  function onKey(e) {
    if (e.key === "Escape") { e.preventDefault(); skip(); return; }
    if (e.key !== "Tab") return;
    // simple focus trap inside the card
    var f = card.querySelectorAll("button:not([style*='hidden']), a[href]:not([hidden]), textarea");
    f = Array.prototype.filter.call(f, function (b) { return b.offsetParent !== null; });
    if (!f.length) return;
    var first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  // `from` is a step number counted from 1 in PAGE_TOUR (search's "Show me" links
  // pass it as ?step=N): the tour opens at that step, or the next one this person
  // can see, and Back still reaches the steps before it.
  function start(from) {
    if (live) return;                               // already running
    var resolved = [], first = 0;
    steps.forEach(function (s, i) {
      var el = s.target ? visible(s.target) : null;
      if (s.target && !el) return;
      if (from && i < from - 1) first = resolved.length + 1;
      resolved.push({ title: s.title, body: s.body, url: s.url || "", at: i + 1, _el: el });
    });
    if (!resolved.length) return;                   // nothing to show for this role
    live = resolved;
    lastFocus = document.activeElement;
    build();
    go(Math.min(first, live.length - 1));
  }

  // ---- wiring -------------------------------------------------------------
  // Replay affordance (nav "?" button) always works, even after opt-out / seen.
  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest("[data-tour-replay]");
    if (t) { e.preventDefault(); start(); }
  });

  var forced = /[?&](tour|welcome|whatsnew)=1(&|$)/.test(window.location.search);
  var at = /[?&]step=(\d+)(&|$)/.exec(window.location.search);
  if (!steps.length) return;
  if (forced) { start(at ? parseInt(at[1], 10) : 0); return; }
  if (lsGet(OPTOUT_KEY)) return;
  if (lsGet(SEEN_KEY) && !welcome) return;
  if (modalOpen()) return;          // defer to a later visit; don't stack on a modal
  // small delay so the page (and any deferred enhancements) settle first
  setTimeout(function () {
    // Recheck after the delay: a search may have opened since initialization.
    var focused = document.activeElement;
    if (modalOpen() || (focused && focused.closest('form[data-search]'))) return;
    start();
  }, 600);
})();

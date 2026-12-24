/* Search palette — one engine, two mount points.
 *
 *   1. Global command palette: Ctrl/⌘-K (or "/") from any page, plus the
 *      "Search" button in the top nav.
 *   2. The landing-page inline box (any <form data-search>).
 *
 * The index is injected server-side as window.SEARCH_INDEX — it only ever
 * contains destinations the current user may open, so there's no client-side
 * role gate to get wrong. Every result is a real <a>, so middle-click / open-in-
 * new-tab work and there's a no-JS fallback (the form posts to /search?q=).
 *
 * On an unscoped box (the home box and the palette) a question-like query also
 * gets an "Ask" row. Choosing it hands the query to window.CSSAssistant
 * (assistant.js) and shows the answer card inside the dropdown, above the
 * normal results, which stay clickable underneath.
 *
 * Exact record results and opt-in spelling suggestions are fetched from
 * /api/search after a 200 ms debounce. Exact pages/records stay first; server
 * close matches are labeled, deduplicated and dropped when their query is stale.
 */
(function () {
  "use strict";

  var INDEX = window.SEARCH_INDEX || [];
  // Only server-defined, permission-filtered page phrases are compiled.
  var pagePatterns = new Map();
  INDEX.forEach(function (item) {
    if (item.page_pattern) pagePatterns.set(item, new RegExp("^(?:" + item.page_pattern + ")$"));
  });
  var phrases = new Set(window.SEARCH_PHRASES || []);

  // Let the server resolve dates, permissions and matches. Recognize just
  // the complete phrases here so Enter never starts Ask during the debounce.
  function isFilter(raw) {
    if (raw.length > 120) return false;
    var phrase = raw.toLowerCase().replace(/’/g, "'").replace(/\s+/g, " ").replace(/ *\?$/, "");
    return phrases.has(phrase) || matchesIntent(window.SEARCH_CLAIM_RULES, intentConcepts(phrase, true));
  }
  var openPalette = function () {};      // set by initPalette once the overlay exists

  // ---- ranking -------------------------------------------------------------
  function wordStart(hay, term) {
    var i = hay.indexOf(term);
    while (i !== -1) {
      if (i === 0 || hay[i - 1] === " " || hay[i - 1] === "/") return true;
      i = hay.indexOf(term, i + 1);
    }
    return false;
  }

  // Mirror search_intents.concepts. Read only the server's vocabulary.
  // A date, person, reference or other unknown qualifier stops the shortcut.
  var vocabulary = new Map(Object.entries(window.SEARCH_VOCABULARY || {}));
  function intentConcepts(query, deadline) {
    if (!query || query.length > 120) return null;
    var words = query.replace(/’/g, "'").replace(/ ?\?$/, "").replace(/, /g, " ").split(" ");
    if (words.length > 16) return null;
    var terms = new Set();
    for (var i = 0; i < words.length;) {
      // Preserve a specific unit label such as "team A".
      if (words[i] === "a" && terms.has("unit")) return null;
      var end = Math.min(i + 4, words.length);
      for (; end > i; end--) {
        var label = vocabulary.get(words.slice(i, end).join(" "));
        if (label !== undefined) break;
      }
      if (end === i || (label === "view" && terms.size)) return null;
      if (label && (deadline || label !== "obligation")) terms.add(label);
      i = end;
    }
    terms.delete("view");
    return terms.size ? terms : null;
  }

  function matchesIntent(rules, terms) {
    return !!(rules && terms && rules.some(function (rule) {
      var required = rule[0], optional = rule[1];
      return required.every(function (key) { return terms.has(key); }) &&
        Array.from(terms).every(function (key) { return required.includes(key) || optional.includes(key); });
    }));
  }

  // Match only a whole page name from this user's index. Leave the original
  // record query and the question sent by an explicit Ask choice intact.
  function exactPage(item, query, concepts) {
    if (!query || !item.mod || item.match === "close") return false;
    var title = item.title.toLowerCase().replace(/’/g, "'");
    var aliases = item.aliases || [];
    var phrase = query.replace(/’/g, "'").replace(/ ?\?$/, "");
    if (phrase === title || aliases.includes(phrase)) return true;
    var pattern = pagePatterns.get(item);
    var target = phrase.replace(/^(?:open |go to |(?:buksan|ipakita|pakita) (?:po )?ang )/, "");
    if (pattern && target === phrase) target = phrase.replace(/^(?:show (?:me )?|patingin (?:po )?ng )/, "");
    return target === title || aliases.includes(target) || !!(pattern && pattern.test(target)) ||
      matchesIntent(item.page_intents, concepts);
  }

  function score(item, terms, raw, concepts) {
    if (exactPage(item, raw, concepts)) return 1000;
    if (item.exact_only) return -1;
    var title = item.title.toLowerCase();
    var hint = (item.hint || "").toLowerCase();
    var kw = (item.kw || "").toLowerCase();
    var section = (item.section || "").toLowerCase();
    var hay = title + " " + hint + " " + kw + " " + section;
    var s = 0;
    for (var i = 0; i < terms.length; i++) {
      var t = terms[i];
      if (hay.indexOf(t) === -1) return -1;          // every term must match somewhere
      if (title === t) s += 100;
      else if (title.indexOf(t) === 0) s += 60;      // title prefix
      else if (wordStart(title, t)) s += 40;         // word start in title
      else if (title.indexOf(t) !== -1) s += 25;     // title substring
      else if (hint.indexOf(t) !== -1) s += 10;      // hint hit
      else s += 4;                                    // keyword-only hit
    }
    if (title.indexOf(raw) === 0) s += 30;           // whole-query prefix bonus
    s -= title.length * 0.05;                         // tie-break: shorter titles win
    return s;
  }

  // scope "all" (or none) ranks the whole index; any other scope ranks only the
  // entries whose `mod` matches (e.g. the /css box passes "css").
  function search(query, scope) {
    var raw = query.trim().toLowerCase().replace(/\s+/g, " ");
    if (!raw) return [];
    var concepts = intentConcepts(raw);
    var terms = raw.split(/\s+/);
    var hits = [];
    for (var i = 0; i < INDEX.length; i++) {
      if (scope && scope !== "all" && INDEX[i].mod !== scope) continue;
      var sc = score(INDEX[i], terms, raw, concepts);
      if (sc >= 0) hits.push({ item: INDEX[i], sc: sc, ord: i });
    }
    hits.sort(function (a, b) { return b.sc - a.sc || a.ord - b.ord; });
    // Multiple approval entries can point at the same inbox.
    var seen = new Set();
    return hits.map(function (h) { return h.item; }).filter(function (item) {
      if (seen.has(item.url)) return false;
      seen.add(item.url);
      return true;
    });
  }

  // Same precedence as search_sources.match_strength. Don't label a
  // keyword-only match or spelling suggestion as the best answer.
  function strength(item, query, concepts) {
    if (!query || item.ask || item.match === "close") return 0;
    var reference = item.reference || (item.section === "Documents" ? item.hint : "");
    if (item.exact_lookup || (reference || "").toLowerCase() === query) return 3;
    var title = item.title.toLowerCase();
    if (title === query || exactPage(item, query, concepts)) return 2;
    return query.length >= 2 && title.indexOf(query) === 0 ? 1 : 0;
  }

  // Promote a few everyday destinations on open. Reuse only links the
  // server already supplied and keep the rest of the catalog browsable.
  function openingRows() {
    var quick = ["/documents/actions", "/documents/actions?view=work", "/approvals",
                 "/calendar", "/rooms", "/wellness/apply"];
    var rows = [], seen = new Set();
    quick.forEach(function (url) {
      var item = INDEX.find(function (it) { return it.url === url; });
      if (item) {
        rows.push(Object.assign({}, item, { section: "Quick links" }));
        seen.add(url);
      }
    });
    return rows.concat(INDEX.filter(function (it) { return !seen.has(it.url); }));
  }

  // ---- "does this read like a question?" -------------------------------------
  // Explicit questions get Ask first unless they name a page exactly.
  // Word count alone adds an option after results. Avoid treating a month
  // and year as a Filipino question.
  var QUESTION_WORDS = ["who", "what", "when", "where", "how", "is", "am", "do", "does", "can",
                        "sino", "ano", "kailan", "saan", "ilan", "may"];
  function explicitQuestion(q) {
    var t = (q || "").trim().toLowerCase();
    if (!t) return false;
    if (t.charAt(t.length - 1) === "?") return true;
    var words = t.split(/\s+/);
    if (words[0] === "may" && (words.length === 1 || /^\d/.test(words[1]))) return false;
    return words.indexOf("ba") !== -1 || QUESTION_WORDS.indexOf(words[0]) !== -1;
  }

  function looksLikeQuestion(q) {
    return explicitQuestion(q) || (q || "").trim().split(/\s+/).length >= 4;
  }

  // ---- rendering -----------------------------------------------------------
  function esc(s) {
    var n = document.createElement("div");
    n.textContent = s == null ? "" : s;
    return n.innerHTML;
  }

  // Highlight the typed query inside a label (case-insensitive, first hit per term).
  function mark(text, raw) {
    var safe = esc(text);
    if (!raw) return safe;
    var terms = raw.trim().split(/\s+/).filter(Boolean).map(function (t) {
      return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    });
    if (!terms.length) return safe;
    try {
      return safe.replace(new RegExp("(" + terms.join("|") + ")", "ig"),
                          "<mark>$1</mark>");
    } catch (e) { return safe; }
  }

  // Attach the engine to an input + results <ul>. Returns a small controller.
  //   opts.input, opts.results  — elements
  //   opts.showAllOnEmpty       — list the whole index when the box is empty
  //   opts.onPick(item)         — optional; default navigates to item.url
  //   opts.scope                — "all" (default) or a module such as "css"; a scoped
  //                               box ends with a "Search everything" row
  function attach(opts) {
    var input = opts.input, listEl = opts.results;
    var scope = opts.scope && opts.scope !== "all" ? opts.scope : "all";
    var showAll = !!opts.showAllOnEmpty;
    var tools = listEl.parentElement.querySelector(".search-tools");
    var filter = tools && tools.querySelector("select");
    var shortcuts = listEl.parentElement.querySelector(".search-shortcuts");
    var notice = listEl.parentElement.querySelector(".search-filter-message");
    var recovery = listEl.parentElement.querySelector(".search-recovery");
    var filtered = false;
    var category = "all", selectedByUser = false, best = null;
    var idPrefix = (listEl.id || "res") + "-opt-";
    var statusId = (listEl.id || "res") + "-status";
    var current = [], active = -1;

    // ---- DB async state --------------------------------------------------
    var _dbTimer = null, _dbCtrl = null, _dbQuery = "";
    var _dbSequence = 0, _dbTimeout = null;
    // Keep deduplication local to this box. Never send the query with a miss.
    var _reportedSearch = new Set();

    function resultSection(item) {
      return item.mod ? "Pages" : item.section;
    }

    function reportSearch(raw, hits) {
      var key = category + ":" + raw;
      if (_reportedSearch.has(key)) return;
      _reportedSearch.add(key);
      try {
        var sections = {};
        current.forEach(function (item) {
          if (item.exit || item.ask || !item.section) return;
          var section = resultSection(item);
          sections[section] = (sections[section] || 0) + 1;
        });
        window.dispatchEvent(new CustomEvent("csi:search", { detail: {
          hits: hits, sections: sections, category: category } }));
        if (!hits) window.dispatchEvent(new CustomEvent("csi:search-empty", {
          detail: { category: category } }));
      } catch (e) { /* telemetry is best-effort */ }
    }

    function reportSelection(item) {
      if (!input.value.trim() || !item || item.exit || item.ask || item.dead) return;
      try {
        window.dispatchEvent(new CustomEvent("csi:search-select", {
          detail: { section: resultSection(item) } }));
      } catch (e) { /* never delay navigation */ }
    }

    function _clearStatus() {
      var el = document.getElementById(statusId);
      if (el) el.parentNode.removeChild(el);
    }

    function _status(message, className) {
      _clearStatus();
      var li = document.createElement("li");
      li.id = statusId;
      li.className = className || "palette-empty";
      li.setAttribute("role", "status");
      listEl.insertBefore(li, listEl.querySelector(".palette-exit"));
      li.textContent = message;
    }

    // Keep recovery controls outside the listbox. Arrow keys and Enter still
    // select only actual results. Nothing is searched until the user chooses.
    function recover(raw, indexes, retry) {
      if (!recovery) return;
      function add(label, action) {
        var button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.addEventListener("click", function () {
          if (input.value.trim() !== raw) return;
          action();
          input.focus();
        });
        recovery.appendChild(button);
      }
      if (retry) {
        add("Try again", render);
      } else {
        if (category !== "all") {
          add("Search all categories", function () {
            filter.value = "all";
            render();
          });
        }
        var words = raw.replace(/\?$/, "").trim().split(/\s+/);
        var choices = [];
        if (indexes) indexes.split(" ").slice(0, 2).forEach(function (index) {
          if (/^[0-7]$/.test(index) && words[index]) choices.push(words[index]);
        });
        if (words.length > 2 && choices.length === 2) choices.unshift(choices.join(" "));
        choices.forEach(function (word) {
          add("Try “" + word + "”", function () {
            input.value = word;
            render();
          });
        });
        add("Edit search", function () { input.select(); });
      }
      recovery.hidden = false;
    }

    // The scoped box's way out: always the last row, whatever has loaded so far.
    function _removeExitRow() {
      var el = listEl.querySelector(".palette-exit");
      if (el) el.parentNode.removeChild(el);
      if (current.length && current[current.length - 1].exit) {
        current.pop();
        if (active === current.length) active = -1;
      }
    }

    function _addExitRow(raw) {
      _removeExitRow();
      if (scope === "all" || !raw) return;
      var item = { exit: true, title: "Search everything for \u201c" + raw + "\u201d \u2192",
                   url: "#", section: "" };
      var idx = current.length;
      listEl.insertAdjacentHTML("beforeend",
        '<li role="presentation" class="palette-item palette-exit"><a id="' + idPrefix + idx +
        '" role="option" aria-selected="false" href="#" tabindex="-1" data-exit>' +
        '<span class="pi-title">' + esc(item.title) + "</span></a></li>");
      current.push(item);
      if (active < 0) { active = idx; syncActive(); }
    }

    function _appendDBRows(data, raw) {
      _clearStatus();
      _removeExitRow();
      var selected = selectedByUser && current[active];
      // Several personal records can link to one requests or bookings page.
      function resultKey(item) {
        if (item.section === "My requests" || (!item.mod && item.url === "/rooms/mine"))
          return JSON.stringify([item.url, item.title, item.hint]);
        return item.url;
      }
      var seen = new Set(current.map(resultKey));
      data.forEach(function (item) {
        var key = resultKey(item);
        if (seen.has(key)) return;
        seen.add(key);
        current.push(item);
      });
      // An explicit question keeps its answer card (including any pending
      // reply) while records arrive. Never replace its interactive elements.
      var answer = listEl.querySelector(".palette-ask-answer");
      rank(raw, selected);
      paint(raw);
      if (answer) listEl.insertBefore(answer, listEl.firstChild);
      _addExitRow(raw);
    }

    function _cancelDB() {
      _dbSequence += 1;
      clearTimeout(_dbTimeout);
      _dbQuery = "";
      if (_dbTimer) { clearTimeout(_dbTimer); _dbTimer = null; }
      if (_dbCtrl) { try { _dbCtrl.abort(); } catch (e) {} _dbCtrl = null; }
      _clearStatus();
    }

    function _fetchDB(raw) {
      if (!raw || raw.length < 2) return;
      _dbQuery = raw;
      var sequence = _dbSequence;
      var status = "", message = "", indexes = "";
      _status("Searching records…", "palette-loading");
      function failed() {
        if (sequence !== _dbSequence) return;
        _cancelDB();
        _status(status === "limited" ? "Too many searches. Wait a minute and try again." :
          "Couldn’t load records. Check your connection and try again.", "palette-error");
        if (status !== "limited") recover(raw, "", true);
      }
      _dbTimer = setTimeout(function () {
        if (sequence !== _dbSequence) return;
        _dbTimer = null;
        _dbTimeout = setTimeout(failed, 10000);
        var ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
        _dbCtrl = ctrl;
        fetch("/api/search?q=" + encodeURIComponent(raw) + "&suggest=1" +
              (scope === "all" ? "" : "&scope=" + encodeURIComponent(scope)) +
              (category === "all" ? "" : "&category=" + encodeURIComponent(category)),
              ctrl ? { signal: ctrl.signal } : {})
          .then(function (res) {
            message = res.headers.get("X-Search-Filter") || "";
            indexes = res.headers.get("X-Search-Word-Indexes") || "";
            status = res.status === 429 ? "limited" : res.headers.get("X-Search-Status");
            if (!res.ok || status === "limited" || !(res.headers.get("content-type") || "").includes("json"))
              throw new Error("Search unavailable");
            return res.json();
          })
          .then(function (data) {
            if (sequence !== _dbSequence || _dbQuery !== raw || input.value.trim() !== raw) return;
            clearTimeout(_dbTimeout);
            _dbCtrl = null;
            if (!Array.isArray(data)) throw new Error("Invalid search response");
            if (message) filtered = true;
            _appendDBRows(data, raw);
            if (status === "partial") {
              _status("Some results couldn’t load. Please try again.", "palette-error");
              recover(raw, "", true);
              return;
            }
            // The debounced DB fetch settling empty on top of zero page hits
            // is the "this search truly found nothing" moment.
            var real = current.filter(function (c) { return !c.exit && !c.ask; }).length;
            if (message && !real) {
              _status(message);
            } else if (message && notice) {
              notice.textContent = message;
              notice.hidden = false;
            } else if (real === 0) {
              if (!current.some(function (it) { return it.ask; })) {
                _status("No matches. Check the spelling or try fewer words.");
              }
              // A question can still benefit from a shorter search. Keep
              // these controls outside the listbox and leave Ask explicit.
              recover(raw, indexes, false);
            }
            // Long titles are common. Offer Ask after the results, with no
            // automatic selection, unless the user wrote an explicit question.
            if (!filtered && category === "all" && scope === "all" && window.CSSAssistant && looksLikeQuestion(raw) && !explicitQuestion(raw)) {
              var item = askItem(raw);
              listEl.insertAdjacentHTML("beforeend", askMarkup(item, current.length));
              current.push(item);
            }
            // An empty approvals queue or deadline filter is a valid answer.
            if (!filtered) reportSearch(raw, real);
          })
          .catch(failed);
      }, 200);
    }

    // ---- core engine ---------------------------------------------------------

    function go(item) {
      if (!item || item.dead) return;
      if (item.exit) { openPalette(input.value.trim()); return; }
      if (item.ask) { askAssistant(item); return; }
      reportSelection(item);
      if (opts.onPick) opts.onPick(item);
      else window.location.href = item.url;
    }

    // Choosing the Ask row: the answer card goes in a box at the TOP of the list, the normal
    // results stay underneath. A fallback retires the Ask row and leaves a visible
    // message and search link, even when there are no page or record matches.
    function askAssistant(item) {
      var raw = input.value.trim();
      if (!raw || !window.CSSAssistant) return;
      var box = listEl.querySelector(".palette-ask-answer");
      if (!box) {
        box = document.createElement("li");
        box.className = "palette-ask-answer";
        box.setAttribute("role", "presentation");
        box.setAttribute("aria-live", "polite");
        listEl.insertBefore(box, listEl.firstChild);
      }
      box.textContent = "Thinking…";
      var row = listEl.querySelector(".palette-ask");
      if (row) row.classList.add("asking");
      // The Ask row has done its job (answered, or nothing to say): retire it so Enter and the
      // arrow keys go back to the normal results.
      var retire = function () {
        item.dead = true;
        if (current.indexOf(item) === -1) return;
        var liveRow = listEl.querySelector(".palette-ask");
        if (liveRow) liveRow.hidden = true;
        if (current[active] && current[active].dead) {
          active = -1;
          for (var i = 0; i < current.length; i++) if (!current[i].dead) { active = i; break; }
          syncActive();
        }
      };
      window.CSSAssistant.ask(raw, box, {
        contextEl: input,
        autoNavigate: false, timeoutMs: 35000,
        onFallback: function () {
          window.CSSAssistant.clear(box);
          box.innerHTML = '<p class="palette-fallback">No assistant answer is available. Try a page name, or ' +
            '<a href="/search?q=' + encodeURIComponent(raw) + '">see the full search</a>.</p>';
          retire();
        },
        onSettled: retire
      });
    }

    // The combobox is "expanded" exactly while its list has rows.
    function syncExpanded() {
      input.setAttribute("aria-expanded", listEl.children.length ? "true" : "false");
    }
    if (typeof MutationObserver !== "undefined") {
      new MutationObserver(syncExpanded).observe(listEl, { childList: true });
    }

    function askItem(raw) {
      return { ask: true, title: "✨ Ask: “" + raw + "”", url: "#", section: "" };
    }

    function askMarkup(it, i) {
      return '<li role="presentation" class="palette-item palette-ask' +
                  (i === active ? " active" : "") + '"><a id="' + idPrefix + i +
                  '" role="option" aria-selected="' + (i === active) + '" href="#" tabindex="-1" data-ask><span class="pi-title">' + esc(it.title) +
                  "</span></a></li>";
    }

    function paint(raw) {
      if (!current.length) {
        listEl.innerHTML = "";
        if (raw.length === 1) _status("Type another character to search records.");
        input.removeAttribute("aria-activedescendant");
        return;
      }
      var html = "";
      var lastSection = null;
      for (var i = 0; i < current.length; i++) {
        var it = current[i];
        if (it.ask) {
          if (!it.dead) html += askMarkup(it, i);
          continue;
        }
        var close = it.match === "close";
        var group = !raw ? it.section : it === best ? "Best match" :
                    it.profile_choice ? "Choose a profile" : close ? "Close matches" : it.mod ? "Pages" : it.section;
        if (group !== lastSection) {
          html += '<li class="palette-group' + (it === best ? ' search-best' : '') +
                  (lastSection ? ' palette-divider' : '') + '" role="presentation">' + esc(group) + "</li>";
          lastSection = group;
        }
        html += '<li role="presentation" class="palette-item' + (close ? " palette-close-match" : "") +
                (i === active ? " active" : "") + '"><a id="' + idPrefix + i +
                '" role="option" aria-selected="' + (i === active) + '" href="' + esc(it.url) + '" tabindex="-1">' +
                '<span class="pi-title">' + mark(it.title, filtered ? "" : raw) + "</span>" +
                '<span class="pi-hint">' + mark(it.hint, filtered ? "" : raw) + "</span>" +
                (raw ? '<span class="pi-tag">' + esc((close ? "Close match · " : "") + (it.profile_label || it.section)) + "</span>" : "") +
                "</a></li>";
      }
      listEl.innerHTML = html;
      syncActive();
    }

    function syncActive() {
      var items = listEl.querySelectorAll(".palette-item [role=option]");
      for (var i = 0; i < items.length; i++) {
        var on = items[i].id === idPrefix + active;
        items[i].parentElement.classList.toggle("active", on);
        items[i].setAttribute("aria-selected", on);
        if (on) {
          input.setAttribute("aria-activedescendant", items[i].id);
          items[i].scrollIntoView({ block: "nearest" });
        }
      }
      if (active < 0) input.removeAttribute("aria-activedescendant");
    }

    function rank(raw, selected) {
      var query = raw.toLowerCase().replace(/\s+/g, " ");
      var concepts = intentConcepts(query);
      var highest = 0, choices = [];
      best = null;
      current.forEach(function (item) {
        if (item.profile_choice) choices.push(item);
        var value = filtered ? 0 : strength(item, query, concepts);
        if (value > highest) { highest = value; best = item; }
        else if (value === highest) best = null;
      });
      // Keep the server's staff-first choice order ahead of page suggestions.
      if (choices.length) {
        current = current.filter(function (it) { return !it.profile_choice; });
        current.splice(current[0] && current[0].ask ? 1 : 0, 0, ...choices);
      }
      if (best) {
        // A confirmed exact lookup, like an exact page, takes priority over Ask.
        var askFirst = current[0].ask && !best.exact_lookup && !(best.mod && highest === 2);
        current.splice(current.indexOf(best), 1);
        current.splice(askFirst ? 1 : 0, 0, best);
      }
      active = selected ? current.indexOf(selected) : -1;
      if (active < 0) active = current.findIndex(function (it) { return !it.dead; });
    }

    function render() {
      var raw = input.value.trim();
      _cancelDB();
      selectedByUser = false;
      if (shortcuts) shortcuts.hidden = !!raw;
      if (notice) notice.hidden = true;
      if (recovery) {
        recovery.hidden = true;
        recovery.replaceChildren();
      }
      if (tools) {
        tools.hidden = !raw;
        if (!raw) filter.value = "all";
        category = filter.value;
        tools.querySelector("a").href = "/search?q=" + encodeURIComponent(raw) +
          "&category=" + encodeURIComponent(category) + "&scope=" + encodeURIComponent(scope);
      }
      filtered = category === "all" && scope === "all" && isFilter(raw);
      current = raw ? (!filtered && (category === "all" || category === "pages") ? search(raw, scope) : [])
                    : (showAll ? openingRows() : []);
      if (raw && !filtered && category === "all" && scope === "all" && window.CSSAssistant && explicitQuestion(raw)) {
        current.unshift(askItem(raw));
      }
      rank(raw);
      paint(raw);
      _addExitRow(raw);
      if (raw) _fetchDB(raw);
    }

    if (shortcuts) shortcuts.addEventListener("click", function (e) {
      var button = e.target.closest("button[data-query]");
      if (!button) return;
      input.value = button.dataset.query;
      render();
      input.focus();
    });

    if (filter) filter.addEventListener("change", function () {
      render();
      input.focus();
    });

    function move(delta) {
      if (!current.length) return;
      selectedByUser = true;
      if (active < 0 && delta < 0) active = 0;
      for (var n = 0; n < current.length; n++) {         // skip rows that have been dropped
        active = (active + delta + current.length) % current.length;
        if (!current[active].dead) { syncActive(); return; }
      }
      active = -1;
      syncActive();
    }

    input.addEventListener("input", render);
    input.addEventListener("keydown", function (e) {
      if (e.isComposing) return;
      if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
      else if (e.key === "Enter") {
        // Do not hand an identifier or a profile lookup to Ask while the
        // authorized record lookup is pending. Explicit selection still works.
        if (!selectedByUser && current[active] && current[active].ask &&
            listEl.querySelector(".palette-loading") &&
            /\b(?:blhsd-(?:in|out)-|tf-[0-9]|profile\b)/i.test(input.value)) {
          e.preventDefault();
          return;
        }
        if (active >= 0 && current[active]) { e.preventDefault(); go(current[active]); }
      } else if (e.key === "Escape" && opts.onEscape) {
        opts.onEscape();
      }
    });
    // Native links handle taps, modified clicks and middle clicks. Enter on
    // the input navigates directly via go(), so it cannot fire both paths.
    function linkSelection(e) {
      if (e.defaultPrevented || (e.type === "auxclick" && e.button !== 1)) return;
      var link = e.target.closest && e.target.closest('a[role="option"]');
      if (link && link.id.startsWith(idPrefix)) {
        reportSelection(current[Number(link.id.slice(idPrefix.length))]);
      }
    }
    listEl.addEventListener("click", linkSelection);
    listEl.addEventListener("auxclick", linkSelection);
    listEl.addEventListener("click", function (e) {
      var ask = e.target.closest && e.target.closest("a[data-ask]");
      if (ask) {
        e.preventDefault();
        for (var i = 0; i < current.length; i++) if (current[i].ask) { go(current[i]); break; }
        return;
      }
      var a = e.target.closest && e.target.closest("a[data-exit]");
      if (!a) return;
      e.preventDefault();
      go({ exit: true });
    });
    // Mouse hover sets the active row so Enter stays predictable.
    listEl.addEventListener("mousemove", function (e) {
      var li = e.target.closest && e.target.closest(".palette-item");
      if (!li) return;
      var option = li.querySelector("[role=option]");
      var idx = option ? parseInt(option.id.slice(idPrefix.length), 10) : NaN;
      if (!isNaN(idx) && idx !== active) { selectedByUser = true; active = idx; syncActive(); }
    });

    return { render: render, cancel: _cancelDB, focus: function () { input.focus(); } };
  }

  // ---- global command palette (Ctrl/⌘-K) -----------------------------------
  function initPalette() {
    var backdrop = document.getElementById("cmdk");
    var input = document.getElementById("cmdkInput");
    var results = document.getElementById("cmdkResults");
    if (!backdrop || !input || !results) return;

    var ctrl = attach({
      input: input, results: results, showAllOnEmpty: true,
      onEscape: close
    });

    var releaseFocus = null;
    function open(q) {
      var text = typeof q === "string" ? q : "";
      if (!backdrop.hidden) { if (!text) return; }
      backdrop.hidden = false;
      document.body.classList.add("cmdk-open");
      if (btn) btn.setAttribute("aria-expanded", "true");
      backdrop.querySelector(".search-tools select").value = "all";
      input.value = text;
      ctrl.render();
      if (window.OfficeA11y) releaseFocus = OfficeA11y.open(backdrop, { initialFocus: input, onDismiss: close });
      input.focus();
    }
    openPalette = open;
    function close() {
      ctrl.cancel();
      backdrop.hidden = true;
      document.body.classList.remove("cmdk-open");
      if (btn) btn.setAttribute("aria-expanded", "false");
      if (releaseFocus) { releaseFocus(); releaseFocus = null; }
    }

    backdrop.addEventListener("mousedown", function (e) {
      if (e.target === backdrop) close();          // click outside the panel
    });

    var btn = document.getElementById("navSearchBtn");
    // The native form still opens /search if the palette fails to initialize.
    if (btn) {
      btn.setAttribute("aria-haspopup", "dialog");
      btn.setAttribute("aria-controls", "cmdk");
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-keyshortcuts", "Control+k Meta+k");
      btn.title = "Search (Ctrl K)";
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        open();
      });
    }
    var closeBtn = backdrop.querySelector(".palette-close");
    if (closeBtn) closeBtn.addEventListener("click", close);

    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
        e.preventDefault();
        backdrop.hidden ? open() : close();
        return;
      }
      if (e.key === "Escape" && !backdrop.hidden) { close(); return; }
      // "/" opens the palette unless the user is typing into a field.
      if (e.key === "/" && backdrop.hidden) {
        var t = e.target, tag = t && t.tagName;
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" ||
            (t && t.isContentEditable)) return;
        e.preventDefault();
        open();
      }
    });
  }

  // ---- landing-page inline box(es) -----------------------------------------
  function initInline() {
    var forms = document.querySelectorAll("form[data-search]");
    for (var i = 0; i < forms.length; i++) {
      (function (form) {
        var input = form.querySelector(".gsearch-input");
        var results = form.querySelector(".gsearch-results");
        if (!input || !results) return;
        // Viewport queries may force layout. Run this after parsing, rather
        // than pausing Home halfway through its content for an inline script.
        var mobileHint = form.closest("[data-search-mobile-placeholder]");
        if (mobileHint && window.matchMedia && window.matchMedia("(max-width:640px)").matches) {
          input.placeholder = mobileHint.dataset.searchMobilePlaceholder;
        }
        var ctrl = attach({ input: input, results: results, showAllOnEmpty: false,
                           scope: form.dataset.scope || "all" });
        form.classList.add("js");                   // lets CSS reveal the live list
        // Enter is handled by the engine (opens the active row); stop the GET
        // fallback from firing when JS is live.
        form.addEventListener("submit", function (e) { e.preventDefault(); });
        input.addEventListener("focus", function () { if (!results.children.length) ctrl.render(); });
      })(forms[i]);
    }
  }

  function initFullResults() {
    var filters = document.querySelector(".search-expanded .search-filters");
    if (!filters || !window.matchMedia) return;
    var phone = window.matchMedia("(max-width:640px)");
    function fitFilters() {
      // Keep keyboard focus visible when the window narrows.
      filters.open = !phone.matches || filters.contains(document.activeElement);
    }
    fitFilters();
    phone.addEventListener("change", fitFilters);
  }

  function init() { initPalette(); initInline(); initFullResults(); }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else { init(); }

  window.CSSSearch = { search: search, attach: attach, index: INDEX, looksLikeQuestion: looksLikeQuestion,
                       openPalette: function (q) { openPalette(q); } };
})();

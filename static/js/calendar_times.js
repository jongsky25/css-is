/* Shared by the quick-add sheet and the full form (refinement phase 5): the end time follows the
   start by an hour until the person sets it themselves, and the people being added are checked
   against what they already have then. The check only ever names items this person may see, and
   it never blocks saving. Text goes in with textContent. */
window.CalendarTimes = (function () {
  "use strict";
  function plusHour(v) {
    var m = /^(\d\d):(\d\d)$/.exec(v || "");
    if (!m) return "";
    var h = +m[1] + 1;
    return h > 23 ? "23:59" : (h < 10 ? "0" : "") + h + ":" + m[2];
  }
  function wire(form, exclude) {
    var start = form.elements.start_time, end = form.elements.end_time, date = form.elements.start_date;
    var box = form.querySelector("[data-overlaps]");
    if (!start || !end || start.readOnly) return;
    var auto = !end.value, timer = null, asked = 0;
    // The same quick-add form is reused. Discard the previous draft's override and pending checks.
    form.addEventListener("reset", function () {
      auto = !end.defaultValue;
      clearTimeout(timer);
      asked++;
      if (box) box.hidden = true;
    });
    end.addEventListener("input", function () { auto = !end.value; });
    function check() {
      if (!box) return;
      var mine = ++asked;
      var ids = Array.prototype.map.call(form.querySelectorAll("input[name=people]"), function (el) {
        return (el.type === "checkbox" && !el.checked) ? "" : el.value;
      }).filter(Boolean);
      if (!ids.length || !date.value || !start.value || !end.value || end.value <= start.value) { box.hidden = true; return; }
      var url = "/calendar/overlaps?date=" + encodeURIComponent(date.value) + "&start=" + encodeURIComponent(start.value) +
                "&end=" + encodeURIComponent(end.value) + "&exclude=" + encodeURIComponent(exclude() || "") +
                ids.slice(0, 60).map(function (id) { return "&people=" + encodeURIComponent(id); }).join("");
      fetch(url, { credentials: "same-origin", headers: { "Accept": "application/json" } })
        .then(function (r) { return r.ok ? r.json() : { overlaps: [] }; })
        .then(function (d) {
          if (mine !== asked) return;
          var rows = d.overlaps || [];
          box.hidden = !rows.length;
          box.textContent = rows.length ? "Already booked then: " + rows.map(function (o) {
            return o.names.join(", ") + " (" + o.title + ", " + o.when + ")";
          }).join("; ") + (d.more ? "; and " + d.more + " more" : "") + ". You can still save." : "";
        })
        .catch(function () { if (mine === asked) box.hidden = true; });
    }
    function soon() { clearTimeout(timer); timer = setTimeout(check, 350); }
    start.addEventListener("change", function () {
      if (auto && start.value) end.value = plusHour(start.value);
      soon();
    });
    end.addEventListener("change", soon);
    date.addEventListener("change", soon);
    form.addEventListener("change", function (ev) { if (ev.target && ev.target.name === "people") soon(); });
    return { check: soon };
  }
  return { wire: wire, plusHour: plusHour };
})();

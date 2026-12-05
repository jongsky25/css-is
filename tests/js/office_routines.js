const assert = require("node:assert/strict");
global.window = global;
require("../../static/js/office_routines.js");
const {activity} = OfficeRoutines;
const lunchStarts = new Set();
for (let id = 1; id <= 80; id++) {
  const seen = new Set();
  let lunch = 0, desk = 0;
  for (let minute = 480; minute < 1080; minute++) {
    const date = new Date(2026, 11, 7, 0, minute);
    const plan = activity(id, date);
    assert.deepEqual(plan, activity(id, date));
    seen.add(plan.label);
    if (plan.label === "Lunch") {
      if (!lunch) lunchStarts.add(minute);
      lunch++;
    }
    if (plan.spot === "desks") desk++;
  }
  assert(lunch >= 35 && lunch <= 50);
  assert(desk > 450, "Most of the day is spent working");
  for (const label of ["Lunch", "Social break", "Coffee break", "Morning coffee"]) assert(seen.has(label));
  assert.equal(activity(id, new Date(2026, 11, 7, 17)).spot, "desks");
}
assert(lunchStarts.size > 20, "Lunch departures are staggered");
console.log("80 full-day schedules passed");

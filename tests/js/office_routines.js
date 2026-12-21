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

const {interest,chooseBreak,topic} = OfficeRoutines;
const interests = new Set();
for (let id = 1; id <= 80; id++) {
  const profile = interest(id);
  assert.equal(interest(String(id)),profile, "DOM and event IDs must agree");
  interests.add(profile.key);
  const counts = {};
  for (let i=0; i<100; i++) {
    const [,station] = chooseBreak(profile,i/100);
    counts[station] = (counts[station] || 0)+1;
  }
  assert.equal(Object.keys(counts).length,4);
  assert(counts[profile.break] > 50);
  assert(profile.waveDelay >= 25 && profile.chatRange <= 32);
  const first = topic(profile);
  assert.equal(first,profile.lines);
  const second = topic(profile,first);
  assert.notDeepEqual(second,first);
  assert.equal(topic(profile,second),first);
}
assert.equal(interests.size,4);
console.log("Four companion interests, break choices and alternating topics passed");

const favorites = new Set();
for (let id = 1; id <= 4; id++) {
  const profile = interest(id);
  favorites.add(profile.seat);
  assert.equal(OfficeRoutines.tableTalk(profile,true,false)[2],profile.invitation);
  assert.equal(OfficeRoutines.tableTalk(profile,false,true)[0],"Happy birthday!");
}
assert.equal(favorites.size,4);

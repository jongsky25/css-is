// Curves may change the shape of a walk, but must preserve endpoints and clear the scenery.
const assert = require("node:assert/strict");
global.window = global;
require("../../static/js/office_terrain.js");
const {Terrain, distance} = window.OfficeTerrain;

for (const setting of ["office", "field", "leave", "cafe"]) {
  const world = new Terrain(setting);
  for (let i = 0; i < world.cells.length; i += 5) {
    for (let j = 1; j < world.cells.length; j += 7) {
      const start = world.cells[i], end = world.cells[j];
      const path = world.path(start, end, j % 2 ? .17 : -.17);
      const trip = setting + " " + i + " to " + j;
      assert(path.length && distance(path[0], start) < 1e-7, trip);
      assert(distance(path.at(-1), end) < 1e-7, trip);
      assert(path.every((p,k) => !k || world.clear(path[k-1],p)), trip);
    }
  }
}
// This diagonal just touches the lower left corner of the office video station at (65,30).
const office = new Terrain("office");
assert.equal(office.clear({x:62.5, y:80/3}, {x:67.5, y:100/3}), false);
for (const [machine, approach] of [[9.5,17],[90.5,83]]) {
  const goal = {x:approach,y:52};
  assert(!office.clear(goal,{x:machine,y:46}));
  const path = office.path({x:50,y:55},goal);
  assert.deepEqual(path.at(-1),goal);
}
for (const [x,exitX] of [[48.5,41],[59.5,65]]) {
  const approach = {x,y:83}, mat = {x,y:80}, exit = {x:exitX,y:82};
  assert.deepEqual(office.path({x:50,y:55},approach).at(-1),approach);
  assert(office.clear(approach,mat));
  assert(office.clear(mat,exit));
}
const windowStop = {x:53,y:25}, sill = {x:53,y:22.5};
assert.deepEqual(office.path({x:50,y:55}, windowStop).at(-1), windowStop);
assert(office.clear(windowStop,sill));
assert(office.clear(sill,{x:56,y:29}));

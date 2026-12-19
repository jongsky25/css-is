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
const office = new Terrain("office");
// A direct shortcut through the right glass panel must detour via the door.
assert(!office.clear({x:36,y:30}, {x:36,y:37}));
assert(office.clear({x:23,y:33}, {x:23,y:37}));
assert(office.clear({x:50,y:14}, {x:50,y:92}));
assert(!office.clear({x:62,y:70}, {x:73,y:70}));
assert(!office.clear({x:17,y:52}, {x:9,y:46}));
assert(!office.clear({x:86,y:80}, {x:86,y:70}));
for (const [name,cells] of Object.entries(office.areas)) assert(cells.length, name);

// A changed wall must not strand an arrival or stack two companions
// on the same narrow aisle. Each grid step spans 2.5% of the map width.
const starts = Object.values(office.starts).flat();
assert.equal(starts.length, 35);
for (const [i,start] of starts.entries()) {
  assert(office.cells.includes(start));
  for (const other of starts.slice(i+1)) {
    assert(Math.max(Math.abs(start.col-other.col), Math.abs(start.row-other.row)) >= 3);
  }
}
for (const [scene,area] of [["cafe","cafe"],["field","site"]]) {
  const world = new Terrain(scene);
  world.reserveStarts(area,world.areas[area]);
  assert(world.starts[area].length >= 35);
}

// Exercise the server's real waypoints, including timed exits and seasonal visits.
const goals = JSON.parse(process.argv[2] || "{}");
for (const [name,[x,y]] of Object.entries(goals)) {
  const goal = {x,y};
  const path = office.path({x:50,y:55},goal);
  assert.deepEqual(path.at(-1),goal,name);
  assert(path.every((p,i) => !i || office.clear(path[i-1],p)),name);
}
for (const [x,exitX,exitY] of [[32.5,29,91],[38.5,44,85]]) {
  assert(office.clear({x,y:87},{x,y:83}));
  assert(office.clear({x,y:83},{x:exitX,y:exitY}));
}
const windowStop = {x:53,y:25}, sill = {x:53,y:22.5};
assert.deepEqual(office.path({x:50,y:55}, windowStop).at(-1), windowStop);
assert(office.clear(windowStop,sill));
assert(office.clear(sill,{x:56,y:29}));

// Coordinates are percentages of the painted maps. A cell represents a companion's feet.
(() => {
  "use strict";
  const columns = 41, rows = 31;
  const paintings = {
    office: {
      outline: [[5,13],[95,13],[95,93],[5,93]],
      obstacles: [
        [4,12,11,19], [13,15,33,34], [35,12,41,20], [58,12,64,20], [65,12,88,30], [89,12,95,20],
        [20,38,40,58], [60,38,80,58], [5,62,12,73], [9,68,33,91], [34,86,42,95],
        [57,86,65,95], [77,61,95,83], [73,72,95,82], [72,82,87,92],
      ],
      areas: {desks:[7,34,93,68], conference:[7,16,49,36], lounge:[6,69,45,88], pantry:[64,64,94,90]},
    },
    field: {
      outline: [[44,18],[61,20],[87,21],[81,32],[85,44],[96,47],[95,51],[80,50],[79,63],
                [86,82],[76,90],[49,95],[23,88],[28,79],[25,62],[16,50],[20,38],[28,27],[43,24]],
      obstacles: [[64,8,85,20],[79,21,86,27],[65,71,81,80],[70,42,75,47],[31,50,39,55]],
      areas: {site:[17,27,85,91]},
    },
    leave: {
      outline: [[6,22],[24,28],[43,30],[66,28],[77,23],[91,43],[92,57],[85,72],[70,82],
                [59,94],[35,94],[24,79],[17,71],[17,56],[5,52]],
      obstacles: [[4,26,16,48],[7,19,22,31],[6,45,23,58],[72,22,95,42],[83,42,96,55],
                  [75,55,92,68],[69,76,96,95],[5,63,21,80],[6,82,32,95]],
      areas: {beach:[16,29,86,89]},
    },
  };
  function inside(x, y, polygon) {
    let result = false;
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
      const [ax, ay] = polygon[i], [bx, by] = polygon[j];
      if ((ay > y) !== (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax) result = !result;
    }
    return result;
  }
  const inBox = (p, [l,t,r,b]) => p.x >= l && p.x <= r && p.y >= t && p.y <= b;
  const distance = (a,b) => Math.hypot(a.x - b.x, (a.y - b.y) * .75);

  class Terrain {
    constructor(key) {
      const {outline, obstacles, areas} = paintings[key];
      this.areas = {};
      this.cells = [];
      const grid = new Map();
      for (let row = 0; row < rows; row++) {
        for (let col = 0; col < columns; col++) {
          const cell = {x:100 * col / (columns - 1), y:100 * row / (rows - 1), row, col, neighbours:[]};
          if (!inside(cell.x, cell.y, outline) || obstacles.some(box => inBox(cell, box))) continue;
          this.cells.push(cell);
          grid.set(row * columns + col, cell);
        }
      }
      for (const cell of this.cells) {
        const at = (dx,dy) => grid.get((cell.row + dy) * columns + cell.col + dx);
        for (const dy of [-1,0,1]) for (const dx of [-1,0,1]) {
          if ((!dx && !dy) || (dx && dy && !(at(dx,0) && at(0,dy)))) continue;
          if (at(dx,dy)) cell.neighbours.push(at(dx,dy));
        }
      }
      // Furniture can enclose a pocket of floor. Only spawn where the central aisle can reach.
      const accessible = new Set([this.nearest({x:50,y:50})]);
      for (const cell of accessible) for (const next of cell.neighbours) accessible.add(next);
      this.cells = this.cells.filter(cell => accessible.has(cell));
      for (const [name,box] of Object.entries(areas)) this.areas[name] = this.cells.filter(p => inBox(p,box));
    }

    nearest(point, cells = this.cells) {
      return cells.reduce((best,p) => distance(p,point) < distance(best,point) ? p : best);
    }

    // Spread the resting places across open ground, even with many offline colleagues.
    place(area, occupied, seed) {
      const choices = this.areas[area];
      let best = choices[0], high = -1;
      for (let i = 0; i < choices.length; i++) {
        const p = choices[(i + seed) % choices.length];
        let space = 100;
        for (const other of occupied) space = Math.min(space,distance(p,other));
        if (space > high) { high = space; best = p; }
      }
      return best;
    }

    path(from, to) {
      const start = this.nearest(from);
      const queue = [start], via = new Map([[start,null]]);
      for (let i = 0; i < queue.length && !via.has(to); i++) {
        for (const next of queue[i].neighbours) {
          if (!via.has(next)) { via.set(next,queue[i]); queue.push(next); }
        }
      }
      if (!via.has(to)) return [];
      const path = [];
      for (let p = to; p; p = via.get(p)) path.push(p);
      return path.reverse();
    }
  }
  window.OfficeTerrain = {Terrain, distance};
})();

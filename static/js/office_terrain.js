// Coordinates are percentages of the painted maps. A cell represents a companion's feet.
(() => {
  "use strict";
  const columns = 41, rows = 31;
  // Standing room excludes controls and the space a head occupies above
  // the feet. Paths and deliberate clicks still use all reachable cells.
  const paintings = {
    office: {
      outline: [[5,13],[95,13],[95,93],[5,93]],
      obstacles: [
        // Glass meeting suite. Its only door opens between the two front panels.
        [4,12,9,33], [39,12,40.5,34.8], [5,34,17.9,35], [29.3,34,40,35],
        [13,15,33,32], [35,12,39,20], [58,12,64,26], [65,12,95,28], [73,28,87,35],
        [5,42,14,53], // Print cabinet
        [19,38,41,59.5], [57,38,79,59.5],
        [5,65,23,85], [23,65,26,73], // Lounge
        [26.5,63,43,76], [31,88,39,95], [57,86,65,95], // Exercise rack and entry plants
        [64,62,95,78.5], [68,81,85,89], // Pantry counter, fridge and island
      ],
      // Preferred starting cells (column, row) in the aisles beside each
      // zone. The room rectangles alone include seats, lanterns and screens.
      starts: {
        desks:[[22,9],[34,15],[6,16],[27,10],[17,11],[37,11],[17,18],[31,11],
               [22,18],[22,14],[27,18],[37,14],[17,14],[31,18],[34,12],[25,21]],
        conference:[[4,5],[14,7],[17,6],[21,6]],
        lounge:[[6,27],[3,19],[10,23],[8,19],[18,21],[14,24]],
        pantry:[[37,27],[27,24],[33,24],[37,24],[28,27]],
        gym:[[18,27],[22,24],[21,21],[22,27]],
      },
      // Leave headroom for a full tap target on compact maps, even behind the glass.
      areas: {gym:[27,77,44,87], desks:[7,35,93,61], conference:[10,16,38,34], lounge:[6,60,26,90], pantry:[64,77,94,93]},
    },
    cafe: {
      outline: [[8,27],[92,27],[92,91],[8,91]], obstacles: [[27,48,75,61]], areas: {cafe:[17,34,88,87]},
      keepClear: [[29,60,73,69],[73,65,88,88]], // Laptops and side chair
    },
    field: {
      outline: [[44,18],[61,20],[87,21],[81,32],[85,44],[96,47],[95,51],[80,50],[79,63],
                [86,82],[76,90],[49,95],[23,88],[28,79],[25,62],[16,50],[20,38],[28,27],[43,24]],
      obstacles: [[64,8,85,20],[79,21,86,27],[65,71,81,80],[70,42,75,47],[31,50,39,55],
                  [41,49,47,53],[58,67,65,71],[64,30,71,34]],
      areas: {site:[17,27,85,91]},
      // Jeep and house, upper bed, coffee, striped chair, map and lower bed.
      keepClear: [[48,15,77,30],[74,20,92,41],[61,25,75,47],[37,45,51,65],
                  [55,63,69,84],[60,68,79,91]],
    },
    leave: {
      outline: [[6,22],[24,28],[43,30],[66,28],[77,23],[91,43],[92,57],[85,72],[70,82],
                [59,94],[35,94],[24,79],[17,71],[17,56],[5,52]],
      obstacles: [[4,26,16,48],[7,19,22,31],[6,45,23,58],[72,22,95,42],[83,42,96,55],
                  [75,55,92,68],[69,76,96,95],[5,63,21,80],[6,82,32,95],
                  [30,56,37,60],[60,48,67,52],[45,72,52,76],
                  [33.5,37,54.5,61]], // Allow room for companions’ bodies above their feet around the BBQ.
      areas: {beach:[16,29,86,91]},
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

  // Compare the rectangular footprints of 6:7 sprites on a 4:3 painting.
  const standingGap = (a,b) => Math.max(Math.abs(a.x-b.x), Math.abs(a.y-b.y) * .75 * 6/7);

  const mix = (a, b, t) => ({x:a.x + (b.x-a.x)*t, y:a.y + (b.y-a.y)*t});
  // Treat near-collinear corners consistently when a rounded path splits a segment.
  function side(a,b,p) {
    const cross = (b.x-a.x)*(p.y-a.y) - (b.y-a.y)*(p.x-a.x);
    return Math.abs(cross) < 1e-8 ? 0 : Math.sign(cross);
  }
  function intersects(a,b,c,d) {
    if (Math.min(a.x,b.x) > Math.max(c.x,d.x) || Math.max(a.x,b.x) < Math.min(c.x,d.x) ||
        Math.min(a.y,b.y) > Math.max(c.y,d.y) || Math.max(a.y,b.y) < Math.min(c.y,d.y)) return false;
    return side(a,b,c)*side(a,b,d) <= 0 && side(c,d,a)*side(c,d,b) <= 0;
  }

  // The renderer travels these short chords, so test the actual curve against the painting.
  function curve(start, control, end) {
    const samples = [];
    for (let i = 1; i <= 8; i++) {
      const t = i / 8;
      samples.push(mix(mix(start,control,t), mix(control,end,t), t));
    }
    return samples;
  }

  class Terrain {
    constructor(key) {
      const {outline, obstacles, areas, keepClear = [], starts} = paintings[key];
      this.edges = [];
      const rectangles = obstacles.map(([l,t,r,b]) => [[l,t],[r,t],[r,b],[l,b]]);
      for (const boundary of [outline,...rectangles]) {
        const points = boundary.map(([x,y]) => ({x,y}));
        points.forEach((p,i) => this.edges.push([p,points[(i+1) % points.length]]));
      }
      this.starts = {};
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
          const next = at(dx,dy);
          if (next && this.clear(cell,next)) cell.neighbours.push(next);
        }
      }
      // Furniture can enclose a pocket of floor. Only spawn where the central aisle can reach.
      const accessible = new Set([this.nearest({x:50,y:50})]);
      for (const cell of accessible) for (const next of cell.neighbours) accessible.add(next);
      this.cells = this.cells.filter(cell => accessible.has(cell));
      for (const [name,box] of Object.entries(areas)) {
        if (starts) this.starts[name] = starts[name].map(([x,y]) => grid.get(y * columns + x)).filter(p => accessible.has(p));
        this.areas[name] = this.cells.filter(p => inBox(p,box) && !keepClear.some(region => inBox(p,region)));
      }
    }

    // With more than 25 companions the last few can get boxed in.
    // Reserve centers three grid steps apart before distributing the roster.
    reserveStarts(area, cells) {
      const starts = [];
      for (const p of cells) {
        if (!starts.some(q => Math.abs(q.col-p.col) < 3 && Math.abs(q.row-p.row) < 3)) starts.push(p);
      }
      this.starts[area] = starts;
    }

    nearest(point, cells = this.cells) {
      return cells.reduce((best,p) => distance(p,point) < distance(best,point) ? p : best);
    }

    // Spread the resting places across open ground, even with many offline colleagues.
    place(area, occupied, seed, choices = this.areas[area]) {
      const gap = area === "cafe" || area === "site" ? standingGap : distance;
      let best = choices[0], high = -1;
      for (let i = 0; i < choices.length; i++) {
        const p = choices[(i + seed) % choices.length];
        let space = 100;
        for (const other of occupied) space = Math.min(space,gap(p,other));
        if (space > high) { high = space; best = p; }
      }
      return best;
    }

    clear(a,b) {
      return !this.edges.some(([c,d]) => intersects(a,b,c,d));
    }

    path(from, to, bend = 0) {
      if (this.clear(from,to)) {
        if (!bend || distance(from,to) < 3) return [from,to];
        const middle = mix(from,to,.5);
        middle.x -= (to.y-from.y) * .75 * bend;
        middle.y += (to.x-from.x) / .75 * bend;
        const arc = [from,...curve(from,middle,to)];
        return arc.every((p,i) => !i || this.clear(arc[i-1],p)) ? arc : [from,to];
      }
      let start = this.nearest(from);
      if (!this.clear(from,start)) {
        const reachable = this.cells.filter(p => this.clear(from,p));
        if (!reachable.length) return [];
        start = this.nearest(from,reachable);
      }
      // A clicked point may lie between grid cells. Route via its nearest visible cell.
      const end = to.neighbours ? to : this.nearest(to);
      if (end !== to && !this.clear(end,to)) return [];
      const queue = [start], via = new Map([[start,null]]);
      for (let i = 0; i < queue.length && !via.has(end); i++) {
        for (const next of queue[i].neighbours) {
          if (!via.has(next)) { via.set(next,queue[i]); queue.push(next); }
        }
      }
      if (!via.has(end)) return [];
      const path = [];
      for (let p = end; p; p = via.get(p)) path.push(p);
      path.reverse();
      if (end !== to) path.push(to);
      const corners = [from];
      for (let i = 0; i < path.length;) {
        let last = path.length - 1;
        while (last > i && !this.clear(corners[corners.length-1],path[last])) last--;
        corners.push(path[last]);
        i = last + 1;
      }

      const route = [from];
      for (let i = 1; i < corners.length-1; i++) {
        const turn = corners[i], before = corners[i-1], after = corners[i+1];
        const incoming = distance(before,turn), outgoing = distance(turn,after);
        if (incoming < .01 || outgoing < .01) continue;
        const trim = Math.min(2.8, incoming*.42, outgoing*.42);
        const entry = mix(turn,before,trim/incoming), exit = mix(turn,after,trim/outgoing);
        const arc = [entry,...curve(entry,turn,exit)];
        if (arc.every((p,j) => !j || this.clear(arc[j-1],p))) route.push(...arc);
        else route.push(turn);
      }
      route.push(to);
      return route;
    }
  }
  window.OfficeTerrain = {Terrain, distance};
})();

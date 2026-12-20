"use strict";

// A new player samples five common shots. Later sets isolate a single
// incoming shot, with an independent pace for each kind of ball.
const picklePaces = ["Easy", "Match", "Fast"];

function pickleAdaptiveDrill(kind, level) {
  const balls = {
    serve:{style:"serve", flightMs:1520},
    drive:{style:"drive", flightMs:1200},
    dink:{style:"dink", target:"short", flightMs:1480},
    lob:{style:"lob", target:"high", flightMs:1740},
    smash:{style:"smash", source:"high", flightMs:980},
    normal:{style:"normal", flightMs:1420},
    feed:{style:"normal", target:"volley", source:"volley", net:true, receiver_net:true,
      kitchen:true, flightMs:1300}
  };
  const gauntlet = kind === "gauntlet";
  const order = gauntlet ? Object.keys(balls) : kind ? Array(5).fill(kind) :
    ["serve", "drive", "dink", "lob", "smash"];
  if (gauntlet) {
    // Shuffle once per run so pausing or redrawing never changes the next ball.
    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
  }
  const lanes = [[0,-1,0,1,0], [-1,1,0,-1,1,0,-1], [1,-1,1,0,-1]][level];
  const direction = Math.random() < .5 ? 1 : -1;
  const results = [];
  let hits = 0;
  const plan = order.map((name, i) => {
    const shot = balls[name];
    return {...shot, lane:lanes[i] * direction, rally:name === "serve" || name === "feed" ? 0 : 1,
      flightMs:shot.flightMs + [260, 0, -180][level], extra:level === 0 ? 60 : 0};
  });
  function feed() {
    const i = results.length, ball = plan[i];
    const type = order[i];
    const label = type === "normal" ? "Return" : type[0].toUpperCase() + type.slice(1);
    const goal = kind ? label + " · " + picklePaces[level] : label;
    return {number:i + 1, total:order.length, hits, goal, target:0, startNet:!!ball.receiver_net, ball};
  }
  function judge(input) {
    const ok = !!input?.perfect;
    if (ok) hits++;
    results.push({type:order[results.length], incoming:plan[results.length], grade:input?.play.quality});
    const message = !input ? "Watch the ring" : ok ? "Perfect!" :
      Math.round(Math.abs(input.delta)) + " ms " + (input.delta < 0 ? "early" : "late");
    return {hits, total:order.length, ok, message, complete:results.length === order.length};
  }
  return {feed, judge, kind, level, results};
}

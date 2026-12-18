"use strict";

// The room supplies the day's sequence. Local timing keeps network latency
// out of the contact window. Only a completed set goes to the leaderboard.
function pickleDailyBoss(roster, start, weekly, career) {
  const $ = id => document.getElementById(id);
  const dialog = $("gy-dboss"), play = $("gy-dboss-play"), loading = $("gy-dboss-loading");
  const rules = {
    turbo:["Turbo", "Every shot arrives 260 ms faster. Get ready early."],
    curve:["Side spin", "Every ball bends sideways. Watch the landing ring."],
    accelerate:["Speed up", "Each shot arrives 60 ms sooner than the last."],
    cross:["Crosscourt", "Aim for the corner opposite the incoming ball."]
  };
  const shots = {
    fox:{style:"drive", target:"deep", spin:"top"},
    frog:{style:"dink", target:"short", spin:"back"},
    owl:{style:"lob", target:"high", spin:"back"}
  };
  const thresholds = [8, 14, 20];
  const rank = score => thresholds.filter(value => score >= value).length;
  const medal = score => ["", "Bronze", "Silver", "Gold"][rank(score)];
  const opponent = spec => roster.find(item => item.kind === spec.boss);
  let run, attempts, points, rollover, requestId = 0;

  async function request(body) {
    const response = await fetch("/office/gym/daily-boss", {
      method:body ? "POST" : "GET", credentials:"same-origin", cache:"no-store",
      headers:{"Content-Type":"application/json"}, body:JSON.stringify(body),
      signal:AbortSignal.timeout(8000)
    });
    if (!response.ok) throw Error("Unavailable");
    return response.json();
  }
  function showBoard(spec) {
    const boss = opponent(spec);
    $("gy-dboss-card").dataset.boss = boss.kind;
    $("gy-dboss-art").innerHTML = boss.art;
    $("gy-dboss-day").textContent = new Date(spec.day + "T00:00:00").toLocaleDateString("en-US",
      {weekday:"short", month:"short", day:"numeric"});
    $("gy-dboss-name").textContent = boss.name;
    $("gy-dboss-rule").textContent = boss.shot + " · " + rules[spec.rule][0];
    $("gy-dboss-tip").textContent = rules[spec.rule][1];
    const best = spec.mine;
    $("gy-dboss-best").textContent = best ?
      "You · #" + best.rank + " · " + best.score + "/24 " + medal(best.score) : "Play to set your score";
    const list = $("gy-dboss-board");
    list.replaceChildren(...spec.leaders.map(row => {
      const li = document.createElement("li"), name = document.createElement("span"), badge = document.createElement("b");
      name.textContent = row.me ? "You" : row.pet;
      badge.textContent = medal(row.score);
      badge.dataset.medal = rank(row.score);
      if (row.me) li.setAttribute("aria-current", "true");
      li.append("#" + row.rank, name, badge, String(row.score));
      return li;
    }));
    if (!list.children.length) list.textContent = "No scores yet today.";
    rollover = setTimeout(() => { if (dialog.open) open(); }, spec.reset_seconds * 1000 + 100);
    play.onclick = () => launch(spec.day);
    play.disabled = false;
    $("gy-dboss-body").hidden = false;
    loading.hidden = true;
  }
  function unavailable() {
    $("gy-dboss-body").hidden = true;
    loading.hidden = false;
    loading.textContent = "Challenge unavailable. Check your connection or reload for a new day.";
    $("gy-dboss-reload").hidden = false;
  }
  async function open() {
    clearTimeout(rollover);
    $("gy-records").close();
    const id = ++requestId;
    $("gy-dboss-body").hidden = $("gy-dboss-reload").hidden = true;
    loading.hidden = false;
    loading.textContent = "Loading today’s boss…";
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    try {
      const spec = await request();
      if (dialog.open && requestId === id) showBoard(spec);
    } catch {
      if (dialog.open && requestId === id) unavailable();
    }
  }
  $("gy-dboss-open").onclick = $("gy-dboss-reload").onclick = open;
  $("gy-dboss-close").onclick = () => dialog.close();

  async function launch(day) {
    clearTimeout(rollover);
    const id = ++requestId;
    play.disabled = true;
    try {
      const spec = await request({action:"start", day});
      if (requestId !== id || !dialog.open) return;
      run = spec;
      attempts = [];
      points = 0;
      dialog.close();
      const boss = opponent(run);
      start({title:boss.name + " · " + rules[run.rule][0], boss, drill:api});
    } catch {
      if (dialog.open && requestId === id) unavailable();
    }
  }
  function feed() {
    const i = attempts.length, boss = opponent(run), target = run.targets[i];
    $("gy-court-panel").dataset.boss = boss.kind;
    const ball = {...shots[boss.kind], lane:run.lanes[i], flightMs:run.times[i], signature:boss.shot};
    if (run.rule === "curve") ball.spin = "side";
    return {number:i+1, total:run.targets.length, hits:points, target, ball,
      goal:target < 0 ? "Aim left" : "Aim right"};
  }
  function judge(input) {
    const aimed = input?.lane === run.targets[attempts.length];
    const gain = input ? 1 + Number(aimed) + Number(input.perfect) : 0;
    points += gain;
    attempts.push(input ? {lane:input.lane, offset:Math.ceil(Math.abs(input.delta))} : null);
    const message = !input ? "Miss · Watch the ring" : (input.perfect ? "Perfect" : "Return") +
      (aimed ? " · On target" : "") + " +" + gain;
    const mark = ["gy-missed", "gy-return", "gy-good", "gy-bullseye"][gain];
    return {message, mark, ok:gain > 0, hits:points, complete:attempts.length === run.targets.length};
  }
  async function finish() {
    const current = run;
    const summary = $("gy-summary"), badge = $("gy-signature-medal");
    const onTarget = attempts.filter((shot, i) => shot?.lane === run.targets[i]).length;
    const perfect = attempts.filter(shot => shot?.offset <= 88).length;
    const result = opponent(run).name + " · " + points + "/24";
    $("gy-dboss-detail").textContent = onTarget + " on target · " + perfect + " Perfect";
    $("gy-dboss-detail").hidden = false;
    $("gy-winner").textContent = medal(points) || "Challenge complete";
    badge.toggleAttribute("hidden", !rank(points));
    badge.dataset.rank = rank(points);
    summary.textContent = result + " · Posting score…";
    $("gy-again").textContent = "Daily leaderboard";
    $("gy-again").onclick = open;
    $("gy-reselect").hidden = true;
    try {
      const {mine, weekly:credit} = await request({action:"finish", token:run.token, shots:attempts});
      if (credit) career.updateWeekly(credit.peak, mine.score);
      if (current !== run) return;
      summary.textContent = result + " · Best " + mine.score + " · Rank #" + mine.rank;
      if (credit) weekly.offer(credit);
    } catch {
      if (current === run) summary.textContent = result + " · Check leaderboard for score";
    }
  }
  function reset() {
    requestId++;
    clearTimeout(rollover);
    $("gy-dboss-detail").hidden = true;
    dialog.close();
    run = null;
  }
  const api = {thresholds, open, feed, judge, finish, reset, status:() => points + "/24 points"};
  return api;
}

"use strict";

// The server supplies the office wall clock. Use UTC arithmetic on that clock
// so calendar days don't depend on the phone's time zone.
function pickleOfficeClock(refresh) {
  const $ = id => document.getElementById(id);
  const dayMs = 86400000;
  const office = Date.parse($("gym").dataset.officeNow + "Z");
  const offset = Number.isFinite(office) ? office - Date.now() : 0;
  const now = () => Date.now() + offset;
  const day = () => Math.floor(now() / dayMs);
  const dateLabel = new Intl.DateTimeFormat("en", {month:"short", day:"numeric", timeZone:"UTC"});

  function scheduleReset() {
    setTimeout(() => {
      refresh();
      scheduleReset();
    }, dayMs - now() % dayMs + 50);
  }
  scheduleReset();
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) refresh();
  });

  return {day, label:d => dateLabel.format(d * dayMs)};
}

function pickleDaily(menu, styles, refresh) {
  const $ = id => document.getElementById(id);
  const {day, label} = pickleOfficeClock(refresh);
  // Keep the established daily rotation stable as optional drills are added.
  const targets = {timing:4, aim:6, touch:5, smash:6};
  const exercises = [...document.querySelectorAll("#gy-drills input")].filter(el => el.value in targets);
  const cards = [...$("gy-daily").querySelectorAll(".gy-mission")];

  // Each choice rotates independently. All difficulties share the same board.
  let board, boardDay;
  function goals(today) {
    if (boardDay === today) return board;
    const exercise = exercises[today % exercises.length];
    const opponent = styles[today % styles.length];
    const target = targets[exercise.value];
    const matches = [
      ["Make 12 returns", 12, r => r.returns],
      ["Win 2 matches", 2, r => Number(r.won)],
      ["Reach an 8-shot rally", 8, r => r.best, true],
      ["Hit 6 perfect shots", 6, r => r.perfect],
      ["Finish 3 matches", 3, () => 1],
    ];
    const [title, total, count, best] = matches[today % matches.length];
    boardDay = today;
    board = [
      {title:exercise.parentElement.querySelector("strong").textContent,
        hint:target + " on target across drills", total:target, xp:10,
        score:r => r.exercise === exercise.value ? r.hits : 0,
        play:() => menu.open(true, undefined, exercise.value)},
      {title, hint:"Solo or live matches", total, xp:15,
        score:r => r.returns ? count(r) : 0, best,
        play:() => menu.open(false)},
      {title:"Beat " + opponent.textContent, hint:"Solo · Any difficulty", total:1, xp:20,
        score:r => Number(r.won && r.style === opponent.value),
        play:() => menu.open(false, opponent.value)},
    ];
    return board;
  }

  function restore(saved) {
    const today = day();
    const valid = n => Number.isSafeInteger(n) && n >= 0;
    const last = valid(saved?.last) && saved.last <= today ? saved.last : 0;
    const streak = last >= today - 1 && valid(saved?.streak) ? saved.streak : 0;
    const scores = goals(today).map(({total}, i) => {
      const score = saved?.day === today ? saved.scores?.[i] : 0;
      return valid(score) ? Math.min(total, score) : 0;
    });
    return {day:today, scores, last, streak, best:valid(saved?.best) ? saved.best : 0};
  }

  function credit(daily, result) {
    let bonus = 0;
    goals(daily.day).forEach((goal, i) => {
      const previous = daily.scores[i];
      if (previous === goal.total) return;
      const points = goal.score(result);
      daily.scores[i] = goal.best ? Math.min(goal.total, Math.max(previous, points)) :
        Math.min(goal.total, previous + points);
      if (daily.scores[i] === goal.total) bonus += goal.xp;
    });
    if (bonus && daily.last !== daily.day) {
      daily.last = daily.day;
      daily.streak++;
      daily.best = Math.max(daily.best, daily.streak);
    }
    return bonus;
  }

  function draw(daily) {
    let done = 0;
    goals(daily.day).forEach((goal, i) => {
      const card = cards[i], score = daily.scores[i], complete = score === goal.total;
      if (complete) done++;
      card.querySelector("strong").textContent = goal.title;
      card.querySelector("small").textContent = goal.hint;
      card.querySelector("b").textContent = "+" + goal.xp + " XP";
      card.querySelector("i").style.width = 100 * score / goal.total + "%";
      card.querySelector(".gy-mission-count").textContent = complete ? "✓ Done" : score + "/" + goal.total;
      card.classList.toggle("gy-complete", complete);
      card.onclick = () => {
        if (day() !== daily.day) { refresh(); return; }
        $("gy-records").close();
        goal.play();
      };
    });
    $("gy-daily-count").textContent = $("gy-daily-score").textContent = done + "/" + cards.length;
    $("gy-daily-open").classList.toggle("gy-complete", done === cards.length);
    $("gy-streak").textContent = daily.streak ? daily.streak + "-day streak" : "Start a streak";
    $("gy-best-streak").textContent = "Best " + daily.best;
    $("gy-daily-help").textContent = done === cards.length ?
      "All three complete! You earned 45 bonus XP today." :
      "Choose a goal to play. Finish matches and drills to earn bonus XP.";
    $("gy-daily-reset").textContent = label(daily.day) + " · Resets at midnight, office time";
  }
  return {restore, draw, credit};
}

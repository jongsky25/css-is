// Ambient routines use the viewer's local clock; they never change live presence.
(() => {
  "use strict";
  function activity(id, date) {
    const seed = Math.abs(Number(id)) || 1;
    const minute = date.getHours()*60 + date.getMinutes() + date.getSeconds()/60;
    const within = (start, duration) => minute >= start && minute < start + duration;
    if (within(720 + (seed*17 % 41) - 20, 35 + seed % 16)) return {spot:"pantry", label:"Lunch"};
    if (within(540 + seed % 25, 7)) return {spot:"pantry", label:"Morning coffee"};
    if (seed % 3 === 0 && within(600 + seed % 4*15, 18))
      return {spot:"conference", label:"Meeting"};
    if (within(825 + seed % 4*20 + seed % 5, 8 + seed % 5))
      return {spot:"lounge", label:"Social break"};
    if (within(900 + seed % 45, 6)) return {spot:"pantry", label:"Coffee break"};
    return {spot:"desks", label:"Desk time"};
  }
  window.OfficeRoutines = {activity};
})();

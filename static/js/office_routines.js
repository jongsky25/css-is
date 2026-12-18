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
  // These are fictional companion interests. A stable slot keeps them the
  // same across reloads, roster changes and viewers without saving a setting.
  const pickleball = ["One more game?", "Pickleball?", "Just a quick one.", "Best of three?", "You’re on!", "I’ll keep score.", "Let’s play!"];
  const interests = [
    {key:"reader", seat:"computer-window", invitation:"One more page?", name:"Bookworm", hint:"Flips through a pocket book and heads for the bookshelf.",
     break:"bookshelf", reach:2, chatRange:23, waveDelay:38, deskPace:1.12,
     lines:["One last page…", "You said that.", "There’s a twist!", "No spoilers!", "Just a hint?", "Not a word!", "Lips sealed."]},
    {key:"music", seat:"computer-west", invitation:"A little music?", name:"Music lover", hint:"Sways to a tune and likes a quiet spot on the sofa.",
     break:"sofa", reach:1.4, chatRange:28, waveDelay:31, deskPace:1.06,
     lines:["Hear that tune?", "Which one?", "Da da dum…", "Oh, that one!", "It’s catchy.", "Now I’m humming!", "Duet?"]},
    {key:"social", seat:"computer", invitation:"Tara, kape?", name:"Social butterfly", hint:"Sends little hearts and looks for company in the pantry.",
     break:"coffee", reach:1.1, chatRange:32, waveDelay:25, deskPace:1,
     lines:["Break soon?", "I hope so!", "I brought snacks.", "Enough to share?", "A whole bag!", "Save me one?", "Two for you!"]},
    {key:"player", seat:"computer-east", invitation:"Game later?", name:"Pickleball fan", hint:"Bounces a ball and takes longer strolls between games.",
     break:"tv", reach:.72, chatRange:30, waveDelay:28, deskPace:.94,
     lines:pickleball},
  ];
  const breaks = {
    coffee:["pantry","coffee","Coffee break"], bookshelf:["lounge","bookshelf","Browsing books"],
    tv:["desks","tv","Watching TV"], sofa:["lounge","sofa","Reading"]
  };

  function interest(id) {
    return interests[Math.abs(Number(id)) % interests.length];
  }

  // Half of unscheduled breaks favor a hobby. Keep every other option possible.
  function chooseBreak(profile,roll) {
    if (roll < .5) return breaks[profile.break];
    return roll < .65 ? breaks.coffee : roll < .78 ? breaks.bookshelf : roll < .88 ? breaks.tv : breaks.sofa;
  }

  const smallTalk = [
    ["Hear that?", "A bird?", "Two of them!", "One’s singing.", "One’s trying.", "Ha, like me!", "Encore!"],
    ["Quick question…", "Go on!", "Tea or coffee?", "Depends.", "On what?", "Got cookies?", "Of course!"],
    ["Nice breeze!", "Feels good.", "Look up there!", "That cloud?", "Looks like a cat.", "With wings!", "I see it now!"],
    pickleball,
  ];

  function topic(profile,previous) {
    // Alternate favorite topics and ordinary small talk without back-to-back repeats.
    if (profile && previous !== profile.lines) return profile.lines;
    const choices = smallTalk.filter(lines => lines !== previous);
    return choices[Math.floor(Math.random()*choices.length)];
  }

  function tableTalk(profile,coffee,birthday) {
    if (birthday) return ["Happy birthday!", "Salamat!", "Make a wish!", "Done!"];
    const intro = coffee ? ["Good coffee?", "Just right!"] : ["Kain tayo!", "Looks good!"];
    return [...intro,profile.invitation,"Count me in!"];
  }

  window.OfficeRoutines = {activity,interest,chooseBreak,topic,tableTalk};
})();

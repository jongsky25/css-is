"use strict";

// The result owns the animation. Manual replays return to the final pose.
function pickleVictory() {
  const $ = id => document.getElementById(id);
  const result = $("gy-result"), stage = $("gy-victory"), pet = $("gy-victory-pet");
  const ribbon = $("gy-comeback"), streamers = $("gy-streamers");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  // Each pose is [horizontal travel %, height %, tilt in degrees, stretch].
  const moves = {
    cat:       [[0,0,-8,.88], [-5,17,-12], [4,1,9,.93], [0,5,2]],
    dog:       [[-6,6,-9], [6,0,9,.9], [-5,17,-6], [5,0,7,.94], [-2,5,-5]],
    rabbit:    [[0,0,0,.82], [-4,12,-7], [0,0,0,.86], [4,21,6], [0,0,0,.9]],
    bird:      [[-8,11,-8], [-4,5,-4], [4,19,5], [8,12,8], [4,16,5]],
    bat:       [[-12,10,-26], [-7,18,-12], [10,14,22], [6,5,14]],
    owl:       [[0,0,18], [0,0,-16], [0,10,-4], [0,0,0,.94]],
    turtle:    [[0,0,0,.84], [0,0,0,.86], [-4,3,-7,1.06], [3,2,6]],
    fish:      [[-10,2,-16], [-6,10,-4], [7,8,12], [10,1,8]],
    dolphin:   [[-11,0,-18], [-8,15,-22], [1,21,-2], [10,11,21], [8,0,12]],
    plant:     [[0,0,-12], [0,0,11], [0,0,-5], [0,0,3]],
    cactus:    [[-4,0,-10], [-4,7,-10], [4,0,10], [4,7,10]],
    bonsai:    [[0,0,0,.92], [0,0,9,.93], [0,0,9,.93], [0,0,-3,1.02]],
    sunflower: [[0,0,-18], [0,0,0,1.08], [0,0,18], [0,0,0,1.06]],
    fern:      [[0,0,8,.94], [0,0,-10,1.04], [0,0,8], [0,0,-6], [0,0,4]],
    mushroom:  [[0,0,0,.8], [0,8,5,1.08], [0,0,-7,.88], [0,3,4,1.03]],
    succulent: [[0,0,0,.93], [0,0,-6,1.04], [0,0,0,.96], [0,0,4]]
  };
  const partner = $("gy-victory-partner");
  let lineup;
  const animations = new Set();
  function animate(node, frames, duration, delay = 0) {
    const animation = node.animate(frames, {duration, delay, fill:"backwards"});
    animations.add(animation);
    animation.onfinish = () => {
      animations.delete(animation);
      if (node.parentElement === streamers) node.remove();
    };
  }
  function stop() {
    for (const animation of animations) animation.cancel();
    animations.clear();
    streamers.replaceChildren();
  }
  function reset() {
    stop();
    stage.hidden = ribbon.hidden = partner.hidden = true;
    lineup = null;
    partner.replaceChildren();
    delete result.dataset.victory;
  }
  reduced.addEventListener("change", stop);
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  new MutationObserver(() => { if (result.hidden) stop(); }).observe(result, {attributeFilter:["hidden"]});

  function confetti(count) {
    const colors = ["#ffda48", "#ff7ba6", "#a48aff", "#5fffe0", "#fffad1"];
    for (let i = 0; i < count; i++) {
      const piece = document.createElement("i");
      const side = i % 2 ? -1 : 1, reach = 12 + (i * 17 % 39), height = 45 + (i * 19 % 49);
      piece.style.background = colors[i % colors.length];
      streamers.append(piece);
      // Sample a ballistic arc, then tumble as the paper falls out of view.
      const frames = Array.from({length:13}, (_, k) => {
        const t = k / 12;
        const x = side * (42 - reach * t), y = 83 - 4 * height * t * (1 - t) + 25 * t;
        return {left:x + 50 + "%", top:y + "%", opacity:Math.min(1, (1-t)*4),
          transform:"rotate(" + (i*37 + side*t*620) + "deg) scaleY(" + Math.cos(t*10 + i) + ")"};
      });
      animate(piece, frames, 1050 + i%7*72, 180 + i%4*55);
    }
  }
  function crop(svg) {
    const {x,y,width,height} = svg.getBBox();
    if (width && height) {
      svg.setAttribute("viewBox", [x-3, y-3, width+6, height+6].join(" "));
      svg.setAttribute("preserveAspectRatio", "xMidYMax meet");
    }
  }
  function show(deficit = 0, title = false, teammate = null) {
    reset();
    const comeback = deficit >= 2;
    $("gy-victory-cup").querySelector("use").setAttribute("href", title === "live" ? "#gy-prize-live" : "#gy-prize-cup");
    result.dataset.victory = title ? "title" : comeback ? "comeback" : "win";
    ribbon.hidden = !comeback;
    ribbon.textContent = comeback ? deficit + "-point comeback" : "";
    stage.hidden = false;
    // Early growth stages occupy much less of the standard avatar viewBox.
    crop(pet.firstElementChild);
    if (teammate) {
      const token = lineup = {};
      teammate.then(art => {
        if (lineup !== token || !art) return;
        partner.innerHTML = art;
        const svg = partner.querySelector("svg");
        if (!svg) return;
        partner.hidden = false;
        crop(svg);
        if (reduced.matches || document.hidden || result.hidden) return;
        // Meet in the middle, tap paddles and spring up together.
        for (const node of [pet, partner]) {
          animate(node, [[-14,0,-10], [10,-8,12], [0,0,0], [0,-22,-8], [0,0,0]].map(([x,y,r]) => ({
            transform:"translate(" + x + "%," + y + "%) rotate(" + r + "deg)",
            easing:"ease-in-out"
          })), 1080);
        }
      });
    }
    result.scrollTop = 0;
    if (reduced.matches || document.hidden) return;
    const rest = [0,0,0], move = moves[$("gym").dataset.kind] || moves.plant;
    if (!teammate) animate(pet, [rest, ...move, rest].map(([x,y,angle,scale = 1]) => ({
      transform:"translate(" + x + "%," + -y + "%) rotate(" + angle + "deg) scale(" + 1/scale + "," + scale + ")",
      easing:"ease-in-out"
    })), 1150);
    if (comeback) {
      // Dip into the first note, then lift the whole podium into the fanfare.
      animate($("gy-podium"), [
        {transform:"translateY(12%) scale(.88)", opacity:.55},
        {transform:"translateY(17%) scale(.95,.8)", offset:.2},
        {transform:"translateY(-9%) scale(1.06)", offset:.54, opacity:1},
        {transform:"translateY(2%) scale(1,.97)", offset:.8}, {transform:"none"}
      ], 620);
      animate(ribbon, [
        {transform:"translateY(50%) scale(.65)", opacity:0}, {transform:"scale(1.09)"}, {transform:"none"}
      ], 440, 150);
    }
    if (title || comeback) confetti(title ? 32 : 16);
    if (title) {
      animate($("gy-victory-cup"), [
        {transform:"translate(135%,170%) rotate(20deg) scale(.45)", opacity:0},
        {transform:"translate(98%,75%) rotate(12deg) scale(.85)", opacity:1, offset:.32},
        {transform:"translateY(-10%) scale(1.1)", offset:.78}, {transform:"none"}
      ], 760, 220);
    }
  }
  return {show, reset};
}

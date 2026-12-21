/* Avatar companions — the behavior engine behind templates/_avatars.html.
 *
 * What lives here (all first-party, offline-safe, no dependencies):
 *  - the delegated tap handler (happy bounce + sparkle + name bubble) that used
 *    to be inline in avatar_defs();
 *  - the IDLE PERSONALITY loop: every visible companion periodically performs a
 *    random behavior from its species' repertoire by toggling an av-do-* class
 *    (the animations themselves are CSS keyframes in avatar_defs());
 *  - the ROAMING engine for the species that travel (bat flies; fish and
 *    dolphin swim a lazy figure-eight) by easing the .avmove group between
 *    waypoints, leaving the swimmers' static water backdrop behind it;
 *  - the OWL's pointer-follow (its facial disc turns toward the cursor);
 *  - CARE actions: the water/feed button plays the droplet/treat animation and
 *    POSTs /avatar/care so the mood survives reloads (offline failures are
 *    swallowed — the animation still played, the mood syncs next load);
 *  - DRAG for [data-drag] companions inside a .av-play area, position kept in
 *    localStorage; arrow keys nudge when the companion is focused.
 *
 * Every motion source checks prefers-reduced-motion (live, via matchMedia
 * change) and the page's visibility, so a background tab spends nothing.
 */
(function () {
  "use strict";
  if (window.__cssAvatarEngine) return;
  window.__cssAvatarEngine = true;

  var mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
  // Read browser preference once; input and timer callbacks use event-updated
  // state rather than querying MediaQueryList on every movement.
  var reducedMotion = !!(mq && mq.matches);
  function still() { return reducedMotion; }

  // One visibility policy owns idle/roaming scheduling and CSS playback.
  var motionWraps = new Set();
  function motionAllowed(w) {
    return w.isConnected && !still() && !document.hidden && !w._avOffscreen && !asleep(w);
  }
  function matureCactus(w) {
    return w.dataset.kind === "cactus" && w.dataset.stage === "7";
  }
  function matureSunflower(w) {
    return w.dataset.kind === "sunflower" && w.dataset.stage === "7";
  }
  function matureFern(w) {
    return w.dataset.kind === "fern" && w.dataset.stage === "7";
  }
  function matureBlossom(w) {
    return w.dataset.kind === "plant" && w.dataset.stage === "7";
  }
  function matureSucculent(w) {
    return w.dataset.kind === "succulent" && w.dataset.stage === "7";
  }

  // Bend a continuous painting so touch reversal cannot separate a limb at its joint.
  // The maps leave the root flare neutral and give distal foliage most of the travel.
  function initBonsaiMotion(w) {
    var tree = w.querySelector(".bonsai-tree");
    var filter = w.querySelector(".bonsai-mature filter");
    var maps = filter.querySelectorAll("feDisplacementMap");
    var pose = [0, 0, 0], velocity = [0, 0, 0];
    var frame = 0, last = 0, began = 0, action = "";
    function reset() {
      cancelAnimationFrame(frame);
      frame = 0;
      action = "";
      pose.fill(0);
      velocity.fill(0);
      tree.removeAttribute("filter");
    }
    function tick(now) {
      frame = 0;
      if (!motionAllowed(w)) { reset(); return; }
      var dt = Math.min(.033, (now - last) / 1000);
      last = now;
      var age = (now - began) / 1000, left = 0, right = 0;
      if (action === "touch") {
        var strength = 7 + 9 * Math.min(1, age / .65);
        if (w.dataset.reactionSide === "left") left = strength;
        else right = -strength;
      } else if (action === "water" || action === "breeze") {
        var watering = action === "water";
        var t = Math.max(0, age - (watering ? .65 : 0));
        var wave = Math.sin(t * (watering ? 6 : 3.3)) * Math.exp(-t * 1.1);
        left = wave * (watering ? 16 : 9);
        right = left * (watering ? -.9 : .85);
        if (t > 3.5) action = "";
      }
      var targets = [left, right, .28 * (pose[0] + pose[1])];
      for (var i = 0; i < pose.length; i++) {
        velocity[i] += ((targets[i] - pose[i]) * (i === 2 ? 45 : 90) - velocity[i] * 10) * dt;
        pose[i] += velocity[i] * dt;
        maps[i].setAttribute("scale", pose[i].toFixed(3));
      }
      if (action || pose.some(function (v,i) { return Math.abs(v) + Math.abs(velocity[i]) > .04; })) {
        frame = requestAnimationFrame(tick);
      } else reset();
    }
    return {
      active: function () { return frame !== 0; },
      play: function (mode) {
        if (!motionAllowed(w)) return;
        action = mode;
        began = performance.now();
        if (!frame) {
          last = began;
          tree.setAttribute("filter", "url(#" + filter.id + ")");
          frame = requestAnimationFrame(tick);
        }
      },
      release: function () {
        if (action === "touch") {
          // Even a quick tap imparts a short impulse to the nearer foliage.
          var side = w.dataset.reactionSide === "left" ? 0 : 1;
          velocity[side] += side === 0 ? 18 : -18;
          action = "";
        }
      },
      reset: reset
    };
  }

  function walkPlant(w) {
    wake(w);
    if (!motionAllowed(w)) return;
    var duration = w._bonsaiMotion ? 2500 : 3000;
    priorityAction(w, duration);
    if (w._bonsaiMotion) w._bonsaiMotion.reset();
    else if (matureSucculent(w)) replayClass(w, "succulent-walking");
    w.classList.add("av-do-plod");
    w._avGaitT = setTimeout(function () {
      w.classList.remove("succulent-walking", "av-do-plod");
    }, duration);
  }

  function initPlantTouch(w) {
    var button = w.querySelector(".av-play-btn");
    var pointer = null;
    var holdTimer, releaseTimer;
    var species = w.dataset.kind;
    function release(immediate) {
      clearTimeout(holdTimer);
      clearTimeout(releaseTimer);
      pointer = null;
      w.classList.remove(species + "-held");
      if (w._bonsaiMotion) w._bonsaiMotion.release();
      if (immediate) w.classList.remove(species + "-pressed");
      else releaseTimer = setTimeout(function () { w.classList.remove(species + "-pressed"); }, 110);
    }
    w._avReleasePlant = function () { release(true); };
    button.addEventListener("pointerdown", function (e) {
      if (pointer !== null || e.button !== 0) return;
      wake(w);
      if (!motionAllowed(w)) return;
      release(true);
      pointer = e.pointerId;
      priorityAction(w, 800);
      reactionSide(w, e);
      w.classList.add(species + "-pressed");
      if (w._bonsaiMotion) w._bonsaiMotion.play("touch");
      if (!w.hasAttribute("data-drag")) button.setPointerCapture(pointer);
      holdTimer = setTimeout(function () { w.classList.add(species + "-held"); }, 400);
    });
    w.addEventListener("pointermove", function (e) {
      if (e.pointerId !== pointer) return;
      if (w._avDragMoved) release(true);
      else reactionSide(w, e);
    });
    ["pointerup", "pointercancel", "lostpointercapture"].forEach(function (type) {
      w.addEventListener(type, function (e) {
        if (pointer === e.pointerId) release(type !== "pointerup");
      });
    });
    var walk = w.querySelector("." + species + "-walk-btn");
    if (walk) walk.addEventListener("click", function () { walkPlant(w); });
  }
  function matureBat(w) {
    return w.dataset.kind === "bat" && w.dataset.stage === "7";
  }
  function matureMushroom(w) {
    return w.dataset.kind === "mushroom" && w.dataset.stage === "7";
  }
  function initMushroom(w) {
    var button = w.querySelector(".av-play-btn");
    var art = button.querySelector(".mushroom-mature");
    var pointer = null, pressedAt = 0, holdTimer, releaseTimer, puffTimer;
    function side(event) {
      var box = art.getBoundingClientRect();
      var left = event.clientX < box.left + box.width / 2;
      if (art.getScreenCTM().a < 0) left = !left;
      w.dataset.mushSide = left ? "left" : "right";
    }
    function reset() {
      clearTimeout(holdTimer); clearTimeout(releaseTimer); clearTimeout(puffTimer);
      pointer = null;
      delete w.dataset.mushSide; delete w.dataset.mushHold;
      w.classList.remove("mush-puff");
    }
    w._avResetMushroom = reset;
    button.addEventListener("pointerdown", function (event) {
      if (!event.isPrimary || event.button !== 0) return;
      wake(w);
      if (!motionAllowed(w)) return;
      reset();
      priorityAction(w, 1200);
      pointer = event.pointerId;
      pressedAt = performance.now();
      if (!w.hasAttribute("data-drag")) button.setPointerCapture(pointer);
      side(event);
      holdTimer = setTimeout(function () {
        if (pointer !== null) w.dataset.mushHold = "";
      }, 350);
    });
    w.addEventListener("pointermove", function (event) {
      if (event.pointerId === pointer && !w._avDragMoved) side(event);
    });
    function release(event) {
      if (pointer !== event.pointerId) return;
      pointer = null; clearTimeout(holdTimer);
      if (w._avDragMoved || event.type === "pointercancel" || !motionAllowed(w)) { reset(); return; }
      releaseTimer = setTimeout(function () {
        delete w.dataset.mushHold; delete w.dataset.mushSide;
        w.classList.add("mush-puff");
        puffTimer = setTimeout(reset, 1400);
      }, Math.max(0, 155 - (performance.now() - pressedAt)));
    }
    w.addEventListener("pointerup", release);
    w.addEventListener("pointercancel", release);
    w.addEventListener("lostpointercapture", release);
  }
  function matureRabbit(w) {
    return w.dataset.kind === "rabbit" && w.dataset.stage === "7";
  }
  function matureCat(w) {
    return w.dataset.kind === "cat" && w.dataset.stage === "7";
  }

  // The atlas has 60 gait frames, then 29 seated face/cheek views from left
  // to right. Each cell has matching crown and collar coordinates in the JSON.
  function initPaintedCat(w) {
    var cat = w.querySelector(".cat-mature");
    if (!cat) return;
    var viewport = cat.querySelector(".cat-frames");
    if (!viewport) return;
    var atlas = viewport.querySelector("image"), rest = cat.querySelector(".cat-rest");
    var head = cat.querySelector('[data-anchor=head]'), neck = cat.querySelector('[data-anchor=neck]');
    var back = cat.querySelector('[data-anchor=back]');
    var mounts, loading, timer, previous = -1, step = 0, look = 0, goal = 0;
    var until = 0, sequence = false, direction = 1;
    // A turn retraces the standing poses, crosses the seated gaze, and
    // steps out on the other side. Reversing again retraces the same arc.
    var bearing = 0, strides = [0, 1, 3, 4, 7, 9];
    function draw(frame) {
      var pose = step && bearing < 0 ? "translate(120 0) scale(-1 1)" : "translate(0 0)";
      if (cat.getAttribute("transform") !== pose) cat.setAttribute("transform", pose);
      if (previous === frame) return;
      previous = frame;
      viewport.style.display = frame ? "block" : "none";
      rest.style.display = frame ? "none" : "block";
      if (frame) viewport.setAttribute("viewBox", (frame % 8 * 120) + " " + (Math.floor(frame / 8) * 140) + " 120 140");
      if (!mounts) return;
      var p = mounts[frame];
      head.setAttribute("transform", "translate(" + p[0] + " " + p[1] + ")");
      neck.setAttribute("transform", "translate(" + p[2] + " " + p[3] + ")");
      back.setAttribute("transform", "translate(" + p[2] + " " + (p[3]+5) + ")");
    }
    function reset() {
      clearTimeout(timer); timer = 0;
      goal = look = step = bearing = until = 0; sequence = false;
      draw(0);
    }
    function tick() {
      timer = 0;
      if (!motionAllowed(w)) { reset(); return; }
      var walking = w.classList.contains("av-do-trot");
      var turning = false;
      if (goal && !w._avPetting && performance.now() > until) goal = 0;
      if (goal || Math.abs(look) > .25) {
        var target = goal * (w._avPetting ? 12 + 2 * Math.sin(performance.now()/185) : 10);
        look += (target-look) * .38;
        step = bearing = 0; sequence = false;
        draw(74 + Math.round(look));
      } else if (walking && !sequence && bearing !== direction * 8) {
        turning = true;
        look = 0;
        bearing += Math.sign(direction * 8 - bearing);
        step = strides[Math.max(0, Math.abs(bearing) - 3)];
        draw(step || 74 + 4 * bearing);
      } else if (walking || sequence || step) {
        look = 0;
        step++;
        if (walking && !sequence && step === 22) step = 10;
        if (step >= 60) { reset(); return; }
        draw(step);
      } else { reset(); return; }
      timer = setTimeout(tick, turning ? 43 : goal || look ? 32 : 72);
    }
    function start() {
      if (!motionAllowed(w) || timer) return;
      if (mounts) { tick(); return; }
      if (loading) return;
      loading = true;
      var painted = new Promise(function (resolve, reject) {
        atlas.onload = resolve; atlas.onerror = reject; atlas.setAttribute("href", atlas.dataset.src);
      });
      Promise.all([painted, fetch("/static/avatars/cat/" + cat.dataset.form + ".json").then(function (r) {
        if (!r.ok) throw new Error("Cat pose coordinates unavailable");
        return r.json();
      })]).then(function (assets) {
        mounts = assets[1]; tick();
      }).catch(function () { loading = false; reset(); });
    }
    w._catMotion = {
      reset: reset,
      face: function (side) { direction = side; },
      cue: function (side) { goal = side; until = performance.now()+750; start(); },
      release: function () { goal = 0; },
      play: function () { goal = look = step = bearing = 0; sequence = true; start(); }
    };
    var observer = new MutationObserver(function () {
      if (w.classList.contains("av-do-trot")) start();
    });
    observer.observe(w, {attributes:true, attributeFilter:["class"]});
  }
  // turtle_frames.py bakes 17 turn views, 16 planted steps, 16 reach frames,
  // then the eight-second hide-and-peek. Head and collar follow the same cell.
  function initPaintedTurtle(w) {
    var root = w.querySelector(".turtle-mature");
    var viewport = root && root.querySelector(".turtle-frames");
    if (!viewport) return;
    var rest = root.querySelector(".turtle-rest"), atlas = viewport.querySelector("image");
    var head = root.querySelector('[data-anchor="head"]'), neck = root.querySelector('[data-anchor="neck"]');
    var back = root.querySelector('[data-anchor="back"]');
    var mounts, loading, timer, previous = -1;
    var heading = 0, direction = 1, gaze = 0, cueUntil = 0, reach = 0, playStart = null;

    function draw(frame, mirror) {
      root.setAttribute("transform", mirror ? "translate(120 0) scale(-1 1)" : "translate(0 0)");
      if (frame === previous) return;
      previous = frame;
      rest.style.display = frame ? "none" : "block";
      viewport.style.display = frame ? "block" : "none";
      viewport.setAttribute("viewBox", (frame % 12 * 120) + " " + (Math.floor(frame / 12) * 69) + " 120 69");
      var p = mounts[frame];
      head.setAttribute("transform", "translate(" + p[0] + " " + p[1] + ") scale(.6)");
      neck.setAttribute("transform", "translate(" + p[2] + " " + p[3] + ") scale(.58)");
      head.style.opacity = neck.style.opacity = back.style.opacity = p[4];
    }
    function reset() {
      clearTimeout(timer); timer = null;
      heading = reach = gaze = cueUntil = 0;
      playStart = null;
      if (mounts) draw(0, false);
    }
    function tick() {
      timer = null;
      if (!motionAllowed(w) || w.classList.contains("av-dragging")) { reset(); return; }
      var now = performance.now();
      if (playStart !== null) {
        if (playStart === 0) playStart = now;
        var elapsed = now - playStart;
        if (elapsed >= 8000) { reset(); return; }
        draw(49 + Math.floor(elapsed * .015), false);
      } else {
        var walking = w.classList.contains("av-do-plod");
        var looking = gaze && (w._avPetting || now < cueUntil);
        var target = looking ? gaze : walking ? direction : 0;
        var delta = target * 16 - heading;
        heading += Math.sign(delta) * Math.min(2, Math.abs(delta));
        reach = Math.max(0, Math.min(15, reach + (w._avPetting && looking ? 2 : -2)));
        var frame = Math.abs(heading);
        if (frame === 16 && reach) frame = 33 + reach;
        else if (frame === 16 && walking && !looking) frame = 17 + Math.floor(now / 86) % 16;
        draw(frame, heading < 0);
        if (!target && !heading && !reach) return;
      }
      timer = setTimeout(tick, 40);
    }
    function start() {
      if (!motionAllowed(w) || timer) return;
      if (mounts) { tick(); return; }
      if (loading) return;
      loading = true;
      var painted = new Promise(function (resolve, reject) {
        atlas.onload = resolve; atlas.onerror = reject; atlas.setAttribute("href", atlas.dataset.src);
      });
      Promise.all([painted, fetch("/static/avatars/turtle/" + root.dataset.form + ".json").then(function (r) {
        if (!r.ok) throw new Error("Turtle pose coordinates unavailable");
        return r.json();
      })]).then(function (assets) {
        mounts = assets[1]; tick();
      }).catch(function () { loading = false; reset(); });
    }
    var hideButton = w.querySelector(".av-hide-btn");
    if (hideButton) hideButton.addEventListener("click", function (event) {
      event.stopPropagation();
      wake(w);
      if (motionAllowed(w)) { priorityAction(w, 8000); w._turtleMotion.play(); }
    });
    w._turtleMotion = {
      face: function (side) { direction = side; start(); },
      cue: function (side) { playStart = null; gaze = side; cueUntil = performance.now() + 850; start(); },
      release: function () { gaze = 0; },
      play: function () { if (motionAllowed(w)) { playStart = 0; gaze = reach = heading = 0; start(); } },
      reset: reset
    };
  }
  function matureDog(w) {
    return w.dataset.kind === "dog" && w.dataset.stage === "7";
  }
  // The mature dog's rig turns its head, shoulders and paws independently.
  // Move its container without interpolating a whole-body mirror through zero.
  function travelFacing(w, direction) {
    if (w._turtleMotion) { w._turtleMotion.face(direction); return; }
    if (w._catMotion) { w._catMotion.face(direction); return; }
    var facing = direction < 0 ? "left" : "right";
    var key = matureDog(w) ? "dogFacing" : "travelFacing";
    if (w.dataset[key] !== facing) w.dataset[key] = facing;
  }
  function matureBird(w) {
    return w.dataset.kind === "bird" && w.dataset.stage === "7";
  }
  function matureSwimmer(w) {
    return (w.dataset.kind === "fish" || w.dataset.kind === "dolphin") && w.dataset.stage === "7";
  }
  function faceSwimmer(w, direction) {
    if (!matureSwimmer(w)) {
      var holder = w._avAway || w;
      var facing = direction < 0 ? "left" : "right";
      if (holder.dataset.travelFacing !== facing) holder.dataset.travelFacing = facing;
    } else if (w.dataset.kind === "dolphin") {
      faceDolphin(w, direction);
    } else if (motionAllowed(w)) {
      var fish = (w._avAway || w).querySelector(".fish-turn");
      if (fish) fish.style.setProperty("--fish-facing", String(direction));
    }
  }

  // Turn through the painted headings. Retarget the running spring when a
  // second tap arrives so both angular position and velocity stay continuous.
  function faceDolphin(w, direction) {
    var root = (w._avAway || w).querySelector(".dolphin-heading");
    if (!root || !motionAllowed(w)) return;
    var state = root._turn;
    if (!state) {
      state = root._turn = { angle: 0, goal: 0, speed: 0, frame: 0 };
    }
    state.goal = direction < 0 ? 180 : 0;
    if (state.frame || state.angle === state.goal && state.speed === 0) return;
    var viewport = root.querySelector(".dolphin-turn");
    var image = viewport.querySelector("image");
    var outfit = root.querySelector(".dolphin-outfit");
    var previous = performance.now();

    function advance(now) {
      state.frame = 0;
      var dt = Math.min(.04, (now - previous) / 1000);
      previous = now;
      state.speed += (18 * (state.goal - state.angle) - 8.5 * state.speed) * dt;
      state.angle = Math.max(0, Math.min(180, state.angle + state.speed * dt));
      if (!root.isConnected || !motionAllowed(w) || Math.abs(state.angle - state.goal) < .25 && Math.abs(state.speed) < 2) {
        state.angle = state.goal;
        state.speed = 0;
      }
      var offset = Math.min(state.angle, 180 - state.angle);
      var cell = Math.round(offset / 2.5);
      root.toggleAttribute("data-turning", cell > 0);
      root.setAttribute("transform", state.angle > 90 ? "translate(120 0) scale(-1 1)" : "translate(0 0)");
      viewport.setAttribute("viewBox", (cell % 6 * 420) + " " + (Math.floor(cell / 6) * 260) + " 420 260");
      // The beak and the wardrobe anchors converge on the centre at head-on.
      outfit.setAttribute("transform", "translate(" + (60 - Number(outfit.dataset.headX)) * (1 - Math.cos(offset * Math.PI / 180)) + " 0)");
      if (state.angle !== state.goal || state.speed !== 0) state.frame = requestAnimationFrame(advance);
    }
    if (!image.hasAttribute("href")) {
      image.addEventListener("load", function () {
        image.dataset.ready = "1";
        if (motionAllowed(w) && root.isConnected) {
          previous = performance.now();
          state.frame = requestAnimationFrame(advance);
        }
      }, { once: true });
      image.setAttribute("href", image.dataset.src);
    } else if (image.dataset.ready) {
      state.frame = requestAnimationFrame(advance);
    }
  }
  function faceFlyer(w, direction) {
    w.style.setProperty("--" + w.dataset.kind + "-travel", String(direction * (matureBird(w) ? 2 : 1)));
  }
  function turnsInFlight(w) {
    return w.dataset.kind === "owl" || matureBird(w);
  }
  function matureFlyer(w) {
    return (w.dataset.kind === "owl" || w.dataset.kind === "bird") && w.dataset.stage === "7";
  }
  // `settle`: how far the art is still offset by a roam it is walking back from. The side is judged from where the art
  // comes to rest under the hand, not from where it is mid-way (a rabbit that had wandered left turned the wrong way).
  // The rabbit is judged by its whole frame, not its portrait: the portrait holds a strip of painted views that slides
  // as the head turns, so its box moved with the turn and the side came out wrong at random.
  function reactionSide(w, event, settle) {
    var selector = "svg[data-avatar-kind=rabbit], .farmdog-face, svg[data-avatar-kind=owl], .bird-face, .succulent-portrait, svg[data-avatar-kind=bat]";
    if (matureSwimmer(w)) selector = ".fish-rest, .dolphin-rest";
    if (w._turtleMotion) selector = "svg[data-avatar-kind=turtle]";
    if (matureSunflower(w)) selector = ".sunflower-mature";
    if (matureFern(w)) selector = "svg[data-avatar-kind=fern]";
    if (matureBlossom(w)) selector = ".blossom-mature";
    if (w._bonsaiMotion) selector = ".bonsai-tree";
    if (matureCactus(w)) selector = ".cactus-lean";
    if (matureCat(w)) selector = "svg[data-avatar-kind=cat]";
    var art = w.querySelector(selector);
    if (!art || event.detail === 0 && event.type === "click") return;
    var face = art.getBoundingClientRect();
    var onLeft = event.clientX < face.left - (settle || 0) + face.width / 2;
    var matrix = matureSwimmer(w) ? null : art.getScreenCTM();
    if (matrix && matrix.a < 0) onLeft = !onLeft;
    if (matureSwimmer(w)) faceSwimmer(w, onLeft ? -1 : 1);
    if (w._turtleMotion) w._turtleMotion.cue(onLeft ? -1 : 1);
    if (w._catMotion) w._catMotion.cue(onLeft ? -1 : 1);
    w.dataset.reactionSide = onLeft ? "left" : "right";
  }
  function clearRabbitReaction(w) {
    clearTimeout(w._rabbitTimer);
    w.classList.remove("av-rabbit-listen", "av-rabbit-binky");
  }
  function releaseRabbitGaze(w) {
    clearTimeout(w._rabbitGazeTimer);
    w.style.removeProperty("--rabbit-look");
  }
  function stopMotion(w) {
    if (w._turtleMotion) w._turtleMotion.reset();
    if (w._avReleasePlant) w._avReleasePlant();
    if (w._bonsaiMotion) w._bonsaiMotion.reset();
    w.classList.remove("succulent-walking");
    if (w._catMotion) w._catMotion.reset();
    if (w._avResetMushroom) w._avResetMushroom();
    if (matureRabbit(w)) {
      clearRabbitReaction(w);
      releaseRabbitGaze(w);
      delete w.dataset.rabbitFacing;
      w._rabbitLastTap = 0;
    }
    if (matureDog(w)) {
      var head = w.querySelector(".farmdog-head");
      if (head) { clearTimeout(head._avBackT); head.style.removeProperty("--dog-look"); }
    }
    if (turnsInFlight(w)) {
      w.style.removeProperty("--" + w.dataset.kind + "-watch");
      w.style.removeProperty("--" + w.dataset.kind + "-travel");
    }
    delete w.dataset.travelFacing;
    w.dataset.motionPaused = '1';
    ['_avIdleT','_avRoamT','_avGaitT','_avChainT','_avDoT','_avActionT','_avPetT','_avExpT'].forEach(function (key) { clearTimeout(w[key]); w[key] = null; });
    clearInterval(w._avHeartI);
    if (w._avStopChase) w._avStopChase();
    w._avPetting = false;
    w.classList.remove('av-petting');
    w.classList.remove.apply(w.classList, ALL_DO.concat(GAITS));
    if (w._avAway) returnHome(w);
  }
  function prepareCompanionTurn(w) {
    if (w.dataset.kind === "owl" || still() || w._avOffscreen || document.hidden || !w.isConnected) return;
    var button = w.querySelector(".av-turn-btn");
    if (!button || w.querySelector(".companion-orbit")) return;
    var stage = w.querySelector(".avstage");
    if (!stage) return; // The swimmer can be exploring outside its card.
    var coat = stage.querySelector("[data-form],[data-coat]");
    var name = coat ? coat.dataset.form || coat.dataset.coat : w.dataset.stage;
    var folder = w.classList.contains("fam-plant") ? "turns" : "orbits";
    var ns = "http://www.w3.org/2000/svg";
    var viewport = document.createElementNS(ns, "svg");
    viewport.classList.add("companion-orbit");
    viewport.setAttribute("viewBox", "0 0 120 140");
    viewport.setAttribute("width", "120");
    viewport.setAttribute("height", "140");
    var frames = document.createElementNS(ns, "image");
    frames.setAttribute("width", String(61 * 120));
    frames.setAttribute("height", "140");
    viewport.appendChild(frames);
    stage.before(viewport);
    frames.addEventListener("load", function () { button.disabled = false; }, {once:true});
    frames.addEventListener("error", function () { button.remove(); viewport.remove(); }, {once:true});
    frames.setAttribute("href", "/static/avatars/" + folder + "/" + w.dataset.kind + "-" + name + ".webp");
  }
  function syncMotion(w) {
    prepareCompanionTurn(w);
    // Load the views for a visible owl even if asleep, so Turn around can wake it.
    if (w.dataset.kind === "owl" && w.dataset.stage === "7" &&
        !still() && !w._avOffscreen && !document.hidden && w.isConnected) {
      var strip = w.querySelector(".owl-orbit image:not([href])");
      if (strip) {
        strip.addEventListener("load", function () {
          strip.closest(".owl-mature").classList.add("orbit-ready");
          var button = w.querySelector(".av-turn-btn");
          if (button) button.disabled = false;
        }, { once: true });
        strip.addEventListener("error", function () {
          var button = w.querySelector(".av-turn-btn");
          if (button) button.remove();
        }, { once: true });
        strip.setAttribute("href", strip.dataset.src);
      }
    }
    if (!motionAllowed(w)) { stopMotion(w); return; }
    if (w.dataset.motionPaused === '0') return;
    w.dataset.motionPaused = '0';
    startIdle(w);
    startRoam(w);
  }
  var motionObserver = window.IntersectionObserver ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) { entry.target._avOffscreen = !entry.isIntersecting; syncMotion(entry.target); });
  }) : null;
  function registerMotion(w) {
    motionWraps.add(w);
    w._avOffscreen = !!motionObserver;
    w.dataset.motionPaused = '1';
    if (motionObserver) motionObserver.observe(w);
    syncMotion(w);
  }
  function releaseRemovedMotion() {
    motionWraps.forEach(function (w) {
      if (w.isConnected) return;
      stopMotion(w);
      ['_avSleepT','_avCareT','_avBubT','_avBackT','_avWagT'].forEach(function (key) { clearTimeout(w[key]); w[key] = null; });
      if (motionObserver) motionObserver.unobserve(w);
      if (w._avResizeObserver) w._avResizeObserver.disconnect();
      if (w._avPointerListener) document.removeEventListener('pointermove', w._avPointerListener);
      motionWraps.delete(w);
    });
  }
  function priorityAction(w, duration) {
    w.classList.remove("succulent-walking");
    w._avBusy = Date.now() + duration;
    w._avPartBusyUntil = w._avBusy;
    clearTimeout(w._avRoamT); clearTimeout(w._avChainT); clearTimeout(w._avGaitT); clearTimeout(w._avDoT);
    if (w._avStopChase) w._avStopChase();
    w.classList.remove.apply(w.classList, ALL_DO.concat(GAITS));
    var head = w.querySelector('.av-head');
    if (head) { head.style.transform = ''; head.style.removeProperty("--dog-look"); }
    clearTimeout(w._avActionT);
    w._avActionT = setTimeout(function () { if (motionAllowed(w)) startRoam(w); }, duration + 100);
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden && watchRaf) { cancelAnimationFrame(watchRaf); watchRaf = null; }
    motionWraps.forEach(syncMotion);
  });
  window.addEventListener('pagehide', function () { motionWraps.forEach(stopMotion); });
  window.addEventListener('pageshow', function () { motionWraps.forEach(syncMotion); });

  /* Interaction geometry changes with layout, not with every input event.
   * Cache untransformed positions and translate them by the movement we own.
   * Resize/scroll/SVG replacement invalidate the cache; all queued measurements
   * finish before curiosity writes any transforms. */
  var geometryState = window.__cssAvatarGeometry;
  if (!geometryState) geometryState = window.__cssAvatarGeometry = { raf: null, bodyObserver: null, listening: false };
  function transitionFraction(t, curve) {
    if (!curve) return t;
    var low = 0, high = 1, u = t;
    for (var i = 0; i < 12; i++) {
      u = (low + high) / 2;
      var x = 3 * (1-u) * (1-u) * u * curve[0] + 3 * (1-u) * u * u * curve[2] + u * u * u;
      if (x < t) low = u; else high = u;
    }
    return 3 * (1-u) * (1-u) * u * curve[1] + 3 * (1-u) * u * u * curve[3] + u * u * u;
  }
  function geometryPosition(w) {
    var motion = w._avMotion;
    if (!motion) return { x: w._avPosX || 0, y: w._avPosY || 0 };
    if (motion.start === null) return { x: motion.fromX, y: motion.fromY };
    var clock = document.timeline.currentTime;
    var t = Math.max(0, Math.min(1, (clock - motion.start) / motion.duration));
    if (t >= 1) { w._avMotion = null; return { x: w._avPosX, y: w._avPosY }; }
    var fraction = transitionFraction(t, motion.curve);
    return { x: motion.fromX + (motion.toX - motion.fromX) * fraction,
             y: motion.fromY + (motion.toY - motion.fromY) * fraction };
  }
  // Capture the browser's actual transition endpoints/start time after styles
  // resolve. Pointer/chase updates then interpolate using only the timeline.
  function syncGeometryTransition(w) {
    if (!w._avMotion) return;
    var animations = w.getAnimations ? w.getAnimations() : [];
    for (var i = 0; i < animations.length; i++) {
      var animation = animations[i];
      if (animation.transitionProperty !== "transform" || !animation.effect) continue;
      var frames = animation.effect.getKeyframes(), timing = animation.effect.getTiming();
      try {
        var from = new DOMMatrix(frames[0].transform), to = new DOMMatrix(frames[frames.length - 1].transform);
        var easing = frames[0].easing !== "linear" ? frames[0].easing : timing.easing;
        var curves = { ease: [.25,.1,.25,1], "ease-in": [.42,0,1,1],
          "ease-out": [0,0,.58,1], "ease-in-out": [.42,0,.58,1] };
        var curve = curves[easing] || null;
        var custom = /^cubic-bezier\(([^)]+)\)$/.exec(easing);
        if (custom) curve = custom[1].split(",").map(Number);
        w._avMotion = { fromX: from.e, fromY: from.f, toX: to.e, toY: to.f,
          start: animation.startTime === null ? document.timeline.currentTime - (animation.currentTime || 0) : animation.startTime,
          duration: Number(timing.duration), curve: curve };
      } catch (ignore) { w._avMotion = null; }
      return;
    }
    w._avMotion = null;
  }
  function measureGeometry(w) {
    var play = w.closest(".av-play"), head = WATCH[w.dataset.kind] ? w.querySelector(".av-head") : null;
    // The clipped owl strip extends far beyond the visible head.
    if (matureFlyer(w) && !matureBird(w)) head = w.querySelector("svg[data-avatar-kind]");
    if (w._avMotion && w._avMotion.start === null) syncGeometryTransition(w);
    var position = geometryPosition(w), box = w.getBoundingClientRect();
    var geometry = { box: box, head: head ? head.getBoundingClientRect() : null,
      x: position.x, y: position.y,
      play: play ? play.getBoundingClientRect() : null, bounds: null };
    if (play) {
      var left = w.offsetLeft, top = w.offsetTop;
      geometry.bounds = { minX: -left, maxX: play.clientWidth - left - w.offsetWidth,
                          minY: -top, maxY: play.clientHeight - top - w.offsetHeight };
    }
    w._avGeometry = geometry;
    return geometry;
  }
  function geometryFor(w) { return w._avGeometry || measureGeometry(w); }
  function positionedBox(w, geometry, box) {
    if (!box) return null;
    var position = geometryPosition(w);
    var dx = position.x - geometry.x, dy = position.y - geometry.y;
    return { left: box.left + dx, right: box.right + dx,
             top: box.top + dy, bottom: box.bottom + dy,
             width: box.width, height: box.height };
  }
  function queueGeometry() {
    if (geometryState.raf !== null) return;
    geometryState.raf = requestAnimationFrame(function () {
      geometryState.raf = null;
      var wraps = document.querySelectorAll(".avwrap[data-interactive]");
      for (var i = 0; i < wraps.length; i++) {
        if (!wraps[i]._avGeometry) measureGeometry(wraps[i]);
      }
    });
  }
  function invalidateGeometry() {
    var wraps = document.querySelectorAll(".avwrap[data-interactive]");
    for (var i = 0; i < wraps.length; i++) wraps[i]._avGeometry = null;
    queueGeometry();
  }
  function trackGeometry(w) {
    if (window.ResizeObserver) {
      var observer = new ResizeObserver(function () {
        if (!w.isConnected) { observer.disconnect(); return; }
        // ResizeObserver runs after layout. Snapshot now: deferring the read
        // to next frame lets intervening animation writes dirty layout again.
        measureGeometry(w);
      });
      w._avResizeObserver = observer;
      observer.observe(w);
      var play = w.closest(".av-play");
      if (play) observer.observe(play);
      if (!geometryState.bodyObserver && document.body) {
        geometryState.bodyObserver = new ResizeObserver(function () {
          var wraps = document.querySelectorAll(".avwrap[data-interactive]");
          for (var i = 0; i < wraps.length; i++) measureGeometry(wraps[i]);
        });
        geometryState.bodyObserver.observe(document.body);
      }
    }
    queueGeometry();
  }
  if (!geometryState.listening) {
    geometryState.listening = true;
    window.addEventListener("resize", invalidateGeometry, { passive: true });
    document.addEventListener("scroll", invalidateGeometry, { passive: true, capture: true });
  }

  /* ---- night-time sleep: 9pm-6am on the viewer's clock ------------------ */
  function isNight() {
    var h = new Date().getHours();
    return h >= 21 || h < 6;
  }
  function asleep(w) { return w.classList.contains("av-asleep"); }
  function refreshSleep(w) {
    // The bat is nocturnal — night is its active time, so it never sleeps here
    // (a bat that dozed all workday would never be seen awake at the office).
    var should = isNight() && w.dataset.kind !== "bat" &&
                 !(w._avWakeUntil && Date.now() < w._avWakeUntil);
    w.classList.toggle("av-asleep", should);
    if (motionWraps.has(w)) syncMotion(w);
  }
  function wake(w) {
    if (!isNight() || w.dataset.kind === "bat") return;
    w._avWakeUntil = Date.now() + 45000;               // stirs for a bit, then dozes off
    w.classList.remove("av-asleep");
    if (motionWraps.has(w)) syncMotion(w);
    clearTimeout(w._avSleepT);
    w._avSleepT = setTimeout(function () { refreshSleep(w); }, 45500);
  }

  /* Recorded voices share one mixer; idle playback never unlocks audio. */
  function play(what, kind) {
    if (window.AvatarAudio) window.AvatarAudio.play(what, kind);
  }
  function maybeVoice(w) {
    if (!window.AvatarAudio || !window.AvatarAudio.isOn()) return;
    if (still() || document.hidden || asleep(w) || w._avAway) return;
    var now = Date.now();
    if (w._avNextVoice && now < w._avNextVoice) return;
    if (Math.random() > 0.18) return;
    w._avNextVoice = now + 45000 + Math.random() * 45000;
    window.AvatarAudio.play("voice", w.dataset.kind, true);
  }

  /* ---- species repertoires: [class, how long the animation runs (ms)] ---- */
  var BEHAVIORS = {
    plant:     [["av-do-stretch", 1400]],
    cactus:    [["av-do-stretch", 1400]],
    bonsai:    [["av-do-stretch", 1400]],
    sunflower: [["av-do-bloom", 3200], ["av-do-stretch", 1400]],
    fern:      [["av-do-ripple", 2000]],
    mushroom:  [["av-do-wobble", 1100], ["av-do-spore", 1600], ["av-do-blink", 500]],
    succulent: [["av-do-plump", 1200]],
    cat:       [["av-do-blink", 500], ["av-do-ear", 800], ["av-do-wag", 1100],
                ["av-do-stretch", 1400], ["av-do-tilt", 1800]],
    bird:      [["av-do-blink", 500], ["av-do-hop", 900], ["av-do-flap", 1200], ["av-do-tilt", 1800]],
    turtle:    [["av-do-blink", 600], ["av-do-hide", 2000], ["av-do-stretch", 1500]],
    dog:       [["av-do-wag", 1100], ["av-do-wag", 1100], ["av-do-blink", 500],
                ["av-do-hop", 900], ["av-do-tilt", 1800], ["av-do-ear", 800]],
    rabbit:    [["av-do-ear", 800], ["av-do-ear2", 900], ["av-do-blink", 500],
                ["av-do-hop", 900], ["av-do-peek", 1700]],
    fish:      [["av-do-bubbles", 1800], ["av-do-fin", 900], ["av-do-blink", 600]],
    dolphin:   [["av-do-bubbles", 1800], ["av-do-fin", 900], ["av-do-blink", 600],
                ["av-do-hop", 900]],
    owl:       [["av-do-slowblink", 1300], ["av-do-turn", 2600], ["av-do-flap", 1200]],
    bat:       [["av-do-flap", 1200], ["av-do-blink", 500], ["av-do-ear", 800]]
  };
  var ALL_DO = ["av-do-blink", "av-do-slowblink", "av-do-ear", "av-do-ear2", "av-do-wag",
                "av-do-hop", "av-do-tilt", "av-do-stretch", "av-do-flap", "av-do-peek",
                "av-do-hide", "av-do-turn", "av-do-bubbles", "av-do-fin", "av-do-ripple", "fern-tap",
                "av-do-wobble", "av-do-spore", "av-do-plump", "av-do-bloom"];

  /* How often a companion does something: the succulent is famously unbothered,
   * a droopy (neglected) pet moves noticeably less, a happy one a bit more. */
  function idleDelay(w) {
    var base = w.dataset.kind === "succulent" ? 15000 + Math.random() * 15000
                                              : 3500 + Math.random() * 6000;
    var mood = w.dataset.mood;
    if (mood === "droopy") base *= 1.9;
    if (mood === "happy") base *= 0.75;
    return base;
  }

  // An absent class starts an animation naturally. Only flush styles when
  // replaying an animation whose class is still present.
  function replayClass(w, cls, clear) {
    var replaying = w.classList.contains(cls);
    if (replaying && cls === "happy" && w.getAnimations) {
      // Restart the live CSS animations without removing/re-adding their class.
      // offsetWidth here used to force layout of the whole mature SVG on taps.
      var animations = w.getAnimations({ subtree: true });
      for (var i = 0; i < animations.length; i++) {
        if (animations[i].animationName === "av-bounce" || animations[i].animationName === "av-spark") {
          animations[i].currentTime = 0;
          animations[i].play();
        }
      }
      return;
    }
    w.classList.remove.apply(w.classList, clear || [cls]);
    if (replaying) void w.offsetWidth;
    w.classList.add(cls);
  }

  function startIdle(w) {
    var reps = BEHAVIORS[w.dataset.kind];
    if (w._turtleMotion) reps = [["av-do-hide", 8000]];
    if (matureSucculent(w)) reps = [["av-do-plump", 2800], ["av-do-slowblink", 250]];
    if (matureCat(w)) reps = [["av-do-stretch", 4600]];
    if (matureBird(w)) {
      reps = [["av-do-slowblink", 1100], ["av-do-hop", 900], ["av-do-flap", 1200], ["av-do-tilt", 1800]];
    }
    if (!reps || !reps.length) return;
    (function tick() {
      w._avIdleT = setTimeout(function () {
        if (!w.isConnected) return;                    // removed from the page
        if (!motionAllowed(w)) return;
        if (w._avPetting || w.classList.contains("av-dragging")) { tick(); return; }
        if (w.dataset.mushSide || (w._bonsaiMotion && w._bonsaiMotion.active()) || (w._avBusy && Date.now() < w._avBusy)) { tick(); return; }  // mid-walk: gait owns .avstage
        if (w.dataset.kind === "owl" && w.classList.contains("av-do-fly")) { tick(); return; }
        var pick = reps[Math.floor(Math.random() * reps.length)];
        w._avBusy = Date.now() + pick[1] + 80; // head/part gestures own their transforms until recovery
        w._avPartBusyUntil = w._avBusy;
        replayClass(w, pick[0], ALL_DO);
        if (w._turtleMotion) w._turtleMotion.play();
        if (w._bonsaiMotion) w._bonsaiMotion.play("breeze");
        if (w._catMotion) w._catMotion.play();
        clearTimeout(w._avDoT);
        w._avDoT = setTimeout(function () { w.classList.remove(pick[0]); }, pick[1] + 80);
        maybeVoice(w);                                 // occasionally vocalize, too
        tick();
      }, idleDelay(w));
    })();
  }

  /* ---- ground roaming: walkers wander their .av-play panel on their own.
   * Travels the .avmove layer only (drag owns the wrap transform, so the two
   * compose), recomputing the reachable range live each leg. A gait class
   * (av-do-trot/zoom/bound/plod — deliberately NOT in ALL_DO, or the idle tick
   * would strip it mid-leg) animates the walk itself. ---------------------- */
  var WALKERS = {
    dog:    { dur: 1600, pause: [2500, 7000],  gait: "av-do-trot",  zoom: 0.08 },
    cat:    { dur: 2800, pause: [6000, 14000], gait: "av-do-trot" },
    rabbit: { dur: 900,  pause: [4000, 10000], gait: "av-do-bound", hops: [1, 3], step: [40, 70] },
    plant:  { dur: 2000, pause: [3500, 8500], gait: "av-do-plod", step: [28, 48] },
    turtle: { dur: 6000, pause: [4000, 9000],  gait: "av-do-plod",  step: [30, 55], ease: "linear" }
  };
  var GAITS = ["av-do-trot", "av-do-zoom", "av-do-bound", "av-do-plod", "av-do-fly", "av-do-swim", "mush-walk-play"];

  function startWalk(w) {
    var spec = WALKERS[w.classList.contains("fam-plant") ? "plant" : w.dataset.kind];
    var move = w.querySelector(".avmove");
    if (!move) return;
    move.style.transformOrigin = "50% 50%";
    w._avGX = 0;
    function pause() { return spec.pause[0] + Math.random() * (spec.pause[1] - spec.pause[0]); }
    function stride(fast) {
      // one leg of travel; returns its duration, or 0 when there's nowhere to go
      var play = w.closest(".av-play");
      if (!play) return 0;
      var pr = play.getBoundingClientRect(), wr = w.getBoundingClientRect();
      if (!wr.width) return 0;
      // the wrap rect ignores the .avmove offset, so these bounds stay valid
      // wherever the art currently is — and self-correct after a drag
      var min = pr.left - wr.left + 10, max = pr.right - wr.right - 10;
      if (max <= min) return 0;
      var target;
      if (spec.step) {                        // short-stepping species (hop / plod)
        var s = spec.step[0] + Math.random() * (spec.step[1] - spec.step[0]);
        target = w._avGX + (Math.random() < 0.5 ? -s : s);
      } else {
        target = min + Math.random() * (max - min);
      }
      target = Math.max(min, Math.min(max, target));
      if (Math.abs(target - w._avGX) < 1) return 0;
      var dur = fast ? 700 : spec.dur;
      var flip = target < w._avGX ? -1 : 1;
      w._avGX = target;
      w._avBusy = Date.now() + dur + 200;    // idle loop yields while travelling
      w.classList.add(fast ? "av-do-zoom" : spec.gait);
      move.style.transition = "transform " + (dur / 1000) + "s " + (spec.ease || "ease-in-out");
      var travel = "translate(" + Math.round(target) + "px,0)";
      if (w.dataset.kind === "rabbit") {
        w.dataset.rabbitFacing = flip < 0 ? "left" : "right";
        move.style.transform = travel;
      } else {
        travelFacing(w, flip);
        move.style.transform = travel;
      }
      clearTimeout(w._avGaitT);
      w._avGaitT = setTimeout(function () {
        w.classList.remove.apply(w.classList, GAITS);
      }, dur + 80);
      return dur;
    }
    (function amble() {
      w._avRoamT = setTimeout(function () {
        if (!w.isConnected) return;
        if (!motionAllowed(w)) return;
        if ((w._avBusy && Date.now() < w._avBusy) || w._avPetting || w.dataset.mushSide ||
            (w._bonsaiMotion && w._bonsaiMotion.active()) || w._avAway ||
            w._avDragMoved || w._avChasing || w.classList.contains("av-dragging")) { amble(); return; }
        var legs = 1, fast = false;
        if (spec.zoom && Math.random() < spec.zoom) { legs = 3; fast = true; }  // zoomies!
        else if (spec.hops) legs = spec.hops[0] + Math.floor(Math.random() * (spec.hops[1] - spec.hops[0] + 1));
        (function run(n) {
          var dur = stride(fast);
          if (!dur) { amble(); return; }
          clearTimeout(w._avChainT);
          w._avChainT = setTimeout(function () {
            if (n <= 1) amble(); else run(n - 1);
          }, dur + 140);
        })(legs);
      }, pause());
    })();
  }

  /* ---- roaming: the bat flies, the fish & dolphin swim ----------------- */
  function startRoam(w) {
    if (matureBat(w)) return; // The mature bat hovers over its perch.
    var kind = w.dataset.kind;
    if ((WALKERS[kind] || w.classList.contains("fam-plant")) && w.closest(".av-play")) { startWalk(w); return; }
    var swims = kind === "fish" || kind === "dolphin";
    if (w.dataset.gait !== "av-do-fly" && !swims) return;
    var move = w.querySelector(".avmove");
    if (!move) return;
    move.style.transformOrigin = "50% 50%";
    /* swimmers repeat a lazy figure-eight; the bat picks random waypoints */
    var fig8 = [[16, -5], [0, -10], [-16, -5], [0, 0]];
    var leg = 0, previousX = 0;
    (function hop() {
      w._avRoamT = setTimeout(function () {
        if (!w.isConnected) return;
        if (!motionAllowed(w)) return;
        if ((w._avBusy && Date.now() < w._avBusy) || w._avPetting || w.classList.contains("av-dragging")) { hop(); return; }
        var x, y;
        if (w._avChasing) { hop(); return; }
        if (swims) {
          var p = fig8[leg++ % fig8.length];
          x = p[0]; y = p[1];
        } else {
          x = Math.round((Math.random() - 0.5) * 44);
          y = Math.round((Math.random() - 0.7) * 26);   // bats prefer up
        }
        w.classList.add(w.dataset.gait);
        clearTimeout(w._avGaitT);
        w._avGaitT = setTimeout(function () { w.classList.remove(w.dataset.gait); }, 2400);
        var heading = Math.sign(x - previousX);
        if (swims) faceSwimmer(w, heading);
        else if (kind === "bat") w.dataset.batBank = heading === 0 ? "" : (heading < 0 ? "left" : "right");
        else if (turnsInFlight(w)) faceFlyer(w, heading);
        else travelFacing(w, heading);
        previousX = x;
        move.style.transition = "transform 2.4s ease-in-out";
        move.style.transform = "translate(" + x + "px," + y + "px)";
        hop();
      }, swims ? 2600 : 2600 + Math.random() * 2600);
    })();
  }

  /* ---- explore: the swimmer leaves its card and swims the whole page ----
   * Opt-in via the 🌊 button (fish/dolphin only — the template gates it). The
   * REAL svg is moved (not cloned) into a fixed, pointer-events:none overlay;
   * the holder carries the avwrap/fam-* classes and data-kind/mood because
   * every descendant selector (breathe, mood tint, av-do-*) stops matching the
   * moment the art leaves its wrap. Tap the swimming pet (or the button) to
   * send it home. Preference is remembered per device. -------------------- */
  var EXPLORE_KEY = "css-av-explore";
  function exploreOn() {
    try { return localStorage.getItem(EXPLORE_KEY) === "on"; } catch (e) { return false; }
  }
  function setExplore(on) {
    try { localStorage.setItem(EXPLORE_KEY, on ? "on" : "off"); } catch (e) {}
  }
  function syncExploreBtn(w, on) {
    var btn = w.querySelector(".av-explore-btn");
    if (btn) btn.setAttribute("aria-pressed", on ? "true" : "false");
  }

  function launchExplore(w) {
    if (w._avAway || !motionAllowed(w)) return;
    if (w.classList.contains("av-do-turn")) priorityAction(w, 0);
    var svg = w.querySelector("svg");
    var span = svg && svg.parentElement;
    if (!svg || !span) return;
    var r = span.getBoundingClientRect();
    var overlay = document.createElement("div");
    overlay.className = "av-explore-layer";
    var holder = document.createElement("span");
    holder.className = "avwrap " + (w.classList.contains("fam-plant") ? "fam-plant" : "fam-animal") +
                       " av-explore-pet";
    holder.dataset.kind = w.dataset.kind;
    if (w.dataset.mood) holder.dataset.mood = w.dataset.mood;
    holder._av = true;                    // the MutationObserver must never re-init it
    holder.style.width = r.width + "px";
    holder.style.height = r.height + "px";
    holder.style.transform = "translate(" + Math.round(r.left) + "px," + Math.round(r.top) + "px)";
    if (matureSwimmer(w)) {
      // Leave the pond at home while the original, interactive artwork travels.
      var pond = svg.cloneNode(false);
      pond.removeAttribute("id");
      var water = svg.querySelector(".av-water");
      pond.appendChild(water);
      span.appendChild(pond);
      w._avPond = pond;
    }
    holder.appendChild(svg);              // gradient url(#avg-*) refs resolve page-wide
    overlay.appendChild(holder);
    document.body.appendChild(overlay);
    w.classList.add("av-away");
    w._avAway = holder;
    w._avHomeSpan = span;
    startIdle(holder);                    // fins keep flicking, eyes keep blinking
    holder.addEventListener("click", function () {
      setExplore(false); syncExploreBtn(w, false); returnHome(w);
    });
    var homeX = r.left;
    (function voyage() {
      w._avExpT = setTimeout(function () {
        if (!w.isConnected || still() || asleep(w)) { returnHome(w); return; }
        if (document.hidden) { voyage(); return; }
        var x = 16 + Math.random() * Math.max(1, window.innerWidth - r.width - 32);
        var y = 72 + Math.random() * Math.max(1, window.innerHeight - r.height - 96);
        var dur = Math.max(2, Math.min(6, Math.abs(x - homeX) / 90));
        faceSwimmer(w, x < homeX ? -1 : 1);
        homeX = x;
        holder.style.transition = "transform " + dur.toFixed(2) + "s ease-in-out";
        holder.style.transform = "translate(" + Math.round(x) + "px," + Math.round(y) + "px)";
        if (w.dataset.kind === "dolphin" && Math.random() < 0.3) {
          holder.classList.add("av-do-hop");    // the dolphin leaps mid-swim
          setTimeout(function () { holder.classList.remove("av-do-hop"); }, 1000);
        }
        voyage();
      }, 2200 + Math.random() * 1800);
    })();
  }

  function returnHome(w) {
    var holder = w._avAway;
    if (!holder) return;
    clearTimeout(w._avExpT);
    if (w._avHomeSpan && motionAllowed(w)) {
      faceSwimmer(w, holder.getBoundingClientRect().left > w._avHomeSpan.getBoundingClientRect().left ? -1 : 1);
    }
    w._avAway = null;
    var svg = holder.querySelector("svg");
    function restore() {
      if (!holder.isConnected) return;
      clearTimeout(holder._avIdleT); clearTimeout(holder._avDoT);
      if (w._avPond) {
        svg.insertBefore(w._avPond.firstElementChild, svg.querySelector(".avmove"));
        w._avPond.remove();
        w._avPond = null;
      }
      if (svg && w._avHomeSpan) w._avHomeSpan.appendChild(svg);
      var overlay = holder.parentElement;
      holder.remove();
      if (overlay && overlay.classList.contains("av-explore-layer")) overlay.remove();
      w.classList.remove("av-away");
      prepareCompanionTurn(w);
    }
    if (still() || document.hidden || w._avOffscreen || !w.isConnected || !w._avHomeSpan) { restore(); return; }
    var r = w._avHomeSpan.getBoundingClientRect();
    holder.style.transition = "transform 1.1s ease-in-out";
    holder.style.transform = "translate(" + Math.round(r.left) + "px," + Math.round(r.top) + "px)";
    var fallback = setTimeout(restore, 1300);
    holder.addEventListener("transitionend", function (event) {
      if (event.target !== holder) return;
      clearTimeout(fallback); restore();
    });
  }

  function initExplore(w) {
    if (w._avExpInit || !w.querySelector(".av-explore-btn")) return;
    w._avExpInit = true;
    syncExploreBtn(w, exploreOn());
    if (exploreOn() && !still()) {
      setTimeout(function () {
        if (exploreOn() && !w._avAway && w.isConnected && !still()) launchExplore(w);
      }, 800);
    }
  }

  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".av-explore-btn");
    if (!btn) return;
    var w = btn.closest(".avwrap");
    if (!w) return;
    var on = !w._avAway;
    if (on && still()) return;            // no exploring under reduced motion
    setExplore(on);
    syncExploreBtn(w, on);
    if (on) launchExplore(w); else returnHome(w);
  });

  /* ---- curiosity: some companions watch your pointer --------------------
   * Younger owls use a ±12° disc swivel. Younger dogs, cats and birds get a
   * subtler ±8° glance. A fast pointer whooshing past the dog also gets it
   * excited (brief tail wag, cooled down so it can't wag forever). --------- */
  var WATCH = {
    owl: { max: 12, div: 16 },
    dog: { max: 8, div: 28 }, cat: { max: 8, div: 28 }, bird: { max: 8, div: 28 }
  };
  var watchRaf = null, lastPX = 0, lastPY = 0, lastPT = 0;
  document.addEventListener("pointermove", function (e) {
    if (still()) return;
    var now = Date.now(), vel = 0;
    if (lastPT && now > lastPT) {
      var dx = e.clientX - lastPX, dy = e.clientY - lastPY;
      vel = Math.sqrt(dx * dx + dy * dy) / (now - lastPT);   // px per ms
    }
    lastPX = e.clientX; lastPY = e.clientY; lastPT = now;
    if (watchRaf) return;
    watchRaf = requestAnimationFrame(function () {
      watchRaf = null;
      if (still()) return; // preference can change after the input was queued
      var wraps = document.querySelectorAll(".avwrap[data-kind]");
      var measured = [];
      // Read every box before changing transforms. Reading a head immediately
      // after tilting its stage forces a second style/layout flush on each move.
      for (var i = 0; i < wraps.length; i++) {
        var wr = wraps[i];
        if (!wr.hasAttribute("data-interactive") || !motionAllowed(wr) || wr._avAway || wr._avPetting) continue;
        var stage = matureDog(wr) || matureCat(wr) || wr._turtleMotion ? null : wr.querySelector(".av-tiltstage");
        var spec = WATCH[wr.dataset.kind];
        var partsBusy = wr._avPartBusyUntil && now < wr._avPartBusyUntil;
        var h = spec && !matureCat(wr) && !partsBusy ? wr.querySelector(".av-head") : null;
        var geometry = geometryFor(wr);
        var sr = stage ? positionedBox(wr, geometry, geometry.box) : null;
        // A pivot moves the dog's head across its torso between geometry snapshots.
        var r = h && matureDog(wr) ? h.querySelector(".farmdog-face").getBoundingClientRect()
          : h ? positionedBox(wr, geometry, geometry.head) : null;
        var excite = wr.dataset.kind === "dog" && vel > 1.5 &&
          (!wr._avNextExcite || now > wr._avNextExcite);
        measured.push({ wrap: wr, stage: stage, stageBox: sr, spec: spec,
          head: h, headBox: r, exciteBox: excite ? (sr || positionedBox(wr, geometry, geometry.box)) : null });
      }
      for (var j = 0; j < measured.length; j++) {
        var item = measured[j];
        var wr = item.wrap, stage = item.stage, sr = item.stageBox;
        var spec = item.spec, h = item.head, r = item.headBox;

        // ---- 3D lean: any interactive companion leans toward the cursor
        // while it's over the companion's own box (Spot Feedback #82, "make
        // the pet 3d") — a tilt-card effect, not species curiosity, so it
        // runs for every kind, not just the WATCH list below.
        if (stage && !matureFlyer(wr)) {
          var within = sr.width > 0 &&
            e.clientX >= sr.left && e.clientX <= sr.right &&
            e.clientY >= sr.top && e.clientY <= sr.bottom;
          if (matureRabbit(wr)) {
            releaseRabbitGaze(wr);
            if (within && !(wr._avPartBusyUntil > now) && e.pointerType !== "touch") {
              var look = (e.clientX - sr.left - sr.width / 2) / (sr.width * .45);
              wr.style.setProperty("--rabbit-look", Math.max(-1, Math.min(1, look)).toFixed(2));
              wr._rabbitGazeTimer = setTimeout(releaseRabbitGaze, 2000, wr);
            }
          } else if (within) {
            var lx = (e.clientX - (sr.left + sr.width / 2)) / (sr.width / 2);
            var ly = (e.clientY - (sr.top + sr.height / 2)) / (sr.height / 2);
            stage.style.transition = "";
            stage.style.transform = "rotateY(" + (lx * 10).toFixed(1) + "deg) " +
                                     "rotateX(" + (ly * -8).toFixed(1) + "deg)";
            stage._avTilted = true;
          } else if (stage._avTilted) {
            stage.style.transition = "transform .35s cubic-bezier(.22,1,.36,1)";
            stage.style.transform = "";
            stage._avTilted = false;
          }
        }
        if (!h || !r.width) continue;
        if (matureFlyer(wr)) {
          if (e.pointerType === "touch") continue;
          var limit = matureBird(wr) ? 2 : 1;
          var yaw = Math.max(-limit, Math.min(limit, (e.clientX - r.left - r.width / 2) / (r.width * .42)));
          wr.style.setProperty("--" + wr.dataset.kind + "-watch", yaw.toFixed(2));
          clearTimeout(h._avBackT);
          h._avBackT = setTimeout((function (wrap) {
            return function () { wrap.style.removeProperty("--" + wrap.dataset.kind + "-watch"); };
          })(wr), 2000);
          continue;
        }
        var tilt = Math.max(-spec.max, Math.min(spec.max,
                   (e.clientX - (r.left + r.width / 2)) / spec.div));
        if (matureDog(wr)) {
          var gaze = Math.max(-1, Math.min(1, (lastPX - (r.left + r.width / 2)) / (r.width * .65)));
          h.style.setProperty("--dog-look", gaze.toFixed(2));
        } else {
          h.style.transform = "rotate(" + tilt.toFixed(1) + "deg)";
          h.style.transition = "transform .5s ease";
        }
        clearTimeout(h._avBackT);
        h._avBackT = setTimeout((function (hh) {
          return function () { hh.style.transform = ""; hh.style.removeProperty("--dog-look"); };
        })(h), 2000);
        if (item.exciteBox) {
          var wb = item.exciteBox;
          var ex = e.clientX - (wb.left + wb.width / 2);
          var ey = e.clientY - (wb.top + wb.height / 2);
          if (ex * ex + ey * ey < 220 * 220) {
            wr._avNextExcite = now + 5000;
            wr.classList.add("av-do-wag");
            clearTimeout(wr._avWagT);
            wr._avWagT = setTimeout((function (ww) {
              return function () { ww.classList.remove("av-do-wag"); };
            })(wr), 1100);
          }
        }
      }
    });
  }, { passive: true });

  /* ---- what the companion says: personal, time-aware, care-aware --------
   * The bubble normally shows the pet's name; a tap swaps in a phrase for a
   * moment. Pools are weighted and never repeat back-to-back. English-only,
   * like the rest of the signed-in shell. -------------------------------- */
  var SPECIES_LINES = {
    dog:     ["Woof! Best day ever!", "Throw something — I'll fetch it!", "You're my favorite person."],
    cat:     ["Hmm. You may pet me.", "I knocked nothing over. Probably.", "Purrrr."],
    rabbit:  ["*wiggles nose*", "Got any carrots?", "Hop hop!"],
    bird:    ["Tweet! Nice to see you!", "La la la~ 🎵", "Look — I found a shiny thing!"],
    turtle:  ["Slow day. Perfect.", "No rush, no worries.", "Steady does it."],
    fish:    ["Blub blub.", "The water's lovely today.", "Just keep swimming~"],
    dolphin: ["Eee-ee! Race you!", "Did you see that flip?", "This whole page could be my ocean!"],
    owl:     ["Hoo… I see everything.", "Wisdom takes patience.", "Hoo's there?"],
    bat:     ["Hanging around, as usual.", "The night is young!", "Got mango?"],
    plant:   ["*rustles happily*", "Growing a little every day.", "Thanks for the sunshine."]
  };
  function phraseFor(w) {
    var pool = [];
    var h = new Date().getHours();
    var person = w.dataset.person || "";
    var greet = h < 12 ? "Good morning" : (h < 18 ? "Good afternoon" : "Good evening");
    pool.push([greet + (person ? ", " + person : "") + "!", 2]);
    var careBtn = w.querySelector(".av-care-btn");
    var waters = careBtn && careBtn.getAttribute("data-care-action") === "water";
    if (w.dataset.mood === "droopy") {
      pool.push(["I missed you…", 4]);
      pool.push([waters ? "A little water would be lovely…"
                        : "I could really use a snack…", 3]);
    }
    var last = Date.parse(w.dataset.lastCare || "");
    if (last && Date.now() - last < 6 * 3600 * 1000) {
      pool.push([waters ? "That water hit the spot!" : "That snack hit the spot!", 4]);
    }
    var streak = parseInt(w.dataset.careStreak || "0", 10);
    if (streak >= 3) pool.push(["Day " + streak + " of you looking after me!", 3]);
    var lines = SPECIES_LINES[w.dataset.kind] ||
                (w.classList.contains("fam-plant") ? SPECIES_LINES.plant : []);
    for (var i = 0; i < lines.length; i++) pool.push([lines[i], 2]);
    var total = 0, j;
    for (j = 0; j < pool.length; j++) if (pool[j][0] !== w._avLastPhrase) total += pool[j][1];
    var roll = Math.random() * total;
    for (j = 0; j < pool.length; j++) {
      if (pool[j][0] === w._avLastPhrase) continue;
      roll -= pool[j][1];
      if (roll <= 0) { w._avLastPhrase = pool[j][0]; return pool[j][0]; }
    }
    return pool[0][0];
  }
  /* show `text` in the bubble for a moment, then restore the pet's name */
  function bubbleFlash(w, text, ms) {
    var b = w.querySelector(".av-bubble");
    if (!b) return;
    if (w._avName === undefined) w._avName = b.textContent;
    b.textContent = text;
    b.classList.add("show");
    clearTimeout(w._avBubT);
    w._avBubT = setTimeout(function () {
      b.classList.remove("show");
      b.textContent = w._avName;
    }, ms || 2600);
  }

  /* ---- tap: happy bounce + sparkle + a personal word -------------------- */
  document.addEventListener("click", function (e) {
    if (e.target.closest(".av-care-btn, .succulent-walk-btn, .bonsai-walk-btn, .cactus-walk-btn, .plant-walk-btn, .fern-walk-btn, .sunflower-walk-btn") || e.target.closest(".av-sound-controls") ||
        e.target.closest(".av-explore-btn")) return;
    var w = e.target.closest(".avwrap[data-interactive]");
    // The space AROUND the companion — its name, stage line, the gaps beside
    // it ([data-pet-area] on the home greeting and the wellness hero) — taps
    // it too. People aimed at the pet and missed: those clicks were the home
    // screen's and wellness hub's remaining dead clicks. Real links inside
    // the area ("Change companion →") still go where they go.
    if (!w && !e.target.closest("a, button, input, select, textarea, label")) {
      var area = e.target.closest("[data-pet-area]");
      if (area) w = area.querySelector(".avwrap[data-interactive]");
    }
    if (!w || w._avDragMoved || w._avPetted || w._avAway) return;   // drags/pets aren't taps; nobody's home while exploring
    wake(w);                                           // a tap stirs a sleeper
    play("tap", w.dataset.kind);
    if (e.target.closest(".av-turn-btn")) {
      if (motionAllowed(w)) {
        if (w._bonsaiMotion) w._bonsaiMotion.reset();
        if (w._catMotion) w._catMotion.reset();
        if (w._turtleMotion) w._turtleMotion.reset();
        if (matureRabbit(w)) { clearRabbitReaction(w); releaseRabbitGaze(w); }
        // Side-on artwork must finish on the same heading it started on.
        var orbit = w.querySelector(".companion-orbit");
        if (orbit) {
          var fish = w.querySelector(".fish-turn"), dolphin = w.querySelector(".dolphin-heading");
          var left = w.dataset.dogFacing === "left" ||
            (w.dataset.travelFacing === "left" && (w.dataset.gait === "av-do-swim" || w.dataset.kind === "turtle")) ||
            (fish && fish.style.getPropertyValue("--fish-facing") === "-1") ||
            (dolphin && dolphin._turn && dolphin._turn.goal === 180);
          if (left) orbit.setAttribute("transform", "translate(120 0) scale(-1 1)");
          else orbit.removeAttribute("transform");
        }
        var replay = w.classList.contains("av-do-turn");
        priorityAction(w, 2600);
        if (replay) void w.offsetWidth;
        w.classList.add("av-do-turn");
        w._avDoT = setTimeout(function () { w.classList.remove("av-do-turn"); }, 2600);
      }
      return;
    }
    var keyboardFlight = matureFlyer(w) && e.detail === 0;
    var keyboardSwim = matureSwimmer(w) && e.detail === 0;
    var keyboardPlod = matureMushroom(w) && e.detail === 0;
    var keyboardTurtle = w._turtleMotion && e.detail === 0;
    var reactionDuration = matureCat(w) && e.detail === 0 ? 4600 : (matureBat(w) ? 1050 : 600);
    priorityAction(w, keyboardTurtle ? 8000 : keyboardPlod ? 6800 : keyboardFlight || keyboardSwim ? 2400 : reactionDuration + 200);
    if (matureRabbit(w)) {
      var now = Date.now();
      var playful = now - (w._rabbitLastTap || 0) <= 400;
      w._rabbitLastTap = playful ? 0 : now;
      clearRabbitReaction(w);
      releaseRabbitGaze(w);
      reactionSide(w, e);
      if (!still()) {
        w.classList.add(playful ? "av-rabbit-binky" : "av-rabbit-listen");
        w._rabbitTimer = setTimeout(function () { clearRabbitReaction(w); }, playful ? 920 : 820);
      }
    } else if (w._turtleMotion) {
      if (keyboardTurtle) w._turtleMotion.play();
      else reactionSide(w, e);
    } else if (w._bonsaiMotion || matureSucculent(w) || matureCactus(w) || matureBlossom(w) || matureFern(w) || matureSunflower(w)) {
      if (e.detail === 0) walkPlant(w);
      else if (matureFern(w) && motionAllowed(w)) {
        reactionSide(w, e);
        replayClass(w, "fern-tap", ALL_DO);
        w._avDoT = setTimeout(function () { w.classList.remove("fern-tap"); }, 1900);
      }
    } else if (w._catMotion) {
      if (e.detail === 0) w._catMotion.play();
      else reactionSide(w, e);
    } else if (matureMushroom(w)) {
      if (keyboardPlod && motionAllowed(w)) {
        replayClass(w, "av-do-plod", GAITS);
        w.classList.add("mush-walk-play");
        w._avGaitT = setTimeout(function () { w.classList.remove("av-do-plod", "mush-walk-play"); }, 6800);
      }
    } else if (keyboardFlight || keyboardSwim) {
      var gait = keyboardSwim ? "av-do-swim" : "av-do-fly";
      if (motionAllowed(w)) {
        replayClass(w, gait, GAITS);
        w._avGaitT = setTimeout(function () { w.classList.remove(gait); }, 2400);
      }
    } else if (matureBat(w) || matureDog(w) || matureFlyer(w) || matureSwimmer(w)) {
      reactionSide(w, e);
      if (motionAllowed(w)) {
        replayClass(w, "av-do-ear", ALL_DO);
        w._avDoT = setTimeout(function () { w.classList.remove("av-do-ear"); }, reactionDuration);
      }
    } else {
      replayClass(w, "happy");
    }
    bubbleFlash(w, phraseFor(w));
  });
  document.addEventListener("animationend", function (e) {
    if (e.animationName === "av-bounce") {
      var w = e.target.closest(".avwrap");
      if (w) w.classList.remove("happy");
    }
  });

  /* ---- care: water / feed ----------------------------------------------- */
  document.addEventListener("click", function (e) {
    var btn = e.target.closest(".av-care-btn");
    if (!btn) return;
    var w = btn.closest(".avwrap");
    if (!w) return;
    if (w._avAway) {                     // call it home first, then care
      setExplore(false); syncExploreBtn(w, false); returnHome(w);
      return;
    }
    var action = btn.getAttribute("data-care-action") || "";
    var cls = action === "water" ? "av-caring-water" : "av-caring-feed";
    wake(w);                                           // being cared for stirs a sleeper
    play(action, w.dataset.kind);
    if (w._turtleMotion) w._turtleMotion.reset();
    priorityAction(w, 3600);
    if (w._bonsaiMotion) w._bonsaiMotion.play("water");
    w.classList.remove("happy", "av-pounce");
    replayClass(w, cls, ["av-caring-water", "av-caring-feed"]);
    clearTimeout(w._avCareT);
    w._avCareT = setTimeout(function () { w.classList.remove(cls); }, 3600);
    try {
      fetch("/avatar/care", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: "action=" + encodeURIComponent(action)
      }).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (res) {
          if (!res || !res.ok) return;
          if (res.mood) w.dataset.mood = res.mood;
          if (res.last_care_at) w.dataset.lastCare = res.last_care_at;
          if (typeof res.streak === "number") w.dataset.careStreak = String(res.streak);
          // ALWAYS say something back. `counted` is false inside the 6-hour
          // cooldown (storage.AVATAR_CARE_COOLDOWN_HOURS) — that is a success,
          // not a failure, but saying nothing read as a dead button: it was the
          // app's single biggest friction source (78 + 26 rage clicks over 8
          // users, and spot feedback saying "Not watering" / "Di gumagana").
          // Under prefers-reduced-motion the care animation is suppressed too
          // (_avatars.html "animation:none !important"), so this bubble is the
          // ONLY feedback those users get at all.
          bubbleFlash(w, res.counted
            ? (action === "water" ? "Ahh, thank you! 💧" : "Yum! Thank you! 😋")
            : (action === "water" ? "Still nicely watered 💧" : "Still full, thank you! 😋"),
            2200);
          if (res.badge) badgeToast(w, res.badge);
        })
        .catch(function () {});                        // offline: cosmetic anyway
    } catch (err) { /* fetch unavailable: animation already played */ }
  });

  /* petting: a few hearts drift up while the hold lasts. Base opacity is 0 and
     the float animation raises it, so under reduced motion (animation:none)
     hearts simply never appear — the .av-spark pattern. */
  function spawnHearts(w) {
    if (still()) return;
    var n = 2 + Math.floor(Math.random() * 2);
    for (var i = 0; i < n; i++) {
      var s = document.createElement("span");
      s.className = "av-heart";
      s.textContent = "❤";
      s.style.left = (30 + Math.random() * 40) + "%";
      s.style.animationDelay = (i * 0.15).toFixed(2) + "s";
      w.appendChild(s);
      setTimeout((function (el) { return function () { el.remove(); }; })(s), 1800);
    }
  }

  /* a freshly-earned badge floats up over the companion (the permanent chip
     appears in the wellness hub's badge row on the next load) */
  function badgeToast(w, label) {
    var t = document.createElement("span");
    t.className = "av-badge-toast";
    t.textContent = "🏅 " + label;
    w.appendChild(t);
    play("badge", null);
    setTimeout(function () { t.remove(); }, 4200);     // also covers reduced-motion
  }

  /* ---- drag around the .av-play area ------------------------------------ */
  var POS_KEY = "css-av-pos";
  function initDrag(w) {
    if (!w.hasAttribute("data-drag") || w._avDrag) return;
    w._avDrag = true;
    var pos = { x: 0, y: 0 };
    var posKey = w.getAttribute("data-drag-key") || POS_KEY;
    w.addEventListener("transitionrun", function (e) {
      if (e.target === w && e.propertyName === "transform") syncGeometryTransition(w);
    });
    function apply(animated) {
      if (w._avPosX === pos.x && w._avPosY === pos.y) {
        // No CSS transition starts for an unchanged destination. Keep the
        // current timeline instead of replacing it with a pending record.
        if (!animated || still()) w._avMotion = null;
        return;
      }
      var from = geometryPosition(w);
      w._avMotion = animated && !still() ? { fromX: from.x, fromY: from.y, start: null } : null;
      w._avPosX = pos.x; w._avPosY = pos.y;
      w.style.transform = "translate(" + pos.x + "px," + pos.y + "px)";
    }
    function playBounds() { return geometryFor(w).bounds; }
    function clampToPlay(bounds) {
      bounds = bounds || playBounds();
      if (!bounds) return;
      pos.x = Math.max(bounds.minX, Math.min(bounds.maxX, pos.x));
      pos.y = Math.max(bounds.minY, Math.min(bounds.maxY, pos.y));
    }
    function save() {
      try { localStorage.setItem(posKey, JSON.stringify(pos)); } catch (e) {}
    }
    try {
      var saved = JSON.parse(localStorage.getItem(posKey) || "null");
      if (saved && typeof saved.x === "number" && typeof saved.y === "number") {
        pos = saved; clampToPlay(); apply(true);
      }
    } catch (e) {}

    var start = null;
    w.addEventListener("pointerdown", function (e) {
      if (e.target.closest(".av-care-btn, .succulent-walk-btn, .bonsai-walk-btn, .cactus-walk-btn, .plant-walk-btn, .fern-walk-btn, .sunflower-walk-btn") || e.target.closest(".av-sound-controls") ||
          e.target.closest(".av-explore-btn, .av-hide-btn, .av-turn-btn") || w._avAway) return;
      // A link inside the companion ("Change companion →") must stay a link: capturing
      // the pointer here sends its click to the companion instead (spot feedback #242).
      if (e.target.closest("a[href]")) return;
      var settle = 0;                                     // how far the art still is from where it comes back to
      if (w._avGX) {
        // walk the art back under the hand: the drag clamp works on the wrap
        // box, so a leftover roam offset would make grab and pet disagree
        var mv = w.querySelector(".avmove");
        if (mv) {
          var shown = getComputedStyle(mv).transform;
          settle = shown && shown !== "none" ? new DOMMatrixReadOnly(shown).m41 : 0;
          mv.style.transition = "transform .3s ease"; mv.style.transform = "";
        }
        w._avGX = 0;
      }
      wake(w);
      w.style.transition = "";
      start = { px: e.clientX, py: e.clientY, x: pos.x, y: pos.y };
      w.setPointerCapture(e.pointerId);
      if (w._turtleMotion || matureCat(w) || matureRabbit(w) || matureDog(w) || matureFlyer(w) || matureSwimmer(w)) reactionSide(w, e, settle);
      // held still long enough = petting, not a tap and not a drag
      clearTimeout(w._avPetT);
      w._avPetT = setTimeout(startPet, 450);
    });
    function startPet() {
      if (!w.isConnected || document.hidden || w._avOffscreen) return;
      priorityAction(w, 1000);
      if (matureRabbit(w)) {
        clearRabbitReaction(w);
        releaseRabbitGaze(w);
        w._rabbitLastTap = 0;
      }
      w._avPetting = true;
      w.classList.add("av-petting");
      play("pet", w.dataset.kind);
      spawnHearts(w);
      clearInterval(w._avHeartI);
      if (!still()) w._avHeartI = setInterval(function () { spawnHearts(w); }, 900);
    }
    function stopPet() {
      clearTimeout(w._avPetT);
      clearInterval(w._avHeartI);
      if (!w._avPetting) return;
      w._avPetting = false;
      if (w._turtleMotion) w._turtleMotion.release();
      if (w._catMotion) w._catMotion.release();
      w.classList.remove("av-petting");
      w._avPetted = true;                                  // the release is not a tap
      setTimeout(function () { w._avPetted = false; }, 0);
    }
    w.addEventListener("pointermove", function (e) {
      if (!start) return;
      // A held succulent follows the finger across its face. An immediate swipe still drags.
      if (w.classList.contains("succulent-held") || w.classList.contains("bonsai-held") || w.classList.contains("cactus-held") || w.classList.contains("plant-held") || w.classList.contains("fern-held") || w.classList.contains("sunflower-held")) return;
      if (w._avPetting && (w._catMotion || w._turtleMotion)) { reactionSide(w, e); return; }
      // A held mushroom follows the finger across its cap. Moving before
      // the hold engages keeps the normal drag gesture.
      if (w.hasAttribute("data-mush-hold")) return;
      var dx = e.clientX - start.px, dy = e.clientY - start.py;
      if (!w._avDragMoved && Math.abs(dx) + Math.abs(dy) <= 4) return;
      var bounds = playBounds();              // read before gesture/class writes
      if (!w._avDragMoved) {
        if (w._avReleasePlant) w._avReleasePlant();
        if (w._avResetMushroom) w._avResetMushroom();
        stopPet();                                         // movement means drag, not pet
        clearTimeout(w._avPetT);
        if (w._turtleMotion) w._turtleMotion.reset();
        w._avDragMoved = true;
        w.classList.add("av-dragging");
      }
      pos.x = start.x + dx; pos.y = start.y + dy;
      clampToPlay(bounds); apply();
    });
    function done() {
      stopPet();
      if (!start) return;
      start = null;
      w.classList.remove("av-dragging");
      if (w._avDragMoved) save();
      setTimeout(function () { w._avDragMoved = false; }, 0);  // let click see it
    }
    w.addEventListener("pointerup", done);
    w.addEventListener("pointercancel", done);

    /* ---- chase: with data-chase the pet trots after a mouse pointer that is
     * moving over (or near) its .av-play stage, pounces when it catches up,
     * then loses interest a few seconds after the pointer goes still. ------- */
    if (w.hasAttribute("data-chase")) {
      var ptr = null, lastMove = 0, caught = 0;
      w._avPointerListener = function (e) {
        if (e.pointerType === "touch" || !motionAllowed(w)) return;
        ptr = { x: e.clientX, y: e.clientY }; lastMove = Date.now();
        if (!w._avChaseI) w._avStartChase();
      };
      document.addEventListener("pointermove", w._avPointerListener, { passive: true });
      var stopChase = w._avStopChase = function () {
        clearInterval(w._avChaseI); w._avChaseI = null;
        if (!w._avChasing) return;
        w._avChasing = false;
        w.classList.remove.apply(w.classList, GAITS);
        w.classList.remove("av-chasing");
        w.style.transition = "";
      };
      w._avStartChase = function () {
        if (w._avChaseI) return;
        w._avChaseI = setInterval(function () {
        if (!w.isConnected) { stopChase(); return; }
        var play = w.closest(".av-play");
        if (!ptr || !play || !motionAllowed(w) || w._avAway || w._avPetting ||
            (w._avBusy && Date.now() < w._avBusy && !w._avChasing) ||
            w._avDragMoved || start || Date.now() - lastMove > 5000) { stopChase(); return; }
        var geometry = geometryFor(w), pr = geometry.play;
        if (ptr.x < pr.left - 140 || ptr.x > pr.right + 140 ||
            ptr.y < pr.top - 100 || ptr.y > pr.bottom + 100) { stopChase(); return; }
        var wr = positionedBox(w, geometry, geometry.box);
        var dx = ptr.x - (wr.left + wr.width / 2), dy = ptr.y - (wr.top + wr.height * 0.6);
        if (w.dataset.gait !== "av-do-fly" && w.dataset.gait !== "av-do-swim") dy = 0;
        var dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 55) {                              // got it! pounce, then wait
          stopChase();
          if (Date.now() - caught > 2500) {
            caught = Date.now();
            replayClass(w, "av-pounce");
            setTimeout(function () { w.classList.remove("av-pounce"); }, 850);
          }
          return;
        }
        var bounds = playBounds(play);        // all layout reads precede gait writes
        var k = Math.min(1, 32 / dist);              // up to 32px per 80ms tick (~400px/s)
        if (!w._avChasing) {
          w._avChasing = true;
          clearTimeout(w._avGaitT);
          w.classList.add("av-chasing", w.dataset.gait);
          if (w._avGX) { w._avGX = 0; }
        }
        var mv = w.querySelector(".avmove");
        if (mv) {
          if (mv.style.transition !== "transform 0.15s") mv.style.transition = "transform .15s";
          var direction = dx < 0 ? -1 : 1;
          if (w.dataset.gait === "av-do-swim") faceSwimmer(w, direction);
          else if (w.dataset.kind === "bat") {
            var bank = Math.abs(dx) < 4 ? "" : (direction < 0 ? "left" : "right");
            if (w.dataset.batBank !== bank) w.dataset.batBank = bank;
          } else if (w.dataset.kind === "rabbit") {
            var rabbitFacing = direction < 0 ? "left" : "right";
            if (w.dataset.rabbitFacing !== rabbitFacing) w.dataset.rabbitFacing = rabbitFacing;
          } else if (turnsInFlight(w)) {
            faceFlyer(w, direction);
          } else travelFacing(w, direction);
          if (mv.style.transform) mv.style.transform = "";
        }
        w._avBusy = Date.now() + 300;
        if (w.style.transition !== "transform 0.08s linear") w.style.transition = "transform .08s linear";
        // Ignore numerical drift below a hundredth of a CSS pixel. At a
        // clamped edge it otherwise restarts an invisible transition forever.
        if (Math.abs(dx * k) >= .01) pos.x += dx * k;
        if (Math.abs(dy * k) >= .01) pos.y += dy * k;
        clampToPlay(bounds); apply(true);
      }, 80);
      };
    }
    w.addEventListener("keydown", function (e) {
      if (!e.target.closest(".av-play-btn")) return;
      var d = { ArrowLeft: [-8, 0], ArrowRight: [8, 0], ArrowUp: [0, -8], ArrowDown: [0, 8] }[e.key];
      if (!d) return;
      e.preventDefault();
      wake(w);
      if (w.dataset.gait === "av-do-swim" && d[0] && motionAllowed(w)) faceSwimmer(w, Math.sign(d[0]));
      if (turnsInFlight(w) && d[0] && motionAllowed(w)) {
        w.style.setProperty("--" + w.dataset.kind + "-watch", String(Math.sign(d[0])));
      }
      if (d[0] && motionAllowed(w) && (matureDog(w) || w.classList.contains("fam-plant") ||
          (w.dataset.stage !== "7" && ["cat","dog","bird","turtle"].includes(w.dataset.kind)))) {
        travelFacing(w, Math.sign(d[0]));
      }
      if (w._turtleMotion && d[0]) w._turtleMotion.cue(Math.sign(d[0]));
      pos.x += d[0]; pos.y += d[1];
      clampToPlay(); apply(true); save();
    });
  }

  /* ---- level-up reveal: notices the tracked wellness stage rising since the
   * last visit and announces the newly earned regalia (templates/_avatars_art
   * .html _regalia/_pot_regalia) through the same badge toast + sound used for
   * a freshly-earned wellness badge. Scoped to [data-interactive] only — the
   * viewer's OWN companion — so looking at someone else's avatar on a person
   * page never fires someone else's level-up. Keyed per device by species so
   * switching companions doesn't read as a level-up; the first time a given
   * species is ever seen just records its stage silently. --------------- */
  var STAGE_SEEN_PREFIX = "css-av-stage-seen-";
  var REGALIA_NAMES = { 2: "Bronze Collar", 3: "Silver Bandana", 4: "Gold Medal",
                         5: "Royal Cape", 6: "Champion's Crown" };
  function checkLevelUp(w) {
    if (!w.hasAttribute("data-interactive")) return;
    var stage = parseInt(w.dataset.stage || "1", 10);
    var key = STAGE_SEEN_PREFIX + w.dataset.kind;
    var seen;
    try { seen = parseInt(localStorage.getItem(key) || "0", 10); } catch (e) { seen = 0; }
    if (seen && stage > seen) {
      var name = REGALIA_NAMES[stage];
      if (name) {
        // let the page settle (idle loop, sleep check) before popping the toast
        setTimeout(function () {
          if (!w.isConnected) return;
          badgeToast(w, "New gear: " + name + "!");
          play("badge", null);
        }, 900);
      }
    }
    try { localStorage.setItem(key, String(stage)); } catch (e) {}
  }

  /* ---- boot ------------------------------------------------------------- */
  function initAll() {
    var wraps = document.querySelectorAll(".avwrap[data-kind]");
    for (var i = 0; i < wraps.length; i++) {
      var w = wraps[i];
      if (w._av) continue;
      w._av = true;
      refreshSleep(w);
      // Picker/growth/teaser copies are illustrations, not additional pets.
      if (!w.hasAttribute("data-interactive")) continue;
      if (w.dataset.kind === "turtle" && w.dataset.stage === "7") initPaintedTurtle(w);
      if (matureCat(w)) initPaintedCat(w);
      if (matureMushroom(w)) initMushroom(w);
      initDrag(w);
      if (w.dataset.kind === "bonsai" && w.dataset.stage === "7") w._bonsaiMotion = initBonsaiMotion(w);
      if (w._bonsaiMotion || matureSucculent(w) || matureCactus(w) || matureBlossom(w) || matureFern(w) || matureSunflower(w)) initPlantTouch(w);
      trackGeometry(w);
      initExplore(w);
      registerMotion(w);
      checkLevelUp(w);
    }
    if (window.AvatarAudio) window.AvatarAudio.sync();
  }
  // re-evaluate bedtime every 5 minutes so the page crosses 9pm/6am live
  setInterval(function () {
    var wraps = document.querySelectorAll(".avwrap[data-kind]");
    for (var i = 0; i < wraps.length; i++) { refreshSleep(wraps[i]); if (wraps[i].hasAttribute("data-interactive")) syncMotion(wraps[i]); }
  }, 300000);
  if (mq) {
    var motionPreferenceChanged = function (event) {
      reducedMotion = !!event.matches;
      motionWraps.forEach(syncMotion);
      if (!still()) return;
      // motion turned off mid-session: freeze the movers where they are
      var moves = document.querySelectorAll(".avwrap[data-kind] .avmove");
      for (var i = 0; i < moves.length; i++) {
        moves[i].style.transition = "none";
        moves[i].style.transform = "";
      }
      var wraps = document.querySelectorAll(".avwrap[data-kind]");
      for (var j = 0; j < wraps.length; j++) {
        wraps[j].classList.remove.apply(wraps[j].classList, GAITS);
        wraps[j]._avGX = 0;
        if (wraps[j]._avAway) returnHome(wraps[j]);   // explorer comes straight home
      }
    };
    if (mq.addEventListener) mq.addEventListener("change", motionPreferenceChanged);
    else if (mq.addListener) mq.addListener(motionPreferenceChanged);
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll);
  } else {
    initAll();
  }
  // pickers/pages that swap avatars in later still get the idle engine
  if (window.MutationObserver) {
    new MutationObserver(function (records) {
      releaseRemovedMotion();
      var addedAvatar = false, changedArt = false;
      for (var i = 0; i < records.length; i++) {
        var nodes = records[i].addedNodes;
        for (var j = 0; j < nodes.length; j++) {
          var node = nodes[j];
          if (node.nodeType !== 1) continue;
          if (node.matches(".avwrap[data-kind]") || node.querySelector(".avwrap[data-kind]")) addedAvatar = true;
          if (node.matches("svg[data-avatar-kind]") || node.querySelector("svg[data-avatar-kind]")) changedArt = true;
        }
      }
      if (changedArt) invalidateGeometry();
      if (addedAvatar) {
        clearTimeout(initAll._t);
        initAll._t = setTimeout(initAll, 200);
      }
    }).observe(document.documentElement, { childList: true, subtree: true });
  }
})();

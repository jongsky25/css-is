// Use a page-sized dialog so the floor works in mobile browsers and embedded Spaces.
window.officeFloorCamera = function (room, centerCamera, openMap, positionOf) {
  "use strict";
  const viewer = document.getElementById("of-viewer");
  const stage = document.getElementById("of-stage");
  const expand = document.getElementById("of-expand");
  const exit = document.getElementById("of-exit");
  const home = room.parentNode;
  const sibling = room.nextSibling;
  const pointers = new Map();
  const followButtons = document.querySelectorAll("[data-follow]");
  const cafeFollow = viewer.querySelector(".cafe-follow");
  const places = document.getElementById("of-places");
  const meButton = document.getElementById("of-me");
  const placesButton = document.getElementById("of-places-open");
  const plan = document.getElementById("of-plan");
  const frame = document.getElementById("of-frame");
  const pin = document.getElementById("of-pin");
  let following = false, own;
  let camera, map, scale = 1, suppressClick = false, savedScroll, pageScroll;
  const rect = el => el.getBoundingClientRect();

  const fitButton = viewer.querySelector('[data-scale="fit"]');
  let mode, size, focusX, focusY, mapWidth, mapHeight;

  function dimensions() {
    const width = camera.clientWidth, height = camera.clientHeight;
    const sea = map.querySelector(".beach-sea");
    const ratio = sea ? 1 / (.75 + 1 / parseFloat(getComputedStyle(sea).aspectRatio)) : 4 / 3;
    const fit = Math.min(width, height * ratio);
    const fill = Math.max(width, height * ratio) / fit;
    // In short landscape views fit the whole sand painting below the
    // toolbar. Keep scale 1 available for the entire bay and for kayaking.
    const shore = sea && width > height && height <= 500 ?
      Math.max(1, Math.min(width, (height - 56) / .75) / fit) : 0;
    return {width, height, fit, fill, ratio, shore};
  }
  function layout(next) {
    size = next;
    if (mode === "fill") scale = size.fill;
    if (mode === "fit") scale = size.shore && !map.querySelector('.me[data-item="kayak"]') ? size.shore : 1;
    mapWidth = size.fit * scale;
    mapHeight = mapWidth / size.ratio;
    map.style.setProperty("--map-width", mapWidth + "px");
    viewer.style.setProperty("--floor-side", Math.max(0, (size.width-mapWidth)/2) + "px");
    viewer.style.setProperty("--floor-top", Math.max(0, (size.height-mapHeight)/2) + "px");
    const spare = (size.height - mapHeight) / 2;
    overview.hidden = mode !== "fit" || placesButton.hidden || spare < 158 || toolbar.hidden;
    if (!overview.hidden) {
      overview.style.setProperty("--above", stage.offsetTop + "px");
      overview.style.setProperty("--space", spare + "px");
    }
    const label = mode === "fit" ? "Fill screen" : "Fit floor";
    if (fitButton.getAttribute("aria-label") === label) return;
    fitButton.textContent = label;
    fitButton.setAttribute("aria-label", label);
    fitButton.dataset.compact = mode === "fit" ? "Fill" : "Fit";
  }
  function centerOn(x, y) {
    camera.scrollTo(mapWidth*x - size.width/2, mapHeight*y - size.height/2);
  }
  function frameBeach() {
    if (mode === "fit") {
      centerOn(.5, 1);
      return;
    }
    // The top of the frame is sky. Center Fill on the actual sand coordinates.
    const point = positionOf(map.querySelector(".of-mate.me")) || {x:50,y:50};
    centerOn(point.x / 100, 1 - .75 * size.ratio * (1 - point.y / 100));
  }
  function kayakChanged() {
    if (!viewer.open || !size.shore) return;
    mode = "fit";
    layout(size);
    frameBeach();
    rememberCenter();
  }
  // Reuse the camera center and the walker's foot coordinates. No layout
  // reads on walking frames, and only write when a viewport edge is crossed.
  let edgeX = 0, edgeY = 0;
  function pointToMe(point) {
    const dx = (point.x / 100 - focusX) * mapWidth;
    const dy = (point.y / 100 - focusY) * mapHeight;
    const x = Math.abs(dx) > size.width / 2 + .5 ? Math.sign(dx) : 0;
    const y = Math.abs(dy) > size.height / 2 + .5 ? Math.sign(dy) : 0;
    if (x === edgeX && y === edgeY) return;
    edgeX = x;
    edgeY = y;
    const direction = [y < 0 ? "up" : y > 0 ? "down" : "", x < 0 ? "left" : x > 0 ? "right" : ""]
      .filter(Boolean).join(" ");
    if (direction) {
      meButton.dataset.direction = direction;
      meButton.style.setProperty("--bearing", Math.atan2(y, x) + "rad");
    } else delete meButton.dataset.direction;
    meButton.title = "Center on my companion" + (direction ? " (" + direction + ")" : "");
    meButton.setAttribute("aria-label", "Me · " + meButton.title);
  }
  function rememberCenter() {
    if (!viewer.open || camera.clientWidth !== size.width || camera.clientHeight !== size.height) return;
    focusX = mapWidth > size.width ? (camera.scrollLeft + size.width/2)/mapWidth : 0.5;
    focusY = mapHeight > size.height ? (camera.scrollTop + size.height/2)/mapHeight : 0.5;
    if (own) pointToMe(positionOf(own));
    if (places.open) showFrame();
  }
  // Lay out the destination once, then let the browser move the live map
  // from its old screen rectangle. No per-frame resizing of the SVGs.
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let glide;
  function finishGlide() {
    glide?.animation.cancel();
    glide = null;
  }
  function changeView(update) {
    finishPinch();
    const animate = !placesButton.hidden && !reducedMotion.matches &&
      !document.hidden && !room.querySelector(".of-light.of-quiet");
    const start = animate && rect(map);
    finishGlide();
    update();
    rememberCenter();
    if (!start) return;
    const end = rect(map);
    const dx = start.left - end.left + (start.width - end.width) / 2;
    const dy = start.top - end.top + (start.height - end.height) / 2;
    const distance = Math.hypot(dx, dy, start.width - end.width);
    if (distance < 3) return;
    const pose = (x, y, width) => `translate(${x}px,${y}px) scale(${width / end.width})`;
    const frames = [{transform:pose(dx, dy, start.width)}];
    // A letterboxed axis cannot scroll yet. Keep it centered until the
    // floor fills that axis, so a touch can stop at any intermediate view.
    const fillWidth = size.fit * size.fill;
    if (start.width < fillWidth - .5 && end.width > fillWidth + .5) {
      const offset = (fillWidth - start.width) / (end.width - start.width);
      const x = start.width < size.width - .5 ? dx : dx * (1 - offset);
      const y = start.height < size.height - .5 ? dy : dy * (1 - offset);
      frames.push({offset, transform:pose(x, y, fillWidth)});
    }
    frames.push({transform:pose(0, 0, end.width)});
    const animation = map.animate(frames, {
      id:"of-camera-glide", duration:Math.min(320, 160 + distance * .22), easing:"cubic-bezier(.22,.65,.26,1)"
    });
    glide = {animation, update};
    animation.onfinish = () => { if (glide?.animation === animation) glide = null; };
  }
  // A gesture takes over at the position currently under the fingers.
  function takeControl() {
    finishPinch();
    if (!glide) return;
    const visible = rect(map), box = rect(camera);
    finishGlide();
    applyView(visible.width / size.fit, box.left - visible.left, box.top - visible.top);
  }
  function applyView(value, left, top) {
    scale = value;
    mode = scale === 1 && !size.shore ? "fit" : "zoom";
    layout(size);
    camera.scrollTo(left, top);
    rememberCenter();
  }
  reducedMotion.addEventListener("change", finishGlide);
  function resize() {
    if (!viewer.open) return;
    const next = dimensions();
    if (next.width === size.width && next.height === size.height) return;
    // A clipped destination can differ from the old camera center. On
    // rotation, frame that destination again using the new dimensions.
    finishPinch();
    const destination = glide?.update;
    finishGlide();
    layout(next);
    if (destination) destination();
    else if (selected) frameLandmark(selected.dataset.viewX/100,selected.dataset.viewY/100,selected);
    else if (following) centerCamera();
    else if (size.shore && mode !== "zoom") frameBeach();
    else centerOn(focusX, focusY);
    rememberCenter();
  }
  new ResizeObserver(resize).observe(stage);

  // Resizing the Office changes container units for every companion. During
  // a pinch, transform the live map and commit its layout only on release.
  let pinch;
  function previewPinch(from, to) {
    if (!pinch) {
      const start = rect(map), box = rect(camera);
      pinch = {
        box, start, span:from.span,
        anchorX:from.x - start.left, anchorY:from.y - start.top
      };
    }
    const p = pinch;
    p.scale = Math.max(1, Math.min(size.fill * 5, scale * to.span / p.span));
    const ratio = p.scale / scale;
    // Keep the original floor point under the midpoint, centering any
    // axis that becomes smaller than the viewport.
    function offset(view, length, position) {
      const space = view - length * ratio;
      return space >= 0 ? space / 2 : Math.min(0, Math.max(space, position));
    }
    p.left = offset(size.width, mapWidth, to.x - p.box.left - p.anchorX * ratio);
    p.top = offset(size.height, mapHeight, to.y - p.box.top - p.anchorY * ratio);
    const dx = p.box.left + p.left - p.start.left + mapWidth * (ratio - 1) / 2;
    const dy = p.box.top + p.top - p.start.top + mapHeight * (ratio - 1) / 2;
    map.style.transform = `translate(${dx}px,${dy}px) scale(${ratio})`;
  }
  function finishPinch() {
    if (!pinch) return;
    map.style.removeProperty("transform");
    applyView(pinch.scale, -pinch.left, -pinch.top);
    pinch = null;
  }

  // Keep the same floor point under the fingers as they spread and move.
  function zoomAt(value, from, to = from) {
    if (value === scale) {
      camera.scrollBy(from.x - to.x, from.y - to.y);
      return;
    }
    const before = rect(map);
    const x = (from.x - before.left) / before.width;
    const y = (from.y - before.top) / before.height;
    scale = Math.max(1, Math.min(size.fill * 5, value));
    mode = scale === 1 && !size.shore ? "fit" : "zoom";
    layout(size);
    const after = rect(map);
    camera.scrollLeft += after.left + x * after.width - to.x;
    camera.scrollTop += after.top + y * after.height - to.y;
    rememberCenter();
  }

  function open() {
    camera = room.querySelector('.of-scene[data-scene="' + room.dataset.scene + '"] .of-camera');
    map = camera.querySelector(".beach-frame, .of-map");
    pageScroll = [window.scrollX, window.scrollY];
    savedScroll = [camera.scrollLeft, camera.scrollTop];
    mode = "fill";
    if (cafeFollow) cafeFollow.hidden = room.dataset.scene !== "cafe";
    placesButton.hidden = room.dataset.scene !== "office";
    own = placesButton.hidden ? null : map.querySelector(".of-mate.me");
    meButton.hidden = !own;
    stage.append(room);
    viewer.showModal();
    layout(dimensions());
    if (size.shore) frameBeach();
    else centerCamera();
    rememberCenter();
    camera.addEventListener("scroll", rememberCenter);
    exit.focus({preventScroll:true});
  }
  expand.addEventListener("click", open);
  function setFollow(active) {
    following = active;
    placesButton.classList.toggle("of-following", active);
    placesButton.title = active ? "Places · Following companion" : "Office places";
    for (const button of followButtons) {
      button.setAttribute("aria-pressed", String(active));
      button.textContent = active ? "Stop following" : "Follow companion";
    }
  }
  function returnToCompanion() {
    releaseStop();
    changeView(() => {
      if (scale < size.fill) { mode = "fill"; layout(size); }
      const point = own && positionOf(own);
      if (point) centerOn(point.x / 100, point.y / 100);
      else centerCamera();
    });
  }
  for (const button of followButtons) {
    button.addEventListener("click", () => {
      if (places.open) places.close();
      if (!viewer.open) expand.click();
      setFollow(!following);
      if (following) returnToCompanion();
    });
  }
  // The plan and its shortcuts move the camera only. Reuse the map's 4:3
  // coordinates, including when one axis fits entirely inside the viewer.
  function showFrame() {
    frame.style.left = 100 * camera.scrollLeft / mapWidth + "%";
    frame.style.top = 100 * camera.scrollTop / mapHeight + "%";
    frame.style.width = Math.min(100, 100 * size.width / mapWidth) + "%";
    frame.style.height = Math.min(100, 100 * size.height / mapHeight) + "%";
  }
  function markCompanion(point) {
    pin.hidden = !point;
    if (!point) return;
    pin.style.left = point.x + "%";
    pin.style.top = point.y + "%";
  }
  // Search the same Office actors the map renders. Keep links to their
  // buttons so a result always uses the latest position, even mid-walk.
  const people = document.getElementById("of-people");
  const showPeople = document.getElementById("of-show-people");
  const showPlaces = document.getElementById("of-show-places");
  const placeList = document.getElementById("of-place-list");
  const help = document.getElementById("of-places-help");
  const placeHelp = help.textContent;
  const search = people.querySelector("input");
  const count = document.getElementById("of-people-count");
  const here = document.getElementById("of-here");
  const viewport = window.visualViewport;
  // A phone keyboard can cover the layout viewport without changing 100dvh.
  // Only track the visible area while the directory is on screen.
  function fitDirectory() {
    const height = viewport.height;
    places.style.setProperty("--guide-height", height + "px");
    places.style.setProperty("--guide-center", viewport.offsetTop + height / 2 + "px");
    places.classList.toggle("of-short", height < 380);
    places.classList.toggle("of-tight", height < 265);
  }

  const results = document.getElementById("of-results");
  const rows = new Map();
  const searchable = text => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  let located, highlightTimer;
  function clearHighlight() {
    if (!located) return;
    clearTimeout(highlightTimer);
    located.classList.remove("of-located");
    located = null;
  }
  function locate(companion) {
    const point = positionOf(companion);
    if (!point) return;
    lookAt(point.x / 100, point.y / 100);
    highlight(companion);
  }
  function highlight(companion) {
    clearHighlight();
    located = companion;
    companion.classList.add("of-located");
    companion.focus({preventScroll:true});
    highlightTimer = setTimeout(clearHighlight, 5000);
  }
  meButton.addEventListener("click", () => {
    if (!own) return;
    returnToCompanion();
    highlight(own);
  });
  function filterPeople(resetScroll = true) {
    const hereOnly = here.getAttribute("aria-pressed") === "true";
    const query = searchable(search.value.trim());
    let matches = 0;
    for (const {row, key} of rows.values()) {
      const hide = (hereOnly && row.dataset.state !== "here") || !key.includes(query);
      if (row.hidden !== hide) row.hidden = hide;
      if (!row.hidden) matches++;
    }
    if (resetScroll) results.scrollTop = 0;
    count.textContent = !rows.size ? "No companions on this floor." :
      !matches ? (query ? "No matches" : "No one here yet") :
      matches + (matches === 1 ? " companion" : " companions");
  }
  function updatePerson(companion) {
    const entry = rows.get(companion);
    if (!entry) return;
    const {row} = entry;
    const {state, team} = companion.dataset;
    row.dataset.state = state;
    row.querySelector(".of-person-state").textContent =
      state === "here" ? "Here now" : state === "online" ? "Online" : "Offline";
    row.querySelector("small").textContent = [team, companion.parentElement.dataset.roomName].filter(Boolean).join(" · ");
  }
  // Only presence changes and transfers between rooms affect a result.
  // Walking frames and gestures never rebuild the list or change its order.
  const changes = new MutationObserver(records => {
    let presenceChanged = false;
    for (const record of records) {
      if (record.type === "attributes") {
        updatePerson(record.target);
        presenceChanged = true;
      } else record.addedNodes.forEach(updatePerson);
    }
    if (presenceChanged && here.getAttribute("aria-pressed") === "true") filterPeople(false);
  });
  // Only instantiate the detailed SVG artwork near the visible rows.
  const portraits = new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      const use = target.querySelector("use");
      if (isIntersecting) use.setAttribute("href", use.dataset.art);
      else use.removeAttribute("href");
    }
  }, {root:results, rootMargin:"80px 0px"});
  function buildPeople() {
    const template = people.querySelector("template").content.firstElementChild;
    const simple = room.querySelector(".of-light").classList.contains("of-quiet");
    const roster = Array.from(map.querySelectorAll(".of-spot > .of-mate"));
    roster.sort((a,b) => a.dataset.name.localeCompare(b.dataset.name));
    for (const companion of roster) {
      const {name, team, id} = companion.dataset;
      const row = template.cloneNode(true);
      row.querySelector("strong").textContent = name + (companion.classList.contains("me") ? " (you)" : "");
      const art = !simple && companion.querySelector("svg[data-avatar-kind]");
      if (art) {
        if (!art.id) art.id = "of-portrait-" + id;
        row.querySelector("use").dataset.art = "#" + art.id;
        portraits.observe(row);
      } else {
        row.querySelector("text").textContent = Array.from(name.trim())[0]?.toUpperCase() || "?";
      }
      row.addEventListener("click", () => locate(companion));
      rows.set(companion, {row, key:searchable(name + " " + team)});
      updatePerson(companion);
      results.append(row);
      changes.observe(companion, {attributeFilter:["data-state"]});
    }
    for (const spot of map.querySelectorAll(".of-spot")) changes.observe(spot, {childList:true});
    filterPeople();
  }
  function switchGuide(directory) {
    if (placeList.hidden === directory) return;
    people.hidden = !directory;
    placeList.hidden = directory;
    showPeople.setAttribute("aria-pressed", String(directory));
    showPlaces.setAttribute("aria-pressed", String(!directory));
    help.textContent = directory ? "Choose a companion to see where they are." : placeHelp;
    if (directory) {
      if (viewport) {
        fitDirectory();
        viewport.addEventListener("resize", fitDirectory);
        viewport.addEventListener("scroll", fitDirectory);
      }
      buildPeople();
    } else {
      viewport?.removeEventListener("resize", fitDirectory);
      viewport?.removeEventListener("scroll", fitDirectory);
      places.classList.remove("of-short", "of-tight");
      places.style.removeProperty("--guide-height");
      places.style.removeProperty("--guide-center");
      here.setAttribute("aria-pressed", "false");
      changes.disconnect();
      portraits.disconnect();
      results.replaceChildren();
      rows.clear();
      search.value = "";
    }
  }
  showPeople.addEventListener("click", () => switchGuide(true));
  showPlaces.addEventListener("click", () => switchGuide(false));
  here.addEventListener("click", () => {
    here.setAttribute("aria-pressed", String(here.getAttribute("aria-pressed") !== "true"));
    filterPeople();
  });
  search.addEventListener("input", () => filterPeople());
  search.addEventListener("keydown", event => {
    if (event.isComposing || event.key !== "Enter") return;
    event.preventDefault();
    const matches = results.querySelectorAll(".of-person:not([hidden])");
    if (matches.length === 1) matches[0].click();
    else matches[0]?.focus();
  });
  places.addEventListener("close", () => switchGuide(false));
  room.addEventListener("click", clearHighlight);

  const restore = viewer.querySelector("#garden-restore");
  const toolbar = viewer.querySelector(".of-controls");
  document.getElementById("garden-hide").addEventListener("click", () => {
    places.close();
    releaseStop();
    toolbar.hidden = true;
    restore.hidden = false;
    restore.focus({preventScroll:true});
  });
  function showToolbar() {
    toolbar.hidden = false;
    restore.hidden = true;
  }
  restore.addEventListener("click", () => {
    showToolbar();
    placesButton.focus({preventScroll:true});
  });
  viewer.addEventListener("close", showToolbar);

  placesButton.addEventListener("click", () => {
    finishGlide();
    clearHighlight();
    markCompanion(places.querySelector("[data-follow]") && positionOf());
    showFrame();
    places.showModal();
  });
  document.getElementById("of-places-close").addEventListener("click", () => places.close());
  places.addEventListener("click", event => {
    if (event.target === places && tappedOutside(places, event)) places.close();
  });
  // Frame the room first. Exploring never sends a move until a station is chosen.
  const overview = viewer.querySelector("#garden-overview");
  const stop = viewer.querySelector("#garden-stop");
  const actions = stop.querySelector(".garden-actions");
  const destinations = {
    meeting:{width:.39,height:.39,title:"Meeting room",label:"Reservations",actions:[["Book room",".of-meeting-now"]]},
    pantry:{width:.38,height:.43,title:"Pantry",label:"Choose a drink",actions:[["Coffee","coffee"],["Water","dispenser"]]},
    water:{width:.23,height:.45,title:"Pantry",label:"Water dispenser",actions:[["Get water","dispenser"]]},
    printer:{width:.24,height:.45,title:"Workstations",label:"Printer",actions:[["Print page","printer"]]},
    lounge:{width:.30,height:.43,title:"Lounge",label:"Reading corner",actions:[["Read","bookshelf"]]},
    gym:{width:.29,height:.42,title:"Wellness",label:"Exercise area",actions:[["Gym",".of-gym-door"]]},
    desks:{width:.67,height:.35},
  };
  let selected;
  function setStop(button) {
    selected = button;
    const target = destinations[button?.dataset.landmark];
    stop.hidden = true;
    delete viewer.dataset.landmark;
    if (!target?.actions) return;
    actions.replaceChildren();
    for (const [name,key] of target.actions) {
      const station = map.querySelector(key.startsWith(".") ? key : 'button[data-item="' + key + '"]');
      if (!station || station.disabled) continue;
      const action = document.createElement("button");
      action.type = "button";
      action.textContent = name;
      action.addEventListener("click", () => station.click());
      actions.append(action);
    }
    if (!actions.childElementCount) return;
    viewer.dataset.landmark = button.dataset.landmark;
    stop.querySelector("small").textContent = target.title;
    stop.querySelector("strong").textContent = target.label;
    stop.hidden = false;
  }
  function releaseStop() {
    if (!selected) return;
    setStop(null);
    layout(dimensions());
    centerOn(focusX,focusY);
    rememberCenter();
  }
  stop.querySelector("[data-dismiss]").addEventListener("click", () => {
    releaseStop();
    placesButton.focus({preventScroll:true});
  });
  function frameLandmark(x,y,button) {
    const area = destinations[button?.dataset.landmark];
    const next = dimensions();
    mode = "zoom";
    scale = area ? Math.max(1,Math.min(next.width/area.width,next.height*next.ratio/area.height)/next.fit)
      : Math.max(next.fill * 1.4, Math.min(next.width * 3, next.height * 3.5) / next.fit);
    layout(next);
    centerOn(x,y);
  }
  function lookAt(x, y, button) {
    places.close();
    setFollow(false);
    changeView(() => {
      setStop(button);
      frameLandmark(x,y,button);
    });
  }
  overview.querySelector("[data-studio]").addEventListener("click", () => document.getElementById("garden-edit").click());
  const jumps = overview.querySelector(".garden-jumps");
  for (const button of places.querySelectorAll("[data-landmark]")) {
    const jump = button.cloneNode(true);
    jump.removeAttribute("data-view-x");
    jump.removeAttribute("data-view-y");
    const visit = () => {
      lookAt(button.dataset.viewX/100, button.dataset.viewY/100, button);
      if (!stop.hidden) actions.firstElementChild.focus({preventScroll:true});
      else placesButton.focus({preventScroll:true});
    };
    button.addEventListener("click", visit);
    jump.addEventListener("click", visit);
    jumps.append(jump);
  }
  plan.addEventListener("click", event => {
    if (!event.detail) {
      const point = !pin.hidden && positionOf();
      lookAt(point ? point.x / 100 : .5, point ? point.y / 100 : .5);
      return;
    }
    const box = rect(plan);
    lookAt((event.clientX - box.left) / box.width, (event.clientY - box.top) / box.height);
  });
  function close() {
    if (!viewer.open) return;
    if (places.open) places.close();
    finishPinch();
    finishGlide();
    clearHighlight();
    own = null;
    setFollow(false);
    camera.removeEventListener("scroll", rememberCenter);
    setStop(null);
    overview.hidden = true;
    viewer.close();
    home.insertBefore(room, sibling);
    map.style.removeProperty("--map-width");
    camera.scrollTo(...savedScroll);
    pointers.clear();
    expand.focus({preventScroll:true});
    window.scrollTo(...pageScroll);
  }
  function backToMap() {
    close();
    openMap();
  }
  exit.addEventListener("click", backToMap);
  document.getElementById("of-tools").addEventListener("click", close);
  viewer.addEventListener("cancel", e => { e.preventDefault(); backToMap(); });
  viewer.querySelectorAll("[data-scale]").forEach(button => button.addEventListener("click", () => {
    finishPinch();
    finishGlide();
    releaseStop();
    const box = rect(camera);
    if (button.dataset.scale === "fit") {
      setFollow(false);
      mode = mode === "fit" ? "fill" : "fit";
      layout(size);
      if (size.shore) frameBeach();
      else centerOn(0.5, 0.5);
      rememberCenter();
      return;
    }
    const steps = {up:scale * 1.5, down:scale / 1.5};
    zoomAt(steps[button.dataset.scale], {x:box.left + box.width/2, y:box.top + box.height/2});
    if (following) centerCamera();
  }));

  function gesture() {
    const [a, b = a] = pointers.values();
    return {x:(a.x+b.x)/2, y:(a.y+b.y)/2, span:Math.hypot(a.x-b.x,a.y-b.y)};
  }
  room.addEventListener("wheel", () => {
    takeControl();
    releaseStop();
    if (following) setFollow(false);
  }, {passive:true});
  room.addEventListener("pointerdown", e => {
    if (e.button !== 0 || !room.classList.contains("map-mode")) return;
    takeControl();
    if (!pointers.size) suppressClick = false;
    else suppressClick = true;
    pointers.set(e.pointerId, {x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY});
    if (viewer.open) e.target.setPointerCapture(e.pointerId);
  });
  window.addEventListener("pointermove", e => {
    const p = pointers.get(e.pointerId);
    if (!p) return;
    const before = gesture();
    p.x = e.clientX;
    p.y = e.clientY;
    if (Math.hypot(p.x-p.startX,p.y-p.startY) > 6) suppressClick = true;
    if (!viewer.open || !suppressClick) return;
    if (following) setFollow(false);
    releaseStop();
    const after = gesture();
    if (!placesButton.hidden && (pinch || before.span && after.span)) {
      previewPinch(before, after);
      return;
    }
    zoomAt(before.span && after.span ? scale * after.span / before.span : scale, before, after);
  });
  function endPointer(e) {
    if (!pointers.delete(e.pointerId)) return;
    finishPinch();
    if (e.type === "pointercancel") suppressClick = true;
  }
  window.addEventListener("pointerup", endPointer);
  window.addEventListener("pointercancel", endPointer);
  room.addEventListener("click", e => {
    if (suppressClick && e.detail) {
      e.preventDefault();
      e.stopImmediatePropagation();
    }
  }, true);
  expand.hidden = false;
  return {open, close, kayakChanged, track(point) {
    if (following && viewer.open) centerOn(point.x / 100, point.y / 100);
    else if (own) pointToMe(point);
    if (places.open && !pin.hidden) markCompanion(point);
  }};
};

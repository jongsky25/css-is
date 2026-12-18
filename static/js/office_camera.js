// Use a page-sized dialog so the floor works in mobile browsers and embedded Spaces.
window.officeFloorCamera = function (room, centerCamera, openMap, ownPosition) {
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
  const placesButton = document.getElementById("of-places-open");
  const plan = document.getElementById("of-plan");
  const frame = document.getElementById("of-frame");
  const pin = document.getElementById("of-pin");
  let following = false;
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
    return {width, height, fit, fill, ratio};
  }
  function layout(next) {
    size = next;
    if (mode === "fill") scale = size.fill;
    if (mode === "fit") scale = 1;
    mapWidth = size.fit * scale;
    mapHeight = mapWidth / size.ratio;
    map.style.setProperty("--map-width", mapWidth + "px");
    viewer.style.setProperty("--floor-side", Math.max(0, (size.width-mapWidth)/2) + "px");
    viewer.style.setProperty("--floor-top", Math.max(0, (size.height-mapHeight)/2) + "px");
    const label = mode === "fit" ? "Fill screen" : "Fit floor";
    fitButton.textContent = label;
    fitButton.setAttribute("aria-label", label);
    fitButton.dataset.compact = mode === "fit" ? "Fill" : "Fit";
  }
  function centerOn(x, y) {
    camera.scrollTo(mapWidth*x - size.width/2, mapHeight*y - size.height/2);
  }
  function rememberCenter() {
    if (!viewer.open || camera.clientWidth !== size.width || camera.clientHeight !== size.height) return;
    focusX = mapWidth > size.width ? (camera.scrollLeft + size.width/2)/mapWidth : 0.5;
    focusY = mapHeight > size.height ? (camera.scrollTop + size.height/2)/mapHeight : 0.5;
    if (places.open) showFrame();
  }
  function resize() {
    if (!viewer.open) return;
    const next = dimensions();
    if (next.width === size.width && next.height === size.height) return;
    layout(next);
    if (following) centerCamera();
    else centerOn(focusX, focusY);
    rememberCenter();
  }
  new ResizeObserver(resize).observe(stage);

  // Keep the same floor point under the fingers as they spread and move.
  function zoomAt(value, from, to = from) {
    const before = rect(map);
    const x = (from.x - before.left) / before.width;
    const y = (from.y - before.top) / before.height;
    if (value !== scale) {
      scale = Math.max(1, Math.min(size.fill * 5, value));
      mode = scale === 1 ? "fit" : "zoom";
      layout(size);
    }
    const after = rect(map);
    camera.scrollLeft += after.left + x * after.width - to.x;
    camera.scrollTop += after.top + y * after.height - to.y;
  }

  function open() {
    camera = room.querySelector('.of-scene[data-scene="' + room.dataset.scene + '"] .of-camera');
    map = camera.querySelector(".beach-frame, .of-map");
    pageScroll = [window.scrollX, window.scrollY];
    savedScroll = [camera.scrollLeft, camera.scrollTop];
    mode = "fill";
    if (cafeFollow) cafeFollow.hidden = room.dataset.scene !== "cafe";
    placesButton.hidden = room.dataset.scene !== "office";
    stage.append(room);
    viewer.showModal();
    layout(dimensions());
    centerCamera();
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
  for (const button of followButtons) {
    button.addEventListener("click", () => {
      if (places.open) places.close();
      if (!viewer.open) expand.click();
      setFollow(!following);
      if (following) {
        if (scale < size.fill) { mode = "fill"; layout(size); }
        centerCamera();
      }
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
  placesButton.addEventListener("click", () => {
    markCompanion(places.querySelector("[data-follow]") && ownPosition());
    showFrame();
    places.showModal();
  });
  document.getElementById("of-places-close").addEventListener("click", () => places.close());
  places.addEventListener("click", event => {
    if (event.target === places && tappedOutside(places, event)) places.close();
  });
  function lookAt(x, y) {
    places.close();
    setFollow(false);
    // Frame a useful slice in either orientation, even from Fit floor.
    mode = "zoom";
    scale = Math.max(size.fill * 1.4, Math.min(size.width * 3, size.height * 3.5) / size.fit);
    layout(size);
    centerOn(x, y);
    rememberCenter();
  }
  plan.addEventListener("click", event => {
    if (!event.detail) {
      const point = !pin.hidden && ownPosition();
      lookAt(point ? point.x / 100 : .5, point ? point.y / 100 : .5);
      return;
    }
    const box = rect(plan);
    lookAt((event.clientX - box.left) / box.width, (event.clientY - box.top) / box.height);
  });
  for (const button of places.querySelectorAll("[data-view-x]")) {
    button.addEventListener("click", () => lookAt(button.dataset.viewX / 100, button.dataset.viewY / 100));
  }
  function close() {
    if (!viewer.open) return;
    if (places.open) places.close();
    setFollow(false);
    camera.removeEventListener("scroll", rememberCenter);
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
    const box = rect(camera);
    if (button.dataset.scale === "fit") {
      setFollow(false);
      mode = mode === "fit" ? "fill" : "fit";
      layout(size);
      centerOn(0.5, 0.5);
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
    if (following) setFollow(false);
  }, {passive:true});
  room.addEventListener("pointerdown", e => {
    if (e.button !== 0 || !room.classList.contains("map-mode")) return;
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
    const after = gesture();
    zoomAt(before.span && after.span ? scale * after.span / before.span : scale, before, after);
  });
  window.addEventListener("pointerup", e => pointers.delete(e.pointerId));
  window.addEventListener("pointercancel", e => {
    if (pointers.delete(e.pointerId)) suppressClick = true;
  });
  room.addEventListener("click", e => {
    if (suppressClick && e.detail) {
      e.preventDefault();
      e.stopImmediatePropagation();
    }
  }, true);
  expand.hidden = false;
  return {open, close, track(point) {
    if (following && viewer.open) centerOn(point.x / 100, point.y / 100);
    if (places.open && !pin.hidden) markCompanion(point);
  }};
};

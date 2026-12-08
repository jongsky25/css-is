// Use a page-sized dialog so the floor works in mobile browsers and embedded Spaces.
window.officeFloorCamera = function (room, centerCamera, openMap) {
  "use strict";
  const viewer = document.getElementById("of-viewer");
  const stage = document.getElementById("of-stage");
  const expand = document.getElementById("of-expand");
  const exit = document.getElementById("of-exit");
  const home = room.parentNode;
  const sibling = room.nextSibling;
  const pointers = new Map();
  const followButtons = document.querySelectorAll("[data-follow]");
  const viewerFollow = viewer.querySelector("[data-follow]");
  let following = false;
  let camera, map, scale = 1, suppressClick = false, savedScroll, pageScroll;
  const rect = el => el.getBoundingClientRect();

  const fitButton = viewer.querySelector('[data-scale="fit"]');
  let mode, size, focusX, focusY;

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
    const width = size.fit * scale;
    map.style.setProperty("--map-width", width + "px");
    viewer.style.setProperty("--floor-side", Math.max(0, (size.width-width)/2) + "px");
    viewer.style.setProperty("--floor-top", Math.max(0, (size.height-width/size.ratio)/2) + "px");
    fitButton.textContent = mode === "fit" ? "Fill screen" : "Fit floor";
  }
  function centerOn(x, y) {
    camera.scrollTo(map.offsetWidth*x - size.width/2, map.offsetHeight*y - size.height/2);
  }
  function rememberCenter() {
    if (!viewer.open || camera.clientWidth !== size.width || camera.clientHeight !== size.height) return;
    focusX = map.offsetWidth > size.width ? (camera.scrollLeft + size.width/2)/map.offsetWidth : 0.5;
    focusY = map.offsetHeight > size.height ? (camera.scrollTop + size.height/2)/map.offsetHeight : 0.5;
  }
  function resize() {
    if (!viewer.open) return;
    const next = dimensions();
    if (next.width === size.width && next.height === size.height) return;
    layout(next);
    centerOn(focusX, focusY);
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
    if (viewerFollow) viewerFollow.hidden = room.dataset.scene !== "cafe";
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
    for (const button of followButtons) {
      button.setAttribute("aria-pressed", String(active));
      button.textContent = active ? "Stop following" : "Follow companion";
    }
  }
  for (const button of followButtons) {
    button.addEventListener("click", () => {
      if (!viewer.open) expand.click();
      setFollow(!following);
      if (following) {
        if (scale < size.fill) { mode = "fill"; layout(size); }
        centerCamera();
      }
    });
  }
  function close() {
    if (!viewer.open) return;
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
  }));

  function gesture() {
    const [a, b = a] = pointers.values();
    return {x:(a.x+b.x)/2, y:(a.y+b.y)/2, span:Math.hypot(a.x-b.x,a.y-b.y)};
  }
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
  }};
};

// Use a page-sized dialog so the floor works in mobile browsers and embedded Spaces.
window.officeFloorCamera = function (room) {
  "use strict";
  const viewer = document.getElementById("of-viewer");
  const stage = document.getElementById("of-stage");
  const expand = document.getElementById("of-expand");
  const exit = document.getElementById("of-exit");
  const home = room.parentNode;
  const sibling = room.nextSibling;
  const pointers = new Map();
  let camera, map, scale = 1, suppressClick = false, savedScroll, pageScroll;
  const rect = el => el.getBoundingClientRect();

  function resize() {
    if (!viewer.open) return;
    const fit = Math.min(camera.clientWidth, camera.clientHeight * 4 / 3);
    map.style.setProperty("--map-width", fit * scale + "px");
  }
  new ResizeObserver(resize).observe(stage);

  // Keep the same floor point under the fingers as they spread and move.
  function zoomAt(value, from, to = from) {
    const before = rect(map);
    const x = (from.x - before.left) / before.width;
    const y = (from.y - before.top) / before.height;
    scale = Math.max(1, Math.min(5, value));
    resize();
    const after = rect(map);
    camera.scrollLeft += after.left + x * after.width - to.x;
    camera.scrollTop += after.top + y * after.height - to.y;
  }

  expand.addEventListener("click", () => {
    camera = room.querySelector('.of-scene[data-scene="' + room.dataset.scene + '"] .of-camera');
    map = camera.querySelector(".of-map");
    pageScroll = [window.scrollX, window.scrollY];
    savedScroll = [camera.scrollLeft, camera.scrollTop];
    scale = 1;
    stage.append(room);
    viewer.showModal();
    resize();
    camera.scrollTo(0, 0);
    exit.focus({preventScroll:true});
  });
  function close() {
    if (!viewer.open) return;
    viewer.close();
    home.insertBefore(room, sibling);
    map.style.removeProperty("--map-width");
    camera.scrollTo(...savedScroll);
    pointers.clear();
    expand.focus({preventScroll:true});
    window.scrollTo(...pageScroll);
  }
  exit.addEventListener("click", close);
  viewer.addEventListener("cancel", e => { e.preventDefault(); close(); });
  viewer.querySelectorAll("[data-scale]").forEach(button => button.addEventListener("click", () => {
    const box = rect(camera);
    const steps = {up:scale * 1.5, down:scale / 1.5, fit:1};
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
  return close;
};

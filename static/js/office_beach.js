// Solar elevation at Manila (14.60 N, 120.98 E). UTC minutes and longitude
// give local solar time independently of the viewer's clock settings.
(() => {
  const scene = document.querySelector(".of-scene-leave");
  if (!scene) return;
  function light() {
    const now = new Date();
    const year = now.getUTCFullYear();
    const day = (now - Date.UTC(year, 0, 1)) / 86400000;
    const gamma = 2 * Math.PI * (day - .5) / 365;
    const c = Math.cos, s = Math.sin;
    const equation = 229.18 * (.000075 + .001868*c(gamma) - .032077*s(gamma)
      - .014615*c(2*gamma) - .040849*s(2*gamma));
    const decl = .006918 - .399912*c(gamma) + .070257*s(gamma) - .006758*c(2*gamma)
      + .000907*s(2*gamma) - .002697*c(3*gamma) + .00148*s(3*gamma);
    const rad = Math.PI / 180;
    const minutes = now.getUTCHours()*60 + now.getUTCMinutes();
    const angle = ((minutes + equation + 4*120.98)/4 - 180)*rad;
    const elevation = Math.asin(s(14.60*rad)*s(decl) + c(14.60*rad)*c(decl)*c(angle))/rad;
    const clamp = x => Math.max(0, Math.min(1, x));
    scene.style.setProperty("--night", .55 * clamp((6-elevation)/16));
    scene.style.setProperty("--gold", .42 * clamp(1-Math.abs(elevation-3)/14));
    scene.style.setProperty("--sun-side", s(angle) < 0 ? "right" : "left");
  }
  light();
  setInterval(light, 60000);
  document.addEventListener("visibilitychange", light);
})();

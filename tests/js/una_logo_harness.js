// Runs apps_script/advisory_una_logo.gs against a fake A4-portrait master (points) and prints JSON.
const fs = require('fs'), path = require('path'), vm = require('vm');
const src = fs.readFileSync(path.resolve(__dirname, '../../apps_script/advisory_una_logo.gs'), 'utf8');
const T = { IMAGE: 'IMAGE', GROUP: 'GROUP', LINE: 'LINE', SHAPE: 'SHAPE' };
function el(type, left, top, width, height, title) {
  const e = { type, left, top, width, height, title: title || '' };
  return Object.assign(e, {
    getPageElementType: () => e.type, getLeft: () => e.left, getTop: () => e.top,
    getWidth: () => e.width, getHeight: () => e.height, getTitle: () => e.title,
    setLeft: v => { e.left = v; }, setWidth: v => { e.width = v; },
    setTitle: v => { e.title = v; }, setDescription: () => {},
  });
}
const slide = { els: [
  el('IMAGE', 30, 20, 55, 55),        // DOH seal
  el('IMAGE', 92, 15, 60, 64),        // Bagong Pilipinas
  el('LINE', 160, 12, 0, 70),         // divider
  el('SHAPE', 170, 25, 380, 45),      // office name
  el('IMAGE', 10, 95, 60, 60),        // megaphone in the band: not the letterhead
  el('SHAPE', 450, 100, 130, 40),     // number box: not the letterhead
] };
slide.getPageElements = () => slide.els;
slide.insertImage = (blob, left, top, width, height) => { const e = el('IMAGE', left, top, width, height); slide.els.push(e); return e; };
const deck = { getPageWidth: () => 595, getPageHeight: () => 842, getSlides: () => [slide] };
const ctx = { SlidesApp: { PageElementType: T }, Logger: { log() {} } };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const first = ctx.unaAddToDeck_(deck, 'blob');
const snap = slide.els.map(e => ({ type: e.type, left: +e.left.toFixed(2), top: +e.top.toFixed(2), width: +e.width.toFixed(2), height: +e.height.toFixed(2), title: e.title }));
const second = ctx.unaAddToDeck_(deck, 'blob');
const png = Buffer.from(vm.runInContext('UNA_LOGO_PNG_', ctx), 'base64');
console.log(JSON.stringify({ first, second, els: snap, count: slide.els.length, pngHead: png.slice(1, 4).toString(), pngW: png.readUInt32BE(16), pngH: png.readUInt32BE(20) }));

// Runs apps_script/advisory_una_logo.gs against a fake master whose design is a full-page layout picture.
const fs = require('fs'), path = require('path'), vm = require('vm');
const src = fs.readFileSync(path.resolve(__dirname, '../../apps_script/advisory_una_logo.gs'), 'utf8');
function el(kind, left, top, width, height) {
  const e = { kind, left, top, width, height, title: '', fill: null, border: true, text: null, bold: [], font: null };
  const style = { setFontFamily: v => { e.font = v; return style; }, setFontSize: v => { e.size = v; return style; },
                  setForegroundColor: v => { e.colour = v; return style; }, setBold: v => { e.bold.push(['all', v]); return style; } };
  const para = { setLineSpacing: () => para, setSpaceAbove: () => para, setSpaceBelow: () => para };
  return Object.assign(e, {
    getTitle: () => e.title, setTitle: v => { e.title = v; }, setDescription: () => {},
    getFill: () => ({ setSolidFill: c => { e.fill = c; } }), getBorder: () => ({ setTransparent: () => { e.border = false; } }),
    setContentAlignment: () => {},
    getText: () => ({ getTextStyle: () => style, getParagraphStyle: () => para,
                      getRange: (a, b) => ({ getTextStyle: () => ({ setBold: v => { e.bold.push([e.text.slice(a, b), v]); } }) }) }),
  });
}
function layout(id) {
  const l = { id, els: [el('picture', 0, 0, 600, 850)] };
  l.getObjectId = () => l.id; l.getPageElements = () => l.els;
  const add = e => { l.els.push(e); return e; };
  l.insertShape = (type, x, y, w, h) => add(el(type, x, y, w, h));
  l.insertImage = (blob, x, y, w, h) => add(el('IMAGE', x, y, w, h));
  l.insertTextBox = (text, x, y, w, h) => { const e = el('TEXT_BOX', x, y, w, h); e.text = text; return add(e); };
  return l;
}
const designA = layout('A'), designB = layout('B');
const slides = [designA, designA, designB, designB].map(l => ({ getLayout: () => l }));
const deck = { getSlides: () => slides };
const ctx = { SlidesApp: { ShapeType: { RECTANGLE: 'RECTANGLE' }, ContentAlignment: { MIDDLE: 'MIDDLE' } }, Logger: { log() {} } };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const first = ctx.unaAddToDeck_(deck, 'blob');
const second = ctx.unaAddToDeck_(deck, 'blob');
const pick = e => ({ kind: e.kind, left: e.left, top: e.top, width: e.width, height: e.height, title: e.title,
                     fill: e.fill, border: e.border, text: e.text, font: e.font, colour: e.colour, bold: e.bold });
const png = Buffer.from(vm.runInContext('UNA_LOGO_PNG_', ctx), 'base64');
console.log(JSON.stringify({ first, second, a: designA.els.map(pick), b: designB.els.length,
                             pngHead: png.slice(1, 4).toString(), pngW: png.readUInt32BE(16), pngH: png.readUInt32BE(20) }));

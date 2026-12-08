// Runs apps_script/advisory_una_logo.gs against a fake master whose design is a full-page layout picture.
const fs = require('fs'), path = require('path'), vm = require('vm');
const src = fs.readFileSync(path.resolve(__dirname, '../../apps_script/advisory_una_logo.gs'), 'utf8');
function el(kind, left, top, width, height) {
  const e = { kind, left, top, width, height, title: '', fill: null, border: true, text: null, bold: [], font: null };
  const style = { setFontFamily: v => { e.font = v; return style; }, setFontSize: v => { e.size = v; return style; },
                  setForegroundColor: v => { e.colour = v; return style; }, setBold: v => { e.bold.push(['all', v]); return style; } };
  const para = { setLineSpacing: () => para, setSpaceAbove: () => para, setSpaceBelow: () => para };
  return Object.assign(e, {
    remove: () => { e.removed = true; }, getTitle: () => e.title, setTitle: v => { e.title = v; }, setDescription: () => {},
    getFill: () => ({ setSolidFill: c => { e.fill = c; } }), getBorder: () => ({ setTransparent: () => { e.border = false; } }),
    setContentAlignment: () => {},
    getText: () => ({ getTextStyle: () => style, getParagraphStyle: () => para,
                      getRange: (a, b) => ({ getTextStyle: () => ({ setBold: v => { e.bold.push([e.text.slice(a, b), v]); } }) }) }),
  });
}
function layout(id) {
  const l = { id, els: [el('picture', 0, 0, 600, 850)] };
  l.getObjectId = () => l.id; l.getPageElements = () => l.els.filter(e => !e.removed);
  const add = e => { l.els.push(e); return e; };
  l.insertShape = (type, x, y, w, h) => add(el(type, x, y, w, h));
  l.insertImage = (blob, x, y, w, h) => { const e = el('IMAGE', x, y, w, h); e.blob = blob; return add(e); };
  l.insertTextBox = (text, x, y, w, h) => { const e = el('TEXT_BOX', x, y, w, h); e.text = text; return add(e); };
  return l;
}
const white = layout('W'), cream = layout('C'), dark = layout('D');
const slides = [white, cream, dark, white].map(l => ({ getLayout: () => l }));
const deck = { getSlides: () => slides };
const ctx = { SlidesApp: { ShapeType: { RECTANGLE: 'RECTANGLE' }, ContentAlignment: { MIDDLE: 'MIDDLE' } }, Logger: { log() {} } };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const logos = { colour: 'colour-png', white: 'white-png' };
const first = ctx.unaAddToDeck_(deck, logos);
const second = ctx.unaAddToDeck_(deck, logos);
const pick = e => ({ blob: e.blob, kind: e.kind, left: e.left, top: e.top, width: e.width, height: e.height, title: e.title,
                     fill: e.fill, border: e.border, text: e.text, font: e.font, colour: e.colour, bold: e.bold });
const live = l => l.getPageElements().map(pick);
const png = n => Buffer.from(vm.runInContext(n, ctx), 'base64');
const white_ = png('UNA_LOGO_WHITE_PNG_');
console.log(JSON.stringify({ first, second, white: live(white), cream: live(cream), dark: live(dark),
                             removed: white.els.filter(e => e.removed).length,
                             whiteHead: white_.slice(1, 4).toString(), whiteW: white_.readUInt32BE(16),
                             pngHead: png('UNA_LOGO_PNG_').slice(1, 4).toString(), pngW: png('UNA_LOGO_PNG_').readUInt32BE(16), pngH: png('UNA_LOGO_PNG_').readUInt32BE(20) }));

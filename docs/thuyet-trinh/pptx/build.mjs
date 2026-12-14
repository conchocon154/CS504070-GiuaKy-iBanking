/*
 * Dựng file PPTX từ các slide HTML của bộ slide (thư mục slides/, thứ tự theo deck.json).
 *
 * Mỗi slide được mở bằng Chrome, đo vị trí từng khối chữ, khung, bảng, ảnh rồi vẽ lại bằng
 * chữ và hình thật của PowerPoint, nên mở bằng LibreOffice vẫn sửa được chữ. Icon SVG được
 * chụp thành PNG độ phân giải cao. Chữ dùng Arial và Courier New cho máy nào cũng có.
 * Ghi chú người nói lấy từ thẻ <aside> của từng slide.
 *
 *   node build.mjs [đường-dẫn-file.pptx]
 */
import puppeteer from 'puppeteer-core';
import PptxGenJS from 'pptxgenjs';
import JSZip from 'jszip';
import { readFile, writeFile, mkdtemp } from 'fs/promises';
import { tmpdir } from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const SLIDES = path.join(ROOT, 'slides');
const OUT = process.argv[2] || path.join(ROOT, 'iBanking-BaoCao-GiuaKy.pptx');
const SODO = path.resolve(ROOT, '../../so-do');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const W = 1920, H = 1080, PX = 13.333 / W;

// Ảnh trong bộ slide trỏ tới asset của artifact; ở đây đổi sang file PNG tương ứng trên máy.
const BLOBS = {
  '29b9714ba70e2bef193a5070804b0d43': 'hinh-sage/01_use_case.png',
  '2edcee0cb0e2dc8f10e3e2017a44793d': 'hinh-sage/02_erd.png',
  '117f6e4d1a55ee4255c63e7632870e8a': 'hinh-sage/03_kien_truc.png',
  '9d2f6cc1f7d46020d81e0de6c46300d2': 'hinh-sage/04_sequence_thanh_toan.png',
  '656bcd253f7738122cb30181b1bdece0': 'hinh-sage/05_trang_thai_giao_dich.png',
  'b4a8cf3c95c9384f5e215863d16f1d22': 'hinh-demo-sage/demo_1a_tra_cuu.png',
  'bc377614c793bb7153636eb2487ff53d': 'hinh-demo-sage/demo_1b_thanh_cong.png',
  '7916bfd1442ca8847b80f80362c24138': 'hinh-demo-sage/demo_2a_bi_chan.png',
  'ed9e72a615e740f3d8ece654bf21827b': 'hinh-demo-sage/demo_2b_thanh_cong.png',
  '581cfd7e2fd214ea0032936feb9a009e': 'hinh-demo-sage/demo_3a_khong_du.png',
  '2a596b2da2e71dc477ed7871706217f2': 'hinh-demo-sage/demo_3b_thanh_cong.png',
  'e52bd53176687a00725a0840281c08ee': 'hinh-demo-sage/demo_4_lich_su.png',
};

const RESET = `
  * { margin: 0; box-sizing: border-box; }
  body { width: ${W}px; height: ${H}px; overflow: hidden; }
  section { position: relative; width: ${W}px; height: ${H}px; }
  table { border-collapse: collapse; }
  th, td { padding: 0.35em 0.6em; border-bottom: 1px solid #C9D6CE; text-align: left; }
  th { font-weight: 600; }
  h1 { font-weight: 600; } h2 { font-weight: 600; } h3 { font-weight: 600; }
  aside { display: none; }
`;

function page(html) {
  const bg = /background:(#[0-9A-Fa-f]{6})/.exec(html)[1];
  const body = html
    .replace(/'Be Vietnam Pro', Arial, sans-serif/g, 'Arial, sans-serif')
    .replace(/'JetBrains Mono', 'Courier New', monospace/g, "'Courier New', monospace")
    .replace(/\/_blob\/([0-9a-f]{32})/g, (_, id) => {
      if (!BLOBS[id]) throw new Error('Chưa khai báo ảnh ' + id);
      return 'file://' + path.join(SODO, BLOBS[id]);
    });
  return `<!doctype html><html lang="vi"><head><meta charset="utf-8"><style>${RESET}</style></head>`
    + `<body style="background:${bg}">${body}</body></html>`;
}

// Chạy trong trang: trả về danh sách hình cần vẽ theo đúng thứ tự trên dưới.
function extract() {
  const items = [];
  let svgIndex = 0;
  const rgba = c => {
    const m = c.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const [r, g, b, a = 1] = m[1].split(',').map(Number);
    if (a === 0) return null;
    return { hex: [r, g, b].map(v => v.toString(16).padStart(2, '0')).join(''), alpha: a };
  };
  const box = r => ({ x: r.left, y: r.top, w: r.width, h: r.height });
  const isMono = cs => /courier|mono/i.test(cs.fontFamily);
  const INLINE = new Set(['SPAN', 'B', 'STRONG', 'I', 'EM', 'A', 'CODE', 'BR']);

  function boxes(cs, r) {
    const fill = rgba(cs.backgroundColor);
    const bw = ['Top', 'Right', 'Bottom', 'Left'].map(s => parseFloat(cs['border' + s + 'Width']) || 0);
    const bc = ['Top', 'Right', 'Bottom', 'Left'].map(s => rgba(cs['border' + s + 'Color']));
    const radius = parseFloat(cs.borderTopLeftRadius) || 0;
    const uniform = bw.every(v => v === bw[0]) && bw[0] > 0;
    if (fill || uniform) items.push({ t: 'rect', ...box(r), fill, radius, line: uniform ? { ...bc[0], w: bw[0] } : null });
    if (!uniform) {
      if (bw[0] && bc[0]) items.push({ t: 'rect', x: r.left, y: r.top, w: r.width, h: bw[0], fill: bc[0] });
      if (bw[2] && bc[2]) items.push({ t: 'rect', x: r.left, y: r.bottom - bw[2], w: r.width, h: bw[2], fill: bc[2] });
    }
  }

  function runsOf(el) {
    const runs = [];
    const visit = n => {
      if (n.nodeType === 3) {
        const cs = getComputedStyle(n.parentElement);
        let text = n.textContent.replace(/\s+/g, ' ');
        if (cs.textTransform === 'uppercase') text = text.toUpperCase();
        if (text) runs.push({ text, mono: isMono(cs), size: parseFloat(cs.fontSize),
          color: rgba(cs.color).hex, bold: parseInt(cs.fontWeight) >= 600 });
      } else if (n.nodeType === 1 && n.tagName === 'BR') {
        if (runs.length) runs[runs.length - 1].br = true;
      } else if (n.nodeType === 1) n.childNodes.forEach(visit);
    };
    el.childNodes.forEach(visit);
    // bỏ khoảng trắng đầu và cuối mỗi dòng
    let start = true;
    for (const r of runs) {
      if (start) r.text = r.text.replace(/^ /, '');
      start = !!r.br;
      if (r.br) r.text = r.text.replace(/ $/, '');
    }
    if (runs.length) runs[runs.length - 1].text = runs[runs.length - 1].text.replace(/ $/, '');
    return runs.filter(r => r.text || r.br);
  }

  function walk(el) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none') return;
    const r = el.getBoundingClientRect();
    if (el.tagName.toLowerCase() === 'svg') {
      el.setAttribute('data-svg', svgIndex);
      items.push({ t: 'svg', ...box(r), idx: svgIndex++ });
      return;
    }
    if (el.tagName === 'IMG') {
      if (rgba(cs.backgroundColor)) items.push({ t: 'rect', ...box(r), fill: rgba(cs.backgroundColor), radius: parseFloat(cs.borderTopLeftRadius) || 0 });
      items.push({ t: 'img', ...box(r), src: decodeURI(new URL(el.src).pathname) });
      const line = rgba(cs.borderTopColor), w = parseFloat(cs.borderTopWidth);
      if (w && line) items.push({ t: 'rect', ...box(r), fill: null, radius: parseFloat(cs.borderTopLeftRadius) || 0, line: { ...line, w } });
      return;
    }
    if (el !== document.body) boxes(cs, r);
    const kids = [...el.childNodes];
    const hasText = kids.some(n => n.nodeType === 3 && n.textContent.trim());
    const allInline = kids.every(n => n.nodeType !== 1 || INLINE.has(n.tagName));
    if (el !== document.body && (hasText || allInline) && el.textContent.trim()) {
      const runs = runsOf(el);
      if (!runs.length) return;
      const range = document.createRange();
      range.selectNodeContents(el);
      const rr = range.getBoundingClientRect();
      const fs = parseFloat(cs.fontSize);
      const lh = cs.lineHeight === 'normal' ? fs * 1.2 : parseFloat(cs.lineHeight);
      const lines = Math.round(rr.height / lh);
      const pl = parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth);
      const pr = parseFloat(cs.paddingRight) + parseFloat(cs.borderRightWidth);
      const centered = cs.textAlign === 'center';
      let x, w;
      if (lines <= 1) { x = rr.left; w = rr.width; } else { x = r.left + pl; w = r.width - pl - pr; }
      items.push({ t: 'text', x, y: rr.top, w, h: rr.height, lh, runs, lines, align: centered ? 'center' : 'left' });
      return;
    }
    [...el.children].forEach(walk);
  }
  walk(document.body);
  return { bg: rgba(getComputedStyle(document.body).backgroundColor).hex, items };
}

const deck = JSON.parse(await readFile(path.join(SLIDES, 'deck.json'), 'utf8'));
const browser = await puppeteer.launch({ executablePath: CHROME, args: ['--no-sandbox', '--font-render-hinting=none'] });
const tab = await browser.newPage();
await tab.setViewport({ width: W, height: H, deviceScaleFactor: 3 });
const tmp = await mkdtemp(path.join(tmpdir(), 'slides-'));

const pptx = new PptxGenJS();
pptx.defineLayout({ name: 'WIDE', width: 13.333, height: 7.5 });
pptx.layout = 'WIDE';
pptx.title = deck.title;
pptx.author = 'Lê Minh Đăng, Bùi Quang Huy';
const inch = v => +(v * PX).toFixed(4);
const problems = [];

for (const id of deck.order) {
  const html = await readFile(path.join(SLIDES, id + '.html'), 'utf8');
  const file = path.join(tmp, id + '.html');
  await writeFile(file, page(html));
  await tab.goto('file://' + file, { waitUntil: 'load' });
  const overflow = await tab.evaluate(() => {
    const s = document.querySelector('section');
    return Math.max(...[...s.querySelectorAll('*')].map(e => e.getBoundingClientRect().bottom)) - 1080;
  });
  if (overflow > 0) problems.push(`${id}: tràn ${Math.round(overflow)}px`);
  const { bg, items } = await tab.evaluate(extract);
  const slide = pptx.addSlide();
  slide.background = { color: bg };

  for (const it of items) {
    if (it.t === 'rect') {
      const opts = { x: inch(it.x), y: inch(it.y), w: inch(it.w), h: inch(it.h),
        fill: it.fill ? { color: it.fill.hex, transparency: Math.round((1 - it.fill.alpha) * 100) } : { type: 'none' },
        line: it.line ? { color: it.line.hex, width: Math.max(0.5, it.line.w * 0.5) } : { type: 'none' } };
      if (it.radius > 0) {
        opts.rectRadius = inch(Math.min(it.radius, it.w / 2, it.h / 2));
        slide.addShape(pptx.ShapeType.roundRect, opts);
      } else slide.addShape(pptx.ShapeType.rect, opts);
    } else if (it.t === 'img') {
      slide.addImage({ path: it.src, x: inch(it.x), y: inch(it.y), w: inch(it.w), h: inch(it.h),
        sizing: { type: 'contain', w: inch(it.w), h: inch(it.h) } });
    } else if (it.t === 'svg') {
      const el = await tab.$(`[data-svg="${it.idx}"]`);
      const png = await el.screenshot({ omitBackground: true, encoding: 'base64' });
      slide.addImage({ data: 'image/png;base64,' + png, x: inch(it.x), y: inch(it.y), w: inch(it.w), h: inch(it.h) });
    } else if (it.t === 'text') {
      // Chừa thêm chỗ để chữ trong PowerPoint hơi rộng hơn cũng không bị rớt dòng
      const slack = it.lines <= 1 ? Math.max(16, it.w * 0.08) : it.w * 0.04;
      const x = it.align === 'center' ? it.x - slack / 2 : it.x;
      const runs = it.runs.map(r => ({ text: r.text, options: {
        fontFace: r.mono ? 'Courier New' : 'Arial', fontSize: +(r.size * 0.5).toFixed(1),
        color: r.color, bold: r.bold, breakLine: !!r.br } }));
      const fs = Math.max(...it.runs.map(r => r.size));
      const base = { x: inch(x), w: inch(it.w + slack), margin: 0, align: it.align, fit: 'none', isTextBox: true };
      if (it.lines <= 1) {
        slide.addText(runs, { ...base, y: inch(it.y - fs * 0.06), h: inch(Math.max(it.h, it.lh)), valign: 'middle' });
      } else {
        slide.addText(runs, { ...base, y: inch(it.y - (it.lh - fs * 1.15) / 2), h: inch(it.h + it.lh * 0.5),
          valign: 'top', lineSpacing: +(it.lh * 0.5).toFixed(1) });
      }
    }
  }
  const notes = /<aside>([\s\S]*?)<\/aside>/.exec(html);
  if (notes) slide.addNotes(notes[1].trim());
  console.log('dựng', id, items.length, 'hình');
}
await browser.close();

// pptxgenjs ghi ghi chú thành một đoạn; tách mỗi dòng thành một đoạn riêng.
const zip = await JSZip.loadAsync(await pptx.write({ outputType: 'nodebuffer' }));
for (const name of Object.keys(zip.files).filter(n => /^ppt\/notesSlides\/notesSlide\d+\.xml$/.test(n))) {
  const xml = await zip.file(name).async('string');
  zip.file(name, xml.replace(
    /<a:p><a:r><a:rPr lang="en-US" dirty="0"\/><a:t>([\s\S]*?)<\/a:t><\/a:r><a:endParaRPr lang="en-US" dirty="0"\/><\/a:p>/,
    (_, text) => text.split(/\r?\n/).map(l => l
      ? `<a:p><a:r><a:rPr lang="vi-VN" sz="1600" dirty="0"/><a:t>${l}</a:t></a:r></a:p>`
      : '<a:p><a:endParaRPr lang="vi-VN"/></a:p>').join('')));
}
await writeFile(OUT, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
console.log('đã ghi', OUT, '|', deck.order.length, 'slide');
if (problems.length) { console.log('CẢNH BÁO:', problems.join('; ')); process.exitCode = 1; }

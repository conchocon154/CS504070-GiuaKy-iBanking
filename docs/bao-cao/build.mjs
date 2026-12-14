/**
 * Dựng file Word của báo cáo từ noi-dung.mjs.
 *
 * Mục lục được ghi số trang thật: lần chạy đầu ghi mục lục chưa có số, chuyển
 * sang PDF bằng LibreOffice để dò trang của từng đề mục, rồi dựng lại lần hai.
 * Cách chạy: node build.mjs   (tự làm cả hai lượt và xuất PDF)
 */
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { imageSize } from './image-size.mjs'
import {
  AlignmentType,
  BorderStyle,
  Document,
  Footer,
  HeadingLevel,
  ImageRun,
  LevelFormat,
  Packer,
  PageBreak,
  PageNumber,
  Paragraph,
  ShadingType,
  Tab,
  Table,
  TableCell,
  TableRow,
  TabStopType,
  TextRun,
  VerticalAlign,
  WidthType
} from 'docx'
import { BODY, COVER } from './noi-dung.mjs'

const here = resolve(fileURLToPath(import.meta.url), '..')
const OUT_NAME = 'Bao-cao-giua-ky-iBanking'
const SOFFICE = '/opt/homebrew/bin/soffice'

const FONT = 'Times New Roman'
const MONO = 'Courier New'
const SIZE = 26 // 13pt
const TEXT_WIDTH = 9071 // A4 trừ lề trái 3 cm, lề phải 2 cm
const TEXT_WIDTH_PX = 600
const LINE = 288 // giãn dòng 1,2

/* --------------------------- Chữ trong đoạn --------------------------- */

/** Tách **đậm** và `mã` thành các TextRun. */
function runs(text, base = {}) {
  const out = []
  for (const part of text.split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
    if (!part) continue
    if (part.startsWith('**')) out.push(new TextRun({ ...base, text: part.slice(2, -2), bold: true }))
    else if (part.startsWith('`')) out.push(new TextRun({ ...base, text: part.slice(1, -1), font: MONO, size: 22 }))
    else out.push(new TextRun({ ...base, text: part }))
  }
  return out
}

const para = (text) =>
  new Paragraph({
    children: runs(text),
    alignment: AlignmentType.JUSTIFIED,
    indent: { firstLine: 567 },
    spacing: { after: 120, line: LINE }
  })

/* ------------------------------ Bảng ------------------------------ */

const THIN = { style: BorderStyle.SINGLE, size: 4, color: '8C877B' }
const CELL_BORDERS = { top: THIN, bottom: THIN, left: THIN, right: THIN }

function cell(text, width, { head = false, align = 'left' } = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    borders: CELL_BORDERS,
    shading: head ? { type: ShadingType.CLEAR, color: 'auto', fill: 'EBE7DD' } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    verticalAlign: VerticalAlign.CENTER,
    children: [
      new Paragraph({
        alignment: head ? AlignmentType.CENTER : align === 'center' ? AlignmentType.CENTER : AlignmentType.LEFT,
        spacing: { line: 276 },
        children: runs(text, { size: 23, bold: head || undefined })
      })
    ]
  })
}

function table({ caption, widths, head, rows, align = [] }) {
  const total = widths.reduce((a, b) => a + b, 0)
  if (total !== TEXT_WIDTH) throw new Error(`${caption}: tổng độ rộng cột ${total} ≠ ${TEXT_WIDTH}`)
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      keepNext: true,
      spacing: { before: 120, after: 80 },
      children: [new TextRun({ text: caption, bold: true, size: 24 })]
    }),
    new Table({
      width: { size: TEXT_WIDTH, type: WidthType.DXA },
      columnWidths: widths,
      rows: [
        new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, widths[i], { head: true })) }),
        ...rows.map(
          (r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, widths[i], { align: align[i] })) })
        )
      ]
    }),
    new Paragraph({ spacing: { after: 120 }, children: [] })
  ]
}

/* ------------------------------ Hình ------------------------------ */

function figure({ file, caption, width: maxW }) {
  const path = resolve(here, file)
  const data = readFileSync(path)
  const { width, height } = imageSize(data)
  const w = maxW ?? TEXT_WIDTH_PX
  const h = Math.round((w * height) / width)
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      keepNext: true,
      spacing: { before: 120, after: 80 },
      children: [new ImageRun({ type: 'png', data, transformation: { width: w, height: h } })]
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: caption, italics: true, size: 24 })]
    })
  ]
}

/* ------------------------------ Mã nguồn ------------------------------ */

function code(lines) {
  const border = { style: BorderStyle.SINGLE, size: 4, color: 'C9C4B8', space: 4 }
  return lines.map(
    (line, i) =>
      new Paragraph({
        shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'F4F1EA' },
        border: {
          left: border,
          right: border,
          ...(i === 0 ? { top: border } : {}),
          ...(i === lines.length - 1 ? { bottom: border } : {})
        },
        indent: { left: 120, right: 120 },
        keepLines: true,
        keepNext: i < lines.length - 1,
        spacing: { line: 240, after: i === lines.length - 1 ? 200 : 0, before: i === 0 ? 80 : 0 },
        children: [new TextRun({ text: line || ' ', font: MONO, size: 18 })]
      })
  )
}

/* ------------------------------ Đề mục ------------------------------ */

const h1 = (text, newPage = true) =>
  new Paragraph({
    heading: HeadingLevel.HEADING_1,
    alignment: AlignmentType.CENTER,
    pageBreakBefore: newPage,
    spacing: { before: newPage ? 0 : 480, after: 360 },
    children: [new TextRun({ text, bold: true, size: 30, font: FONT, color: '000000' })]
  })

const h2 = (text) =>
  new Paragraph({
    heading: HeadingLevel.HEADING_2,
    keepNext: true,
    spacing: { before: 240, after: 120 },
    children: [new TextRun({ text, bold: true, size: SIZE, font: FONT, color: '000000' })]
  })

/* ------------------------------ Bìa ------------------------------ */

function cover() {
  const center = (text, opts = {}, spacing = {}) =>
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 80, ...spacing },
      children: [new TextRun({ text, ...opts })]
    })
  const gap = (n) => new Paragraph({ spacing: { after: 0, line: 240 * n }, children: [] })
  return [
    center(COVER.school, { bold: true, size: 28 }),
    center(COVER.faculty, { bold: true, size: 28 }),
    center('———————', { size: 24 }),
    gap(4),
    center(COVER.kind, { bold: true, size: 36 }, { after: 120 }),
    center(COVER.course, { bold: true, size: 30 }),
    gap(3),
    ...COVER.title.map((line) => center(line, { bold: true, size: 32 }, { after: 120 })),
    gap(5),
    ...COVER.people.map(
      ([label, value]) =>
        new Paragraph({
          indent: { left: 2200 },
          tabStops: [{ type: TabStopType.LEFT, position: 4800 }],
          spacing: { after: 100 },
          children: [new TextRun({ text: label ? `${label}:` : '', size: SIZE }), new TextRun({ children: [new Tab(), value], bold: true, size: SIZE })]
        })
    ),
    gap(6),
    center(COVER.place, { italics: true, size: SIZE })
  ]
}

/* ------------------------------ Mục lục ------------------------------ */

function toc(entries, pages) {
  const out = [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 360 },
      children: [new TextRun({ text: 'MỤC LỤC', bold: true, size: 30 })]
    })
  ]
  for (const e of entries) {
    const top = e.level === 1
    out.push(
      new Paragraph({
        tabStops: [{ type: TabStopType.RIGHT, position: TEXT_WIDTH, leader: 'dot' }],
        indent: { left: top ? 0 : 400 },
        spacing: { before: top ? 120 : 0, after: 60, line: 276 },
        children: [
          new TextRun({ text: e.text, bold: top, size: SIZE }),
          new TextRun({ children: [new Tab(), String(pages[e.text] ?? '')], bold: top, size: SIZE })
        ]
      })
    )
  }
  return out
}

/* ------------------------------ Lắp ráp ------------------------------ */

function tocEntries() {
  const list = []
  for (const b of BODY) {
    if (b.h1) list.push({ level: 1, text: b.h1 })
    if (b.h2) list.push({ level: 2, text: b.h2 })
  }
  return list
}

function body() {
  const out = []
  for (const b of BODY) {
    if (b.h1) out.push(h1(b.h1, !b.samePage))
    else if (b.h2) out.push(h2(b.h2))
    else if (b.p) out.push(para(b.p))
    else if (b.bullets)
      out.push(
        ...b.bullets.map(
          (t) =>
            new Paragraph({
              numbering: { reference: 'dau-cham', level: 0 },
              alignment: AlignmentType.JUSTIFIED,
              spacing: { after: 80, line: LINE },
              children: runs(t)
            })
        )
      )
    else if (b.table) out.push(...table(b.table))
    else if (b.fig) out.push(...figure(b.fig))
    else if (b.code) out.push(...code(b.code))
    else if (b.refs)
      out.push(
        ...b.refs.map(
          (r, i) =>
            new Paragraph({
              indent: { left: 567, hanging: 567 },
              spacing: { after: 100, line: 276 },
              children: [new TextRun({ text: `[${i + 1}]`, size: SIZE }), new TextRun({ children: [new Tab(), r], size: SIZE })]
            })
        )
      )
  }
  return out
}

function buildDoc(pages) {
  const margins = { top: 1134, bottom: 1134, left: 1701, right: 1134 }
  const A4 = { width: 11906, height: 16838 }
  const frame = { style: BorderStyle.DOUBLE, size: 12, color: '000000', space: 24 }
  return new Document({
    creator: 'Lê Minh Đăng, Bùi Quang Huy',
    title: 'Dự án giữa kỳ CS504070 - Phân hệ đóng học phí iBanking',
    styles: {
      default: { document: { run: { font: FONT, size: SIZE } } },
      paragraphStyles: [
        { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 30, bold: true, color: '000000' }, paragraph: { outlineLevel: 0 } },
        { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: SIZE, bold: true, color: '000000' }, paragraph: { outlineLevel: 1 } }
      ]
    },
    numbering: {
      config: [
        {
          reference: 'dau-cham',
          levels: [{ level: 0, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 851, hanging: 284 } } } }]
        }
      ]
    },
    sections: [
      {
        properties: {
          page: {
            size: A4,
            margin: margins,
            borders: { pageBorderTop: frame, pageBorderBottom: frame, pageBorderLeft: frame, pageBorderRight: frame }
          }
        },
        children: cover()
      },
      {
        properties: { page: { size: A4, margin: margins } },
        footers: {
          default: new Footer({
            children: [
              new Paragraph({
                alignment: AlignmentType.CENTER,
                children: [new TextRun({ children: [PageNumber.CURRENT], size: 22 })]
              })
            ]
          })
        },
        children: [...toc(tocEntries(), pages), ...body()]
      }
    ]
  })
}

/* --------------------------- Dò số trang --------------------------- */

const norm = (s) => s.normalize('NFC').replace(/\s+/g, ' ').trim()

function findPages(pdf) {
  const count = Number(/Pages:\s+(\d+)/.exec(execFileSync('pdfinfo', [pdf]).toString())[1])
  const texts = []
  for (let i = 1; i <= count; i++) {
    texts.push(norm(execFileSync('pdftotext', ['-f', String(i), '-l', String(i), '-layout', pdf, '-']).toString()))
  }
  // Bỏ qua trang bìa và mục lục: bắt đầu tìm từ trang đầu chương 1
  const start = texts.findIndex((t) => t.includes('CHƯƠNG 1.') && !t.includes('MỤC LỤC'))
  const pages = {}
  let from = start
  for (const e of tocEntries()) {
    const key = norm(e.text)
    for (let i = from; i < texts.length; i++) {
      if (texts[i].includes(key)) {
        pages[e.text] = i + 1
        from = i
        break
      }
    }
    if (!pages[e.text]) console.warn('  ! không tìm thấy trang của:', e.text)
  }
  return { pages, count }
}

async function write(pages) {
  const buf = await Packer.toBuffer(buildDoc(pages))
  const docx = join(here, `${OUT_NAME}.docx`)
  writeFileSync(docx, buf)
  const tmp = join(here, '.pdf-tmp')
  if (!existsSync(tmp)) mkdirSync(tmp)
  execFileSync(SOFFICE, ['--headless', '--convert-to', 'pdf', '--outdir', tmp, docx], { stdio: 'ignore' })
  const pdf = join(here, `${OUT_NAME}.pdf`)
  renameSync(join(tmp, `${OUT_NAME}.pdf`), pdf)
  rmSync(tmp, { recursive: true, force: true })
  return pdf
}

const first = findPages(await write({}))
const pdf = await write(first.pages)
const second = findPages(pdf)
const drift = Object.keys(first.pages).filter((k) => first.pages[k] !== second.pages[k])
console.log(`  ✔ ${OUT_NAME}.docx và .pdf — ${second.count} trang`)
console.log(drift.length ? `  ! số trang lệch sau lượt hai: ${drift.join(', ')}` : '  ✔ mục lục khớp số trang')
for (const e of tocEntries()) console.log(`    ${String(second.pages[e.text]).padStart(3)}  ${e.text}`)

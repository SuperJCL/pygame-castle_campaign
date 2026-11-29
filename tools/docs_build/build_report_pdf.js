// One printing pass of the final report: docs/M5_final_report.md -> PDF, with headless Chrome.
// Normally run by make_report_pdf.py (two passes, so the contents get their page numbers).
//
//   node tools/docs_build/build_report_pdf.js <out.pdf> [--toc <toc.json>] [--commit bc75e51]
//
// Prints a JSON summary (images loaded, figures, captions, code lines, headings) on stdout.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { pathToFileURL } = require("url");
const puppeteer = require("puppeteer-core");
const { marked } = require("marked");
const { ROOT, FROZEN_COMMIT, findChrome, option } = require("./common");

const args = process.argv.slice(2);
const outPdf = path.resolve(args[0] || "");
if (!args[0]) { console.error("usage: node build_report_pdf.js <out.pdf> [--toc <toc.json>] [--commit <sha>]"); process.exit(2); }
const tocPath = option(args, "--toc");
const commit = option(args, "--commit", FROZEN_COMMIT);
const toc = tocPath && fs.existsSync(tocPath) ? JSON.parse(fs.readFileSync(tocPath, "utf8")) : {};
const docsDir = path.join(ROOT, "docs");
const mdPath = path.join(docsDir, "M5_final_report.md");

const css = `
  @page { size: Letter; margin: 0.62in 0.7in 0.72in 0.7in; }
  body { font-family: "Segoe UI", Arial, Helvetica, sans-serif; font-size: 10.2pt; line-height: 1.42; color: #1b1f24; }
  h1 { font-size: 21pt; margin: 0 0 10pt; color: #14304f; }
  h2 { font-size: 15pt; color: #14304f; border-bottom: 1.5px solid #c9d3de; padding-bottom: 3pt; margin: 14pt 0 7pt; break-after: avoid; }
  h3 { font-size: 11.6pt; color: #1f3a5f; margin: 11pt 0 4pt; break-after: avoid; }
  p, li { orphans: 2; widows: 2; }
  ul, ol { margin: 4pt 0 6pt; padding-left: 18pt; }
  li { margin: 1.5pt 0; }
  table { border-collapse: collapse; margin: 6pt 0 9pt; font-size: 9.2pt; width: 100%; break-inside: auto; }
  th, td { border: 1px solid #c9d3de; padding: 3pt 5pt; vertical-align: top; text-align: left; }
  th { background: #eef3f8; }
  tr { break-inside: avoid; }
  code { font-family: Consolas, "Courier New", monospace; font-size: 8.8pt; background: #f2f4f7; padding: 0 2px; border-radius: 2px; }
  a { color: #1a5fb4; text-decoration: none; }
  .pb { break-after: page; height: 0; }
  .toc table { width: 72%; font-size: 10.2pt; }
  .toc td:last-child { width: 50pt; text-align: right; }
  figure { margin: 8pt 0 10pt; break-inside: avoid; text-align: center; }
  figure img { max-width: 100%; max-height: 7.6in; object-fit: contain; border: 1px solid #d5dbe2; }
  figure.tall img { max-height: 8.2in; border: none; }
  figure.diagram img { border: none; }
  figure figcaption { text-align: left; font-size: 9.2pt; color: #333; margin-top: 4pt; }
  .shots figure { display: grid; grid-template-columns: 4.75in 1fr; gap: 10pt; align-items: center;
                  margin: 0 0 9pt; text-align: left; }
  .shots figure img { width: 4.75in; max-height: 2.7in; }
  .shots figure figcaption { margin: 0; }
  figure.terminal img { max-height: 3.4in; }
  h3.newfile { break-before: page; }
  table.files { table-layout: fixed; font-size: 8pt; }
  table.files th:nth-child(1) { width: 5%; } table.files th:nth-child(2) { width: 21%; }
  table.files th:nth-child(3) { width: 6%; } table.files th:nth-child(4) { width: 35%; }
  table.files td:nth-child(2) code { font-size: 7.8pt; overflow-wrap: anywhere; }
  table.files td:nth-child(4) code { font-size: 6.8pt; word-break: break-all; background: none; }
  .code { font-family: Consolas, "Courier New", monospace; font-size: 7.6pt; line-height: 1.28; border: 1px solid #d5dbe2; background: #fbfcfd; padding: 3pt 0; margin: 4pt 0 8pt; }
  .code .ln { display: flex; break-inside: avoid; }
  .code .no { flex: 0 0 34pt; text-align: right; padding-right: 7pt; color: #8a96a3; user-select: none; border-right: 1px solid #dfe5eb; }
  .code .tx { flex: 1; white-space: pre-wrap; overflow-wrap: anywhere; padding-left: 14pt; text-indent: -8pt; }
`;

(async () => {
  const source = fs.readFileSync(mdPath, "utf8");
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>Castle Siege — CS5001 Final Project Report</title>
    <base href="${pathToFileURL(docsDir).href}/"><style>${css}</style></head>
    <body>${marked.parse(source, { gfm: true })}</body></html>`;
  const htmlFile = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "castle-report-")), "report.html");
  fs.writeFileSync(htmlFile, html, "utf8");
  const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true,
                                           args: ["--no-sandbox", "--allow-file-access-from-files"] });
  try {
    const page = await browser.newPage();
    await page.goto(pathToFileURL(htmlFile).href, { waitUntil: "load" });
    const summary = await page.evaluate(async (tocPages) => {
      // Figures: a paragraph made of an image and its bold caption becomes <figure>.
      let figures = 0;
      for (const p of [...document.querySelectorAll("p")]) {
        const img = p.querySelector(":scope > img");
        if (!img) continue;
        const figure = document.createElement("figure");
        const caption = document.createElement("figcaption");
        [...p.childNodes].filter((n) => n !== img).forEach((n) => caption.appendChild(n));
        figure.appendChild(img);
        if (caption.textContent.trim()) figure.appendChild(caption);
        const name = img.getAttribute("src");
        if (name.includes("turn_flowchart")) figure.classList.add("tall");
        if (name.includes("figures/")) figure.classList.add("diagram");
        if (name.includes("test_run_terminal")) figure.classList.add("terminal");
        p.replaceWith(figure);
        const next = figure.nextElementSibling;          // a caption written as its own paragraph
        if (!caption.textContent.trim() && next && next.tagName === "P" && /^Figure \d+/.test(next.textContent)) {
          [...next.childNodes].forEach((n) => caption.appendChild(n));
          figure.appendChild(caption);
          next.remove();
        }
        figures += 1;
      }
      // Code: one row per source line, with its number in a gutter.
      let codeLines = 0;
      for (const pre of [...document.querySelectorAll("pre > code")]) {
        const lines = pre.textContent.replace(/\n$/, "").split("\n");
        const box = document.createElement("div");
        box.className = "code";
        lines.forEach((line, i) => {
          const row = document.createElement("div");
          row.className = "ln";
          const no = document.createElement("span");
          no.className = "no";
          no.textContent = String(i + 1);
          const tx = document.createElement("span");
          tx.className = "tx";
          tx.textContent = line.length ? line : " ";
          row.append(no, tx);
          box.appendChild(row);
        });
        codeLines += lines.length;
        pre.parentElement.replaceWith(box);
      }
      for (const table of document.querySelectorAll("table")) {   // the file tables of Appendix B and C
        if (/SHA-256/.test(table.tHead ? table.tHead.textContent : "")) table.classList.add("files");
      }
      for (const h3 of document.querySelectorAll("h3")) {         // every file of Appendix B and C on a new page
        if (/^[BC]\.\d+ /.test(h3.textContent)) h3.classList.add("newfile");
      }
      for (const span of document.querySelectorAll("span[data-toc]")) {   // contents: page numbers of the last pass
        span.textContent = tocPages[span.dataset.toc] ? String(tocPages[span.dataset.toc]) : "";
      }
      await Promise.all([...document.images].map((img) => img.complete ? null :
        new Promise((resolve) => { img.onload = img.onerror = resolve; })));
      const images = [...document.images];
      return { images: images.length, imagesLoaded: images.filter((i) => i.naturalWidth > 0).length,
               figures, captions: document.querySelectorAll("figcaption").length, codeLines,
               headings: [...document.querySelectorAll("h2")].map((h) => h.textContent) };
    }, toc);
    await page.pdf({ path: outPdf, format: "Letter", printBackground: true, preferCSSPageSize: true,
                     displayHeaderFooter: true, headerTemplate: "<span></span>",
                     footerTemplate: `<div style="width:100%;font-family:Arial,sans-serif;font-size:7.5pt;color:#7b8794;
                       padding:0 0.7in;display:flex;justify-content:space-between">
                       <span>Castle Siege — CS5001 Final Project Report · commit ${commit}</span>
                       <span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>` });
    console.log(JSON.stringify(summary));
  } finally {
    await browser.close();
    fs.rmSync(path.dirname(htmlFile), { recursive: true, force: true });
  }
})().catch((error) => { console.error(error); process.exit(1); });

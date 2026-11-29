// Render the report's Mermaid diagrams (docs/*.mmd) to PNG with mermaid 11.4.1 and headless Chrome.
//
//   node tools/docs_build/render_mermaid.js [--out-dir <folder>]
//
// Without --out-dir the images go to docs/figures/ (the files the report uses). Each diagram is
// drawn at its own size and captured at device scale 2.
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");
const { ROOT, findChrome, option } = require("./common");

const SCALE = 2;
const FIGURES = [                                       // [source in docs/, image name]
  ["M5_architecture.mmd", "architecture.png"],
  ["M5_turn_flowchart.mmd", "turn_flowchart.png"],
  ["M5_class_diagram_main.mmd", "class_diagram_main.png"],
  ["M5_class_diagram.mmd", "class_diagram_full.png"],
  ["M5_class_diagram_part_2.mmd", "class_diagram_part_2.png"],
  ["M5_class_diagram_part_3.mmd", "class_diagram_part_3.png"],
  ["M5_class_diagram_part_4.mmd", "class_diagram_part_4.png"],
  ["M5_class_diagram_part_5.mmd", "class_diagram_part_5.png"],
  ["M5_class_diagram_part_6.mmd", "class_diagram_part_6.png"],
];

(async () => {
  const outDir = path.resolve(option(process.argv.slice(2), "--out-dir", path.join(ROOT, "docs", "figures")));
  fs.mkdirSync(outDir, { recursive: true });
  const mermaid = require.resolve("mermaid/dist/mermaid.min.js");
  const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true, args: ["--no-sandbox"] });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 2400, height: 1600, deviceScaleFactor: SCALE });
    for (const [source, image] of FIGURES) {
      await page.setContent(`<!doctype html><html><head><meta charset="utf-8">
        <style>body{margin:0;background:#fff;font-family:Arial,Helvetica,sans-serif}#box{display:inline-block;padding:16px}</style>
        </head><body><div id="box"></div></body></html>`);
      await page.addScriptTag({ path: mermaid });
      const ok = await page.evaluate(async (text) => {
        mermaid.initialize({ startOnLoad: false, theme: "default", securityLevel: "strict",
                             flowchart: { htmlLabels: true }, class: { htmlLabels: true },
                             themeVariables: { fontFamily: "Arial, Helvetica, sans-serif", fontSize: "16px" } });
        const { svg } = await mermaid.render("diagram", text);
        document.getElementById("box").innerHTML = svg;
        const element = document.querySelector("#box svg");
        const view = element.viewBox.baseVal;            // draw it at its own size, not "100%"
        element.setAttribute("width", view.width);
        element.setAttribute("height", view.height);
        element.style.maxWidth = "none";
        return element.getBoundingClientRect().width > 0;
      }, fs.readFileSync(path.join(ROOT, "docs", source), "utf8"));
      if (!ok) throw new Error("render failed: " + source);
      const box = await page.$("#box");
      await box.screenshot({ path: path.join(outDir, image) });
      const size = await box.boundingBox();
      console.log(`${image}: ${Math.round(size.width)} x ${Math.round(size.height)} css px, scale ${SCALE}`);
    }
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exit(1); });

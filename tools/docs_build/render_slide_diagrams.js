// Render the two presentation diagrams in docs/presentation/ (architecture, fire_flow) as 16:9 slide
// pictures (3840 x 2160: title, subtitle, the Mermaid diagram fitted in the middle, a one-line legend)
// and as bare SVG. The titles and legends are in slide_diagrams.json.
//
//   node tools/docs_build/render_slide_diagrams.js [--out-dir <folder>]
//
// Without --out-dir the files are written where slide_diagrams.json says (docs/presentation/).
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");
const { ROOT, findChrome, option } = require("./common");

const FONT = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif';
const SPECS = JSON.parse(fs.readFileSync(path.join(__dirname, "slide_diagrams.json"), "utf8"));

(async () => {
  const outDir = option(process.argv.slice(2), "--out-dir");
  const where = (file) => (outDir ? path.join(path.resolve(outDir), path.basename(file)) : path.join(ROOT, file));
  if (outDir) fs.mkdirSync(path.resolve(outDir), { recursive: true });
  const mermaid = require.resolve("mermaid/dist/mermaid.min.js");
  const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true, args: ["--no-sandbox"] });
  try {
    for (const spec of SPECS) {
      const page = await browser.newPage();
      await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 2 });
      await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>
        body{margin:0;width:1920px;height:1080px;background:#fff;font-family:${FONT};color:#1F3A5F;overflow:hidden}
        #title{position:absolute;left:58px;top:38px;font-size:50px;font-weight:700;color:#1B2A3A}
        #title small{font-size:28px;font-weight:400;color:#607D8B;margin-left:22px}
        #area{position:absolute;left:40px;right:40px;top:130px;bottom:110px;display:flex;align-items:center;justify-content:center}
        #legend{position:absolute;left:58px;bottom:38px;font-size:25px;color:#37474F;display:flex;align-items:center;gap:14px}
        .line{display:inline-block;width:46px;height:0;border-top:5px solid #1F3A5F;margin-right:6px;vertical-align:middle}
        .box{display:inline-block;width:22px;height:18px;border:3px solid;border-radius:2px;margin-right:6px;vertical-align:middle}
        .sep{color:#B0BEC5}
      </style></head><body><div id="title">${spec.title}<small>${spec.subtitle}</small></div>
      <div id="area"></div><div id="legend">${spec.legend}</div></body></html>`);
      await page.addScriptTag({ path: mermaid });
      const svg = await page.evaluate(async (text) => {
        mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });
        const { svg } = await mermaid.render("diagram", text);
        const area = document.getElementById("area");
        area.innerHTML = svg;
        const element = area.querySelector("svg");
        const view = element.viewBox.baseVal;
        const scale = Math.min(area.clientWidth / view.width, area.clientHeight / view.height);
        element.setAttribute("width", view.width * scale);
        element.setAttribute("height", view.height * scale);
        element.style.maxWidth = "none";
        const bare = element.cloneNode(true);
        bare.setAttribute("width", view.width);
        bare.setAttribute("height", view.height);
        return bare.outerHTML;
      }, fs.readFileSync(path.join(ROOT, spec.mmd), "utf8"));
      await new Promise((resolve) => setTimeout(resolve, 300));
      await page.screenshot({ path: where(spec.png) });
      fs.writeFileSync(where(spec.svg), svg, "utf8");
      console.log(`${path.basename(spec.png)} (3840 x 2160) and ${path.basename(spec.svg)}`);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exit(1); });

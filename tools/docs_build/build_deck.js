// Castle Siege — M5.6 presentation (six slides, 16:9, editable PowerPoint, click-by-click animation).
//
//   node tools/docs_build/build_deck.js [--out-dir <folder>] [--static]
//
// Builds Castle_Siege_Presentation.pptx from presentation_script.json (the spoken script with its
// [CLICK — …] cues, the speaker notes, the clicks and the videos) and the real screenshots in
// docs/final_screenshots/, writes the theme colours, makes the theme dark (clrMap: text = lt1,
// background = dk1) and writes speaker_script.md from the same script. Without --out-dir both files go
// to docs/presentation/.
//
// The slides are made here with pptxgenjs, which cannot write animations. Every shape that one click
// reveals is recorded in a named reveal group; the plan (groups, clicks, videos) is checked against
// the slide XML and then applied by Microsoft PowerPoint itself (animate_deck.ps1, Windows only), so
// the animations, the embedded videos and the transitions are PowerPoint's own. --static skips that
// step and leaves a deck without animation or video (for machines without PowerPoint). The PDF is
// made from the .pptx by export_deck_pdf.ps1.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const gi = require("react-icons/gi");
const JSZip = require("jszip");
const { ROOT, option } = require("./common");

const args = process.argv.slice(2);
const outDir = path.resolve(option(args, "--out-dir", path.join(ROOT, "docs", "presentation")));
const staticOnly = args.includes("--static");
fs.mkdirSync(outDir, { recursive: true });
const outPptx = path.join(outDir, "Castle_Siege_Presentation.pptx");
const outScript = path.join(outDir, "speaker_script.md");
const SHOT = (name) => path.join(ROOT, "docs", "final_screenshots", name);
const SCRIPT = JSON.parse(fs.readFileSync(path.join(__dirname, "presentation_script.json"), "utf8"));
const SLOTS = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];

const THEME = {
  name: "Castle Siege", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "141B26", lt1: "F3EFE6", dk2: "1E2938", lt2: "A9B4C2", accent1: "C9A45C", accent2: "6E9BD3",
            accent3: "A58BD6", accent4: "34435A", accent5: "E4CB91", accent6: "78B08F", hlink: "E4CB91", folHlink: "C9A45C" },
};
const HEX = THEME.colors;
const HEAD = "+mj-lt";                       // the theme's heading font (Cambria)

// The spoken words only: the [CLICK — …] cues are not counted.
const CUE = /\[CLICK — ([^\]]+)\]/g;
const spoken = (t) => t.replace(CUE, " ");
const words = (t) => spoken(t).split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).length;
const cues = (t) => [...t.matchAll(CUE)].map((m) => m[1]);
const parts = (t) => t.split(/(?=\[CLICK — )/).map((p) => p.trim()).filter(Boolean);

async function icon(name, color) {
  const Icon = gi[name];
  if (!Icon) throw new Error("no icon " + name);
  const svg = RDS.renderToStaticMarkup(React.createElement(Icon, { color: "#" + color, size: 256 }));
  const png = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + png.toString("base64");
}

// ---- reveal groups ---------------------------------------------------------------------------------
// track(slide) records the objectName of every shape added while a reveal group is open; within()
// opens one. A click in presentation_script.json shows reveal groups or single shapes by name.
const PLAN = [];
function track(s) {
  const plan = { groups: {}, open: null, tables: [] };
  PLAN.push(plan);
  for (const [method, at] of [["addText", 1], ["addShape", 1], ["addImage", 0], ["addTable", 1]]) {
    const original = s[method].bind(s);
    s[method] = (...a) => {
      const name = a[at] && a[at].objectName;
      if (method === "addTable") plan.tables.push(name);
      if (plan.open) {
        if (!name) throw new Error(`a shape without objectName in reveal group "${plan.open}"`);
        if (method === "addTable") throw new Error(`a table cannot be grouped in PowerPoint ("${name}")`);
        plan.groups[plan.open].push(name);
      }
      return original(...a);
    };
  }
  return s;
}
async function within(s, name, fn) {
  const plan = PLAN[PLAN.length - 1];
  plan.groups[name] = [];
  plan.open = name;
  await fn();
  plan.open = null;
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";               // 13.333 x 7.5 in
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.title = "Castle Siege — CS5001 Final Project";
  pres.author = "Castle Siege project";
  pres.subject = "Six-slide presentation of the final project (code at commit bc75e51)";
  const C = pres.SchemeColor;
  // With the dark clrMap written after the build: text1 = lt1 (light), text2 = lt2 (muted),
  // background1 = dk1 (navy), background2 = dk2 (panel).
  const TXT = C.text1, MUTED = C.text2, NAVY = C.background1, PANEL = C.background2;
  const GOLD = C.accent1, BLUE = C.accent2, VIOLET = C.accent3, EDGE = C.accent4, LIGHT = C.accent5, GREEN = C.accent6;

  pres.defineSlideMaster({
    title: "TITLE_SLIDE", background: { color: HEX.dk1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.15, w: 4.95, h: 1.1, fontSize: 50, bold: true,
                                  color: LIGHT, fontFace: HEAD, align: "left", valign: "bottom", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "subtitle", type: "body", x: 0.6, y: 2.33, w: 4.95, h: 0.55, fontSize: 24,
                                  color: TXT, align: "left", valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT", background: { color: HEX.dk1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.38, w: 12.13, h: 0.8, fontSize: 36, bold: true,
                                  color: LIGHT, fontFace: HEAD, align: "left", valign: "middle", margin: 0 }, text: "" } },
      { text: { text: "Castle Siege  ·  CS5001 Final Project", options: { x: 0.6, y: 7.02, w: 6, h: 0.28, fontSize: 10,
                                                                           color: MUTED, margin: 0, valign: "middle" } } },
    ],
    slideNumber: { x: 12.13, y: 7.02, w: 0.6, h: 0.28, fontSize: 10, color: HEX.lt2, align: "right", valign: "middle" },
  });

  // ---- helpers -------------------------------------------------------------------------------
  const shadow = () => ({ type: "outer", color: "000000", blur: 10, offset: 3, angle: 90, opacity: 0.45 });
  const text = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, margin: 0, color: TXT, fontSize: 14, valign: "top" }, o));
  const panel = (s, x, y, w, h, o = {}) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: o.fill || PANEL }, line: { color: o.line || EDGE, width: o.width || 0.75 },
    objectName: o.name });
  function framedImage(s, file, x, y, w, h, alt, name) {
    s.addShape(pres.shapes.RECTANGLE, { x: x - 0.04, y: y - 0.04, w: w + 0.08, h: h + 0.08, fill: { color: GOLD },
                                        shadow: shadow(), objectName: name + " frame" });
    s.addImage({ path: file, x, y, w, h, altText: alt, objectName: name });
  }
  async function iconDisc(s, name, x, y, d, o = {}) {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: o.fill || NAVY }, line: { color: o.line || GOLD, width: 1 },
                                   objectName: name + " disc" });
    const i = d * 0.6;
    s.addImage({ data: await icon(name, o.color || HEX.accent5), x: x + (d - i) / 2, y: y + (d - i) / 2, w: i, h: i,
                 altText: "Decorative icon", objectName: name });
  }
  function badge(s, n, x, y, d, size = 14, name = "step " + n) {
    s.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: d, h: d, fill: { color: GOLD }, color: NAVY, bold: true,
                           fontSize: size, align: "center", valign: "middle", margin: 0, objectName: name });
  }
  function line(s, x, y, w, h, o = {}) {
    const ln = { color: o.color || LIGHT, width: o.width || 1.75 };
    if (o.end !== false) ln.endArrowType = "triangle";
    if (o.begin) ln.beginArrowType = "triangle";
    if (o.dash) ln.dashType = "dash";
    s.addShape(pres.shapes.LINE, { x, y, w, h, line: ln, objectName: o.name || "connector" });
  }
  function box(s, x, y, w, h, title, lines, color, o = {}) {
    const runs = [{ text: title, options: { fontSize: o.titleSize || 16, bold: true, color: TXT, breakLine: lines.length > 0 } }];
    lines.forEach((l, i) => runs.push({ text: l, options: { fontSize: 12, color: MUTED, breakLine: i < lines.length - 1 } }));
    const ln = { color, width: o.width || 1.75 };
    if (o.dash) ln.dashType = "dash";
    s.addText(runs, { shape: pres.shapes.ROUNDED_RECTANGLE, x, y, w, h, rectRadius: 0.08, fill: { color: PANEL }, line: ln,
                      align: o.align || "left", valign: "middle", margin: 8, objectName: title });
  }
  function label(s, t, x, y, w, o = {}) {
    text(s, t, { x, y, w, h: o.h || 0.28, fontSize: o.size || 11, color: o.color || MUTED, bold: !!o.bold, italic: !!o.italic,
                 align: o.align || "center", valign: "middle", objectName: "label " + t });
  }
  const notes = (s, n) => {
    const e = SCRIPT[n - 1];
    const count = e.clicks.length ? `, ${e.clicks.length} click${e.clicks.length > 1 ? "s" : ""}` : ", no clicks";
    s.addNotes(`Time: about ${e.time} (${words(e.script)} words${count})\n\nSCRIPT\n${parts(e.script).join("\n\n")}\n\n` +
               `NOTES AND BACKUP\n${e.extra}`);
  };
  const slide = (master, section) => track(pres.addSlide({ masterName: master, sectionTitle: section }));

  // ---- 1. Project overview -------------------------------------------------------------------
  // The gameplay video is placed by PowerPoint over "Battle screenshot", which stays under it as the
  // still for viewers that cannot play video; the video's own poster frame is the same picture.
  pres.addSection({ title: "Introduction" });
  let s = slide("TITLE_SLIDE", "Introduction");
  s.addText("Castle Siege", { placeholder: "title" });
  s.addText("A Turn-Based Artillery Game", { placeholder: "subtitle" });
  text(s, "A turn-based strategy game where two teams use cannons, destructible cover, and unique character abilities to defeat each other.",
       { x: 0.6, y: 3.2, w: 4.95, h: 1.45, fontSize: 18, lineSpacingMultiple: 1.1, objectName: "Concept" });
  for (const [t, x, w] of [["Python 3.11", 0.6, 1.7], ["Pygame 2.6.1", 2.5, 1.85]]) {
    s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, x, y: 4.95, w, h: 0.5, rectRadius: 0.08, fill: { color: PANEL },
                   line: { color: GOLD, width: 1 }, color: LIGHT, bold: true, fontSize: 15, align: "center", valign: "middle",
                   margin: 0, objectName: t });
  }
  text(s, [{ text: "CS5001 Final Project  ·  ", options: { color: MUTED } },
           { text: "[Presenter name: student to fill in]", options: { color: LIGHT } }],
       { x: 0.6, y: 6.4, w: 5.2, h: 0.4, fontSize: 14, valign: "middle", objectName: "Presenter" });
  framedImage(s, SHOT("04_battle_3v3.png"), 5.95, 1.25, 6.78, 3.81,
              "Castle Siege battle screen: a 3 v 3 battle with both teams, their cover blocks and cannons", "Battle screenshot");
  text(s, "Recorded in the real game (scripted inputs, commit bc75e51): the LEFT Gunner aims, fires and hits two RIGHT characters. The video is muted and loops; the PDF shows its first frame.",
       { x: 5.95, y: 5.22, w: 6.78, h: 0.5, fontSize: 12, color: MUTED, objectName: "Caption" });
  notes(s, 1);

  // ---- 2. Gameplay & characters --------------------------------------------------------------
  s = slide("CONTENT", "Introduction");
  s.addText("Gameplay & Characters", { placeholder: "title" });
  framedImage(s, SHOT("01_team_selection_rename.png"), 0.6, 1.45, 6.3, 3.54,
              "Team selection screen with six role cards per team and Rename buttons", "Team selection screenshot");
  text(s, "Team selection (scripted screenshot): six role cards per team, the team size, and a Rename button on each chosen card.",
       { x: 0.6, y: 5.1, w: 6.3, h: 0.45, fontSize: 12, color: MUTED, objectName: "Caption" });
  const roles = [["Knight", "Rally", "GiVisoredHelm"], ["Archer", "Power Shot", "GiBowArrow"], ["Engineer", "Repair", "GiSpanner"],
                 ["Gunner", "Triple Volley", "GiCannonBall"], ["Bombardier", "Airburst", "GiUnlitBomb"],
                 ["Medic", "Field Dressing", "GiHealthNormal"]];
  await within(s, "Click 1 – Six roles", async () => {
    text(s, "Six playable roles", { x: 7.3, y: 1.38, w: 5.43, h: 0.45, fontSize: 20, bold: true, fontFace: HEAD, color: LIGHT,
                                     valign: "middle", objectName: "Roles heading" });
    for (let i = 0; i < roles.length; i++) {
      const [name, special, ic] = roles[i];
      const x = 7.3 + (i % 3) * 1.865, y = 1.95 + Math.floor(i / 3) * 1.18;
      panel(s, x, y, 1.7, 1.05, { name: name + " card" });
      s.addImage({ data: await icon(ic, HEX.accent5), x: x + 0.14, y: y + 0.12, w: 0.38, h: 0.38, altText: "Decorative icon", objectName: name + " icon" });
      text(s, name, { x: x + 0.14, y: y + 0.52, w: 1.45, h: 0.27, fontSize: 15, bold: true, valign: "middle", objectName: name });
      text(s, special, { x: x + 0.14, y: y + 0.78, w: 1.45, h: 0.22, fontSize: 12, color: MUTED, valign: "middle",
                         objectName: name + " special" });
    }
  });
  const actions = [["Attack", "GiCrossedSwords"], ["Defend", "GiShield"], ["Special", "GiSparkles"]];
  await within(s, "Click 2 – Actions", async () => {
    text(s, "One selected character acts per turn", { x: 7.3, y: 4.33, w: 5.43, h: 0.35, fontSize: 16, bold: true, color: LIGHT,
                                                      valign: "middle", objectName: "Actions heading" });
    for (let i = 0; i < 3; i++) {
      const x = 7.3 + i * 1.865, y = 4.78;
      panel(s, x, y, 1.7, 0.62, { name: actions[i][0] + " pill", line: GOLD, width: 1 });
      s.addImage({ data: await icon(actions[i][1], HEX.accent5), x: x + 0.16, y: y + 0.13, w: 0.36, h: 0.36, altText: "Decorative icon",
                   objectName: actions[i][0] + " icon" });
      text(s, actions[i][0], { x: x + 0.62, y: y + 0.11, w: 1.0, h: 0.4, fontSize: 16, bold: true, valign: "middle",
                               objectName: actions[i][0] });
    }
  });
  const tiles = [["GiCrossedPistols", "1v1 · 2v2 · 3v3", "Three team sizes; 3 v 3 is the default"],
                 ["GiStoneWall", "Destructible cover", "0–6 blocks on 8 slots per team"],
                 ["GiTrophyCup", "Team elimination", "Defeat every enemy character"]];
  await within(s, "Click 3 – Team sizes, cover, victory", async () => {
    for (let i = 0; i < 3; i++) {
      const x = 0.6 + i * 4.115, y = 5.85;
      panel(s, x, y, 3.9, 0.9, { name: tiles[i][1] + " tile" });
      await iconDisc(s, tiles[i][0], x + 0.17, y + 0.15, 0.6);
      text(s, tiles[i][1], { x: x + 0.95, y: y + 0.12, w: 2.85, h: 0.33, fontSize: 16, bold: true, valign: "middle", objectName: tiles[i][1] });
      text(s, tiles[i][2], { x: x + 0.95, y: y + 0.47, w: 2.85, h: 0.3, fontSize: 13, color: MUTED, valign: "middle",
                             objectName: tiles[i][1] + " note" });
    }
  });
  notes(s, 2);

  // ---- 3. Architecture & OOP -----------------------------------------------------------------
  // A guided walkthrough: Game, Battle, the class hierarchy, the AI, then events and the log. Each
  // OOP card appears with the part of the diagram it explains; earlier parts stay visible.
  pres.addSection({ title: "Design" });
  s = slide("CONTENT", "Design");
  s.addText("System Architecture & OOP", { placeholder: "title" });
  const oop = [["GiPuzzle", "Separation of concerns", "Rules never import Pygame; Game draws, Battle decides."],
               ["GiPadlock", "Encapsulation", "Internal state is protected through read-only properties and controlled methods."],
               ["GiFamilyTree", "Inheritance", "Six roles inherit one Character base class."],
               ["GiMagicSwirl", "Polymorphism", "One call, use_special(), gives each role its own effect."]];
  async function oopCard(i) {
    const x = 8.75, y = 1.5 + i * 1.33;
    panel(s, x, y, 3.98, 1.18, { name: oop[i][1] + " card" });
    await iconDisc(s, oop[i][0], x + 0.18, y + 0.2, 0.56);
    text(s, oop[i][1], { x: x + 0.92, y: y + 0.1, w: 2.95, h: 0.35, fontSize: 16, bold: true, color: LIGHT, valign: "middle",
                         objectName: oop[i][1] });
    text(s, oop[i][2], { x: x + 0.92, y: y + 0.45, w: 2.95, h: 0.68, fontSize: 14, objectName: oop[i][1] + " text" });
  }
  await within(s, "Click 1 – Game", async () => {
    box(s, 0.6, 1.5, 3.1, 1.1, "Game", ["main.py · Pygame interface", "input, screens, drawing"], BLUE);
  });
  await within(s, "Click 2 – Battle", async () => {
    box(s, 5.2, 1.5, 3.1, 1.1, "Battle", ["battle.py · core game rules", "turns, physics, damage, EXP, winner"], GOLD);
    line(s, 3.7, 1.8, 1.5, 0, { name: "actions arrow" });
    label(s, "perform_action()", 3.7, 1.48, 1.5);
    await oopCard(0);
  });
  const subs = ["Knight", "Archer", "Engineer", "Gunner", "Bombardier", "Medic"];
  await within(s, "Click 3 – Team, Character, six roles", async () => {
    line(s, 5.9, 2.6, 0, 0.6, { name: "owns arrow" });
    label(s, "owns 2 teams", 6.02, 2.75, 1.25, { align: "left" });
    box(s, 5.2, 3.2, 1.4, 0.75, "Team", ["1–3 characters"], GOLD, { titleSize: 15 });
    box(s, 6.9, 3.2, 1.4, 0.75, "Character", ["base class"], GOLD, { titleSize: 15 });
    line(s, 6.6, 3.575, 0.3, 0, { name: "team-character arrow" });
    line(s, 7.725, 3.95, 0, 0.41, { end: false, begin: true, color: GOLD, width: 1.5, name: "inheritance arrow" });
    line(s, 0.6 + 0.575, 4.36, 6.55, 0, { end: false, color: GOLD, width: 1.5, name: "inheritance bus" });
    subs.forEach((name, i) => {
      const x = 0.6 + i * 1.31;
      line(s, x + 0.575, 4.36, 0, 0.26, { end: false, color: GOLD, width: 1.5, name: name + " link" });
      s.addText(name, { shape: pres.shapes.ROUNDED_RECTANGLE, x, y: 4.62, w: 1.15, h: 0.52, rectRadius: 0.06,
                        fill: { color: PANEL }, line: { color: GOLD, width: 1 }, color: TXT, bold: true, fontSize: 13,
                        align: "center", valign: "middle", margin: 0, objectName: name + " class" });
    });
    label(s, "inheritance", 3.85, 4.03, 1.3, { italic: true });
    for (const i of [1, 2, 3]) await oopCard(i);
  });
  await within(s, "Click 4 – AIController, battle copy", async () => {
    box(s, 0.6, 5.6, 3.1, 1.05, "AIController", ["ai.py · Easy / Normal / Hard", "plan → perform_action(), like a player"], VIOLET);
    box(s, 5.2, 5.6, 3.1, 1.05, "Battle copy", ["copy.deepcopy: imagined shots", "its events are never logged"], VIOLET, { dash: true });
    line(s, 3.7, 6.12, 1.5, 0, { color: VIOLET, name: "simulates arrow" });
    label(s, "simulates", 3.7, 5.8, 1.5);
  });
  await within(s, "Click 5 – Battle events, MatchLog", async () => {
    line(s, 3.7, 2.3, 1.5, 0, { end: false, begin: true, width: 2.5, name: "events arrow" });
    label(s, "Battle events", 3.62, 2.36, 1.66, { size: 12, bold: true, color: LIGHT });
    line(s, 2.15, 2.6, 0, 0.6, { name: "log arrow" });
    label(s, "writes events", 2.27, 2.75, 1.35, { align: "left" });
    box(s, 0.6, 3.2, 3.1, 0.95, "MatchLog", ["match_log.py · one timestamped", "log file per real match"], GREEN);
  });
  notes(s, 3);

  // ---- 4. How an attack works ----------------------------------------------------------------
  // Six stages, one per click; the stage being explained gets a gold border (a PowerPoint
  // line-colour emphasis on its panel, so the static PDF shows every stage alike). The brackets and
  // the two boxes below separate what happens for every shell from what happens once per attack.
  s = slide("CONTENT", "Design");
  s.addText("How an Attack Works", { placeholder: "title" });
  framedImage(s, SHOT("09_multi_shell_triple_volley.png"), 0.6, 3.6, 5.2, 2.925,
              "A Gunner's Triple Volley: three shells of one attack in flight", "Triple Volley screenshot");
  text(s, "Real game recording (scripted inputs): Triple Volley, 3 shells",
       { x: 0.6, y: 6.58, w: 5.2, h: 0.28, fontSize: 11, color: MUTED, valign: "middle", objectName: "Caption" });
  const steps = [["Player Input", "Pick a character and an action", "GiPerspectiveDiceSixFacesRandom"],
                 ["Aim & Fire", "Angle and power; run to the cannon", "GiCannon"],
                 ["Projectile Physics", "Gravity, 60 fixed steps per second", "GiCannonShot"],
                 ["Collision & Damage", "Per shell: blast, cover, ATK − DEF", "GiAnvilImpact"],
                 ["EXP Settlement", "+10 for any damage; +20 per defeat", "GiStarsStack"],
                 ["Next Turn", "Winner check, then the other team", "GiCastle"]];
  const stageX = (i) => 0.6 + i * 2.06, STAGE_Y = 1.4, STAGE_W = 1.82, STAGE_H = 1.62;
  async function stage(i) {
    const x = stageX(i), y = STAGE_Y;
    const id = steps[i][0].replace(/&/g, "and");   // pptxgenjs escapes "&" in a text shape's name twice
    panel(s, x, y, STAGE_W, STAGE_H, { name: `Stage ${i + 1} panel`, width: 1.5 });
    await within(s, `Click ${i + 1} – ${steps[i][0]}`, async () => {
      if (i > 0) s.addShape(pres.shapes.CHEVRON, { x: x - 0.19, y: y + 0.68, w: 0.14, h: 0.26, fill: { color: GOLD },
                                                   objectName: "flow arrow " + i });
      badge(s, i + 1, x + 0.14, y + 0.12, 0.42);
      s.addImage({ data: await icon(steps[i][2], HEX.accent5), x: x + 1.3, y: y + 0.14, w: 0.38, h: 0.38, altText: "Decorative icon",
                   objectName: id + " icon" });
      text(s, steps[i][0], { x: x + 0.14, y: y + 0.62, w: 1.56, h: 0.48, fontSize: 15, bold: true, objectName: id });
      text(s, steps[i][1], { x: x + 0.14, y: y + 1.1, w: 1.56, h: 0.46, fontSize: 12, color: MUTED, objectName: id + " note" });
    });
  }
  function bracket(x0, x1, words_, color, name) {
    const y = STAGE_Y + STAGE_H + 0.17;
    line(s, x0, y, x1 - x0, 0, { end: false, color, width: 1.5, name: name + " line" });
    line(s, x0, y - 0.1, 0, 0.1, { end: false, color, width: 1.5, name: name + " left tick" });
    line(s, x1, y - 0.1, 0, 0.1, { end: false, color, width: 1.5, name: name + " right tick" });
    text(s, words_, { x: (x0 + x1) / 2 - 0.95, y: y - 0.14, w: 1.9, h: 0.28, fontSize: 12, bold: true, color, align: "center",
                      valign: "middle", fill: { color: NAVY }, objectName: name + " label" });
  }
  function scopeBox(x, title, items, color, name) {
    s.addText([{ text: title, options: { fontSize: 15, bold: true, color: LIGHT, breakLine: true, paraSpaceAfter: 4 } },
               ...items.map((t, i) => ({ text: t, options: { fontSize: 12, color: TXT, bullet: { indent: 12 },
                                                            breakLine: i < items.length - 1, paraSpaceAfter: 2 } }))],
              { shape: pres.shapes.ROUNDED_RECTANGLE, x, y: 4.45, w: 2.85, h: 2.3, rectRadius: 0.08, fill: { color: NAVY },
                line: { color, width: 1.5 }, valign: "top", margin: [8, 10, 8, 10], objectName: name });
  }
  for (let i = 0; i < 4; i++) await stage(i);
  await within(s, "Click 4 – For every shell", async () => {
    bracket(stageX(2), stageX(3) + STAGE_W, "for every shell", BLUE, "Per-shell bracket");
    panel(s, 6.2, 3.56, 6.53, 3.3, { name: "Damage and settlement panel" });
    text(s, "Damage per shell, settlement once", { x: 6.45, y: 3.66, w: 6.0, h: 0.42, fontSize: 20, bold: true, fontFace: HEAD,
                                                    color: LIGHT, valign: "middle", objectName: "Settlement heading" });
    text(s, "A Triple Volley fires 3 shells; an Airburst shell splits into 5.",
         { x: 6.45, y: 4.08, w: 6.0, h: 0.32, fontSize: 14, valign: "middle", objectName: "Settlement intro" });
    scopeBox(6.45, "Every shell", ["Flies in fixed steps, 60 per second", "Explodes on an enemy block, a character or the ground",
                                   "Hurts enemy characters (ATK − DEF)", "Damages cover blocks; standing cover shields characters"],
             BLUE, "Every shell box");
  });
  await stage(4);
  await within(s, "Click 5 – Once per attack", async () => {
    bracket(stageX(4), stageX(5) + STAGE_W, "once per attack", GOLD, "Once-per-attack bracket");
    line(s, 9.34, 5.58, 0.27, 0, { color: GOLD, width: 1.75, name: "settle arrow" });
    scopeBox(9.65, "Once per attack", ["All projectiles resolved", "+10 EXP if an enemy character or cover block was damaged",
                                       "+20 EXP per enemy defeated", "A miss earns no EXP", "Winner check, then the next turn"],
             GOLD, "Once per attack box");
  });
  await stage(5);
  notes(s, 4);

  // ---- 5. AI & testing -----------------------------------------------------------------------
  // First the AI: imagined trajectories (a labelled conceptual drawing, not game data), their
  // scores and the pick; then the tests.
  pres.addSection({ title: "Evaluation" });
  s = slide("CONTENT", "Evaluation");
  s.addText("AI & Testing", { placeholder: "title" });
  await iconDisc(s, "GiBrain", 0.6, 1.42, 0.5);
  text(s, "Simulation-based AI", { x: 1.25, y: 1.42, w: 5.0, h: 0.5, fontSize: 20, bold: true, fontFace: HEAD, color: LIGHT,
                                   valign: "middle", objectName: "AI heading" });
  panel(s, 0.6, 2.02, 5.65, 2.25, { name: "AI diagram panel" });
  text(s, "Conceptual illustration, not game data", { x: 0.78, y: 2.08, w: 3.2, h: 0.26, fontSize: 11, italic: true, color: MUTED,
                                                      valign: "middle", objectName: "Illustration label" });
  // Each imagined shot is a parabola (one quadratic Bézier: from the cannon to its landing point,
  // control point twice the apex height up), drawn under the cover block and the enemies.
  const GROUND = 3.92, LAUNCH = 1.0;
  line(s, 0.72, GROUND, 3.42, 0, { end: false, color: EDGE, width: 1.5, name: "Ground" });
  s.addImage({ data: await icon("GiCannon", HEX.accent5), x: 0.66, y: GROUND - 0.4, w: 0.38, h: 0.38, altText: "Decorative icon",
               objectName: "AI cannon" });
  const shots = [[1.9, 0.5, "miss"], [2.6, 0.75, "low"], [3.2, 0.98, "best"], [3.8, 1.2, "good"]];
  const arc = (land, h, ln, name) => s.addShape(pres.shapes.CUSTOM_GEOMETRY, {
    x: LAUNCH, y: GROUND - h, w: land - LAUNCH, h, line: ln, objectName: name,
    points: [{ x: 0, y: h }, { x: land - LAUNCH, y: h, curve: { type: "quadratic", x1: (land - LAUNCH) / 2, y1: -h } }] });
  const aiStep = (i, t) => {
    const y = 2.2 + i * 0.5;
    badge(s, i + 1, 4.28, y + 0.07, 0.3, 11, `AI badge ${i + 1}`);
    text(s, t, { x: 4.66, y, w: 1.52, h: 0.46, fontSize: 12, valign: "middle", objectName: `AI step ${i + 1}` });
  };
  await within(s, "Click 1 – Imagined shots", async () => {
    shots.forEach(([land, h], i) => arc(land, h, { color: MUTED, width: 1.5, dashType: "dash" }, `Imagined shot ${i + 1}`));
    aiStep(0, "Copy the battle (copy.deepcopy)");
    aiStep(1, "Imagine shots with the real rules");
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 2.515, y: GROUND - 0.36, w: 0.17, h: 0.36, fill: { color: EDGE }, line: { color: MUTED, width: 0.75 },
                                      objectName: "Cover block" });
  for (const [x, n] of [[3.2, 1], [3.8, 2]]) {
    s.addImage({ data: await icon("GiPerson", HEX.accent5), x: x - 0.15, y: GROUND - 0.32, w: 0.3, h: 0.3,
                 altText: "Decorative icon", objectName: "Enemy " + n });
  }
  await within(s, "Click 2 – Scores", async () => {
    shots.forEach(([land, , tag]) => s.addText(tag, { shape: pres.shapes.ROUNDED_RECTANGLE, x: land - 0.23, y: GROUND + 0.05,
      w: 0.46, h: 0.2, rectRadius: 0.05, fill: { color: NAVY }, line: { color: MUTED, width: 0.75 }, color: TXT, fontSize: 10,
      align: "center", valign: "middle", margin: 0, objectName: "Score " + tag }));
    aiStep(2, "Score: damage, defeats, cover, a win");
  });
  await within(s, "Click 3 – Pick", async () => {
    arc(3.2, 0.98, { color: GOLD, width: 2.75 }, "Picked shot");
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.2 - 0.27, y: GROUND + 0.02, w: 0.54, h: 0.26, rectRadius: 0.06,
                                                line: { color: GOLD, width: 1.75 }, objectName: "Picked ring" });
    aiStep(3, "Pick one of the best, add aim error");
    text(s, "The AI acts only through perform_action(), like a player.",
         { x: 0.6, y: 6.2, w: 5.65, h: 0.32, fontSize: 12, color: MUTED, valign: "middle", objectName: "AI note" });
  });
  // The exact numbers (aim error, options picked from, specials) are in the speaker notes and defense_qa.md.
  const head = (t) => ({ text: t, options: { bold: true, color: LIGHT, fill: { color: EDGE }, fontSize: 13 } });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ color: TXT, fill: { color: PANEL }, fontSize: 14 }, o) });
  s.addTable([
    [head("Level"), head("How it plays")],
    [cell("Easy", { bold: true }), cell("Lower accuracy, more randomness")],
    [cell("Normal", { bold: true }), cell("Moderate accuracy, balanced selection")],
    [cell("Hard", { bold: true }), cell("Higher accuracy, best-scored option")],
  ], { x: 0.6, y: 4.45, w: 5.65, colW: [1.15, 4.5], rowH: 0.4, valign: "middle", margin: 0.06,
       border: { type: "solid", pt: 0.75, color: HEX.accent4 }, objectName: "Difficulty table" });
  await within(s, "Click 4 – Testing", async () => {
    text(s, "707", { x: 6.75, y: 1.3, w: 2.25, h: 1.15, fontSize: 66, bold: true, fontFace: HEAD, color: LIGHT, valign: "middle",
                     objectName: "Test count" });
    text(s, "automated tests, all passing", { x: 9.1, y: 1.48, w: 3.63, h: 0.42, fontSize: 20, bold: true, valign: "middle",
                                              objectName: "Test label" });
    text(s, "0 failed · 0 errors · 0 skipped · 14 files", { x: 9.1, y: 1.92, w: 3.63, h: 0.35, fontSize: 13, color: MUTED,
                                                            valign: "middle", objectName: "Test detail" });
    const kinds = [["GiCheckMark", "Unit tests", "rules, roles and physics"], ["GiGears", "Integration", "whole turns, AI-vs-AI games"],
                   ["GiMagnifyingGlass", "UI tests", "real Game, hidden display"], ["GiChecklist", "Manual tests", "owner's acceptance tests"]];
    for (let i = 0; i < 4; i++) {
      const x = 6.75 + (i % 2) * 3.08, y = 2.75 + Math.floor(i / 2) * 0.85;
      panel(s, x, y, 2.9, 0.72, { name: kinds[i][1] + " chip" });
      s.addImage({ data: await icon(kinds[i][0], HEX.accent5), x: x + 0.14, y: y + 0.19, w: 0.34, h: 0.34, altText: "Decorative icon",
                   objectName: kinds[i][1] + " icon" });
      text(s, [{ text: kinds[i][1], options: { bold: true, fontSize: 14, color: TXT, breakLine: true } },
               { text: kinds[i][2], options: { fontSize: 12, color: MUTED } }],
           { x: x + 0.6, y: y + 0.08, w: 2.22, h: 0.56, valign: "middle", objectName: kinds[i][1] });
    }
    framedImage(s, SHOT("15_test_run_terminal.png"), 6.75, 4.6, 3.6, 2.028,
                "Real console window: the full test suite ran 707 tests in 262.296 seconds, OK", "Test run screenshot");
    text(s, [{ text: "Real console window, commit bc75e51", options: { breakLine: true } },
             { text: "Ran 707 tests in 262.3 s: OK", options: { bold: true, color: TXT, breakLine: true } },
             { text: "Python 3.11.9 · Pygame 2.6.1" }],
         { x: 10.6, y: 4.6, w: 2.13, h: 2.03, fontSize: 12, color: MUTED, paraSpaceAfter: 6, objectName: "Test caption" });
  });
  notes(s, 5);

  // ---- 6. Results & reflection ---------------------------------------------------------------
  s = slide("CONTENT", "Evaluation");
  s.addText("Results & Reflection", { placeholder: "title" });
  framedImage(s, SHOT("11_victory.png"), 0.6, 1.45, 5.9, 3.32,
              "Result screen: LEFT TEAM WINS after a complete match", "Victory screenshot");
  text(s, "Victory screen from a complete, unmodified match against the computer; the LEFT moves were chosen by the game's built-in AI (natural screenshot).",
       { x: 0.6, y: 4.88, w: 5.9, h: 0.45, fontSize: 12, color: MUTED, objectName: "Caption" });
  const sub = (t, y) => text(s, t, { x: 6.95, y, w: 4.0, h: 0.4, fontSize: 18, bold: true, fontFace: HEAD, color: LIGHT,
                                     valign: "middle", objectName: t });
  const bullets = (items, y, h, name) => text(s, items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < items.length - 1 } })),
                                              { x: 6.95, y, w: 5.78, h, fontSize: 14, paraSpaceAfter: 3, objectName: name });
  await within(s, "Click 1 – Final result", async () => {
    sub("Final result", 1.4);
    text(s, "A complete, playable game: six roles, 1v1 to 3v3, an AI at three levels, match logs and 707 passing tests.",
         { x: 6.95, y: 1.82, w: 5.78, h: 0.62, fontSize: 14, objectName: "Final result text" });
  });
  await within(s, "Click 2 – Learning areas, limitations", async () => {
    sub("Key technical learning areas", 2.7);
    s.addText("Student to confirm", { shape: pres.shapes.ROUNDED_RECTANGLE, x: 10.95, y: 2.74, w: 1.78, h: 0.32, rectRadius: 0.08,
                                      fill: { color: NAVY }, line: { color: GOLD, width: 1, dashType: "dash" }, color: LIGHT,
                                      fontSize: 11, align: "center", valign: "middle", margin: 0, objectName: "Student tag" });
    bullets(["Applying object-oriented programming", "Separating game logic from the user interface",
             "Testing and improving a complex application"], 3.12, 1.0, "Learning areas");
    // Two limitations on the slide; the others are in the notes, the report and defense_qa.md.
    sub("Known limitations", 4.4);
    bullets(["Native macOS testing is still pending", "The Game class could be further modularized"],
            4.82, 0.7, "Limitations");
  });
  await within(s, "Click 3 – Thank you", async () => {
    panel(s, 0.6, 5.55, 5.9, 1.2, { line: GOLD, width: 1.25, name: "Questions panel" });
    await iconDisc(s, "GiScrollUnfurled", 0.95, 5.85, 0.6);
    text(s, "Thank you — questions?", { x: 1.8, y: 5.6, w: 4.55, h: 1.1, fontSize: 28, bold: true, fontFace: HEAD, color: LIGHT,
                                        valign: "middle", objectName: "Questions" });
  });
  notes(s, 6);

  // ---- write, theme colours, dark colour map -------------------------------------------------
  // pptxgenjs writes the two theme fonts but Office's stock palette, so the theme's colour scheme and
  // name are written here. Every colour in the deck must be six hex digits (a scheme colour given to
  // a hex-only option would turn into an invalid value).
  await pres.writeFile({ fileName: outPptx });
  const zip = await JSZip.loadAsync(fs.readFileSync(outPptx));
  for (const name of Object.keys(zip.files).filter((n) => /\.xml$/.test(n))) {
    const xml = await zip.file(name).async("string");
    const bad = [...xml.matchAll(/<a:srgbClr val="([^"]*)"/g)].map((m) => m[1]).filter((v) => !/^[0-9A-Fa-f]{6}$/.test(v));
    if (bad.length) throw new Error(`invalid colour ${JSON.stringify(bad[0])} in ${name}`);
  }
  const themePath = "ppt/theme/theme1.xml";
  const scheme = `<a:clrScheme name="${THEME.name}">` +
    SLOTS.map((slot) => `<a:${slot}><a:srgbClr val="${HEX[slot]}"/></a:${slot}>`).join("") + "</a:clrScheme>";
  const themeXml = await zip.file(themePath).async("string");
  const themed = themeXml.replace(/<a:clrScheme [\s\S]*?<\/a:clrScheme>/, scheme)
                         .replace(/(<a:theme [^>]*name=")[^"]*(")/, `$1${THEME.name}$2`)
                         .replace(/(<a:fontScheme name=")[^"]*(")/, `$1${THEME.name}$2`);
  if (!themed.includes(scheme)) throw new Error("theme colour scheme not found in " + themePath);
  zip.file(themePath, themed);
  const masterPath = "ppt/slideMasters/slideMaster1.xml";
  const master = await zip.file(masterPath).async("string");
  const dark = master.replace(/<p:clrMap [^>]*\/>/, (m) => m.replace('bg1="lt1"', 'bg1="dk1"').replace('tx1="dk1"', 'tx1="lt1"')
                                                         .replace('bg2="lt2"', 'bg2="dk2"').replace('tx2="dk2"', 'tx2="lt2"'));
  if (dark === master) throw new Error("clrMap not changed: " + (master.match(/<p:clrMap [^>]*\/>/) || ["none"])[0]);
  zip.file(masterPath, dark);
  const clean = new JSZip();                 // files only: folder entries upset some cloud services
  for (const [name, entry] of Object.entries(zip.files)) {
    if (!entry.dir) clean.file(name, await entry.async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(outPptx, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("clrMap:", dark.match(/<p:clrMap [^>]*\/>/)[0]);

  // ---- the animation plan: check it against the slides ----------------------------------------
  // Every cue in a script has a click, in the same order; every name a click shows is a reveal group
  // or a shape that occurs exactly once on its slide; every grouped shape occurs exactly once.
  const plan = { colors: { highlight: HEX.accent1, normal: HEX.accent4 }, slides: [] };
  for (let n = 1; n <= SCRIPT.length; n++) {
    const e = SCRIPT[n - 1], groups = PLAN[n - 1].groups;
    const xml = await clean.file(`ppt/slides/slide${n}.xml`).async("string");
    const names = [...xml.matchAll(/<p:cNvPr id="\d+" name="([^"]*)"/g)].map((m) => m[1]
      .replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'"));
    const once = (name, where) => {
      const count = names.filter((x) => x === name).length;
      if (count !== 1) throw new Error(`slide ${n}: "${name}" (${where}) occurs ${count} times on the slide`);
    };
    const said = cues(e.script), planned = e.clicks.map((c) => c.cue);
    if (JSON.stringify(said) !== JSON.stringify(planned)) {
      throw new Error(`slide ${n}: the script's cues ${JSON.stringify(said)} differ from the clicks ${JSON.stringify(planned)}`);
    }
    for (const [group, members] of Object.entries(groups)) {
      if (names.includes(group)) throw new Error(`slide ${n}: reveal group "${group}" has the name of a shape`);
      members.forEach((m) => once(m, "in " + group));
    }
    const media = (e.media || []).map((m) => {
      once(m.over, "under " + m.name);
      return Object.assign({}, m, { file: path.join(ROOT, m.file), poster: path.join(ROOT, m.poster) });
    });
    media.forEach((m) => [m.file, m.poster].forEach((f) => { if (!fs.existsSync(f)) throw new Error("missing " + f); }));
    const known = (name) => {
      if (!groups[name] && !media.some((m) => m.name === name)) once(name, "shown by a click");
    };
    e.clicks.forEach((c) => {
      c.show.forEach(known);
      if (c.highlight) known(c.highlight);
      if (c.play && !media.some((m) => m.name === c.play)) throw new Error(`slide ${n}: no video "${c.play}"`);
    });
    const shown = new Set(e.clicks.flatMap((c) => c.show));
    for (const group of Object.keys(groups)) {
      if (!shown.has(group)) throw new Error(`slide ${n}: reveal group "${group}" is never shown`);
    }
    plan.slides.push({ slide: n, groups, clicks: e.clicks, media });
  }

  // ---- speaker_script.md -----------------------------------------------------------------------
  const total = SCRIPT.reduce((n, e) => n + words(e.script), 0);
  const clicks = SCRIPT.reduce((n, e) => n + e.clicks.length, 0);
  const md = [
    "# Castle Siege — Speaker Script",
    "",
    "Six slides, about 4 minutes, plus an optional 1-minute live demo. Simple spoken English.",
    `Script length: **${total} words** (only the spoken text below is counted; the cues and notes are not).`,
    "The same script and notes are in the speaker notes of `Castle_Siege_Presentation.pptx`.",
    "",
    "## How the clicks work",
    "",
    `The slides build up click by click (${clicks} clicks in all). Each **[CLICK — …]** cue below is one click`,
    "(mouse, Space, the right arrow key or a presentation remote): click, then say the words after the cue. Nothing",
    "moves by itself except the two videos: Slide 1's recording starts and loops by itself, and Slide 4's plays",
    "once at the \"Projectile Physics\" click. After a slide's last cue, the next click goes to the next slide.",
    "",
    "| Slide | Title | Time | Words | Clicks |",
    "|---|---|---|---|---|",
    ...SCRIPT.map((e) => `| ${e.slide} | ${e.title} | ${e.time} | ${words(e.script)} | ${e.clicks.length} |`),
    `| | **Total** | **4:00** | **${total}** | **${clicks}** |`,
    "| (optional) | Live demo, after Slide 4 | 1:00 | | |",
    "",
  ];
  for (const e of SCRIPT) {
    md.push(`## Slide ${e.slide} — ${e.title} (${e.time}, ${e.clicks.length ? e.clicks.length + " clicks" : "no clicks"})`, "");
    for (const p of parts(e.script)) md.push("> " + p.replace(/^\[CLICK — ([^\]]+)\]\s*/, "**[CLICK — $1]** "), ">");
    md.pop();
    md.push("", `*Notes and backup:* ${e.extra}`, "");
    if (e.slide === 4) {
      md.push("## Optional live demo (1:00, after Slide 4)", "",
        "Prepare before the talk: open a terminal in the project folder with the virtual environment active, run",
        "`python main.py`, and wait on the team-selection screen (the 2.5-second intro plays once at launch).", "",
        "1. Player vs AI, Normal and 3 v 3 are the defaults. Click three role cards, for example Knight, Gunner and Medic.",
        "2. Click **Rename** on one card, type a short name and press **Enter**.",
        "3. Press **PLACE COVER**, keep the preset, then press **Start Battle**.",
        "4. Choose the Gunner (key **2** if it is in slot 2), set the angle with **Up/Down** and the power with",
        "   **Right/Left**, and click **TRIPLE VOLLEY** to show a multi-shell attack.",
        "5. While the computer thinks, point at an enemy character to show its status card.",
        "",
        "Suggested words: \"Here is the real game. I rename a character, place cover, and fire a Triple Volley. The three",
        "shells land, and the turn passes once.\" If anything goes wrong, go back to the slides: the screenshots show",
        "the same screens.", "");
    }
  }
  md.push("## Student-owned items to confirm before presenting", "",
    "- **Slide 1:** replace \"[Presenter name: student to fill in]\" with your name.",
    "- **Slide 6:** the three \"Key technical learning areas\" are statements for you to approve, not a personal",
    "  reflection written for you. Confirm that they match what you learned (or change them), then delete the",
    "  \"Student to confirm\" tag.",
    "- **Questions about your own contribution:** answer from your own experience; see `defense_qa.md`, questions 17 and 18.",
    "", "## Facts used in the script", "",
    "- Code: frozen gameplay baseline, commit `bc75e51`. Report: `docs/M5_final_report.md` (M5.5).",
    "- Tests: 707 tests in 14 files; on `bc75e51`: 707 passed, 0 failed, 0 errors, 0 skipped (Ran 707 tests in 262.296 s).",
    "- EXP (classic, the game's; checked against `bc75e51`): +10 once per attack if any shell damaged an enemy character or an",
    "  enemy cover block (cover alone is enough), +20 more per enemy defeated; a miss earns nothing; one settlement per attack,",
    "  when all its projectiles are resolved.",
    "- Difficulty (ai.DIFFICULTY_SETTINGS): Easy best 4 options, ±4° / ±5 power, specials 25 % of turns; Normal best 3, ±3° / ±4,",
    "  50 %; Hard the best, ±1° / ±2, every turn.",
    "- The two videos were recorded from the real game with scripted inputs (`tools/docs_build/record_gameplay.py`).",
    "- Slide 5's trajectories are a conceptual illustration, not data from a real decision.",
    "- Native macOS has not been verified by a person (emulation tests only).", "");
  fs.writeFileSync(outScript, md.join("\n"), "utf8");
  console.log(JSON.stringify({ words: total, perSlide: SCRIPT.map((e) => words(e.script)), clicks: SCRIPT.map((e) => e.clicks.length) }));

  // ---- PowerPoint: animations, videos, transitions -----------------------------------------------
  if (staticOnly) {
    console.log("--static: no animation or video added");
    return;
  }
  const planFile = path.join(os.tmpdir(), `castle-deck-plan-${process.pid}.json`);
  fs.writeFileSync(planFile, JSON.stringify(plan, null, 1), "utf8");
  const run = spawnSync("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path.join(__dirname, "animate_deck.ps1"),
                                       "-Pptx", outPptx, "-Plan", planFile], { stdio: "inherit" });
  fs.rmSync(planFile, { force: true });
  if (run.status !== 0) throw new Error("animate_deck.ps1 failed (PowerPoint is needed; --static builds without it)");
})().catch((e) => { console.error(e); process.exit(1); });

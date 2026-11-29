// Castle Siege — M5.6 presentation (six slides, 16:9, editable PowerPoint).
//
//   node tools/docs_build/build_deck.js [--out-dir <folder>]
//
// Builds Castle_Siege_Presentation.pptx from presentation_script.json (the spoken script and the
// speaker notes) and the real screenshots in docs/final_screenshots/, writes the theme colours, makes
// the theme dark (clrMap: text = lt1, background = dk1) and writes speaker_script.md from the same
// script. Without --out-dir both files go to docs/presentation/. The PDF is made from the .pptx by
// export_deck_pdf.ps1 (PowerPoint).
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const gi = require("react-icons/gi");
const JSZip = require("jszip");
const { ROOT, option } = require("./common");

const outDir = path.resolve(option(process.argv.slice(2), "--out-dir", path.join(ROOT, "docs", "presentation")));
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

const words = (t) => t.split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).length;

async function icon(name, color) {
  const Icon = gi[name];
  if (!Icon) throw new Error("no icon " + name);
  const svg = RDS.renderToStaticMarkup(React.createElement(Icon, { color: "#" + color, size: 256 }));
  const png = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + png.toString("base64");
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
  function badge(s, n, x, y, d, size = 14) {
    s.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: d, h: d, fill: { color: GOLD }, color: NAVY, bold: true,
                           fontSize: size, align: "center", valign: "middle", margin: 0, objectName: "step " + n });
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
    s.addNotes(`Time: about ${e.time} (${words(e.script)} words)\n\nSCRIPT\n${e.script}\n\nNOTES AND BACKUP\n${e.extra}`);
  };

  // ---- 1. Project overview -------------------------------------------------------------------
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_SLIDE", sectionTitle: "Introduction" });
  s.addText("Castle Siege", { placeholder: "title" });
  s.addText("A Turn-Based Artillery Game", { placeholder: "subtitle" });
  text(s, "Two teams face each other across a valley. Each team fires one shared cannon from behind its own cover, and the first team to defeat every enemy character wins.",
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
  text(s, "A 3 v 3 battle in the real game: LEFT (blue) against RIGHT (red), cover blocks in the middle and one cannon per team. Scripted screenshot, commit bc75e51.",
       { x: 5.95, y: 5.22, w: 6.78, h: 0.5, fontSize: 12, color: MUTED, objectName: "Caption" });
  notes(s, 1);

  // ---- 2. Gameplay & characters --------------------------------------------------------------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  s.addText("Gameplay & Characters", { placeholder: "title" });
  framedImage(s, SHOT("01_team_selection_rename.png"), 0.6, 1.45, 6.3, 3.54,
              "Team selection screen with six role cards per team and Rename buttons", "Team selection screenshot");
  text(s, "Team selection (scripted screenshot): six role cards per team, the team size, and a Rename button on each chosen card.",
       { x: 0.6, y: 5.1, w: 6.3, h: 0.45, fontSize: 12, color: MUTED, objectName: "Caption" });
  text(s, "Six playable roles", { x: 7.3, y: 1.38, w: 5.43, h: 0.45, fontSize: 20, bold: true, fontFace: HEAD, color: LIGHT,
                                   valign: "middle", objectName: "Roles heading" });
  const roles = [["Knight", "Rally", "GiVisoredHelm"], ["Archer", "Power Shot", "GiBowArrow"], ["Engineer", "Repair", "GiSpanner"],
                 ["Gunner", "Triple Volley", "GiCannonBall"], ["Bombardier", "Airburst", "GiUnlitBomb"],
                 ["Medic", "Field Dressing", "GiHealthNormal"]];
  for (let i = 0; i < roles.length; i++) {
    const [name, special, ic] = roles[i];
    const x = 7.3 + (i % 3) * 1.865, y = 1.95 + Math.floor(i / 3) * 1.18;
    panel(s, x, y, 1.7, 1.05, { name: name + " card" });
    s.addImage({ data: await icon(ic, HEX.accent5), x: x + 0.14, y: y + 0.12, w: 0.38, h: 0.38, altText: "Decorative icon", objectName: name + " icon" });
    text(s, name, { x: x + 0.14, y: y + 0.52, w: 1.45, h: 0.27, fontSize: 15, bold: true, valign: "middle", objectName: name });
    text(s, special, { x: x + 0.14, y: y + 0.78, w: 1.45, h: 0.22, fontSize: 12, color: MUTED, valign: "middle",
                       objectName: name + " special" });
  }
  text(s, "One selected character acts per turn", { x: 7.3, y: 4.33, w: 5.43, h: 0.35, fontSize: 16, bold: true, color: LIGHT,
                                                    valign: "middle", objectName: "Actions heading" });
  const actions = [["Attack", "GiCrossedSwords"], ["Defend", "GiShield"], ["Special", "GiSparkles"]];
  for (let i = 0; i < 3; i++) {
    const x = 7.3 + i * 1.865, y = 4.78;
    panel(s, x, y, 1.7, 0.62, { name: actions[i][0] + " pill", line: GOLD, width: 1 });
    s.addImage({ data: await icon(actions[i][1], HEX.accent5), x: x + 0.16, y: y + 0.13, w: 0.36, h: 0.36, altText: "Decorative icon",
                 objectName: actions[i][0] + " icon" });
    text(s, actions[i][0], { x: x + 0.62, y: y + 0.11, w: 1.0, h: 0.4, fontSize: 16, bold: true, valign: "middle",
                             objectName: actions[i][0] });
  }
  const tiles = [["GiCrossedPistols", "1v1 · 2v2 · 3v3", "Three team sizes; 3 v 3 is the default"],
                 ["GiStoneWall", "Destructible cover", "0–6 blocks on 8 slots per team"],
                 ["GiTrophyCup", "Team elimination", "Defeat every enemy character"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.115, y = 5.85;
    panel(s, x, y, 3.9, 0.9, { name: tiles[i][1] + " tile" });
    await iconDisc(s, tiles[i][0], x + 0.17, y + 0.15, 0.6);
    text(s, tiles[i][1], { x: x + 0.95, y: y + 0.12, w: 2.85, h: 0.33, fontSize: 16, bold: true, valign: "middle", objectName: tiles[i][1] });
    text(s, tiles[i][2], { x: x + 0.95, y: y + 0.47, w: 2.85, h: 0.3, fontSize: 13, color: MUTED, valign: "middle",
                           objectName: tiles[i][1] + " note" });
  }
  notes(s, 2);

  // ---- 3. Architecture & OOP -----------------------------------------------------------------
  pres.addSection({ title: "Design" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("System Architecture & OOP", { placeholder: "title" });
  box(s, 0.6, 1.5, 3.1, 1.1, "Game", ["main.py · Pygame interface", "input, screens, drawing"], BLUE);
  box(s, 5.2, 1.5, 3.1, 1.1, "Battle", ["battle.py · core game rules", "turns, physics, damage, EXP, winner"], GOLD);
  line(s, 3.7, 1.8, 1.5, 0, { name: "actions arrow" });
  label(s, "perform_action()", 3.7, 1.48, 1.5);
  line(s, 3.7, 2.3, 1.5, 0, { end: false, begin: true, width: 2.5, name: "events arrow" });
  label(s, "Battle events", 3.62, 2.36, 1.66, { size: 12, bold: true, color: LIGHT });
  box(s, 0.6, 3.2, 3.1, 0.95, "MatchLog", ["match_log.py · one timestamped", "log file per real match"], GREEN);
  line(s, 2.15, 2.6, 0, 0.6, { name: "log arrow" });
  label(s, "writes events", 2.27, 2.75, 1.35, { align: "left" });
  box(s, 5.2, 3.2, 1.4, 0.75, "Team", ["1–3 characters"], GOLD, { titleSize: 15 });
  box(s, 6.9, 3.2, 1.4, 0.75, "Character", ["base class"], GOLD, { titleSize: 15 });
  line(s, 5.9, 2.6, 0, 0.6, { name: "owns arrow" });
  label(s, "owns 2 teams", 6.02, 2.75, 1.25, { align: "left" });
  line(s, 6.6, 3.575, 0.3, 0, { name: "team-character arrow" });
  const subs = ["Knight", "Archer", "Engineer", "Gunner", "Bombardier", "Medic"];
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
  box(s, 0.6, 5.6, 3.1, 1.05, "AIController", ["ai.py · Easy / Normal / Hard", "plan → perform_action(), like a player"], VIOLET);
  box(s, 5.2, 5.6, 3.1, 1.05, "Battle copy", ["copy.deepcopy: imagined shots", "its events are never logged"], VIOLET, { dash: true });
  line(s, 3.7, 6.12, 1.5, 0, { color: VIOLET, name: "simulates arrow" });
  label(s, "simulates", 3.7, 5.8, 1.5);
  const oop = [["GiPadlock", "Encapsulation", "Private HP, EXP and cannon angle change only through methods."],
               ["GiFamilyTree", "Inheritance", "Six roles inherit one Character base class."],
               ["GiMagicSwirl", "Polymorphism", "One call, use_special(), gives each role its own effect."],
               ["GiPuzzle", "Separation of concerns", "Rules never import Pygame; Game draws, Battle decides."]];
  for (let i = 0; i < 4; i++) {
    const x = 8.75, y = 1.5 + i * 1.33;
    panel(s, x, y, 3.98, 1.18, { name: oop[i][1] + " card" });
    await iconDisc(s, oop[i][0], x + 0.18, y + 0.2, 0.56);
    text(s, oop[i][1], { x: x + 0.92, y: y + 0.13, w: 2.95, h: 0.35, fontSize: 16, bold: true, color: LIGHT, valign: "middle",
                         objectName: oop[i][1] });
    text(s, oop[i][2], { x: x + 0.92, y: y + 0.5, w: 2.95, h: 0.6, fontSize: 14, objectName: oop[i][1] + " text" });
  }
  notes(s, 3);

  // ---- 4. How an attack works ----------------------------------------------------------------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Design" });
  s.addText("How an Attack Works", { placeholder: "title" });
  const steps = [["Player Input", "Pick a character and an action", "GiPerspectiveDiceSixFacesRandom"],
                 ["Aim & Fire", "Angle and power; run to the cannon", "GiCannon"],
                 ["Projectile Physics", "Gravity, 60 fixed steps per second", "GiCannonShot"],
                 ["Collision & Damage", "Swept path test; blast, cover, ATK − DEF", "GiAnvilImpact"],
                 ["EXP Settlement", "Once per attack: +10, +20 per defeat", "GiStarsStack"],
                 ["Next Turn", "Winner check, then the other team", "GiCastle"]];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + i * 2.06, y = 1.45;
    panel(s, x, y, 1.82, 1.75, { name: steps[i][0] + " step", line: i === 4 ? GOLD : EDGE, width: i === 4 ? 1.5 : 0.75 });
    badge(s, i + 1, x + 0.14, y + 0.14, 0.42);
    s.addImage({ data: await icon(steps[i][2], HEX.accent5), x: x + 1.3, y: y + 0.16, w: 0.38, h: 0.38, altText: "Decorative icon",
                 objectName: steps[i][0] + " icon" });
    text(s, steps[i][0], { x: x + 0.14, y: y + 0.66, w: 1.56, h: 0.5, fontSize: 15, bold: true, objectName: steps[i][0] });
    text(s, steps[i][1], { x: x + 0.14, y: y + 1.17, w: 1.56, h: 0.5, fontSize: 12, color: MUTED, objectName: steps[i][0] + " note" });
    if (i < 5) s.addShape(pres.shapes.CHEVRON, { x: x + 1.87, y: y + 0.745, w: 0.14, h: 0.26, fill: { color: GOLD },
                                                objectName: "flow arrow " + (i + 1) });
  }
  framedImage(s, SHOT("09_multi_shell_triple_volley.png"), 0.6, 3.55, 5.2, 2.925,
              "A Gunner's Triple Volley: three shells of one attack in flight", "Triple Volley screenshot");
  text(s, "Triple Volley: three shells of one attack in flight (scripted screenshot)",
       { x: 0.6, y: 6.55, w: 5.2, h: 0.28, fontSize: 11, color: MUTED, valign: "middle", objectName: "Caption" });
  panel(s, 6.2, 3.51, 6.53, 3.3, { name: "Multi-shell panel" });
  text(s, "Multi-shell attacks settle once", { x: 6.45, y: 3.63, w: 6.0, h: 0.45, fontSize: 20, bold: true, fontFace: HEAD,
                                               color: LIGHT, valign: "middle", objectName: "Multi-shell heading" });
  text(s, "A Triple Volley fires 3 shells; an Airburst shell splits into 5.",
       { x: 6.45, y: 4.1, w: 6.0, h: 0.35, fontSize: 14, valign: "middle", objectName: "Multi-shell intro" });
  const mini = ["Each shell explodes and is removed", "Shells still flying? Wait for the next frame", "Last shell landed: settle the attack"];
  for (let i = 0; i < 3; i++) {
    const x = 6.45 + i * 2.14;
    s.addText(mini[i], { shape: pres.shapes.ROUNDED_RECTANGLE, x, y: 4.62, w: 1.72, h: 1.0, rectRadius: 0.08,
                         fill: { color: NAVY }, line: { color: i === 2 ? GOLD : EDGE, width: i === 2 ? 1.5 : 1 }, color: TXT,
                         fontSize: 14, align: "center", valign: "middle", margin: 4, objectName: "settle step " + (i + 1) });
    if (i < 2) line(s, x + 1.77, 5.12, 0.32, 0, { name: "settle arrow " + (i + 1) });
  }
  text(s, "One EXP award, one winner check and one change of turn: never one per shell.",
       { x: 6.45, y: 5.85, w: 6.0, h: 0.75, fontSize: 15, bold: true, color: LIGHT, valign: "middle", objectName: "Settle result" });
  notes(s, 4);

  // ---- 5. AI & testing -----------------------------------------------------------------------
  pres.addSection({ title: "Evaluation" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Evaluation" });
  s.addText("AI & Testing", { placeholder: "title" });
  await iconDisc(s, "GiBrain", 0.6, 1.42, 0.5);
  text(s, "Simulation-based AI", { x: 1.25, y: 1.42, w: 5.0, h: 0.5, fontSize: 20, bold: true, fontFace: HEAD, color: LIGHT,
                                   valign: "middle", objectName: "AI heading" });
  const aiSteps = ["Copy the battle (copy.deepcopy)", "Imagine shots with the real rules", "Score: damage, defeats, cover, a win",
                   "Pick one of the best, then add aim error"];
  aiSteps.forEach((t, i) => {
    const y = 2.1 + i * 0.55;
    badge(s, i + 1, 0.6, y + 0.04, 0.36, 12);
    text(s, t, { x: 1.1, y, w: 5.15, h: 0.44, fontSize: 15, valign: "middle", objectName: "AI step " + (i + 1) });
  });
  const head = (t) => ({ text: t, options: { bold: true, color: LIGHT, fill: { color: EDGE }, fontSize: 13 } });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ color: TXT, fill: { color: PANEL }, fontSize: 14 }, o) });
  s.addTable([
    [head("Level"), head("Aim error (±)"), head("Picks from best"), head("Specials tried")],
    [cell("Easy", { bold: true }), cell("4° / 5 power"), cell("4 options"), cell("25 % of turns")],
    [cell("Normal", { bold: true }), cell("3° / 4 power"), cell("3 options"), cell("50 % of turns")],
    [cell("Hard", { bold: true }), cell("1° / 2 power"), cell("1 (the best)"), cell("every turn")],
  ], { x: 0.6, y: 4.45, w: 5.65, colW: [1.15, 1.55, 1.5, 1.45], rowH: 0.4, valign: "middle", margin: 0.06,
       border: { type: "solid", pt: 0.75, color: HEX.accent4 }, objectName: "Difficulty table" });
  text(s, "The AI acts only through perform_action(), like a player.",
       { x: 0.6, y: 6.2, w: 5.65, h: 0.32, fontSize: 12, color: MUTED, valign: "middle", objectName: "AI note" });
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
  notes(s, 5);

  // ---- 6. Results & reflection ---------------------------------------------------------------
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Evaluation" });
  s.addText("Results & Reflection", { placeholder: "title" });
  framedImage(s, SHOT("11_victory.png"), 0.6, 1.45, 5.9, 3.32,
              "Result screen: LEFT TEAM WINS after a complete match", "Victory screenshot");
  text(s, "Victory screen from a complete, unmodified match against the computer; the LEFT moves were chosen by the game's built-in AI (natural screenshot).",
       { x: 0.6, y: 4.88, w: 5.9, h: 0.45, fontSize: 12, color: MUTED, objectName: "Caption" });
  panel(s, 0.6, 5.55, 5.9, 1.2, { line: GOLD, width: 1.25, name: "Questions panel" });
  await iconDisc(s, "GiScrollUnfurled", 0.95, 5.85, 0.6);
  text(s, "Thank you — questions?", { x: 1.8, y: 5.6, w: 4.55, h: 1.1, fontSize: 28, bold: true, fontFace: HEAD, color: LIGHT,
                                      valign: "middle", objectName: "Questions" });
  const sub = (t, y) => text(s, t, { x: 6.95, y, w: 4.0, h: 0.4, fontSize: 18, bold: true, fontFace: HEAD, color: LIGHT,
                                     valign: "middle", objectName: t });
  sub("Final result", 1.4);
  text(s, "A complete, playable game: six roles, 1v1 to 3v3, an AI at three levels, match logs and 707 passing tests.",
       { x: 6.95, y: 1.82, w: 5.78, h: 0.62, fontSize: 14, objectName: "Final result text" });
  sub("Key technical learning areas", 2.7);
  s.addText("Student to confirm", { shape: pres.shapes.ROUNDED_RECTANGLE, x: 10.95, y: 2.74, w: 1.78, h: 0.32, rectRadius: 0.08,
                                    fill: { color: NAVY }, line: { color: GOLD, width: 1, dashType: "dash" }, color: LIGHT,
                                    fontSize: 11, align: "center", valign: "middle", margin: 0, objectName: "Student tag" });
  const bullets = (items, y, h, name) => text(s, items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < items.length - 1 } })),
                                              { x: 6.95, y, w: 5.78, h, fontSize: 14, paraSpaceAfter: 3, objectName: name });
  bullets(["Object-oriented design: inheritance and polymorphism", "The game loop and an event-driven GUI",
           "Projectile physics and swept collision", "A simulation-based AI opponent", "Automated testing with unittest"],
          3.12, 1.6, "Learning areas");
  sub("Known limitations", 4.88);
  bullets(["Not yet verified by hand on a real Mac", "Balance measured with AI-vs-AI games only",
           "The Game class is still large", "The specification's EXP rules are built but not enabled"],
          5.3, 1.45, "Limitations");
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

  // ---- speaker_script.md -----------------------------------------------------------------------
  const total = SCRIPT.reduce((n, e) => n + words(e.script), 0);
  const md = [
    "# Castle Siege — Speaker Script",
    "",
    "Six slides, about 4 minutes, plus an optional 1-minute live demo. Simple spoken English.",
    `Script length: **${total} words** (only the spoken text below is counted; the notes are not).`,
    "The same script and notes are in the speaker notes of `Castle_Siege_Presentation.pptx`.",
    "",
    "| Slide | Title | Time | Words |",
    "|---|---|---|---|",
    ...SCRIPT.map((e) => `| ${e.slide} | ${e.title} | ${e.time} | ${words(e.script)} |`),
    `| | **Total** | **4:00** | **${total}** |`,
    "| (optional) | Live demo, after Slide 4 | 1:00 | |",
    "",
  ];
  for (const e of SCRIPT) {
    md.push(`## Slide ${e.slide} — ${e.title} (${e.time})`, "", `> ${e.script}`, "", `*Notes and backup:* ${e.extra}`, "");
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
    "- **Slide 6:** the \"Key technical learning areas\" are the project's main technical topics, not a personal",
    "  reflection. Confirm that they match what you learned (or change them), then delete the \"Student to confirm\" tag.",
    "- **Questions about your own contribution:** answer from your own experience; see `defense_qa.md`, questions 17 and 18.",
    "", "## Facts used in the script", "",
    "- Code: frozen gameplay baseline, commit `bc75e51`. Report: `docs/M5_final_report.md` (M5.5).",
    "- Tests: 707 tests in 14 files; on `bc75e51`: 707 passed, 0 failed, 0 errors, 0 skipped (Ran 707 tests in 262.296 s).",
    "- Native macOS has not been verified by a person (emulation tests only).", "");
  fs.writeFileSync(outScript, md.join("\n"), "utf8");
  console.log(JSON.stringify({ words: total, perSlide: SCRIPT.map((e) => words(e.script)) }));
})().catch((e) => { console.error(e); process.exit(1); });

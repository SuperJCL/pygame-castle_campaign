# Documentation build tools (`tools/docs_build`)

These scripts rebuild the final report PDF, its diagrams and the presentation (with its click-by-click
animation and two short gameplay recordings) from the files in the repository. They are documentation tooling only: the game and its tests never import them, and they
never change gameplay code. The documents describe the gameplay code frozen at commit `bc75e51`;
the report's Appendices B and C print the submitted source, commit `4200534` (the same code with
shorter comments and docstrings and a 110-column layout, M7).

## Requirements (versions they were tested with)

| Tool | Needed for | Tested with |
|---|---|---|
| Git | the source appendix and the PDF check (`git show 4200534:<file>`) | 2.55.0 (Windows) |
| Node.js and npm | every `.js` script | Node 24.20.0 (Node 18 or later should work) |
| Google Chrome or Chromium | the report PDF and all diagrams (found automatically; or set `CHROME_PATH`) | Chrome 158.0.8127.88 |
| Python 3 with PyMuPDF | the report PDF, its checks, the presentation overview | Python 3.11.9, PyMuPDF 2.2 |
| Microsoft PowerPoint on Windows | the presentation's animations, videos and transitions (`build_deck.js` runs `animate_deck.ps1`), its PDF (`export_deck_pdf.ps1`) and the Slide Show check (`check_slideshow.ps1`) | PowerPoint 2021 (16.0), Windows 11 |
| ffmpeg with libx264 | only `record_gameplay.py` (the two gameplay clips); on PATH or set `FFMPEG` | ffmpeg 9.0.1 (gyan.dev build) |
| The game's own Python (Pygame 2.6.1) | only `record_gameplay.py`, which runs the real game | the project's `.venv`, Python 3.11.9 |
| Fonts | Segoe UI, Consolas, Arial (report); Cambria, Calibri (slides); Microsoft YaHei (Chinese slide diagrams) | Windows 11 fonts |

The Node packages are pinned in `package.json` and `package-lock.json`; the Python package in
`requirements.txt` (separate from the game's own `requirements.txt`). On a machine without the same
fonts, the text is drawn with replacement fonts and page breaks can move.

## One-time setup

From the project folder, in PowerShell (on macOS or Linux use `.venv/bin/python` instead of
`.venv\Scripts\python.exe`):

```powershell
cd tools\docs_build
npm ci
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\..
```

`node_modules/` and `.venv/` are ignored by Git. npm may warn that the install script of `sharp` was
not run; `sharp` 0.33 uses its prebuilt package and works without it.

All commands below are run from the project folder.

## Final report: `docs/Castle_Siege_Final_Report.pdf`

| Step | Command | Writes |
|---|---|---|
| 1. Source appendix (only if Appendices B and C must be refreshed) | `python tools\report_appendix.py generate --commit 4200534` | Appendices B and C in `docs/M5_final_report.md` |
| 2. Check the source appendix | `python tools\report_appendix.py verify --commit 4200534` | nothing (exit 1 if a block differs from the commit) |
| 3. Class diagram parts | `tools\docs_build\.venv\Scripts\python.exe tools\docs_build\cut_class_diagram.py` | `docs/M5_class_diagram_part_2.mmd` … `_part_6.mmd` |
| 4. Report figures | `node tools\docs_build\render_mermaid.js` | `docs/figures/*.png` (9 images) |
| 5. PDF | `tools\docs_build\.venv\Scripts\python.exe tools\docs_build\make_report_pdf.py` | `docs/Castle_Siege_Final_Report.pdf` |

Step 5 prints the report with headless Chrome until the page numbers in the contents settle (two
passes), then checks the result: all 12 headings found, all 13 files of Appendices B and C present,
numbered 1..N and identical to `git show 4200534:<file>`, no missing characters and no private paths.
The PDF is written only if every check passes. `report_appendix.py` needs only Python and Git (any
Python 3, for example the game's virtual environment).

## Presentation: `docs/presentation/`

| Step | Command | Writes |
|---|---|---|
| 1. Gameplay clips (only if they must be re-recorded) | `.venv\Scripts\python.exe tools\docs_build\record_gameplay.py` (the game's Python) | `media/attack_clip.mp4`, `media/triple_volley_clip.mp4` |
| 2. Slides, animation, videos and script | `node tools\docs_build\build_deck.js` | `Castle_Siege_Presentation.pptx`, `speaker_script.md` |
| 3. PDF and overview | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\docs_build\export_deck_pdf.ps1 -Python tools\docs_build\.venv\Scripts\python.exe` | `Castle_Siege_Presentation.pdf`, `Castle_Siege_Presentation_overview.png` |
| 4. Slide Show check | `powershell -NoProfile -ExecutionPolicy Bypass -File tools\docs_build\check_slideshow.ps1` | nothing in the repository (captures in `%TEMP%\castle-slideshow-check`; exit 1 if a check fails) |
| 5. Talk diagrams (Chinese labels) | `node tools\docs_build\render_slide_diagrams.js` | `architecture.png/.svg`, `fire_flow.png/.svg` |

**The committed `.pptx` is the presenter's final version (M5.7); do not rebuild over it.** After the
last build the presenter edited it by hand in PowerPoint: new speaker notes on all six slides and three
backup slides (7–9) with diagrams and code pictures. Step 2 as written would replace the file and lose
those edits, so to check the tools build into a temporary folder (`--out-dir`, see *Checking without
overwriting*). The committed PDF, overview and `speaker_script.md` come from the last build (M5.6-R2):
the PDF has the same text and pixels as the six main slides of the final `.pptx` but no backup slides,
and the script is not the presenter's new wording. `export_deck_pdf.ps1` quits PowerPoint when it
ends: close your other presentations first.

`presentation_script.json` holds, for each slide, the spoken script with its `[CLICK — …]` cues, the
speaker notes, the clicks (what each one shows, which panel it highlights, which video it starts) and
the videos. `build_deck.js` makes the slides with pptxgenjs, records the shapes of every reveal group,
checks the plan against the slide XML (every cue has a click, every name exists exactly once), puts
the script and notes in the slides' notes and writes `speaker_script.md` with the word and click
counts. It then runs `animate_deck.ps1`, which lets PowerPoint itself group the shapes, add the
animations (Fade 0.4 s on click; gold line-colour emphasis on Slide 4), embed the videos (muted, no
click-to-pause trigger, Slide 1 looping, poster = the matching screenshot), set the transitions (Fade
0.4 s, advance on click) and save; it reads every timeline back and stops if it differs from the plan.
`node build_deck.js --static` builds the slides without PowerPoint, with no animation and no video.

`record_gameplay.py` runs the frozen game on a hidden display and drives it only through its own
input (key presses with the window's key repeat, mouse clicks), at the game's 60 frames a second,
keeping every second frame (30 fps, H.264, no sound). It writes the clips only if the first frame of
the attack clip equals `04_battle_3v3.png` and the Triple Volley clip contains the frame of
`09_multi_shell_triple_volley.png`. The slides use those two screenshots as the videos' posters, so the
PDF and any viewer that cannot play video show a real frame of each clip.

`check_slideshow.ps1` copies the deck alone into an empty folder and plays it in a Slide Show window,
pressing "next" like a presenter: on each slide the number of clicks must equal the cues in the notes,
each press must move one click on, Slide 1's video must play by itself and loop, and Slide 4's video
must start only with the "Projectile Physics" click. It captures every click state from PowerPoint's
own window (PrintWindow, never the screen) and puts them on one sheet. A window capture shows a
video's poster, not its moving picture; the check reads the playing position instead.

## Checking without overwriting

`render_mermaid.js`, `render_slide_diagrams.js`, `build_deck.js`, `cut_class_diagram.py` and
`record_gameplay.py` take `--out-dir <folder>`; `make_report_pdf.py` takes `--out <file.pdf>`;
`export_deck_pdf.ps1` takes `-Pptx`, `-Pdf` and `-Overview`; `check_slideshow.ps1` takes `-Pptx` and
`-OutDir`. Write to a temporary folder and compare with the committed files.

## Not made by these tools

- `docs/final_screenshots/`: real frames of the game and real console captures (evidence). (The two
  clips in `docs/presentation/media/` are made by `record_gameplay.py`.)
- The text of `docs/M5_final_report.md` (except Appendices B and C), the Mermaid sources
  (except the five class diagram parts), `defense_qa.md` and `talk_notes.md`: written by hand.

## Reproducibility check (2026-11-28)

Every output was regenerated into a temporary folder and compared with the committed files:

- Class diagram parts, the two presentation SVGs and `speaker_script.md`: the same bytes.
- Report figures and presentation diagrams: identical pixels, except `class_diagram_part_5.png`,
  where 45 of 3.8 million bytes differed (a few anti-aliased pixels; Chrome's text smoothing can
  vary slightly between runs).
- Report PDF: the same text and the same pixels (at 40 dpi) on all 140 pages; only the creation
  dates differ.
- Presentation (before M5.6-R1): the same parts in the `.pptx`, byte for byte, except
  `docProps/core.xml` (time stamps) and `ppt/presentation.xml` (pptxgenjs gives the three slide
  sections new random ids on every build); the presentation PDF has the same text and pixels on all
  six pages.

## M5.6-R1 checks (2026-11-29): animation and videos

- `record_gameplay.py` run twice: both clips the same bytes; the checks against screenshots 04 and 09
  passed.
- The videos inside the `.pptx` are the same bytes as `docs/presentation/media/` (PowerPoint embeds,
  does not re-encode them); no external links in the package; the pptx skill's OOXML validator
  passes on the PowerPoint-saved deck.
- `check_slideshow.ps1` on the deck: 21 clicks (0, 3, 5, 6, 4, 3), each equal to the cues in the notes;
  27 presses from Slide 1 to the end screen; Slide 1's video playing and looping; Slide 4's video at
  0 ms before its click and playing after it.
- The `.pptx` is saved by PowerPoint, so it is not byte-for-byte reproducible (PowerPoint writes its
  own ids and time stamps); the animation plan it was made from is checked on every build.

## v1.0.1 rebuild (2026-12-01): the report for the submitted source

- Appendices B and C regenerated from commit `4200534` (`report_appendix.py generate`, then `verify`: all 13
  blocks byte-for-byte the commit's files, with their line counts and SHA-256).
- `make_report_pdf.py` rebuilt `docs/Castle_Siege_Final_Report.pdf`: 125 pages (140 before; the report itself
  is still pages 1–18), all checks passed (12 headings, 13 files numbered 1..N and identical to
  `git show 4200534:<file>`, no missing characters, no private text).
- The figures, the Mermaid sources and the class diagram parts were not rebuilt: the classes, methods and
  modules they show are the same in `4200534` (the code that runs did not change).
- The presentation was not rebuilt: `Castle_Siege_Presentation.pptx` is still the presenter's version, byte for
  byte. Its recordings and notes describe `bc75e51`, whose code runs the same as `4200534`.

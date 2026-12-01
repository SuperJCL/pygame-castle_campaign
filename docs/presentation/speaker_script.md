# Castle Siege — Speaker Script

Six slides, about 4 minutes, plus an optional 1-minute live demo. Simple spoken English.
Script length: **396 words** (only the spoken text below is counted; the cues and notes are not).
The same script and notes are in the speaker notes of `Castle_Siege_Presentation.pptx`.

## How the clicks work

The slides build up click by click (21 clicks in all). Each **[CLICK — …]** cue below is one click
(mouse, Space, the right arrow key or a presentation remote): click, then say the words after the cue. Nothing
moves by itself except the two videos: Slide 1's recording starts and loops by itself, and Slide 4's plays
once at the "Projectile Physics" click. After a slide's last cue, the next click goes to the next slide.

| Slide | Title | Time | Words | Clicks |
|---|---|---|---|---|
| 1 | Project Overview | 0:25 | 33 | 0 |
| 2 | Gameplay & Characters | 0:40 | 64 | 3 |
| 3 | System Architecture & OOP | 0:50 | 79 | 5 |
| 4 | How an Attack Works | 0:55 | 91 | 6 |
| 5 | AI & Testing | 0:45 | 69 | 4 |
| 6 | Results & Reflection | 0:25 | 60 | 3 |
| | **Total** | **4:00** | **396** | **21** |
| (optional) | Live demo, after Slide 4 | 1:00 | | |

## Slide 1 — Project Overview (0:25, no clicks)

> Hello, everyone. My project is Castle Siege, written in Python with Pygame. It is a turn-based strategy game where two teams use cannons, destructible cover and unique character abilities to defeat each other.

*Notes and backup:* No clicks on this slide. The 7-second gameplay recording starts by itself, muted, and loops: the LEFT Gunner aims, fires and hits two RIGHT characters (recorded from the real game with scripted inputs, commit bc75e51). If the video cannot play, its first frame (the battle screenshot) is shown instead. Before presenting, replace the presenter-name placeholder on the slide.

## Slide 2 — Gameplay & Characters (0:40, 3 clicks)

> **[CLICK — Six roles]** There are six roles: Knight, Archer, Engineer, Gunner, Bombardier and Medic. Every character has HP, attack, defence, EXP and one special ability.
>
> **[CLICK — Attack, Defend, Special]** On each turn, the team selects one character, who chooses Attack, Defend or Special.
>
> **[CLICK — Team sizes, cover, victory]** Teams have one, two or three characters; three versus three is the default. Cover blocks can be destroyed, but a team wins only by defeating every enemy character.

*Notes and backup:* If asked about numbers: the stats table is in report section 3.3 (for example Knight HP 140, ATK 30, DEF 12). Defend halves damage until the team's next turn and gives Guarded Strike (ATK x 1.25 on the next Attack); a team cannot Defend two turns in a row. A match that reaches the end of round 30 is a draw.

## Slide 3 — System Architecture & OOP (0:50, 5 clicks)

> **[CLICK — Game]** Game is the Pygame interface: it reads input and draws the screens.
>
> **[CLICK — Battle]** Battle holds the rules and never imports Pygame. Game sends each action to Battle.
>
> **[CLICK — Team, Character, six roles]** The six roles inherit from Character, and Battle calls use_special the same way for all of them. That is polymorphism. Properties and methods protect internal state, like HP.
>
> **[CLICK — AIController and battle copy]** The AI tests its shots on a copy of the battle.
>
> **[CLICK — Battle events and MatchLog]** Battle sends back events; Game shows them, and MatchLog saves them to a file.

*Notes and backup:* If asked: a Battle owns two Teams, two Castles and two Cannons; a Team owns its 1-3 characters. Only main.py, drawing.py and sound.py import Pygame, so the rules and the AI are tested without a window. Game turns events into effects, sounds and log lines. MatchLog belongs to Game, not Battle, so the AI's imagined copies can never write to the log. Encapsulation: values such as _hp, _exp and the cannon's _angle use Python's leading-underscore convention for internal state (Python does not enforce privacy); other code reads them through read-only properties (no setters) and changes them only through methods such as take_hit() and gain_exp(), which keep them valid. The complete diagram has 26 classes (report Appendix A).

## Slide 4 — How an Attack Works (0:55, 6 clicks)

> **[CLICK — Player Input]** The player picks a character and an action.
>
> **[CLICK — Aim & Fire]** They set the angle and power, and fire.
>
> **[CLICK — Projectile Physics]** The shell flies under gravity in fixed steps, sixty per second. Each step checks the whole path, so a fast shell cannot skip a thin block.
>
> **[CLICK — Collision & Damage]** Each shell explodes on its own and can damage enemy characters and cover.
>
> **[CLICK — EXP Settlement]** EXP is settled once, after all projectiles are resolved: ten if any enemy character or cover block was damaged, twenty per defeat, nothing for a miss.
>
> **[CLICK — Next Turn]** Then it checks for a winner and passes the turn.

*Notes and backup:* The Triple Volley recording (4 seconds, muted) starts with the Projectile Physics click and plays once; it was recorded from the real game with scripted inputs (commit bc75e51). Numbers if asked: speed = power x 7 px/s; gravity 400 px/s2; one step = 1/60 s (semi-implicit Euler); a shell still flying after 600 steps is a miss. Damage = int(ATK x multiplier) - DEF, at least 1, halved if the target defends. Classic EXP, checked against bc75e51 (battle._explode and _end_attack): +10 once per attack if any shell damaged an enemy character or an enemy cover block (damaging cover alone is enough), +20 more for each enemy character defeated; a shell that misses or damages nothing earns nothing; the attack is settled once, when all its projectiles are resolved. Optional 1-minute live demo after this slide (see speaker_script.md).

## Optional live demo (1:00, after Slide 4)

Prepare before the talk: open a terminal in the project folder with the virtual environment active, run
`python main.py`, and wait on the team-selection screen (the 2.5-second intro plays once at launch).

1. Player vs AI, Normal and 3 v 3 are the defaults. Click three role cards, for example Knight, Gunner and Medic.
2. Click **Rename** on one card, type a short name and press **Enter**.
3. Press **PLACE COVER**, keep the preset, then press **Start Battle**.
4. Choose the Gunner (key **2** if it is in slot 2), set the angle with **Up/Down** and the power with
   **Right/Left**, and click **TRIPLE VOLLEY** to show a multi-shell attack.
5. While the computer thinks, point at an enemy character to show its status card.

Suggested words: "Here is the real game. I rename a character, place cover, and fire a Triple Volley. The three
shells land, and the turn passes once." If anything goes wrong, go back to the slides: the screenshots show
the same screens.

## Slide 5 — AI & Testing (0:45, 4 clicks)

> **[CLICK — Imagine shots]** The AI copies the battle and imagines many shots with the real rules.
>
> **[CLICK — Score each result]** It scores each result by damage, defeats and cover.
>
> **[CLICK — Pick a shot]** It picks one of the best and adds some aiming error. Easy, Normal and Hard change how many options it considers and how well it aims.
>
> **[CLICK — Testing]** The project has 707 automated tests, and all of them pass. They check the rules, AI matches and the user interface.

*Notes and backup:* The trajectories are a conceptual illustration (labelled on the slide), not data from a real decision. Exact difficulty settings (ai.DIFFICULTY_SETTINGS): Easy picks at random among its best 4 options, aim error up to ±4° and ±5 power, specials considered on 25 % of turns; Normal among its best 3, ±3° and ±4, 50 %; Hard always the best option, ±1° and ±2, every turn. The final features were also tested by hand (the owner's acceptance tests). Advanced details if asked: AIController.imagine() remembers each imagined shot for the current decision (memoization, keyed by slot, action, angle and power), because the rules have no randomness. thinking_ahead() is a generator: during the computer's 40-frame pause it runs for at most 10 ms per frame, so the window stays responsive, and the final decision is the same as without it (a test checks this). Test run: python -m unittest discover tests, 707 tests in 14 files, 707 passed, 0 failed, 0 skipped on commit bc75e51.

## Slide 6 — Results & Reflection (0:25, 3 clicks)

> **[CLICK — Final result]** Castle Siege is a complete, playable game, and all 707 tests pass.
>
> **[CLICK — Learning areas and limits]** The main learning areas were applying object-oriented programming, separating game logic from the user interface, and testing and improving a complex application. Two limits remain: native macOS testing is still pending, and the Game class could be modularized further.
>
> **[CLICK — Thank you]** Thank you. I am happy to take your questions.

*Notes and backup:* [STUDENT TO CONFIRM] The three learning areas on this slide are statements for the student to approve; confirm that they match what you personally learned, and change them if not, then remove the 'Student to confirm' tag. The Game class is large (main.py has 3,061 lines). Other limitations (in the report and defense_qa.md): names after a rematch are checked only by automated tests; balance comes from AI-vs-AI simulations; the specification's EXP rules are built but not enabled.

## Student-owned items to confirm before presenting

- **Slide 1:** replace "[Presenter name: student to fill in]" with your name.
- **Slide 6:** the three "Key technical learning areas" are statements for you to approve, not a personal
  reflection written for you. Confirm that they match what you learned (or change them), then delete the
  "Student to confirm" tag.
- **Questions about your own contribution:** answer from your own experience; see `defense_qa.md`, questions 17 and 18.

## Facts used in the script

- Code: frozen gameplay baseline, commit `bc75e51`. Report: `docs/M5_final_report.md` (M5.5).
- Tests: 707 tests in 14 files; on `bc75e51`: 707 passed, 0 failed, 0 errors, 0 skipped (Ran 707 tests in 262.296 s).
- EXP (classic, the game's; checked against `bc75e51`): +10 once per attack if any shell damaged an enemy character or an
  enemy cover block (cover alone is enough), +20 more per enemy defeated; a miss earns nothing; one settlement per attack,
  when all its projectiles are resolved.
- Difficulty (ai.DIFFICULTY_SETTINGS): Easy best 4 options, ±4° / ±5 power, specials 25 % of turns; Normal best 3, ±3° / ±4,
  50 %; Hard the best, ±1° / ±2, every turn.
- The two videos were recorded from the real game with scripted inputs (`tools/docs_build/record_gameplay.py`).
- Slide 5's trajectories are a conceptual illustration, not data from a real decision.
- Native macOS has not been verified by a person (emulation tests only).

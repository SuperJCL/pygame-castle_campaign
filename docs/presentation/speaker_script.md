# Castle Siege — Speaker Script

Six slides, about 4 minutes, plus an optional 1-minute live demo. Simple spoken English.
Script length: **385 words** (only the spoken text below is counted; the notes are not).
The same script and notes are in the speaker notes of `Castle_Siege_Presentation.pptx`.

| Slide | Title | Time | Words |
|---|---|---|---|
| 1 | Project Overview | 0:30 | 45 |
| 2 | Gameplay & Characters | 0:45 | 65 |
| 3 | System Architecture & OOP | 0:45 | 77 |
| 4 | How an Attack Works | 0:45 | 69 |
| 5 | AI & Testing | 0:45 | 74 |
| 6 | Results & Reflection | 0:30 | 55 |
| | **Total** | **4:00** | **385** |
| (optional) | Live demo, after Slide 4 | 1:00 | |

## Slide 1 — Project Overview (0:30)

> Hello, everyone. My project is Castle Siege, a turn-based artillery game written in Python with Pygame. Two teams face each other across a valley. Each team hides behind its own cover and fires one shared cannon. The first team to defeat every enemy character wins.

*Notes and backup:* Show the battle screenshot: LEFT team (blue) against RIGHT team (red), cover blocks in the middle, one cannon per team. Before presenting, replace the presenter-name placeholder on the slide.

## Slide 2 — Gameplay & Characters (0:45)

> There are six roles: Knight, Archer, Engineer, Gunner, Bombardier and Medic. Every character has HP, attack, defence, EXP and one special ability. Teams can have one, two or three characters; three versus three is the default. On each turn, the team selects one character, who chooses Attack, Defend or Special. Cover blocks can be destroyed, but a team wins only by defeating every enemy character.

*Notes and backup:* If asked about numbers: the stats table is in report section 3.3 (for example Knight HP 140, ATK 30, DEF 12). Defend halves damage until the team's next turn and gives Guarded Strike (ATK x 1.25 on the next Attack); a team cannot Defend two turns in a row. A match that reaches the end of round 30 is a draw.

## Slide 3 — System Architecture & OOP (0:45)

> The Game class is the Pygame interface: it reads input and draws the screens. The Battle class holds the rules and never imports Pygame. Game sends actions to Battle, and Battle sends back events. Game turns events into effects, sounds and log lines; MatchLog saves them to a file. The six roles inherit from Character, and Battle calls use_special the same way for all of them. That is polymorphism. Private attributes, like HP, change only through methods.

*Notes and backup:* If asked: a Battle owns two Teams, two Castles and two Cannons; a Team owns its 1-3 characters. Only main.py, drawing.py and sound.py import Pygame, so the rules and the AI are tested without a window. MatchLog belongs to Game, not Battle, so the AI's imagined copies can never write to the log. The complete diagram has 26 classes (report Appendix A).

## Slide 4 — How an Attack Works (0:45)

> The player picks a character, sets the angle and power, and fires. The shell flies under gravity in fixed steps, sixty per second. Each step checks the whole path, so a fast shell cannot jump over a thin block. The explosion damages blocks and characters, and cover can protect them. A Triple Volley or Airburst fires several shells, but the attack settles only once, after the last shell lands.

*Notes and backup:* Numbers if asked: speed = power x 7 px/s; gravity 400 px/s2; one step = 1/60 s (semi-implicit Euler); a shell still flying after 600 steps is a miss. Damage = int(ATK x multiplier) - DEF, at least 1, halved if the target defends. EXP: +10 for an attack that damages something (once per attack), +20 per defeat. Optional 1-minute live demo after this slide (see speaker_script.md).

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

## Slide 5 — AI & Testing (0:45)

> The computer opponent does not follow fixed rules. It copies the battle, imagines many shots with the real rules, and scores each result by damage, defeats and cover. Easy, Normal and Hard change how many good options it considers and how well it aims. The project has 707 automated tests, and all of them pass. They check the rules, whole AI matches and the user interface. The final features were also tested by hand.

*Notes and backup:* Advanced details if asked: AIController.imagine() remembers each imagined shot for the current decision (memoization, keyed by slot, action, angle and power), because the rules have no randomness. thinking_ahead() is a generator: during the computer's 40-frame pause it runs for at most 10 ms per frame, so the window stays responsive, and the final decision is the same as without it (a test checks this). Test run: python -m unittest discover tests, 707 tests in 14 files, 707 passed, 0 failed, 0 skipped on commit bc75e51.

## Slide 6 — Results & Reflection (0:30)

> In the end, Castle Siege is a complete, playable game, and all 707 tests pass on the final version. The key technical areas were object-oriented design, the game loop, physics, AI and testing. One limit: it has not been checked by hand on a real Mac. Thank you. I am happy to take your questions.

*Notes and backup:* [STUDENT TO CONFIRM] The 'key technical learning areas' on this slide are the project's main technical topics; confirm that they match what you personally learned, and change them if not. Other limitations: names after a rematch are checked only by automated tests; balance comes from AI-vs-AI simulations; the Game class is large (3,728 lines); the specification's EXP rules are built but not enabled. See defense_qa.md.

## Student-owned items to confirm before presenting

- **Slide 1:** replace "[Presenter name: student to fill in]" with your name.
- **Slide 6:** the "Key technical learning areas" are the project's main technical topics, not a personal
  reflection. Confirm that they match what you learned (or change them), then delete the "Student to confirm" tag.
- **Questions about your own contribution:** answer from your own experience; see `defense_qa.md`, questions 17 and 18.

## Facts used in the script

- Code: frozen gameplay baseline, commit `bc75e51`. Report: `docs/M5_final_report.md` (M5.5).
- Tests: 707 tests in 14 files; on `bc75e51`: 707 passed, 0 failed, 0 errors, 0 skipped (Ran 707 tests in 262.296 s).
- Native macOS has not been verified by a person (emulation tests only).

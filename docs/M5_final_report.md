# Castle Siege — CS5001 Final Project Report

| | |
|---|---|
| **Project** | Castle Siege: a turn-based artillery battle game in Python and Pygame |
| **Course** | CS5001 Final Project (games-based project) |
| **Student** | **[STUDENT TO COMPLETE: name and student ID]** |
| **Code version** | Frozen gameplay baseline, commit `bc75e51` (`bc75e516913ca3f328df41d167ab1945baf184b8`) |
| **Environment** | Python 3.11.9 and Pygame 2.6.1 (`requirements.txt`; nothing else). Developed and tested on Windows 11. Native macOS has not been verified by a person. |
| **Run** | `pip install -r requirements.txt`, then `python main.py` from the project folder |
| **Tests** | `python -m unittest discover tests`: 707 tests, 707 passed, 0 failed, 0 skipped (section 6) |

**Contents**

<div class="toc">

| Section | Page |
|---|---:|
| 1. Project details (above) | 1 |
| 2. Explanation of how the code works (300–500 words) | <span data-toc="2. Explanation of how the code works"></span> |
| 3. Game description and design | <span data-toc="3. Game description and design"></span> |
| 4. Program algorithm and flowchart | <span data-toc="4. Program algorithm and flowchart"></span> |
| 5. Object-oriented design | <span data-toc="5. Object-oriented design"></span> |
| 6. Testing methods and results | <span data-toc="6. Testing methods and results"></span> |
| 7. Screenshots | <span data-toc="7. Screenshots"></span> |
| 8. Final results and conclusion | <span data-toc="8. Final results and conclusion"></span> |
| 9. AI assistance disclosure | <span data-toc="9. AI assistance disclosure"></span> |
| 10. References | <span data-toc="10. References"></span> |
| Appendix A — Complete class diagram | <span data-toc="Appendix A — Complete class diagram"></span> |
| Appendix B — Complete Python source code | <span data-toc="Appendix B — Complete Python source code"></span> |
| Appendix C — Supporting experiment code | <span data-toc="Appendix C — Supporting experiment code"></span> |

</div>

Text in **[STUDENT TO COMPLETE …]** or **[STUDENT TO CONFIRM …]** must be filled in or confirmed by the
student before submission; it was not written for the student.

<div class="pb"></div>

## 2. Explanation of how the code works (300–500 words)

*Word count: **445**, counted automatically as whitespace-separated words between two markers in the
Markdown source (`docs/M5_final_report.md`).*

<!-- explanation:start -->
Castle Siege is a turn-based artillery battle written in Python with Pygame. Two teams of one to
three characters (three by default), chosen from six roles, stand behind destructible cover and
share one cannon per team. A team wins by defeating every enemy character.

The program runs one main loop in main.py, sixty times per second. First it calls
pygame.event.get(), which returns everything the user did since the last frame, and
Game.handle_event() passes each event to the current screen: team selection, where players can
also rename their characters, cover placement, battle or result. In a battle the keys aim the
team's cannon, a click or a number key chooses the character who acts, and the ATTACK, DEFEND and
SPECIAL buttons choose the action. Second, the loop calls Game.update(), which advances the game
by one frame. Third, Game.draw() draws the current screen from the current state, and
pygame.display.flip() shows it.

The rules live in a Battle object that never imports Pygame. Every action, whether from a button,
a key or the computer, goes through Battle.perform_action(), which first asks why_not_allowed();
a refused action changes nothing. Defend, Rally, Repair and Field Dressing take effect at once.
For an attack, the interface first shows the character running to the cannon, then launches one
shell, or three for a Triple Volley; an Airburst shell splits into five at the top of its arc.
Each frame, Battle.update() moves every shell one physics step and checks the whole segment of
that step against enemy blocks, enemy characters and the ground, so a fast shell cannot pass
through a target. On impact, the explosion damages nearby blocks and every nearby character that
no standing block shields.

When the last shell has landed, the action is settled once: the Battle gives EXP, checks for an
elimination and for the 30-round limit, and passes the turn to the other team; a new round counts
down the special-ability cooldowns. On the computer's turn, Game.update() waits 40 frames while
the AIController thinks ahead a little in each frame. It then chooses a move by imagining shots
on copies of the battle and scoring what happens.

The GUI learns what happened through events. The Battle appends small dictionaries, such as an
explosion with its damage, to a list, and once per frame Game.update() collects them with
take_events(). For each event the GUI adds a combat-log line, shows explosions and floating
numbers, plays a sound, writes a time-stamped line to the match's log file, and opens the result
screen at the end. Health bars, name plates, buttons and the turn banner are drawn from the
Battle's current state, and a button is enabled only when why_not_allowed() allows its action.
<!-- explanation:end -->

<div class="pb"></div>

## 3. Game description and design

### 3.1 The game

**Goal.** Two teams face each other across a valley. Each team has one to three characters, its own
cover blocks and one cannon standing in front of the cover. **A team wins by defeating every enemy
character.** Destroying cover never wins by itself.

**Modes.** *Player vs AI* (the default): you play the LEFT team against the computer at Easy, Normal
or Hard. *Two players*: both teams are played on one computer, each with its own keys.

**One match.**
1. **Team selection.** Mode, computer level, team size (**3 v 3 by default**, or 1 v 1 or 2 v 2), aim
   style (Classic or Reflex) and the roles; a team can't have a role twice. Every chosen card of a
   person's team has a **Rename** button: the player types a name (up to 12 English letters, digits,
   spaces or simple signs), and an empty name keeps the role's own name. Against the computer, its
   team is picked when the battle starts and its characters are named "AI" and two random digits
   (for example AI87), different within the team, new for every new match and kept for a rematch.
2. **Cover placement.** Each team places 0–6 blocks (100 HP each) on 8 slots in front of its
   characters: four columns and two rows, and a raised block needs a block under it. Two presets
   (Inner Wall, Outer Wall) give a starting layout. The computer places its own cover.
3. **Battle.** The teams alternate turns. On its turn a team picks **one** living character, aims its
   cannon and chooses **Attack**, **Defend** or **Special**.
4. **Result.** Victory, defeat or draw, the reason and the final round; **Rematch** (same teams, names
   and cover; the other side moves first) or **Change teams**.

A practice range (Archer, Gunner and Bombardier against fixed targets that reset after every shot)
is available from the selection screen. It is not a match: it never ends and is never logged.

### 3.2 Gameplay mechanics, winning and losing

- **Aiming.** *Classic Aim:* the angle (5°–80°) and the power (10–100) are set with the keys (Shift
  for steps of 5) or the power slider; dots show the first part of the shot's path. *Reflex Aim:* the
  barrel swings by itself between 20° and 75° (one swing in 3 seconds) and the ATTACK button or the
  fire key locks the angle at that moment; the power is set as in Classic Aim. The computer always
  aims by calculation.
- **Shots.** Shells fly under gravity and explode where they first touch an enemy block, an enemy
  character or the ground. A shell that leaves the field, or is still flying after 10 seconds, is a
  miss. There is no friendly fire.
- **Explosions and cover.** An explosion damages enemy blocks and enemy characters within its blast
  radius (50 px; smaller for multi-shell specials). A standing block on the straight line between the
  explosion and a character shields that character; a direct hit is never shielded. Blocks crack as
  they lose HP and disappear at 0.
- **Defend.** The defender takes half damage until its team's next turn, and while any of a team's
  characters defends its blocks also take half damage (Cover Guard). A Defend also gives that
  character **Guarded Strike**: its normal Attack in the team's next turn uses ATK × 1.25. A team can't
  Defend two turns in a row (Rally doesn't count).
- **Specials and cooldowns.** Each role has one special (table below). After use it waits its cooldown,
  counted in rounds; the button and the status card say how long.
- **Winning, losing and draws.** A team whose characters are all defeated loses, and the other team
  wins at once, even on the last turn. If round 30 ends with both teams alive, the match is a **draw**
  (shown as "Time limit reached"). Both teams defeated by the same shot would also be a draw; it can't
  happen in play, because no shot hurts its own team.

### 3.3 Characters, attributes and abilities

Every character has HP, ATK, DEF, EXP and a level. The six roles share all rules through the
`Character` base class and differ in their numbers and their special.

| Role | HP | ATK | DEF | Block damage | Special (cooldown in rounds): effect |
|---|---:|---:|---:|---:|---|
| Knight | 140 | 30 | 12 | 50 | **Rally** (4): every living ally defends until the team's next turn |
| Archer | 90 | 40 | 4 | 50 | **Power Shot** (3): an aimed shot, ATK × 1.5, ignores DEF, 75 per block |
| Engineer | 110 | 34 | 8 | 60 | **Repair** (4): up to 150 HP back to damaged standing blocks, most damaged first |
| Gunner | 115 | 35 | 7 | 50 | **Triple Volley** (3): three shells in a fixed fan, each ATK × 0.6 and 18 per block |
| Bombardier | 100 | 32 | 6 | 50 | **Airburst** (4): one shell that splits into five at the top of its arc, each ATK × 0.45 and 16 per block |
| Medic | 105 | 28 | 6 | 45 | **Field Dressing** (4): heals the ally who gains most, up to 32 HP (24 on itself) |

**Damage** (`characters.calculate_damage`): damage = int(ATK × multiplier) − DEF (DEF is skipped for
Power Shot), at least 1, then halved (rounded down, still at least 1) if the target is defending. The
multiplier is 1.0 for Attack, 1.25 for Guarded Strike, 1.5 for Power Shot, 0.6 for a Triple Volley
shell and 0.45 for an Airburst shell. Example: an Archer's Attack on a Knight does 40 − 12 = 28, or 14
if the Knight defends. There is no random part, so the same hit always does the same damage.

**EXP and levels (the game's "classic" progression).** An action that damages at least one enemy block
or character gives the actor +10 EXP, once however many shells hit, and +20 more for each enemy it
defeats; Rally, Repair and Field Dressing give +5; Defend and misses give nothing. The next level needs
30 × the current level (30, 60, 90, 120). Each level-up gives +10 max HP and HP, +3 ATK and +1 DEF, up
to level 5. A defeated character earns nothing, so a level-up never revives it.

**Names and identity.** A character's name is only what people see. What it can do comes from its
class: the rules, the computer, the sounds and the drawing decide by class or by slot, never by name.
Name plates show the name with the role under it ("AI87" over "Knight"), and the combat log, the
panel, the status card and the match log write "AI87 (Knight)".

### 3.4 Deliberate design differences

The game meets the course's core requirements in its own way. These differences are deliberate and
are not claimed to be exact compliance with the course examples or with the supplementary
Turn-Based Battle Game specification:

| Topic | Castle Siege |
|---|---|
| Who acts in a turn | **One selected character** acts per team turn; the other characters wait. A round is one turn of each team. |
| Targeting | **Projectile-based:** a player aims a shared cannon (angle and power) instead of picking a target. Shots can miss, explosions hit an area, and cover can shield. |
| Computer opponent | **Simulation-based:** it imagines shots on copies of the battle with the real rules and scores the results, instead of following fixed rules. |
| Damage | Deterministic ATK − DEF (minimum 1, halved by Defend); the course's random reference formula is only an example, and student-defined values are allowed. |
| EXP | The **classic** progression above. The supplementary specification's EXP rules were built and tested, but **not adopted** after a balance experiment (section 6.4). |
| Roles | Six roles of our own design (no Warrior or Tanker categories). |
| Our additions | Cover and Cover Guard, Guarded Strike, the anti-stall rule, the 30-round draw, a shared cannon, two-player mode, difficulty levels, Reflex Aim, the practice range, character names and match logs. **None of these has been approved by the instructor.** |

## 4. Program algorithm and flowchart

### 4.1 Architecture

![Figure 1 — Architecture](figures/architecture.png)

**Figure 1. Architecture.** The interface (blue, Pygame) turns input into actions; the rules (orange)
never import Pygame; the computer (purple) imagines shots on copies of the battle, whose events go
nowhere; only the real match's events reach the screen, the sounds and the match log (green). Source:
`docs/M5_architecture.mmd`.

### 4.2 Program flowchart

![Figure 2 — Program flowchart](figures/turn_flowchart.png)

**Figure 2. Program flowchart: one match, one turn, one attack.** Behind every step the main loop
runs 60 times a second: `pygame.event.get()` → `Game.handle_event()` → `Game.update()` →
`Game.draw()` → `pygame.display.flip()`, and Battle events reach the screen, the sounds and the
match log through `take_events()`. Source: `docs/M5_turn_flowchart.mmd`.

### 4.3 Main loop, screens and input

`main.main()` repeats `pygame.event.get()` → `Game.handle_event()` → `Game.update()` →
`Game.draw()` → `pygame.display.flip()` → `clock.tick(60)`. `handle_event` sends key presses and
clicks to the current screen (`"select"`, `"cover"`, `"battle"`, `"result"`); Esc, M (sound) and R
(rematch, or a Restart question during a match) work everywhere. While a name is being typed, every
key goes to the name, and text input is switched on only then, so a Chinese input method can't
capture the game's keys at other times. During a battle, aiming and actions are ignored while
`controls_locked()` is true: a character is running, a shell is flying, the match is over or paused,
or it is the computer's turn. Before every click and every frame, `refresh_buttons()` asks
`Battle.why_not_allowed()` about each action, so a button is enabled exactly when the rules allow it.

### 4.4 Turn handling

Every action goes through `Battle.perform_action(actor_index, action)`, which checks
`why_not_allowed()` first; a refused action records an `"invalid"` event and changes nothing.
Defend, Rally, Repair and Field Dressing take effect at once. An attack first shows the character
running to the cannon (`animation.CannonRun`, 20 frames); the angle, power, character and action
are fixed in a `PendingShot` when the button is pressed, and `perform_action` is called on the
arrival frame. When the action is over, `_finish_turn()` gives EXP, drops an unused Guarded Strike,
checks for an elimination, checks the round-30 limit and passes the turn. A new round counts down
every cooldown (`_start_round`); the new turn ends that team's old Defend and readies its Guarded
Strike (`_start_turn`).

### 4.5 Projectile physics

Speed = power × 7 px/s. With direction +1 (LEFT) or −1 (RIGHT): vx = direction × speed × cos(angle) and
vy = −speed × sin(angle). Every step of 1/60 s: vy += 400 × 1/60, then x += vx × 1/60 and
y += vy × 1/60 (semi-implicit Euler with a fixed step, so the same aim always gives the same flight).
A shell still flying after 600 steps is a miss. Classic Aim's dots use the same step function on a new
projectile, so they show exactly where the shell will go.

### 4.6 Swept collision

`segment_entry()` tests the whole straight segment a shell moves along in one step against each enemy
block and character rectangle. It finds the part of the segment inside the rectangle's x range and
the part inside its y range; if they overlap, the segment enters where the later one starts. All
touches (blocks, characters, the ground, the field's edge) are sorted, and the first is the hit. So a
fast shell can't jump over a thin target between two frames.

### 4.7 Explosions and destructible cover

On impact (`Battle._explode`) everything is read **before** any damage: whether Cover Guard is on,
which enemy characters are within the blast (a direct hit always counts) and which of them a standing
block shields (`Team.is_covered`: a block on the straight line from the explosion to the character's
centre). Then the blocks in range lose HP (`Castle.apply_blast`, halved under Cover Guard), the
unshielded characters take damage (`Character.take_hit` → `calculate_damage`), and an `"explosion"`
event is recorded. A block destroyed by this explosion still shields against it. Destroyed blocks are
skipped by later collision tests; Repair restores only standing blocks.

### 4.8 Multi-shell settlement

A Triple Volley fires three shells at once with fixed angle and power changes; an Airburst shell, when
it starts to come down, is replaced by five small shells with different horizontal speeds. All shells of
one attack live in `Battle.projectiles`. Each frame `Battle.update()` moves them one after another;
each one explodes on its own and is removed. Only when the list is empty does `_end_attack()` settle
the attack **once**: one EXP award for the whole attack, one winner check and one change of turn, so
three hits never give three awards and the turn never passes while a shell is still flying.

### 4.9 The computer opponent

**Choosing** (`AIController.choose`):
1. **Defend?** Never right after its own defensive turn. If a character is below half HP it defends with
   probability 40 / 50 / 60 % (Easy / Normal / Hard), otherwise 10 / 5 / 0 %. The weakest character
   defends, or a Knight uses Rally when specials are allowed this turn and at least two allies live.
2. **Otherwise attack.** It imagines shots at 30°, 45° and 60° with every second power from 100 down,
   each on a copy of the battle (`copy.deepcopy`) that runs the real rules, and ranks the targets: an
   enemy character, or the cover in front of one. Specials are allowed this turn with probability
   25 / 50 / 100 %; with a Triple Volley or Airburst available, every shooter is also tried at the aims
   of two more of the best targets. A Repair or a Field Dressing replaces the attack when it would be
   worth more.
3. **Scoring** (`ai.progress`). An option scores the enemy HP it removes as a share of the enemy HP left,
   +0.25 for each enemy it would defeat, the share of the cover's HP a Repair restores, and +10 for a
   win. Breaking cover that hides an enemy counts half (the opening pays off one turn later at the
   earliest). Each option is rated by its average over the computer's own power error.
4. **Picking.** It picks at random among the best 4 / 3 / 1 options and adds an aiming error of up to
   ±4° / ±5, ±3° / ±4 or ±1° / ±2.
5. **Safety net.** A plan the rules would refuse is replaced by an allowed Defend or Attack, so the turn
   never gets stuck. The computer acts only through `perform_action`, like a player.

**Memoization and thinking ahead.** The rules have no chance in them, so the same action with the same
aim on the same battle always ends the same way. `AIController.imagine()` remembers each imagined shot
for the current decision, keyed by (slot, action, angle, power), and never reuses one from another
Battle object. `thinking_ahead()` is a **generator** that imagines one shot per step. During the
computer's 40-frame pause, `Game.think_a_little()` runs it for at most 10 ms of each frame, so the
window stays responsive; the final `choose()` then finds most shots already in the memory. The
decision is the same as without thinking ahead (a test checks this).

### 4.10 GUI and event-driven updates

The Battle records what happens as small dictionaries (`fire`, `action`, `special`, `heal`, `repair`,
`explosion`, `miss`, `split`, `exp`, `turn`, `round`, `game_over`, ...); each one that concerns a
character also gives its slot and role. Each frame `Game.update()` collects them with `take_events()`,
and `show_event()` reacts to each: a combat-log line, floating numbers, explosions and impact marks, a
sound, the match log, and the result screen at the end. Everything else is drawn every frame from the
Battle's state: health bars and name plates, the turn banner, the panel (the chosen character's name,
role, HP, ATK, DEF, EXP and special) and, under the mouse, a status card for any character. Sounds
(fire, explosion, cover hit and destroyed, defend, level-up, victory, defeat, draw) are made in code; M
mutes them, and without an audio device the game is silent but works. A 2.5-second studio intro plays
once at launch.

### 4.11 Persistent match logs

`match_log.MatchLog` is the only code that writes files. Each real match (not the practice range)
creates `logs/match_YYYY-MM-DD_HH-MM-SS.txt` next to `main.py` (with `_2`, `_3` if a match started in
the same second; a log is never overwritten). Every line starts with its time. The first lines give the
mode and computer level, the team size, the aim style, the first mover, both teams (names, roles,
starting HP, ATK, DEF, EXP and special) and their cover; then every round and turn, the computer's
decisions, actions, each shot's angle and power, impacts, damage with the HP left, cover damage,
shielded characters, EXP and promotions, healing, repairs, defeats and the result. A rematch or a
restart starts a new file; a match left before its end is marked as abandoned. The log is owned by
`Game`, never by `Battle`, so the computer's imagined copies can't write to it. A file that can't be
written ends that log quietly: the combat log says so once and the game goes on.

## 5. Object-oriented design

![Figure 3 — Main class diagram](figures/class_diagram_main.png)

**Figure 3. The main classes and how they relate** (hollow triangle: inheritance; filled diamond:
composition; plain arrow: association; dashed arrow: dependency). The complete diagram of all 26
classes is Appendix A. Sources: `docs/M5_class_diagram_main.mmd` and `docs/M5_class_diagram.mmd`.

- **Inheritance.** `Knight`, `Archer`, `Engineer`, `Gunner`, `Bombardier` and `Medic` inherit from
  `Character`. Health, damage, healing, Defend, cooldowns, EXP and levels are written once in
  `Character`; each subclass sets its numbers and overrides `use_special()`. `Engineer` and `Medic`
  also extend `special_blocked_reason()` with `super()` (nothing to repair, nobody to heal).
- **Encapsulation.** Private attributes (a leading underscore) change only through methods that keep
  them valid: `Character`'s `_hp`, `_level`, `_exp` and `_special_cooldown` (HP never below 0 or above
  its maximum, levels only through `gain_exp`); `Block._hp`; `Cannon`'s `_angle` and `_power` (always
  clamped to the legal range); `Battle._events` (emptied only by `take_events`); `MatchLog._file`.
  Other code reads them through read-only properties.
- **Polymorphism.** `Battle.perform_action` calls `actor.use_special(team)` for every role: a Knight
  makes its allies defend, an Archer, a Gunner or a Bombardier returns a `ShotDamage` for the cannon
  to fire, an Engineer repairs the cover and a Medic heals.
- **Composition and association.** A `Battle` owns two `Team`s, two `Castle`s and two `Cannon`s and
  refers to the shells in flight; a `Team` owns its 1–3 characters and refers to its `Castle`; a `Castle`
  owns its 0–6 `Block`s. `Game` owns the current `Battle`, the selection and cover choices, the
  `CannonRun`, two `AimSwing`s, the `ShotRecord`s of each team's last shot, the `MatchLog` of a real
  match and, against the computer, an `AIController`, which receives the `Battle` as an argument and
  works on copies of it.
- **Identity separate from display.** A character's name is data for people; `role` comes from its
  class, events carry its slot, and a `Team` refuses two characters with one name.
- **Rules separated from the GUI.** `battle.py`, `castle.py`, `characters.py`, `ai.py`, `animation.py`,
  `setup_choices.py`, `battle_feedback.py`, `reflex_aim.py` and `match_log.py` never import Pygame;
  only `main.py`, `drawing.py` and `sound.py` do. The rules can therefore be tested without a window.

## 6. Testing methods and results

### 6.1 Methods

- **Automated tests:** 707 `unittest` tests in 14 files (9,560 lines). They call the real classes. The
  rule and AI tests don't need Pygame; the interface tests click, type and press keys through the real
  `Game` on a hidden display, without sound. The computer takes a seed, so its tests repeat exactly.
- **macOS emulation:** on macOS the window has an alpha channel, which once turned text into solid bars.
  `MacWindowTest` runs the game on a window of the Mac's format and requires every compared screen to
  look pixel for pixel as on Windows. This is an emulation, not a run on a Mac.
- **Scripted complete matches** drive the real game through whole matches by clicking and pressing
  keys, with an AI choosing the moves. **They are automated checks, not human play-testing.**
- **Seeded balance simulations** (`tools/exp_balance.py`, Appendix C) play computer-versus-computer
  matches with the real rules (section 6.4).
- **Human acceptance tests** were done by the project owner on the final feature set (section 6.5).

| Test file | Tests | Main areas |
|---|---:|---|
| `test_characters.py` | 45 | Stats, damage formula and minimum, Defend, cooldowns, levels, specials, inheritance |
| `test_castle.py` | 28 | Cover rules (all 76 legal layouts), blasts, Repair |
| `test_battle.py` | 32 | Physics, swept collision, events, no Pygame in the rules |
| `test_combat.py` | 78 | Whole turns, cover, Cover Guard, specials, EXP, victory, round limit, Guarded Strike, anti-stall |
| `test_ai.py` | 54 | The computer's choices, difficulty, whole computer-vs-computer matches |
| `test_animation.py` | 16 | The run to the cannon |
| `test_sound.py` | 9 | Sound effects and the silent fallback |
| `test_main.py` | 156 | Screens, buttons, keys, the computer's turn, results, sounds, the macOS emulation |
| `test_playability.py` | 56 | Path preview, action buttons, cover presets, shot results, intro, role cards, panel |
| `test_reflex_aim.py` | 13 | The Reflex Aim swing |
| `test_reflex_aim_game.py` | 28 | Reflex Aim in the game |
| `test_six_roles.py` | 79 | Gunner, Bombardier and Medic; multi-shell flights and settlement |
| `test_ux_aids.py` | 58 | Last shot, shells above the window, Restart question, thinking ahead, practice range |
| `test_spec_alignment.py` | 55 | Names, Rename, AI names, status card, match logs, both EXP progressions |

### 6.2 Results

![Figure 4 — Test run in a terminal](final_screenshots/15_test_run_terminal.png)

**Figure 4. The complete test suite in a real console window** (a screen capture, not edited). It ran
from 21:06:20 to 21:10:43 on 2026-11-28 (UTC−8) on commit `bc75e51` with Python 3.11.9 and Pygame 2.6.1:
"Ran 707 tests in 262.296s", "OK". **707 passed, 0 failed, 0 errors, 0 skipped.** The prompt was
shortened to ">" so that no local folder name appears.

### 6.3 Boundary and integration cases

Tested, among others: damage of at least 1 and HP never below 0; the level-5 cap and several levels
from one award; defeated characters earn nothing and are never revived; Repair never overheals or
rebuilds; an elimination on the last turn of round 30 still wins; a timeout is a draw even when one team
is far ahead; Defend refused right after a Defend; three shells of one attack give one EXP award and one
change of turn; a shell flies through a block that an earlier shell of the same attack destroyed;
duplicate or confusing names are refused; a held Enter confirms a name once and doesn't also start the
match; the computer's imagined shots never reach the match log; a log folder that can't be written
never stops the game; no audio device.

### 6.4 Experiment: the specification's EXP rules (not adopted)

The supplementary specification proposes another progression: 100 EXP per promotion, attacker EXP
equal to the effective damage plus 20 per defeat, and defender EXP from DEF (+20 % above 10 damage). It
was implemented and tested as progression `"spec"` (`Battle(progression="spec")`) and compared with
the classic rules in **seeded computer-versus-computer matches** on Normal: 800 matches per system over
16 fixed matchups and AI-picked teams, plus 1,200 per system for the six Medic and Bombardier 1v1
matchups.

| Measure | Classic | Spec |
|---|---:|---:|
| Average rounds (all 800) | 18.0 | 17.7 |
| Timeouts (all 800) | 8 % | 6 % |
| Medic vs Knight, Medic wins (200 matches) | 15 % | 6 % |
| Medic vs Medic, timeouts (200 matches) | 6 % | 12 % |
| Level-ups per 100 turns, Medic / Bombardier (1v1) | 10.1 / 12.3 | 5.6 / 3.7 |

Match length and timeouts did not get worse, but the Medic and the Bombardier lost win rate in all six
of their 1v1 matchups and levelled up much more slowly, because their damage, and so their EXP, is low.
**The rules were therefore not adopted:** the game keeps the classic progression
(`battle.PROGRESSION = "classic"`), and the experimental rules stay in the code with their tests. Re-run
with the final code, the classic setting reproduced the earlier baseline match for match (800 of 800
identical results). These conclusions come from AI-versus-AI simulations, not from human players.

### 6.5 Manual testing

The project owner tested the final version by hand and reported (M6.5 acceptance):

| Item | Result |
|---|---|
| Default 3 v 3 | Passed |
| Custom character names (Rename) | Passed |
| Computer names (AI + two digits) | Passed |
| Status card | Passed |
| Role identity independent of names | Passed |
| Naming in two-player mode | Passed |
| Match log files | Passed |
| Names after a rematch and a new match | **Not verified by hand** (automated tests only) |
| Native macOS | **Not verified by hand** (emulation tests only) |

Earlier versions were also play-tested by a person (the interface polish of M4.1 and the sound and
atmosphere version of M4.2-A). The screenshots in section 7 were taken by scripts and are not evidence
of human testing.

## 7. Screenshots

Every picture is a real frame of the running game (`main.Game`, commit `bc75e51`), saved by a script on a
hidden display; no picture was edited. **Scripted** pictures were taken with moves chosen to show a
screen. **Natural** pictures come from complete, unmodified Player vs AI matches: the script only
entered the LEFT side's moves through the game's own controls, choosing them with a built-in AI; no HP,
cooldown or other value was changed. Figure 18 is a capture of a real console window.

<div class="shots">

![Figure 5 — Team selection](final_screenshots/01_team_selection_rename.png)
**Figure 5. Team selection (scripted).** Player vs AI, 3 v 3 (the default). Each chosen card has a gold
Rename button; the computer picks its own team.

![Figure 6 — Character naming](final_screenshots/02_character_naming.png)
**Figure 6. Character naming (scripted).** The Knight is now "Sir Bob" (card band and row); the Medic's
name is being typed in the row under the cards, and its button says "Typing".

![Figure 7 — Cover placement](final_screenshots/03_cover_placement.png)
**Figure 7. Cover placement (scripted).** LEFT team: the Outer Wall preset with one block removed (5 of 6),
open slots ("+") and the named characters.

![Figure 8 — A 3v3 battle](final_screenshots/04_battle_3v3.png)
**Figure 8. The battle screen (scripted, two players).** Turn banner, team counts, name plates with roles,
the chosen character, the aim and its path dots, the action buttons and the combat log.

![Figure 9 — Status card](final_screenshots/05_status_card.png)
**Figure 9. Status card (scripted).** The mouse over the RIGHT Bombardier "Boom": name, role, level, HP,
ATK, DEF, EXP and its special's cooldown.

![Figure 10 — Attack](final_screenshots/06_attack_run_to_cannon.png)
**Figure 10. Attack (scripted).** The LEFT Medic runs to its team's cannon; the shell is launched when it
arrives.

![Figure 11 — Defend](final_screenshots/07_defend.png)
**Figure 11. Defend (scripted).** The RIGHT Knight defends (blue bubble); its cover shows GUARDED and a
star marks its Guarded Strike. The "-60" is the Power Shot of Figure 12.

![Figure 12 — Special: Power Shot](final_screenshots/08_special_power_shot.png)
**Figure 12. Special ability (scripted).** The LEFT Archer's Power Shot (orange) in flight.

![Figure 13 — Triple Volley](final_screenshots/09_multi_shell_triple_volley.png)
**Figure 13. Multi-shell attack (scripted).** The LEFT Gunner's Triple Volley: three shells in flight,
settled as one attack.

![Figure 14 — Airburst](final_screenshots/10_multi_shell_airburst.png)
**Figure 14. Multi-shell attack (scripted).** The RIGHT Bombardier's Airburst after the split: five small
shells.

![Figure 15 — Victory](final_screenshots/11_victory.png)
**Figure 15. Victory (natural).** A complete match: the LEFT moves were chosen by a Hard AI against the
Easy computer (seed 1). Round 6: every RIGHT character (AI17, AI72, AI97) was defeated.

![Figure 16 — Defeat](final_screenshots/12_defeat.png)
**Figure 16. Defeat (natural).** A complete match: the LEFT moves were chosen by an Easy AI against the
Hard computer (seed 1). Round 7: the computer has defeated every LEFT character.

![Figure 17 — Draw](final_screenshots/13_draw_round_limit.png)
**Figure 17. Draw at the round limit (scripted).** Both teams passed every turn (Defend, or a harmless shot
when Defend wasn't allowed) until round 30 ended.

![Figure 18 — Match log](final_screenshots/14_match_log_terminal.png)
**Figure 18. Persistent match log.** The log file the game wrote for the match of Figure 15, shown in a
real console: the header with both teams, the first turns and the result. A complete example is
`docs/m6_5_sample_match_log.txt`.

</div>

## 8. Final results and conclusion

**What was achieved.**
- A complete Python and Pygame turn-based battle game with character selection, HP, Attack, Defend and
  Special, an AI opponent at three levels, health bars, buttons, a combat log, a background, sounds for
  attack, defence, victory and defeat, and victory by eliminating the enemy.
- Six roles, destructible cover, projectile physics with swept collision, multi-shell specials settled
  once per attack, Classic and Reflex aiming, character names, a status card and a log file for every
  match.
- The rules are separate from the interface and covered by 707 automated tests, all passing on the
  frozen commit.

**Known limitations.**
- **Native macOS compatibility has not been verified by a person;** the fix for macOS was checked only by
  emulation on Windows.
- **Names after a rematch and a new match** are covered by automated tests but have not been verified by
  hand.
- **Balance experiments used AI-versus-AI simulations,** not human players.
- **The `Game` class remains large** (`main.py` has 3,728 lines); it was not refactored after the
  feature freeze.
- **The specification-aligned EXP rules are not enabled** (section 6.4).
- Names are limited to English letters, digits, spaces and simple signs (the font has no other
  characters); long names are shortened on the name plates.
- Our additions (section 3.4) have not been approved by the instructor.

**[STUDENT TO COMPLETE: personal reflection, if the course asks for one — what you learned, what was
difficult, what you would do differently. It is left blank on purpose.]**

## 9. AI assistance disclosure

**[STUDENT TO CONFIRM: check the course's policy on AI tools and adjust this section. The policy is not
known to the author of this draft.]**

This project was developed with AI assistance:
- **ChatGPT** acted as the project manager: it wrote the milestone plans and briefs, set constraints,
  reviewed each milestone and made the approval decisions.
- **Claude Code** (an AI coding assistant) wrote the Python code and the tests, ran them, and wrote the
  documentation, including this report. It also produced the diagrams, the screenshots and this PDF,
  all by script from the real game and code.
- **The project owner** tested the game by hand (section 6.5), reported problems and accepted each
  milestone.

**[STUDENT TO COMPLETE: what you designed, decided, tested or wrote yourself.]**

## 10. References

- Pygame documentation: https://www.pygame.org/docs/
- Python documentation (`unittest`, `copy`, `random`, `math`, `array`, `pathlib`, `datetime`):
  https://docs.python.org/3/
- [ryonsherman/pygame-rebound](https://github.com/ryonsherman/pygame-rebound) (MIT License): studied
  for ideas only. No code or assets were copied.
- Mermaid (used only to draw the diagrams): https://mermaid.js.org/

<div class="pb"></div>

## Appendix A — Complete class diagram

Figure 19 shows all 26 classes and 29 relationships in one picture (source: `docs/M5_class_diagram.mmd`).
It is too large to read at page size, so Figures 20–24 show the same diagram in five parts. Each part is
cut automatically from the same source, with its class boxes and relationships unchanged, and each
relationship is drawn in exactly one part. A box marked «in A.x» is a class whose members are shown in
part A.x. Functions that are not methods, such as `calculate_damage`, `layout_problem` and
`segment_entry`, are not drawn.

### A.1 Overview

![Figure 19 — Complete class diagram](figures/class_diagram_full.png)
**Figure 19.** The complete class diagram (overview; zoom in to read it, or see Figures 20–24).

### A.2 Game and its screens

![Figure 20 — Game and its screens](figures/class_diagram_part_2.png)
**Figure 20.** `Game` owns the selection and cover choices, the buttons, the sound board, the two Reflex
Aim swings, each team's last-shot record, the match log and the current `Battle`.

### A.3 The run to the cannon and the computer opponent

![Figure 21 — The run and the computer opponent](figures/class_diagram_part_3.png)
**Figure 21.** `Game` owns a `CannonRun`, which holds the `PendingShot` of a running character, and,
against the computer, an `AIController`, which creates `Plan`s and imagines shots on copies of the
`Battle`.

### A.4 The battle, its teams, cannons and shells

![Figure 22 — Battle, teams, cannons and shells](figures/class_diagram_part_4.png)
**Figure 22.** `Battle` owns two `Team`s and two `Cannon`s and refers to the shells in flight, which a
`Cannon` creates.

### A.5 The cover

![Figure 23 — The cover](figures/class_diagram_part_5.png)
**Figure 23.** `Battle` owns the two `Castle`s (a team's cover); a `Team` refers to its `Castle`; a
`Castle` owns its `Block`s.

### A.6 The characters

![Figure 24 — The characters](figures/class_diagram_part_6.png)
**Figure 24.** The six roles inherit from `Character`; a `Team` owns its characters; a character's attack
or special returns a `ShotDamage`.

<div class="pb"></div>

<!-- source-appendix:start -->
## Appendix B — Complete Python source code

The 12 runtime modules of the game, 7470 lines in total, copied by `tools/report_appendix.py` from the frozen code (commit `bc75e51`, `bc75e516913ca3f328df41d167ab1945baf184b8`), not by hand. Every comment and every space of indentation is kept. The same tool checked each block below against the commit: same bytes, same line count, same SHA-256. The tests (`tests/`, 14 files) and the tools are submitted with the code; the balance experiment is printed in Appendix C. In the PDF, line numbers are printed beside the code, and a line too long for the page continues on the next printed row, indented.

| | File | Lines | SHA-256 of the file | Contents |
|---|---|---|---|---|
| B.1 | `main.py` | 3728 | `38a553f230281c6f528c3eff98cb5b1e918c770162c9ddcc553d8b6048d2d3e9` | Game: the window, screens, input, drawing, the computer's turn, the match log and the main loop |
| B.2 | `battle.py` | 772 | `7a4a7595a7ffbb9846679107ba316fe76f8f7c2acc4563195ca240c91565ebc2` | Battle, Team, Cannon, Projectile: physics, collision, explosions, EXP, turns, victory |
| B.3 | `characters.py` | 474 | `5b3170734aede447542554b849cdce24b81be81d4bf55df45a0e84bcd8a19602` | Character and its six roles; the damage formula; the two EXP progressions |
| B.4 | `castle.py` | 213 | `b5fbb7ac9c2854825933773bf270f5ecdc6acf4c51d70f04c6506094fc844adb` | Block, Castle and the cover-layout rules |
| B.5 | `ai.py` | 647 | `0d0ca08e5bf14a07f4161a72aa5d64cc09bd67f9923da3a37ccf4b4bdc0217fc` | AIController and Plan: the computer opponent |
| B.6 | `animation.py` | 130 | `8fb8a770748f96a135e758ab770bc15b98d1ce41eb9c82ea23a27d26e27c21ae` | CannonRun and PendingShot: the run to the cannon |
| B.7 | `battle_feedback.py` | 309 | `7fa5d92ce94b9bcf6bc7238580a4a440e268466a2a1b30d0a37d009c992bc820` | Combat-log and match-log text, attack summaries, ShotRecord |
| B.8 | `setup_choices.py` | 169 | `e30d5f31918fa156f688fddf4da51b5201f89db4eb62117c03adeb773658a0b2` | TeamSelection (roles, names) and CoverSetup |
| B.9 | `match_log.py` | 89 | `e39e5eb28615bd8ccba5e63b711bac03efae2b4cdc0b63f49e72c9284338c84f` | MatchLog: one log file per match |
| B.10 | `reflex_aim.py` | 62 | `e1ad801a09c9bbea597262fe9747b39cc3319d0bb8f5316d4cea3ad49b8b4d7c` | AimSwing: the swinging barrel of Reflex Aim |
| B.11 | `drawing.py` | 713 | `678919896d26550218fba4f5ee7f1cd6d500ed8a844628dd51b9a45d07407e09` | Colours, figures, cover blocks, the background, plates, Button |
| B.12 | `sound.py` | 164 | `9559b6174fadc8e55f60b78bf64c19f36152c0144c096e6674870419dd0bc045` | Sound effects made in code and SoundBoard |

### B.1 `main.py` (3728 lines)

```python
"""Castle Siege - the Pygame interface (the only module that uses Pygame).

Screens (Game.state):
  "select"  team selection: mode (Player vs AI or two players), AI level, team size
            (1v1, 2v2 or 3v3) and the characters
  "cover"   cover placement (M3.4-B): one team at a time clicks its 8 cover slots to
            place up to 6 blocks (Game.placing says which team)
  "battle"  the battlefield: pick a character, aim the cannon, pick an action
  "result"  the battlefield with the winner (or DRAW), plus Rematch / Change teams buttons
Each team has its cover blocks in front of its characters and one cannon in front of
the cover.

Setup flow:  Player vs AI:  select -> LEFT cover -> battle (the computer places RIGHT's cover)
             Two players:   select -> LEFT cover -> RIGHT cover -> battle
Back on a cover screen returns to the previous step; nothing chosen is lost.

Player vs AI: the human plays LEFT and the computer (ai.py) picks, places and plays RIGHT.
Two players: both teams play on this computer and take turns ("hot seat").
All game rules live in battle.py, castle.py and characters.py: this file reads
the mouse and keyboard, calls Battle methods and draws what the Battle reports.

An attack (ATTACK or Power Shot, by a person or the computer) is not fired at once (M3.4-C):
the character first runs to its team's cannon (animation.py), the shot is fired with
Battle.perform_action() when it gets there, and it runs back while the shot flies. Combat
input and the computer wait until it is back. Defend, Rally and Repair still happen at once.

Reflex Aim (M6.1, an experimental prototype, reflex_aim.py): chosen with "Aim" on the selection
screen (Classic is the default and works exactly as before). In Reflex Aim the active person's
barrel swings between 20 and 75 degrees by itself, and ATTACK or SPACE locks the angle shown at
that moment; power is set with the arrow keys or power slider. The swing stops while the controls are
locked. The computer opponent keeps its own aim search and never swings.

M6.2 (playability and presentation; no rule changed): a 2.5 s studio intro at launch (a click,
SPACE or Enter skips it); "Aim style" explained on the selection screen and named on the cover
screen; Reflex Aim's swing gauge with a lock mark that stays on the shooter's cannon; Classic
Aim's short path dots (V hides them, Battle.preview_path); action buttons named after the real
special, with a note and one line of help; Inner Wall / Outer Wall cover presets and a hover
preview of what a click removes; a short result for every shot (DIRECT HIT, COVER HIT, GROUND
IMPACT, OUT OF FIELD) with a mark where it landed; role portraits; a darker, clearer battlefield
floor; the panel in three groups; and a solid result panel.

Local two players (M6.2 rework, after a playtest): each team has its own keys, so nobody has to
reach across: LEFT aims with W/S, sets the power with D (more) / A (less) and fires with F; RIGHT
uses Up/Down, Left (more) / Right (less) and Enter. The power keys add power toward the middle of the
field. Against the computer the person keeps the arrow keys and SPACE. A fire key that is held down
fires once: it must be let go before it fires again (also across a turn, or from the cover screen).

M6.3 (six roles): Gunner, Bombardier and Medic join Knight, Archer and Engineer; each team still picks
1-3 different roles, now from six compact cards (3 x 2), with the specials explained in the roster
box under them. A Triple Volley or an Airburst is one run to the cannon and one attack: its shells fly
together (an Airburst shell splits at the top of its arc, with a flash), each one explodes on its
own, and the top line sums the whole attack up. Field Dressing names its target and the HP before it
is used. Classic Aim's dots show the path of the center shell.

M6.4 (five aids, no rule changed): on its turn each team sees its own last shot that has landed
("Last shot · 45° / 83 · COVER HIT", ShotRecord) and a faint ring where its center shell landed; a
gold marker under the HUD follows shells above the top of the window; R during a match pauses it
and asks Restart / Continue (the whole match waits; holding R never restarts); the computer thinks
ahead during its 40-frame pause (AIController.thinking_ahead), so its decision frame is short; and
Practice on the selection screen opens a practice range (Archer, Gunner, Bombardier against fixed
targets that reset after every shot; Back returns to the selection as it was).

Sound (M4.2-A, sound.py): effects made in code play for Battle events (a shot, an explosion,
cover hit or destroyed, a Defend or Rally (M5.2-A), a level-up, the result). M turns the sound off and on; without an audio
device the game is silent and works the same.

Run from the project folder:   python main.py
"""

import math
import random
import time

import pygame

from ai import DIFFICULTY_SETTINGS, AIController, aim_cannon
from animation import (
    FIRE,
    FIRE_FRAMES,
    RUN_TO_CANNON,
    CannonRun,
    PendingShot,
    fires_the_cannon,
)
from battle import (
    CHARACTER_HEIGHT,
    FIELD_WIDTH,
    MAX_POWER,
    MAX_TEAM_SIZE,
    MIN_POWER,
    ROUND_LIMIT,
    SLOT_X,
    Battle,
    Cannon,
    direction,
    other_side,
)
from battle_feedback import ShotRecord, attack_summary, describe_event
from battle_feedback import display_name, log_lines, match_header_lines  # M6.5
from match_log import LOG_FOLDER, MatchLog  # M6.5
from castle import (
    BLOCK_SIZE,
    COLUMN_X,
    DEFAULT_LAYOUT,
    GROUND_Y,
    MAX_BLOCKS,
    SLOT_COUNT,
    layout_problem,
    place_block,
    remove_block,
    slot_position,
)
from characters import (
    ARCHETYPES,
    MAX_LEVEL,
    Archer,
    Bombardier,
    Engineer,
    Gunner,
    Knight,
    Medic,
)
from drawing import (
    ACTIVE_RING_COLOR,
    AIM_COLOR,
    BUTTON_OFF,
    CANNON_COLOR,
    CLOSED_SLOT_COLOR,
    COOLDOWN_COLOR,
    DAMAGE_COLOR,
    DEFEATED_COLOR,
    DEFEND_COLOR,
    DIM_TEXT,
    DRAW_COLOR,
    FLASH_COLOR,
    FLASH_EDGE,
    GROUND_COLOR,
    GUARD_COLOR,
    LABEL_COLORS,
    LIGHT_TEXT,
    OPEN_SLOT_COLOR,
    PANEL_COLOR,
    POWER_SHOT_COLOR,
    READY_COLOR,
    SHOT_COLOR,
    SKY_COLOR,
    TEAM_COLORS,
    TEXT_COLOR,
    TRAIL_COLOR,
    WOOD,
    Button,
    block_color,
    draw_block,
    draw_figure,
    draw_firing_figure,
    draw_outlined_text,
    draw_rubble_outline,
    draw_running_figure,
    draw_text,
    fit_text,  # M6.5
    hp_bar_color,
    hp_bar_width,
    wrap_text,
)
from drawing import (
    EMBLEM_COLOR,
    EMBLEM_Y,
    draw_badge,
    draw_emblem,
    draw_plate,
    make_background,
)  # M4.2-A
from drawing import EXPIRED_COLOR, GUARD_STRIKE_COLOR, draw_guard_mark  # M4.2-B
from drawing import BRASS, PANEL_EDGE, load_valley_art, make_menu_background
from drawing import opaque_surface  # macOS: pictures that fill the screen keep no alpha
from drawing import (
    INTRO_COLOR,
    OUTLINE,
    PORTRAIT_BACK,
    arc_point,
    chip_rect,  # M6.2
    draw_chip,
    draw_contact_shadow,
    draw_path_dots,
    draw_six_seal,
    draw_swing_gauge,
)
from drawing import (
    CARD_PORTRAIT_SIZE,
    HEAL_COLOR,
    card_portrait,
    draw_marked_shell,  # M6.3
    draw_split_flash,
    draw_spread_icon,
)
from setup_choices import COVER_PRESETS, PRESET_NOTES, CoverSetup, TeamSelection
from setup_choices import MAX_NAME_LENGTH, ai_names  # M6.5
from sound import BUFFER, SAMPLE_RATE, SoundBoard
from reflex_aim import SWING_HIGH, SWING_LOW, AimSwing  # M6.1 (experimental)

WINDOW_WIDTH = FIELD_WIDTH  # 1280
WINDOW_HEIGHT = 720
FPS = 60
AI_DELAY_FRAMES = 40  # the computer waits this long (2/3 s) before it acts
# M6.4: during that pause the computer thinks ahead (AIController.thinking_ahead), at most this long
# in one frame, so a frame still fits in 1/60 s with the drawing.
AI_THINK_SECONDS = 0.010
EXPLOSION_FRAMES = 20  # how long an explosion stays on screen
EXPLOSION_ALPHA = 160  # explosions are see-through (0-255), so the target stays visible
FLOAT_FRAMES = 60  # a floating damage number stays 1 s, rising slowly
TRAIL_LENGTH = 12  # dots behind a flying shot
LOG_LINES = 5  # combat-log lines shown at most (fewer if the last result wraps)
PANEL_TOP = 580  # the control panel fills the bottom of the window
COVER_HELP_TOP = 122  # the placement screen's instructions start at this y ...
COVER_HELP_STEP = 26  # ... one line every 26 px
AIM_DESCRIPTIONS = {
    "classic": "Up/Down set the angle. Press Space to fire.",  # M6.2: always shown
    "reflex": "The cannon swings. Press Space to lock and fire.",
}  # under "Aim style"
TWO_PLAYER_AIM_DESCRIPTIONS = {
    "classic": "Each team aims with its own keys. F (left) or Enter (right) fires.",
    "reflex": "The cannon swings. F (left) or Enter (right) locks and fires.",
}
SWING_MARK_RADIUS = (
    58  # Reflex Aim (M6.2): the swing gauge's arc, this far from the pivot
)
AIM_ARROW_MIN, AIM_ARROW_MAX = (
    40,
    96,
)  # tip distance from the pivot at minimum and maximum power
PATH_STEPS, PATH_EVERY = (
    24,
    4,
)  # Classic Aim's path dots: one every 4 physics steps, for 24 steps

# M6.2: the studio intro, once when the game starts: fade in, stay, fade out (2.5 s at 60 FPS:
# 0.5 s, 1.5 s, 0.5 s; first 1.2 s, lengthened after a playtest request).
STUDIO_NAME = "DOUBLE SIX STUDIO"
INTRO_FADE_IN, INTRO_HOLD, INTRO_FADE_OUT = 30, 90, 30
INTRO_FRAMES = INTRO_FADE_IN + INTRO_HOLD + INTRO_FADE_OUT
INTRO_SKIP_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)
SEAL_SIZE = 76
SEAL_CENTERS = ((588, 300), (692, 300))

REMOVE_COLOR = (235, 70, 55)  # the outline of the blocks a click would remove

IMPACT_COLORS = {
    "character": (235, 70, 55),
    "block": (120, 190, 255),
    "ground": (240, 200, 120),
}
SHOT_RIM = (
    245,
    245,
    240,
)  # a light ring round a plain shot, so it shows on dark scenery

# M6.2: the panel in three groups (who acts, what to do, what happened), with gaps between them.
PANEL_GROUPS = {
    "actor": pygame.Rect(12, PANEL_TOP + 8, 368, 128),
    "controls": pygame.Rect(392, PANEL_TOP + 8, 496, 128),
    "log": pygame.Rect(900, PANEL_TOP + 8, 368, 128),
}
GROUP_COLOR = (31, 43, 56)
CONTROL_X = 404  # the middle group: buttons, then ANGLE / POWER, then one help line
POWER_X = 672
AIM_LABEL_Y = PANEL_TOP + 58
AIM_VALUE_Y = PANEL_TOP + 70
HINT_Y = PANEL_TOP + 104
HINT_WIDTH = 472
RESULT_BADGE_RADIUS = 22

# M6.2 rework (local two players): each team has its own keys, and the power keys add power toward
# the middle of the field. Against the computer the person keeps the arrow keys and SPACE.
PVP_KEYS = {
    "left": {
        "up": pygame.K_w,
        "down": pygame.K_s,
        "more": pygame.K_d,
        "less": pygame.K_a,
        "fire": (pygame.K_f,),
    },
    "right": {
        "up": pygame.K_UP,
        "down": pygame.K_DOWN,
        "more": pygame.K_LEFT,
        "less": pygame.K_RIGHT,
        "fire": (pygame.K_RETURN, pygame.K_KP_ENTER),
    },
}
PVAI_KEYS = {
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
    "more": pygame.K_RIGHT,
    "less": pygame.K_LEFT,
    "fire": (pygame.K_SPACE,),
}
# What the panel calls those keys: (angle, power, fire). Pygame's built-in font has no arrow signs.
KEY_NAMES = {
    "computer": ("Up/Down", "Left/Right", "SPACE"),
    "left": ("W/S", "D+ / A−", "F"),
    "right": ("Up/Down", "Left+ / Right−", "Enter"),
}
FIRE_KEYS = (pygame.K_SPACE, pygame.K_f, pygame.K_RETURN, pygame.K_KP_ENTER)
# Keys that act once per press: they are remembered as held until they are let go (handle_key).
# M6.4: R too, so holding R can't answer the Restart question it has just opened.
ONCE_KEYS = FIRE_KEYS + (pygame.K_r, pygame.K_ESCAPE)
CONTINUE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE)

# M6.3: six roles, so each team's cards are 3 columns x 2 rows of compact cards. A card names the
# special; the team's roster box under the cards explains it.
CARD_SIZE = (180, 128)
CARD_STEP = (190, 136)  # from one card to the next, across and down
CARD_GRID = {
    "left": (50, 222),
    "right": (670, 222),
}  # the top-left corner of each team's first card
ROSTER_BOX_TOP, ROSTER_BOX_HEIGHT = 494, 52
# M6.5: the widest chosen name a name plate shows in full; a longer one is cut short with "..."
# there (the panel, the status card and the match log show it whole). A role's own name is never
# cut ("Bombardier" is 75 px). M6.5-R1: 70 px, so the two plates of slots 0 and 2, side by side
# between the screen edge and the cover, always fit (plate widths are text + 12).
NAME_PLATE_TEXT = 70
# M6.5-R1: a name plate holds the name, the role under it (when the name is not the role's own)
# and the HP bar. The middle slot's plate sits one plate higher (neighbours stand 45 px apart).
PLATE_HEIGHT = 35
PLATE_GAP = 14  # from the bottom of a plate to the top of the character under it
# M6.5-R1: the Rename button on a chosen card's band (selection screen), and its width.
RENAME_WIDTH = 72
SELECT_MESSAGE_Y = 560
SPLIT_FLASH_FRAMES = 18  # how long an Airburst's split flash stays on screen
SHOT_STYLES = {
    Archer: "power",
    Gunner: "volley",
    Bombardier: "airburst",
}  # how a special's shells look
SHELL_SIZES = {"attack": 5, "volley": 4, "airburst": 3}  # radius of a plain shell
# M6.4: the faint ring where a team's last center shell landed (shown on that team's turn).
LAST_MARK_RADIUS = 9
LAST_MARK_ALPHA = 190  # 0-255: see-through, so it is never mistaken for a real impact
# M6.4: the practice range (Practice on the selection screen). The three roles whose shots differ
# most shoot at a fixed target team behind the default cover; after every shot the targets, the
# cover and the specials are new again. One shot can never defeat a target (strongest hit 60, the
# weakest target has 90 HP), so a practice never ends by itself.
PRACTICE_SIDE = "left"
PRACTICE_ROSTER = {"left": [Archer, Gunner, Bombardier], "right": [Knight, Archer, Engineer]}
PRACTICE_LAYOUTS = {"left": DEFAULT_LAYOUT, "right": DEFAULT_LAYOUT}
PRACTICE_NO_DEFEND = "Practice range: shots only. DEFEND is for matches."
# M6.4: a shell above the top of the window is still flying (it falls back). A small gold
# triangle under the HUD follows it from side to side, with "Shell above view" under it.
ABOVE_Y = 80  # the tip of the triangle: under the turn banner and the message line
ABOVE_COLOR = BRASS
# ----- small helpers -------------------------------------------------------------


def slot_rect(side, slot):
    """The clickable square of cover slot `slot` (0-7) of `side`: exactly where its block stands."""
    return pygame.Rect(slot_position(side, slot), (BLOCK_SIZE, BLOCK_SIZE))


def guard_badge_rect(side):
    """Where the GUARDED badge of `side`'s cover is drawn: just above the higher cover row,
    centred over the four slot columns, clear of the characters and their HP bars, the
    cannon and the HUD. The two sides are mirror images."""
    center_x = COLUMN_X["left"][0] + 2 * BLOCK_SIZE  # 236: the middle of the columns
    if side == "right":
        center_x = WINDOW_WIDTH - center_x  # 1044
    badge = pygame.Rect(0, 0, 84, 20)
    badge.center = (
        center_x,
        GROUND_Y - 2 * BLOCK_SIZE - 20,
    )  # y 476: above the raised row
    return badge


def keep_off_cover(side, plate):
    """Move a name plate toward the edge of the screen if it would reach over its team's cover
    columns (M6.3: "Bombardier", the longest name, stands in the front slot right next to them)."""
    if side == "left":
        plate.right = min(plate.right, min(COLUMN_X["left"]))
    else:
        plate.left = max(plate.left, max(COLUMN_X["right"]) + BLOCK_SIZE)
    return plate


def result_banner_rect():
    """The coloured title band of the result overlay: the winner's colour, or DRAW_COLOR."""
    return pygame.Rect(310, 120, 660, 90)


def pause_panel_rect():
    """The pause menu over the current match."""
    return pygame.Rect(320, 200, 640, 196)


def muzzle_point(cannon):
    """Centre of the muzzle flash: just past the tip of the 24 px barrel, along its angle."""
    radians = math.radians(cannon.angle)
    return (
        round(cannon.x + direction(cannon.side) * 30 * math.cos(radians)),
        round(cannon.y - 30 * math.sin(radians)),
    )


class Game:
    """Connects the mouse, keyboard and screen to the team selection, the cover placement
    and one Battle.

    ai_seed: a number makes the computer's choices (team, cover, moves) repeatable; the
    tests use it. None (the real game) gives a different computer opponent every time.
    intro: True plays the studio intro first (M6.2; main() asks for it, the tests mostly don't).
    log_folder: where each match's log file goes (M6.5; main() gives match_log.LOG_FOLDER). None
    keeps no log files (the tests, unless they test the log).
    """

    def __init__(self, screen, ai_seed=None, intro=False, log_folder=None):
        self.screen = screen
        self.ai_seed = ai_seed
        self.log_folder = log_folder
        self.match_log = None  # M6.5: the MatchLog of the match being played, or None
        self.match_number = 0  # matches with the current teams (1 = new teams, 2+ = rematches)
        # M6.5: the computer's names (AI + two digits). Their own generator, so naming never
        # changes the computer's other random choices.
        self.name_rng = random.Random(ai_seed)
        self.name_edit = None  # (side, slot) of the name being typed on the selection screen, or None
        self.name_text = ""  # what has been typed so far
        self.name_composing = False  # an input method is composing (its Enter etc. are not ours)
        # Font(None, size) uses Pygame's built-in font. (SysFont scans the system's
        # installed fonts, and on some Windows machines that scan crashes.)
        self.big_font = pygame.font.Font(None, 80)
        self.title_font = pygame.font.Font(None, 54)
        self.font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 24)
        self.tiny_font = pygame.font.Font(None, 19)
        self.banner_font = pygame.font.Font(None, 24)
        self.banner_font.set_bold(
            True
        )  # the turn banner stands out from the other HUD text
        self.aim_font = pygame.font.Font(
            None, 40
        )  # M6.2: the angle and power, the biggest panel text
        self.role_font = pygame.font.Font(None, 16)  # M6.5-R1: the role under a name on its plate
        art = load_valley_art(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.background = make_background(WINDOW_WIDTH, PANEL_TOP, GROUND_Y, art)
        self.menu_background = make_menu_background(
            WINDOW_WIDTH, WINDOW_HEIGHT, art, self.background
        )
        self.power_bar = pygame.Rect(POWER_X + 52, PANEL_TOP + 79, 150, 10)
        self.dragging_power = False
        self.running = True
        self.held_keys = (
            set()
        )  # fire keys held down now: a held key fires only once (handle_key)
        self.state = "select"
        self.selection = TeamSelection()
        self.setup = CoverSetup()
        self.placing = "left"  # the team whose cover is being placed (state "cover")
        self.battle = None
        self.ai = None  # the AIController playing RIGHT, or None (two players)
        self.ai_wait = 0  # frames the computer has waited on this turn
        self.ai_thoughts = None  # M6.4: its thinking ahead on this turn (a generator), or None
        self.cannon_run = (
            CannonRun()
        )  # an attacking character's run to the cannon and back (M3.4-C)
        self.aim_mode = (
            "classic"  # M6.1: the Aim mode of the current match (from the selection)
        )
        self.swings = {
            "left": AimSwing(),
            "right": AimSwing(),
        }  # Reflex Aim: each cannon's swing
        self.sounds = (
            SoundBoard()
        )  # sound effects (M4.2-A); silent if there is no audio device
        self.standing_blocks = {}  # standing blocks per side, to hear when one is destroyed
        self.selected = {"left": 0, "right": 0}  # slot of the character chosen to act
        self.explosions = []  # each one is [x, y, age in frames]
        self.floaters = []  # floating damage numbers: [x, y, text, colour, age in frames]
        self.trails = {}  # each flying shell's last positions (drawn as dots), by shell
        self.shot_style = "attack"  # how the flying shells look: "power", "volley", "airburst" (SHOT_STYLES)
        # M6.3
        self.shot_name = (
            None  # "TRIPLE VOLLEY" or "AIRBURST" while such an attack flies, else None
        )
        self.split_flashes = []  # where an Airburst shell split: [x, y, age in frames]
        self.attack_events = []  # the explosion and miss events of the attack in flight (its summary)
        self.attack_destroyed = 0  # blocks that attack has destroyed so far
        self.log = []  # combat-log lines, newest last
        # M6.2
        self.locked_shot = None  # Reflex Aim: the PendingShot whose angle was locked, until its attack is over
        self.show_path = True  # Classic Aim's path dots (V switches them)
        self.impacts = []  # where shots landed: [x, y, kind, age in frames]
        self.last_result = (
            None  # the last shot's result, e.g. "COVER HIT · Archer shielded"
        )
        # M6.4: each team's last shot that has landed (a ShotRecord), and the one in the air.
        self.last_shots = {"left": None, "right": None}
        self.flying_record = None
        self.match_paused = False  # the match waits for an answer from the pause menu
        self.practice = False  # M6.4: True in the practice range (state "battle")
        self.intro_frame = (
            0 if intro else INTRO_FRAMES
        )  # the studio intro plays once, at launch
        self.intro_card = self.make_intro_card() if intro else None
        self.message = "Click characters to add them to a team (click again to remove)."
        self.make_buttons()
        self.refresh_buttons()

    def make_buttons(self):
        # Team selection screen.
        self.mode_buttons = {
            "ai": Button(290, 72, 180, 38, "Player vs AI"),
            "pvp": Button(480, 72, 180, 38, "Two players"),
        }
        self.difficulty_buttons = {
            level: Button(800 + i * 110, 72, 100, 38, level.capitalize())
            for i, level in enumerate(DIFFICULTY_SETTINGS)
        }
        self.size_buttons = [
            Button(290 + i * 125, 120, 115, 38, f"{n} v {n}")
            for i, n in enumerate(range(1, MAX_TEAM_SIZE + 1))
        ]
        self.aim_buttons = {
            "classic": Button(800, 120, 155, 38, "Classic"),  # M6.1
            "reflex": Button(965, 120, 155, 38, "Reflex"),
        }
        self.card_rects = {}
        for side, (
            first_x,
            first_y,
        ) in CARD_GRID.items():  # M6.3: 3 columns x 2 rows per team
            for i, role in enumerate(ARCHETYPES):
                x, y = (
                    first_x + (i % 3) * CARD_STEP[0],
                    first_y + (i // 3) * CARD_STEP[1],
                )
                self.card_rects[(side, role)] = pygame.Rect((x, y), CARD_SIZE)
        self.start_button = Button(515, 576, 250, 46, "PLACE COVER", primary=True)
        self.practice_button = Button(785, 576, 150, 46, "Practice")  # M6.4
        # M6.4: in the practice range the right panel group holds its own three buttons.
        log = PANEL_GROUPS["log"]
        self.practice_buttons = {
            "classic": Button(log.left + 12, PANEL_TOP + 72, 108, 38, "Classic"),
            "reflex": Button(log.left + 128, PANEL_TOP + 72, 108, 38, "Reflex"),
            "back": Button(log.left + 244, PANEL_TOP + 72, 112, 38, "Back"),
        }
        # Cover placement screen (M6.2: two presets on the left, Back and the next step on the right).
        self.preset_buttons = {
            name: Button(40 + i * 174, PANEL_TOP + 36, 160, 42, name)
            for i, name in enumerate(COVER_PRESETS)
        }
        self.back_button = Button(744, PANEL_TOP + 36, 150, 44, "Back")
        self.confirm_button = Button(
            908, PANEL_TOP + 36, 250, 44, "Start Battle", primary=True
        )
        # Battle screen: the middle group of the panel (M6.2: SPECIAL is named after the real skill).
        self.action_buttons = {
            "attack": Button(
                CONTROL_X, PANEL_TOP + 16, 150, 38, "ATTACK", primary=True
            ),
            "defend": Button(CONTROL_X + 161, PANEL_TOP + 16, 150, 38, "DEFEND"),
            "special": Button(CONTROL_X + 322, PANEL_TOP + 16, 150, 38, "SPECIAL"),
        }
        # Result overlay.
        self.rematch_button = Button(430, 300, 200, 46, "Rematch", primary=True)
        self.change_teams_button = Button(650, 300, 200, 46, "Change teams")
        # Pause menu: Continue is the default, in gold.
        self.continue_button = Button(338, 296, 190, 46, "Continue", primary=True)
        self.restart_button = Button(545, 296, 190, 46, "Restart")
        self.main_menu_button = Button(752, 296, 190, 46, "Main Menu")

    # ----- starting matches ------------------------------------------------------

    def start_battle(self, roster, layouts, ai=None, names=None):
        """Start a match. `ai` is the AIController playing RIGHT, or None if two people play.
        `names` (M6.5): each side's character names, in slot order (None: the roles' names)."""
        self.battle = Battle(roster=roster, layouts=layouts, names=names)
        self.ai = ai
        self.aim_mode = (
            self.selection.aim_mode
        )  # kept for every rematch with these teams
        self.match_number = 1
        self.begin_match()
        if ai is not None:
            self.log.append(
                f"AI ({ai.difficulty.capitalize()}) placed {len(layouts['right'])} cover blocks."
            )
        self.open_match_log()

    def rematch(self):
        """Play again with the same teams, names and cover (the Rematch button or R). The side
        that moves first swaps every time: LEFT, then RIGHT, then LEFT... A new choice of teams
        starts with LEFT again. M6.5: a match restarted before its end is logged as abandoned, and
        the new one gets its own log."""
        problem = None
        if not self.battle.is_over():
            problem = self.end_match_log("Match restarted before it ended: abandoned.")
        self.battle.reset(first_side=other_side(self.battle.first_side))
        if self.ai is not None:
            self.ai.new_match()
        self.match_number += 1
        self.begin_match()  # (starts a new combat log ...)
        if problem is not None:
            self.log.append(problem)  # ... so a failed close is said after it
        self.open_match_log()

    # ----- the match log (M6.5) ------------------------------------------------------------

    def open_match_log(self):
        """Start the log file of the match that has just begun (none without a log folder)."""
        if self.log_folder is None or self.practice:
            return
        if self.ai is not None:
            mode = f"Player vs AI, computer {self.ai.difficulty.capitalize()}"
            players = {"left": "player", "right": "computer"}
        else:
            mode = "Two players on one computer"
            players = {"left": "player 1", "right": "player 2"}
        self.match_log = MatchLog(self.log_folder)
        header = match_header_lines(self.battle, mode, players, self.aim_mode,
                                    rematch=self.match_number > 1)
        if not self.match_log.start(header):
            self.log_problem()

    def write_match_log(self, lines):
        if self.match_log is not None and lines and not self.match_log.write(lines):
            self.log_problem()

    def end_match_log(self, *lines):
        """Write the last lines and close the log, if one is open. Returns the line that says the
        log could not be saved, or None."""
        problem = None
        if self.match_log is not None:
            self.match_log.close(lines)
            if self.match_log.problem is not None:
                problem = self.log_problem()
            self.match_log = None
        return problem

    def log_problem(self):
        """The log file could not be written: say so once in the combat log, and play on.
        Returns the line."""
        line = f"The match log could not be saved ({self.match_log.problem})."
        self.match_log = None
        self.log = (self.log + [line])[-50:]
        return line

    def result_log_lines(self, event):
        """The lines after the result in the log: the rounds and, against the computer, how the
        match ended for the person."""
        lines = [f"Rounds played: {self.battle.round_number}."]
        if self.ai is not None:
            if event["winner"] == "draw":
                outcome = "draw"
            else:
                outcome = "defeat" if event["winner"] == self.ai.side else "victory"
            lines.append(f"Player result: {outcome}.")
        return lines

    def begin_match(self):
        self.state = "battle"
        self.match_paused = False  # M6.4
        self.cannon_run.cancel()  # a rematch (R) mid-run: nothing is fired later
        self.sounds.stop()  # nothing from the last match keeps playing
        self.standing_blocks = {
            side: len(castle.alive_blocks())
            for side, castle in self.battle.castles.items()
        }
        self.selected = {"left": 0, "right": 0}
        self.ai_wait = 0
        self.ai_thoughts = None  # M6.4: no thinking from the last match goes on
        if self.ai is not None:
            self.ai.forget()
        self.explosions = []
        self.floaters = []
        self.trails = {}
        self.split_flashes = []  # M6.3: nor an Airburst's flash, nor the last attack's summary
        self.attack_events = []
        self.attack_destroyed = 0
        self.impacts = []  # M6.2: nothing from the last match stays on screen
        self.last_result = None
        self.last_shots = {"left": None, "right": None}  # M6.4: nor its last shots
        self.flying_record = None
        self.locked_shot = None
        for (
            side,
            swing,
        ) in self.swings.items():  # Reflex Aim: every swing starts again at its
            swing.reset()  # low limit, and each person's barrel with it
            if self.aim_mode == "reflex" and self.is_human_side(side):
                cannon = self.battle.cannons[side]
                aim_cannon(cannon, swing.angle(), cannon.power)
        first = f"{self.battle.first_side.upper()} team moves first."
        self.log = ["--- Round 1 ---", first]
        if self.ai is not None and self.battle.first_side == self.ai.side:
            self.message = f"The computer ({self.ai.side.upper()}) moves first."  # nothing to do yet
        elif self.aim_mode == "reflex":
            fire = self.key_names()[2]
            self.message = (
                first
                + f" Choose a character, then time your shot: ATTACK or {fire} locks the angle."
            )
        else:
            self.message = first + " Choose a character, aim, then choose an action."
        self.refresh_buttons()

    # ----- the practice range (M6.4) ----------------------------------------------------

    def start_practice(self):
        """Practice (selection screen): the battlefield and shooting of a match with PRACTICE_ROSTER
        and the default cover, no computer, and the aim style chosen on the selection screen. The
        selection's choices are not touched, so Back returns to them exactly."""
        self.practice = True
        self.battle = Battle(roster=PRACTICE_ROSTER, layouts=PRACTICE_LAYOUTS)
        self.ai = None
        self.aim_mode = self.selection.aim_mode
        self.begin_match()
        self.message = (
            "Practice: choose Archer, Gunner or Bombardier (1-3), aim and fire. "
            "Targets reset after every shot."
        )
        self.log = ["--- Practice range ---"]

    def reset_range(self):
        """After every practice shot (and on R): the targets, the cover and the shooters' specials
        are new again (Battle.reset) and LEFT is to move. The aim and the last shot stay, to
        compare the next shot with."""
        cannon = self.battle.cannons[PRACTICE_SIDE]
        angle, power = cannon.angle, cannon.power
        self.battle.reset(first_side=PRACTICE_SIDE)
        aim_cannon(self.battle.cannons[PRACTICE_SIDE], angle, power)
        self.standing_blocks = {
            side: len(castle.alive_blocks())
            for side, castle in self.battle.castles.items()
        }

    def set_practice_aim(self, aim_mode):
        """Classic or Reflex, for the practice range only (the selection keeps its own choice)."""
        self.aim_mode = aim_mode
        swing = self.swings[PRACTICE_SIDE]
        swing.reset()
        if aim_mode == "reflex":  # the barrel starts swinging from its low limit
            cannon = self.battle.cannons[PRACTICE_SIDE]
            aim_cannon(cannon, swing.angle(), cannon.power)
        self.message = f"Practice with {aim_mode.capitalize()} Aim."

    def leave_practice(self):
        """Back (or Backspace): to the selection screen, with every choice as it was left."""
        self.return_to_menu("Back from practice: the team choices are as you left them.")

    def return_to_menu(self, message="Back at the main menu. Your setup is kept for this session."):
        """End the active session and preserve the roster and cover choices."""
        if self.battle is not None and not self.battle.is_over():
            problem = self.end_match_log("Match abandoned: back to the main menu.")
            if problem is not None:  # (the combat log is not on the menu)
                message = f"{message} {problem}"
        self.match_paused = False
        self.practice = False
        self.cannon_run.cancel()
        self.sounds.stop()
        if self.ai is not None:
            self.ai.forget()
        self.ai_thoughts = None
        self.ai = None
        self.battle = None
        self.locked_shot = None
        self.flying_record = None
        self.trails.clear()
        self.dragging_power = False
        self.state = "select"
        self.message = message

    def try_start(self):
        """PLACE COVER (or Enter) on the selection screen: go on to the LEFT cover screen."""
        if not self.selection.is_complete():
            size = self.selection.team_size
            self.message = (
                f"Each team needs exactly {size} character{'s' if size > 1 else ''}."
            )
        else:
            self.begin_cover("left")

    # ----- cover placement -----------------------------------------------------------

    def begin_cover(self, side):
        self.state = "cover"
        self.placing = side
        # M6.2: the button says what comes next.
        two_steps = side == "left" and not self.selection.vs_ai
        self.confirm_button.label = "Next: Right Cover" if two_steps else "Start Battle"
        self.message = (
            f"{side.upper()} team: pick a preset or click the slots, then press "
            f"{self.confirm_button.label}."
        )

    def click_cover(self, pos):
        for slot in range(SLOT_COUNT):
            if slot_rect(self.placing, slot).collidepoint(pos):
                self.message = self.setup.click_slot(self.placing, slot)
                return
        for name, button in self.preset_buttons.items():  # M6.2
            if button.is_clicked(pos):
                self.message = self.setup.apply_preset(self.placing, name)
                return
        if self.back_button.is_clicked(pos):
            self.back_from_cover()
        elif self.confirm_button.is_clicked(pos):
            self.confirm_cover()

    def back_from_cover(self):
        """Back: RIGHT's cover screen returns to LEFT's, LEFT's to team selection. Nothing is lost."""
        if self.placing == "right":
            self.begin_cover("left")
        else:
            self.state = "select"
            self.message = "Change the teams, then press PLACE COVER."

    def confirm_cover(self):
        """Confirm: RIGHT places its cover next (two players), or the battle starts."""
        layout = self.setup.layouts[self.placing]
        problem = layout_problem(layout)
        if (
            problem is not None
        ):  # clicks always keep the layout legal; this is a safety net
            self.message = f"This cover can't be used: {problem}."
            return
        if self.placing == "left" and not self.selection.vs_ai:
            self.begin_cover("right")
        elif self.selection.vs_ai:
            ai = AIController("right", self.selection.difficulty, seed=self.ai_seed)
            roster = {
                "left": list(self.selection.picks["left"]),
                "right": ai.pick_team(self.selection.team_size),
            }
            # M6.5: a new match has a new computer team, with new names (a rematch keeps them).
            names = {"left": self.selection.team_names("left"),
                     "right": ai_names(self.selection.team_size, self.name_rng)}
            self.start_battle(roster, {"left": layout, "right": ai.choose_layout()}, ai, names)
        else:
            names = {side: self.selection.team_names(side) for side in ("left", "right")}
            self.start_battle(self.selection.roster(), dict(self.setup.layouts), names=names)

    def is_ai_turn(self):
        """True while it is the computer's turn to act (it acts by itself in update())."""
        return (
            self.state == "battle"
            and self.ai is not None
            and self.battle.active_side == self.ai.side
            and self.battle.can_fire()
        )

    def is_human_side(self, side):
        """True if a person plays `side` (both sides in two-player mode)."""
        return self.ai is None or side != self.ai.side

    def aim_swings(self):
        """Reflex Aim (M6.1): True while the active person's barrel swings, i.e. while that person
        may act. It stops whenever the controls are locked, so the computer's never swings."""
        return self.aim_mode == "reflex" and not self.controls_locked()

    def swing_aim(self):
        """One frame of Reflex Aim: the active team's swing moves on and its cannon turns with it."""
        side = self.battle.active_side
        swing, cannon = self.swings[side], self.battle.cannons[side]
        swing.step()
        aim_cannon(cannon, swing.angle(), cannon.power)

    def swing_gauge(self):
        """What Reflex Aim's gauge shows (M6.2): (side, angle, locked), or None for no gauge.

        A locked angle belongs to the shot, not to the turn: it is drawn on the cannon of
        locked_shot.side (the PendingShot) until that attack is over, even if the shot has landed
        and the turn has passed while the shooter runs back. Otherwise the gauge follows the
        swinging barrel, which only swings while a person may act (aim_swings), so the
        computer's cannon never gets one, and Classic Aim never draws one."""
        if self.aim_mode != "reflex" or self.state != "battle":
            return None
        if self.locked_shot is not None:
            return self.locked_shot.side, self.locked_shot.angle, True
        if self.aim_swings():
            side = self.battle.active_side
            return side, self.battle.cannons[side].angle, False
        return None

    def aim_status(self):
        """The short status beside the angle in the panel (M6.2), or "" for none:
        "REFLEX · SWINGING", "REFLEX · LOCKED 47°" (the real locked angle) or "REFLEX · WAITING"
        (the last shooter is still running back); "THINKING" while the computer chooses; in
        Classic Aim, whether the path dots are on (V switches them)."""
        if self.battle.is_over():
            return ""
        if self.ai_thinking():
            return "THINKING"
        side = self.battle.active_side
        if not self.is_human_side(side):
            return ""  # the computer's run and shot
        if self.aim_mode == "classic":
            if self.controls_locked():
                return ""
            return "PATH ON · V" if self.show_path else "PATH OFF · V"
        if self.locked_shot is not None and self.locked_shot.side == side:
            return f"REFLEX · LOCKED {self.locked_shot.angle}°"
        return "REFLEX · SWINGING" if self.aim_swings() else "REFLEX · WAITING"

    def path_points(self):
        """Classic Aim's path dots (M6.2): where the next shot would be after every PATH_EVERY
        physics steps of its first PATH_STEPS (Battle.preview_path: the real step and collision
        check, nothing fired). Only on a person's Classic turn while they may aim; V hides them.
        The far end and any damage are never shown: judging those is the player's job."""
        if self.aim_mode != "classic" or not self.show_path or self.controls_locked():
            return []
        return self.battle.preview_path(self.battle.active_side, PATH_STEPS, PATH_EVERY)

    def controls_locked(self):
        """True while nobody may aim or act in the battle: a character is running to or from
        the cannon (M3.4-C), a shot is flying, the game is over, or it is the computer's turn."""
        return (
            self.state != "battle"
            or self.match_paused
            or self.cannon_run.is_busy()
            or not self.battle.can_fire()
            or self.is_ai_turn()
        )

    # ----- the character who acts --------------------------------------------------

    def selected_index(self):
        """Slot of the active team's chosen character (moved to a living one if needed)."""
        side = self.battle.active_side
        team = self.battle.teams[side]
        if not team.characters[self.selected[side]].is_alive():
            for index, character in enumerate(team.characters):
                if character.is_alive():
                    self.selected[side] = index
                    break
        return self.selected[side]

    def selected_character(self):
        if self.battle is None:
            return None
        return self.battle.teams[self.battle.active_side].characters[
            self.selected_index()
        ]

    def select_actor(self, index):
        """Choose who acts. Only living characters of the team whose turn it is can be chosen."""
        team = self.battle.teams[self.battle.active_side]
        if not 0 <= index < len(team.characters):
            return
        character = team.characters[index]
        if not character.is_alive():
            self.message = f"{character.name} has been defeated and can't act."
            return
        self.selected[self.battle.active_side] = index
        if (
            self.message != self.last_result
        ):  # M6.2: the last shot's result stays on top
            self.message = f"{character.name} is ready. Aim, then choose an action."

    def do_action(self, action):
        """Ask the Battle to carry out an action for the chosen character.

        ATTACK and Power Shot first send the character to the cannon (start_cannon_run): the
        shot is fired when it gets there. Defend, Rally and Repair happen at once."""
        if self.cannon_run.is_busy():
            return  # one action per turn: a character is already on its way
        if self.practice and action == "defend":  # M6.4: the practice range is for shots
            self.message = PRACTICE_NO_DEFEND
            return
        index = self.selected_index()
        reason = self.battle.why_not_allowed(index, action)
        if reason is not None:
            self.message = reason
            return
        side = self.battle.active_side
        if fires_the_cannon(self.battle.teams[side].characters[index], action):
            cannon = self.battle.cannons[side]
            shot = PendingShot(side, index, action, cannon.angle, cannon.power)
            self.start_cannon_run(shot)
            if (
                self.aim_mode == "reflex"
            ):  # the angle shown now is the one that will be fired
                self.locked_shot = (
                    shot  # M6.2: its lock mark stays until this attack is over
                )
                self.message += f" Angle locked at {cannon.angle}°."
                self.log = (
                    self.log
                    + [
                        f"{side.upper()} locked the angle at {cannon.angle}° "
                        f"(power {cannon.power})."
                    ]
                )[-50:]
        else:
            self.battle.perform_action(index, action)

    # ----- the run to the cannon (M3.4-C) -------------------------------------------

    def start_cannon_run(self, shot):
        """Send the character of `shot` (a PendingShot) from its slot to the cannon. The
        controls stay locked until it is back; nothing is fired yet."""
        team = self.battle.teams[shot.side]
        self.cannon_run.start(shot, team.slot_center(shot.actor_index)[0])
        self.message = f"{shot.side.upper()} {team.characters[shot.actor_index].name} runs to the cannon..."

    def update_cannon_run(self):
        """One frame of the run. On the frame the character reaches the cannon, the one real
        shot of this attack is fired (fire_pending_shot)."""
        shot = self.cannon_run.shot
        if not self.battle.teams[shot.side].characters[shot.actor_index].is_alive():
            self.cannon_run.cancel()  # not possible in play, but never leave a ghost runner
            return
        if self.cannon_run.step():
            self.fire_pending_shot(shot)

    def fire_pending_shot(self, shot):
        """Fire the shot the character carried to the cannon, through the Battle like every
        action. The computer's plan is carried out by its AIController (it aims, then calls
        Battle.perform_action); a person's shot uses the aim it had when the action was chosen."""
        if shot.plan is not None:
            fired = self.ai.carry_out(self.battle, shot.plan) is not None
        else:
            aim_cannon(self.battle.cannons[shot.side], shot.angle, shot.power)
            fired = self.battle.perform_action(shot.actor_index, shot.action)
        if not fired:
            self.cannon_run.cancel()  # not possible in play; the log says why it was refused
        character = self.battle.teams[shot.side].characters[shot.actor_index]
        special = shot.action == "special"
        self.shot_style = (
            SHOT_STYLES.get(type(character), "attack") if special else "attack"
        )  # only how it is drawn
        self.shot_name = (
            character.SPECIAL_NAME.upper()
            if special and character.SPECIAL_SHELLS > 1
            else None
        )

    # ----- the studio intro (M6.2) ------------------------------------------------------

    def intro_playing(self):
        """True during the studio intro (the first INTRO_FRAMES frames after a launch)."""
        return self.intro_frame < INTRO_FRAMES

    def skip_intro(self):
        self.intro_frame = INTRO_FRAMES

    def make_intro_card(self):
        """The intro's picture, made once: two gold six-pip seals and STUDIO_NAME. Returns the
        seals and name alone (to fade in on the blue) and the whole picture (to fade out)."""
        layer = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        for center in SEAL_CENTERS:
            draw_six_seal(layer, center, SEAL_SIZE)
        draw_text(
            layer, STUDIO_NAME, self.title_font, BRASS, center=(WINDOW_WIDTH // 2, 392)
        )
        card = opaque_surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        card.fill(INTRO_COLOR)
        card.blit(layer, (0, 0))
        return layer, card

    def draw_intro(self):
        """Drawn over the selection screen: the seals and name fade in on deep blue, stay, then
        the whole picture fades out, uncovering the selection screen and its CASTLE SIEGE title.
        Only the transparency changes from frame to frame; nothing waits or blocks."""
        layer, card = self.intro_card
        frame = self.intro_frame
        if frame < INTRO_FADE_IN + INTRO_HOLD:
            self.screen.fill(INTRO_COLOR)
            layer.set_alpha(min(255, round(255 * (frame + 1) / INTRO_FADE_IN)))
            self.screen.blit(layer, (0, 0))
        else:
            card.set_alpha(round(255 * (INTRO_FRAMES - frame) / INTRO_FADE_OUT))
            self.screen.blit(card, (0, 0))

    # ----- input -------------------------------------------------------------------

    def quit(self):
        """Esc or closing the window: stop the main loop, and any run with it."""
        if self.battle is not None and not self.battle.is_over():
            self.end_match_log("Match abandoned: the game was closed.")
        self.end_match_log()  # (closed already unless a match was on)
        self.cannon_run.cancel()
        self.sounds.stop()
        self.running = False

    def toggle_sound(self):
        """M (on every screen): sound off, or back on."""
        if not self.sounds.available:
            self.message = "No sound: the audio device could not be opened."
            return
        self.sounds.toggle_mute()
        self.message = (
            "Sound off. Press M to turn it back on."
            if self.sounds.muted
            else "Sound on."
        )

    def handle_event(self, event):
        if self.intro_playing():  # M6.2: during the intro input only skips it ...
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                self.quit()  # ... (Esc and closing the window still quit)
            elif event.type == pygame.MOUSEBUTTONDOWN or (
                event.type == pygame.KEYDOWN and event.key in INTRO_SKIP_KEYS
            ):
                self.skip_intro()
            return  # nothing reaches the selection screen under it
        if self.name_edit is not None and event.type in (pygame.KEYDOWN, pygame.TEXTINPUT,
                                                         pygame.TEXTEDITING):
            self.handle_name_input(event)  # M6.5: typing a name: every key goes to the name
            return
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYUP:
            self.held_keys.discard(event.key)
        elif event.type == pygame.KEYDOWN:
            self.handle_key(event.key, event.mod)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)
        elif event.type == pygame.MOUSEMOTION and self.dragging_power:
            if self.controls_locked() or not event.buttons[0]:
                self.dragging_power = False
            else:
                self.set_power_from_mouse(event.pos[0])
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.dragging_power = False
            self.held_keys.clear()  # a key let go while the window was in the background sends no KEYUP
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging_power = False

    # ----- naming characters on the selection screen (M6.5) ------------------------------

    def can_name(self, side):
        """True if people name `side`'s characters (the computer names its own team)."""
        return not (side == "right" and self.selection.vs_ai)

    def roster_lists_picks(self, side, mouse):
        """True when `side`'s roster box lists its picks: one row per pick, clicked to rename it.
        (Pointing at a card shows that card's special there instead, except while naming.)"""
        if not self.can_name(side) or not self.selection.picks[side]:
            return False
        editing = self.name_edit is not None and self.name_edit[0] == side
        return editing or self.hovered_card(side, mouse) is None

    def hovered_card(self, side, mouse):
        """The role of `side`'s card under the mouse, or None."""
        return next((role for (card_side, role), rect in self.card_rects.items()
                     if card_side == side and rect.collidepoint(mouse)), None)

    def roster_row_rects(self, side):
        """The row of each pick in `side`'s roster box (what a click renames)."""
        box = self.roster_info_rect(side)
        return [pygame.Rect(box.left + 4, box.top + 3 + 15 * i, box.width - 8, 15)
                for i in range(len(self.selection.picks[side]))]

    def name_field_rect(self, side, slot):
        """The outline drawn around the name in a pick's row, so it reads as something to edit."""
        row = self.roster_row_rects(side)[slot]
        role = self.selection.picks[side][slot]
        if self.name_edit == (side, slot):
            left = row.left + 4 + self.tiny_font.size(f"{slot + 1} Name: ")[0]
            width = max(self.tiny_font.size(self.name_text)[0], 60) + 8
        else:
            left = row.left + 4 + self.tiny_font.size(f"{slot + 1} ")[0]
            name = display_name(self.selection.name_of(side, role), role.__name__)
            width = self.tiny_font.size(name)[0] + 8
        return pygame.Rect(left - 2, row.top, width - 2, row.height)  # clear of the slot number

    def begin_name_edit(self, side, slot):
        """Start typing a name for `side`'s pick in `slot`. Text input is on only while typing, so the
        Chinese input method can't capture the game's keys at any other time (see open_window)."""
        role = self.selection.picks[side][slot]
        self.name_edit = (side, slot)
        self.name_text = self.selection.names[side].get(role, "")
        pygame.key.start_text_input()
        self.message = (f"Type a name for {side.upper()} slot {slot + 1} ({role.__name__}), up to "
                        f"{MAX_NAME_LENGTH} characters. Enter = OK, Esc = cancel, empty = {role.__name__}.")

    def handle_name_input(self, event):
        """A typed character (TEXTINPUT), an input method's unfinished text (TEXTEDITING) or a key
        while a name is being typed. While an input method (e.g. Chinese) is composing, Enter, Tab,
        Esc and Backspace belong to it: they don't finish or change the name."""
        if event.type == pygame.TEXTEDITING:
            self.name_composing = bool(event.text)
            return
        if event.type == pygame.TEXTINPUT:
            self.name_composing = False  # the input method has finished its text
            self.type_name(event.text)
            return
        if self.name_composing and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB,
                                                 pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return
        if event.key in ONCE_KEYS:  # a held Enter or Esc acts once, as everywhere
            fresh = event.key not in self.held_keys
            self.held_keys.add(event.key)
            if not fresh:
                return
        side, slot = self.name_edit
        if event.key == pygame.K_BACKSPACE:
            self.name_text = self.name_text[:-1]
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.finish_name_edit(keep=True)
        elif event.key == pygame.K_TAB:
            if self.finish_name_edit(keep=True) and slot + 1 < len(self.selection.picks[side]):
                self.begin_name_edit(side, slot + 1)
        elif event.key == pygame.K_ESCAPE:
            self.finish_name_edit(keep=False)

    def type_name(self, text):
        """Add typed text to the name: printable ASCII only (the font has nothing else), and at most
        MAX_NAME_LENGTH characters in all."""
        kept = "".join(c for c in text if " " <= c <= "~")
        if kept != text:
            self.message = "Names can use English letters, digits, spaces and simple signs only."
        room = MAX_NAME_LENGTH - len(self.name_text)
        if len(kept) > room:
            self.message = f"A name has at most {MAX_NAME_LENGTH} characters."
        self.name_text += kept[:max(0, room)]

    def finish_name_edit(self, keep, from_click=False):
        """Stop typing. keep: True to use the typed name (Enter, Tab, a click elsewhere), False to
        drop it (Esc). A refused name (another role's or a teammate's) keeps the typing going after
        Enter or Tab, so it can be fixed; after a click elsewhere the old name stays. Returns True
        if the typing has stopped."""
        side, slot = self.name_edit
        role = self.selection.picks[side][slot]
        if keep:
            problem = self.selection.set_name(side, role, self.name_text)
            if problem is not None and not from_click:
                self.message = problem
                return False
            name = display_name(self.selection.name_of(side, role), role.__name__)
            self.message = (f"{problem} The name stays {name}." if problem is not None
                            else f"{side.upper()} slot {slot + 1}: {name}.")
        else:
            self.message = "The name was not changed."
        self.name_edit = None
        self.name_text = ""
        self.name_composing = False
        pygame.key.stop_text_input()
        return True

    def set_power_from_mouse(self, x):
        """Map the power bar to the same range the arrow keys use."""
        fraction = max(0, min(1, (x - self.power_bar.left) / self.power_bar.width))
        power = MIN_POWER + round(fraction * (MAX_POWER - MIN_POWER))
        cannon = self.battle.cannons[self.battle.active_side]
        cannon.adjust_power(power - cannon.power)

    def handle_key(self, key, mods):
        self.dragging_power = False
        # Key repeat is on for aiming. Track fire keys until KEYUP so a held Enter cannot
        # confirm more than one setup screen or fire when the right team's turn starts.
        fresh = key not in self.held_keys
        if key in ONCE_KEYS:
            self.held_keys.add(key)
        if self.match_paused:
            self.handle_pause_key(key, fresh)
        elif key == pygame.K_ESCAPE:
            if fresh:
                if self.practice:
                    self.leave_practice()
                elif self.state == "battle":
                    self.open_pause_menu()
                elif self.state == "result":
                    self.return_to_menu()
                else:
                    self.quit()
        elif key == pygame.K_m:
            self.toggle_sound()
        elif self.state == "select":
            if fresh and key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.try_start()
        elif self.state == "cover":
            if fresh and key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.confirm_cover()
            elif key == pygame.K_BACKSPACE:
                self.back_from_cover()
        elif self.practice and key == pygame.K_BACKSPACE:  # M6.4: out of the practice range
            self.leave_practice()
        elif key == pygame.K_r:
            if fresh:  # M6.4: a held R acts once
                self.press_r()
        elif not self.controls_locked():
            self.handle_battle_key(key, mods, fresh)
        self.refresh_buttons()

    # ----- R: rematch, or ask first during a match (M6.4) ---------------------------

    def press_r(self):
        """R: after the match, a rematch at once (as before). During a match a press could throw
        the match away by mistake, so the match pauses and asks first (open_pause_menu). In the practice
        range there is nothing to lose: R resets it at once, even during a run or a flight."""
        if self.practice:
            self.cannon_run.cancel()  # nothing is fired later
            self.locked_shot = None
            self.reset_range()
        elif self.state == "result":
            self.rematch()
        else:
            self.open_pause_menu()

    def open_pause_menu(self):
        """Open the pause menu. Continue resumes from exactly the same frame."""
        self.match_paused = True
        self.dragging_power = False

    def keep_playing(self):
        """Continue (the default): the question closes and the match goes on where it stopped."""
        self.match_paused = False

    def confirm_restart(self):
        """Restart: the same rematch R always started (new HP, cover and turn; the other side
        moves first). Also cancels a run and a shell in the air (begin_match)."""
        self.match_paused = False
        self.rematch()

    def handle_pause_key(self, key, fresh):
        """A key while the question is open. A key still held down from before (not fresh)
        answers nothing: holding R opens the question once and never restarts. R pressed again
        restarts; Enter, Space or Esc continue. Backspace returns to the menu."""
        if key == pygame.K_m:
            self.toggle_sound()
        elif not fresh:
            return
        elif key == pygame.K_r:
            self.confirm_restart()
        elif key == pygame.K_BACKSPACE:
            self.return_to_menu()
        elif key in CONTINUE_KEYS:
            self.keep_playing()

    def handle_battle_key(self, key, mods, fresh=True):
        """Keys during a turn: aim, choose a character (1-3) and fire. Only the keys of the team to
        move work (battle_keys): in two-player mode each team has its own. `fresh`: False for a fire
        key that is still held down from before (see handle_key), which never fires."""
        keys = self.battle_keys()
        step = 5 if mods & pygame.KMOD_SHIFT else 1
        cannon = self.battle.cannons[self.battle.active_side]
        if key in (keys["up"], keys["down"]) and self.aim_mode == "reflex":
            self.message = (
                f"Reflex Aim: the angle swings by itself. "
                f"Press ATTACK or {self.key_names()[2]} to lock it."
            )
        elif key == keys["up"]:
            cannon.adjust_angle(step)
        elif key == keys["down"]:
            cannon.adjust_angle(-step)
        elif key == keys["more"]:
            cannon.adjust_power(step)
        elif key == keys["less"]:
            cannon.adjust_power(-step)
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.select_actor(key - pygame.K_1)
        elif key == pygame.K_v:  # M6.2: Classic Aim's path dots on / off
            self.show_path = not self.show_path
            self.message = (
                "Path dots on (V hides them)."
                if self.show_path
                else "Path dots off (V shows them)."
            )
        elif key in keys["fire"] and fresh:
            self.do_action("attack")

    def battle_keys(self):
        """The keys of the team to move (M6.2 rework): its own in two-player mode (PVP_KEYS); against
        the computer, the person's arrow keys and SPACE (PVAI_KEYS). M6.4: the practice range uses
        the keys of the mode chosen on the selection screen (LEFT's own keys for two players)."""
        if self.uses_person_keys():
            return PVAI_KEYS
        return PVP_KEYS[self.battle.active_side]

    def key_names(self):
        """(angle, power, fire): what the panel calls the keys of the team to move."""
        if self.uses_person_keys():
            return KEY_NAMES["computer"]
        return KEY_NAMES[self.battle.active_side]

    def uses_person_keys(self):
        """True for the arrow keys and SPACE: against the computer, and in the practice range when
        "Player vs AI" is chosen on the selection screen."""
        return self.ai is not None or (self.practice and self.selection.vs_ai)

    def handle_click(self, pos):
        self.dragging_power = False
        self.refresh_buttons()  # decide using the situation right now
        if self.match_paused:
            if self.continue_button.is_clicked(pos):
                self.keep_playing()
            elif self.restart_button.is_clicked(pos):
                self.confirm_restart()
            elif self.main_menu_button.is_clicked(pos):
                self.return_to_menu()
        elif self.state == "select":
            self.click_selection(pos)
        elif self.state == "cover":
            self.click_cover(pos)
        elif self.state == "battle":
            if not self.controls_locked() and self.power_bar.inflate(
                14, 16
            ).collidepoint(pos):
                self.dragging_power = True
                self.set_power_from_mouse(pos[0])
            else:
                self.click_battle(pos)
        elif self.rematch_button.is_clicked(pos):
            self.rematch()
        elif self.change_teams_button.is_clicked(pos):
            self.return_to_menu("Change the teams, then press PLACE COVER.")
        self.refresh_buttons()

    def click_selection(self, pos):
        was_editing = self.name_edit
        if self.name_edit is not None:  # M6.5: a click anywhere finishes the name being typed
            self.finish_name_edit(keep=True, from_click=True)
        # M6.5-R1: the Rename button on a chosen card (before the card itself, which would remove
        # the pick), or (M6.5) a pick's row in the roster box. A click on the one being typed in
        # only finishes it.
        targets = [((side, self.selection.picks[side].index(role)), rect)
                   for (side, role), rect in self.rename_rects().items()]
        for side in ("left", "right"):
            if self.roster_lists_picks(side, pos):
                targets += [((side, slot), row) for slot, row in enumerate(self.roster_row_rects(side))]
        for target, rect in targets:
            if rect.collidepoint(pos):
                if target != was_editing:
                    self.begin_name_edit(*target)
                return
        for mode, button in self.mode_buttons.items():
            if button.is_clicked(pos):
                self.selection.set_mode(vs_ai=(mode == "ai"))
                self.message = (
                    "You play LEFT; the computer picks and plays RIGHT."
                    if mode == "ai"
                    else "Two players: pick both teams, then take turns."
                )
        for level, button in self.difficulty_buttons.items():
            if button.is_clicked(pos):
                self.selection.difficulty = level
                self.message = f"Computer level: {level.capitalize()}."
        for size, button in enumerate(self.size_buttons, start=1):
            if button.is_clicked(pos):
                self.selection.set_team_size(size)
                self.message = (
                    f"{size} v {size}: each team picks {size} different character(s)."
                )
        for aim_mode, button in self.aim_buttons.items():
            if button.is_clicked(pos):
                self.selection.set_aim_mode(aim_mode)
                if not self.selection.vs_ai:  # two players: each team has its own keys
                    self.message = (
                        f"Reflex Aim: the barrel swings between {SWING_LOW}° and {SWING_HIGH}°; "
                        "ATTACK, F (left) or Enter (right) locks the angle."
                        if aim_mode == "reflex"
                        else "Classic Aim: LEFT aims with W/S and D/A, RIGHT with the arrow keys."
                    )
                else:
                    self.message = (
                        f"Reflex Aim: the barrel swings between {SWING_LOW}° and {SWING_HIGH}°; "
                        "ATTACK or SPACE locks the angle. The arrow keys set the power."
                        if aim_mode == "reflex"
                        else "Classic Aim: the arrow keys set the angle and the power."
                    )
        for (side, role), rect in self.card_rects.items():
            if rect.collidepoint(pos):
                refusal = self.selection.toggle(side, role)
                if refusal:
                    self.message = refusal
                elif role in self.selection.picks[side] and self.can_name(side):  # M6.5: how to name it
                    slot = self.selection.picks[side].index(role) + 1
                    self.message = (f"{role.__name__} is {side.upper()} slot {slot}. Press Rename on its "
                                    f"card to give it a name.")
        if self.start_button.rect.collidepoint(pos):
            self.try_start()  # explains what is missing if incomplete
        elif self.practice_button.is_clicked(pos):  # M6.4
            self.start_practice()

    def click_battle(self, pos):
        if self.practice:  # M6.4: the practice range's own buttons (Back works at any time)
            for name, button in self.practice_buttons.items():
                if button.is_clicked(pos):
                    if name == "back":
                        self.leave_practice()
                    else:
                        self.set_practice_aim(name)
                    return
        if self.cannon_run.is_busy():
            return  # wait until the character is back in its slot
        if self.is_ai_turn():
            self.message = "The computer is playing the RIGHT team's turn."
            return
        for action, button in self.action_buttons.items():
            if button.is_clicked(pos):
                self.do_action(action)
                return
            if button.rect.collidepoint(pos):  # greyed out: say why (M4.2-B)
                reason = self.battle.why_not_allowed(self.selected_index(), action)
                if reason is not None:
                    self.message = reason[0].upper() + reason[1:] + "."
                return
        if not self.battle.can_fire():
            return  # can't change who acts while a shot flies
        active = self.battle.active_side
        for side, team in self.battle.teams.items():
            for index in range(len(team.characters)):
                if pygame.Rect(team.character_rect(index)).collidepoint(pos):
                    if side == active:
                        self.select_actor(index)
                    else:
                        self.message = f"It is the {active.upper()} team's turn."
                    return

    def refresh_buttons(self):
        """Enable or disable buttons to match the current situation."""
        for mode, button in self.mode_buttons.items():
            button.chosen = (mode == "ai") == self.selection.vs_ai
        for level, button in self.difficulty_buttons.items():
            button.chosen = level == self.selection.difficulty
            button.enabled = self.selection.vs_ai
        for size, button in enumerate(self.size_buttons, start=1):
            button.chosen = size == self.selection.team_size
        for aim_mode, button in self.aim_buttons.items():
            button.chosen = aim_mode == self.selection.aim_mode
        self.start_button.enabled = self.selection.is_complete()
        for (
            name,
            button,
        ) in self.preset_buttons.items():  # M6.2: the preset now in place
            button.chosen = self.setup.layouts[self.placing] == COVER_PRESETS[name]
        if self.practice:  # M6.4: the aim style can change only while the shooter may aim
            for name, button in self.practice_buttons.items():
                button.chosen = name == self.aim_mode
                button.enabled = name == "back" or not self.controls_locked()
        if self.battle is not None:
            index = self.selected_index()
            special = (
                self.battle.teams[self.battle.active_side]
                .characters[index]
                .SPECIAL_NAME
            )
            self.action_buttons["special"].label = (
                "SPECIAL" if self.ai_thinking() else special.upper()
            )
            for action, button in self.action_buttons.items():
                button.enabled = (
                    not self.controls_locked()
                    and self.battle.why_not_allowed(index, action) is None
                    and not (self.practice and action == "defend")  # M6.4
                )
                button.note = self.action_note(action)

    # ----- update ------------------------------------------------------------------

    def update(self):
        if self.intro_playing():
            self.intro_frame += 1  # M6.2: the intro's clock (60 frames a second)
        if self.match_paused:  # M6.4: the whole match waits for the answer
            self.refresh_buttons()
            return
        if self.cannon_run.is_busy():
            self.update_cannon_run()  # the controls and the computer wait for it
        elif self.is_ai_turn():
            self.update_ai()
        elif self.aim_swings():
            self.swing_aim()  # Reflex Aim (M6.1): only while a person may act
        if self.battle is not None and self.state in ("battle", "result"):
            self.battle.update()
            for event in self.battle.take_events():
                self.show_event(event)
            if self.practice and self.battle.active_side != PRACTICE_SIDE:
                self.reset_range()  # M6.4: the shot has landed (the turn passed): all back
            for explosion in self.explosions:
                explosion[2] += 1
            self.explosions = [e for e in self.explosions if e[2] < EXPLOSION_FRAMES]
            for floater in self.floaters:  # rise slowly, then disappear
                floater[1] -= 0.5
                floater[4] += 1
            self.floaters = [f for f in self.floaters if f[4] < FLOAT_FRAMES]
            for mark in self.impacts:  # M6.2: impact marks last as long as the numbers
                mark[3] += 1
            self.impacts = [m for m in self.impacts if m[3] < FLOAT_FRAMES]
            for flash in self.split_flashes:  # M6.3
                flash[2] += 1
            self.split_flashes = [
                f for f in self.split_flashes if f[2] < SPLIT_FLASH_FRAMES
            ]
            # Each flying shell keeps its own short trail (a shell that landed or split loses its own).
            self.trails = {
                shell: (self.trails.get(shell, []) + [(shell.x, shell.y)])[
                    -TRAIL_LENGTH:
                ]
                for shell in self.battle.projectiles
            }
            if (
                self.locked_shot is not None
                and not self.cannon_run.is_busy()
                and not self.battle.projectiles
            ):
                self.locked_shot = (
                    None  # M6.2: that attack is over (landed, runner back)
                )
        self.refresh_buttons()

    def update_ai(self):
        """On the computer's turn: wait AI_DELAY_FRAMES (so the player can see the turn
        change), then let the AIController choose. Defend, Rally and Repair are carried out
        at once. An attack or Power Shot takes the same run to the cannon as a person's and is
        carried out (AIController.carry_out -> Battle.perform_action) when the character gets
        there. Its events are shown as usual.

        M6.4: in the frames of the pause it already thinks ahead, a little in each frame
        (think_a_little), so on frame AI_DELAY_FRAMES choose() finds most shots in its memory and
        the window does not stop. If the thinking is not finished by then (a slow computer),
        choose() imagines the rest itself: the decision is the same, only that frame is longer."""
        if self.ai_thoughts is None:  # the first frame of its turn
            self.ai_thoughts = self.ai.thinking_ahead(self.battle)
        self.think_a_little()
        self.ai_wait += 1
        if self.ai_wait < AI_DELAY_FRAMES:
            return
        self.ai_wait = 0
        self.ai_thoughts = None
        plan = self.ai.choose(self.battle)
        if plan is None:
            return
        self.selected[self.ai.side] = plan.actor_index  # the panel shows who acts
        self.log = (
            self.log + [f"AI ({self.ai.difficulty.capitalize()}): {plan.reason}."]
        )[-50:]
        self.write_match_log([f"Computer's decision: {plan.reason}."])  # M6.5
        if plan.fires_a_shot():
            # The barrel turns to the aim now, while the character runs; the shot waits for it.
            aim_cannon(self.battle.cannons[self.ai.side], plan.angle, plan.power)
            self.start_cannon_run(
                PendingShot(
                    self.ai.side,
                    plan.actor_index,
                    plan.action,
                    plan.angle,
                    plan.power,
                    plan,
                )
            )
        else:
            self.ai.carry_out(self.battle, plan)

    def think_a_little(self):
        """M6.4: let the computer think ahead for at most AI_THINK_SECONDS of this frame. Each step
        of its thinking imagines one shot; the loop stops at the time limit and goes on from there
        on the next frame. When there is nothing left to think about, the loop ends at once."""
        stop = time.perf_counter() + AI_THINK_SECONDS
        for _ in self.ai_thoughts:
            if time.perf_counter() >= stop:
                break

    def show_event(self, event):
        """React to one battle event: effects, sounds, the log, and the end of the game.
        M6.2: a shot's explosion or miss also gives the short result on top (impact_summary),
        kept until the next action, and an impact mark where the Battle says it landed."""
        destroyed = 0
        if self.match_log is not None:  # M6.5: only the real match's events come here
            self.write_match_log(log_lines(event))
            if event["type"] == "game_over":
                self.end_match_log(*self.result_log_lines(event))
        if event["type"] == "fire":  # M6.3: a new attack: its summary starts empty
            self.attack_events, self.attack_destroyed = [], 0
            cannon = self.battle.cannons[event["side"]]  # M6.4: the aim it was fired with
            self.flying_record = ShotRecord(event["side"], cannon.angle, cannon.power)
        if (
            event["type"] == "explosion"
        ):  # (before play_event_sound counts the blocks again)
            target = other_side(event["side"])
            standing = len(self.battle.castles[target].alive_blocks())
            destroyed = max(0, self.standing_blocks.get(target, standing) - standing)
        self.play_event_sound(event)
        if event["type"] == "explosion":
            self.explosions.append(
                [event["x"], event["y"], 0, event["radius"]]
            )  # M6.3: its own blast
            self.impacts.append([event["x"], event["y"], event["kind"], 0])
            target = other_side(event["side"])
            for slot in event["covered_slots"]:  # M6.5: by slot, whatever the names are
                self.add_floater(target, slot, "shielded", GUARD_COLOR)
            for hit in event["characters_hit"]:
                self.add_floater(target, hit["slot"], f"-{hit['damage']}", DAMAGE_COLOR)
                if hit["defeated"]:
                    self.add_floater(
                        target, hit["slot"], "DEFEATED", DAMAGE_COLOR, below=True
                    )
        elif event["type"] == "split":  # M6.3: where the Airburst shell split
            self.split_flashes.append([event["x"], event["y"], 0])
        elif event["type"] == "heal":  # M6.3: "+26" over the healed character
            self.add_floater(
                event["side"], event["slot"], f"+{event['amount']}", HEAL_COLOR
            )
        elif event["type"] == "guard_used":  # M4.2-B: the bonus, where the player looks
            self.add_floater(event["side"], event["slot"], "+25%", GUARD_STRIKE_COLOR)
        elif event["type"] == "guard_expired":
            self.add_floater(event["side"], event["slot"], "expired", EXPIRED_COLOR)
        elif event["type"] == "game_over":
            self.state = "result"
        lines = describe_event(event)
        if lines:
            self.log = (self.log + lines)[-50:]
        if event["type"] in (
            "explosion",
            "miss",
        ):  # M6.3: the summary of every shell so far
            self.attack_events.append(event)
            self.attack_destroyed += destroyed
            self.last_result = self.message = attack_summary(
                self.attack_events, self.attack_destroyed, self.shot_name
            )
            self.note_landing(event)
        elif lines and event["type"] not in (
            "round",
            "exp",
            "guard_expired",
            "game_over",
        ):
            # The HUD keeps the outcome of the action: what happens after it in the same turn
            # (EXP, a new round, an unused Guarded Strike expiring, the end) is only in the log.
            self.message = lines[-1]

    def note_landing(self, event):
        """M6.4: one shell of the attack in the air has landed ("explosion" or "miss"). When no
        shell is left flying, the attack is settled and becomes its team's last shot."""
        record = self.flying_record
        if record is None:  # (a test may show an explosion that no "fire" came before)
            return
        record.landings.append(event)
        if not self.battle.projectiles:
            self.last_shots[record.side] = record

    def shown_record(self):
        """M6.4: the last shot of the team to move while a person of that team may aim, or None
        (no shot yet, the controls are locked, or it is the computer's turn)."""
        if self.state != "battle" or self.controls_locked():
            return None
        side = self.battle.active_side
        return self.last_shots[side] if self.is_human_side(side) else None

    def last_shot_line(self):
        """The panel's "Last shot · 45° / 83 · COVER HIT", or None (see shown_record)."""
        record = self.shown_record()
        return None if record is None else record.text()

    def last_shot_mark(self):
        """Where to draw the faint "last" ring, or None (see shown_record and ShotRecord.mark)."""
        record = self.shown_record()
        return None if record is None else record.mark()

    def above_marker(self):
        """M6.4: (x, words) for the shells above the top of the window, or None if there are none.
        x is the middle of those shells, so the marker moves with them; the words count them
        ("Shell above view", "3 shells above"). A shell that leaves by the side is no longer in
        Battle.projectiles (it is a miss), so it is never shown as still flying."""
        if self.battle is None:
            return None
        above = [shell.x for shell in self.battle.projectiles if shell.y < 0]
        if not above:
            return None
        words = "Shell above view" if len(above) == 1 else f"{len(above)} shells above"
        return round(sum(above) / len(above)), words

    def above_marker_rect(self):
        """Where the marker and its words are drawn: under the HUD at ABOVE_Y, moved in from the
        edges so the words stay inside the window."""
        x, words = self.above_marker()
        width, height = self.small_font.size(words)
        half = width // 2 + 2
        x = min(max(x, half), WINDOW_WIDTH - half)
        return pygame.Rect(x - half, ABOVE_Y, 2 * half, 16 + height)

    def play_event_sound(self, event):
        """The sound for one battle event (M4.2-A). Each event is read once, so each sound plays
        once. A Defend, and a Knight's Rally (the whole team defends), play the defend sound
        (M5.2-A). A refused action is an "invalid" event and makes no sound; nor does Repair."""
        kind = event["type"]
        if kind == "fire":
            self.sounds.play("fire")
        elif (kind == "action" and event["action"] == "defend") or (
            kind == "special" and self.is_rally(event)
        ):
            self.sounds.play("defend")
        elif kind == "explosion":
            self.sounds.play("explosion")
            target = other_side(event["side"])
            standing = len(self.battle.castles[target].alive_blocks())
            if standing < self.standing_blocks.get(target, standing):
                self.sounds.play("cover_destroyed")
            elif event["blocks_hit"]:
                self.sounds.play("cover_hit")
            self.standing_blocks[target] = standing
        elif kind == "exp" and event["levels"] > 0:
            self.sounds.play("level_up")
        elif kind == "game_over":
            self.sounds.stop()
            if event["winner"] == "draw":
                self.sounds.play("draw")
            elif self.ai is not None and event["winner"] == self.ai.side:
                self.sounds.play(
                    "defeat"
                )  # against the computer, its win is your defeat
            else:
                self.sounds.play("victory")

    def is_rally(self, event):
        """True if a "special" event is a Knight's Rally. M6.5: the character is found by its slot
        and recognised by its class, so its name (a player may choose it) never matters."""
        return isinstance(self.battle.teams[event["side"]].characters[event["slot"]], Knight)

    def add_floater(self, side, index, text, color, below=False):
        """A word or number floating up from above the character in slot `index` (M4.1): "-28",
        "DEFEATED", "shielded"."""
        team = self.battle.teams[side]
        rect = pygame.Rect(team.character_rect(index))
        top = self.label_plate_rect(side, index).top - 10  # above its name plate
        floater = [rect.centerx, top + (18 if below else 0), text, color, 0]
        # M4.2-A: move it up until it overlaps no other floating word (quick hits on one character).
        for _ in range(8):
            if not any(
                self.floater_rect(floater).colliderect(self.floater_rect(other))
                for other in self.floaters
            ):
                break
            floater[1] -= 16
        self.floaters.append(floater)

    def floater_font(self, text):
        """Damage ("-28") and heal ("+26", M6.3) numbers are bigger than the words."""
        return (
            self.small_font
            if text.startswith("-") or text[1:].isdigit()
            else self.tiny_font
        )

    def floater_rect(self, floater):
        """The area a floating word covers (its text plus the 1 px outline)."""
        x, y, text = floater[0], floater[1], floater[2]
        width, height = self.floater_font(text).size(text)
        rect = pygame.Rect(0, 0, width + 2, height + 2)
        rect.center = (x, round(y))
        return rect

    # ----- text shown on the battle screen --------------------------------------------

    def ai_thinking(self):
        """True while it is the computer's turn and it has not chosen yet (its 2/3 s pause)."""
        return self.is_ai_turn() and not self.cannon_run.is_busy()

    def selected_info_lines(self):
        """The panel text about the character chosen to act."""
        if self.ai_thinking():  # nobody is chosen yet: don't show a character
            return [
                f"{self.battle.active_side.upper()} TEAM: the computer ({self.ai.difficulty.capitalize()})",
                "The computer is thinking about its move.",
                "",
                "",
            ]
        character = self.selected_character()
        team = self.battle.teams[self.battle.active_side]
        if character.level == MAX_LEVEL:
            exp_text = "EXP max"
        else:
            exp_text = f"EXP {character.exp}/{character.exp_to_next_level()}"
        blocked = character.special_blocked_reason(
            team
        )  # M6.2: also "nothing to repair", as the button
        special_text = (
            f"{character.SPECIAL_NAME}: ready" if blocked is None else blocked
        )
        if self.battle.is_over():
            status = "The game is over."
        elif character.is_defending:
            status = "Defending until your next turn."
        elif self.ai is not None and self.battle.active_side == self.ai.side:
            status = "Played by the computer."
        elif self.cannon_run.is_busy():
            status = self.cannon_run_text()  # the controls wait for the runner
        elif character.guarded_strike_ready:
            status = "Guarded Strike ready: ATTACK +25% this turn."
        else:
            status = "Click a character or press 1-3 to choose who acts."
        stats = (
            f"HP {character.hp}/{character.max_hp}   ATK {character.atk}   "
            f"DEF {character.defense}   {exp_text}"
        )
        who = display_name(character.name, character.role)  # M6.5: "Sir Bob (Knight)"
        return [
            f"{self.battle.active_side.upper()} TEAM: {who}   Level {character.level}",
            stats,
            special_text,
            status,
        ]

    def action_hint_lines(self):
        """The one line of help under the aim (M6.2): what is happening, or else what the action
        button under the mouse would do (the chosen character's special if the mouse is elsewhere)."""
        if self.battle.is_over():
            return ["The game is over: choose Rematch or Change teams."]
        if self.cannon_run.is_busy() and self.battle.projectile is None:
            return [self.cannon_run_text()]
        if self.is_ai_turn():
            return [
                f"The computer ({self.ai.difficulty.capitalize()}) is choosing the RIGHT team's move..."
            ]
        if self.battle.projectile is not None:
            return ["The shot is in the air..."]
        return [self.action_help(self.focused_action(pygame.mouse.get_pos()))]

    def focused_action(self, pos):
        """The action whose button is at `pos`, or "special" (the default help: the skill)."""
        for action, button in self.action_buttons.items():
            if button.rect.collidepoint(pos):
                return action
        return "special"

    def action_help(self, action):
        """What `action` does for the chosen character and what it costs (M6.2), or why it can't
        be used now: Battle.why_not_allowed decides, exactly as it does for the buttons."""
        character = self.selected_character()
        reason = self.battle.why_not_allowed(self.selected_index(), action)
        if reason is not None:
            return reason[0].upper() + reason[1:] + "."
        reflex = self.aim_mode == "reflex"
        if action == "attack":
            fire = (
                "locks the swinging angle and fires"
                if reflex
                else "fires with the current angle and power"
            )
            bonus = (
                " Guarded Strike: ATK +25%." if character.guarded_strike_ready else ""
            )
            return f"ATTACK (or {self.key_names()[2]}) {fire}.{bonus} Ends your turn."
        if action == "defend":
            if self.practice:
                return PRACTICE_NO_DEFEND  # M6.4
            return (
                "DEFEND halves damage until your next turn; then your ATTACK gets +25% (Guarded Strike). "
                "Ends your turn; not two turns in a row."
            )
        name = character.SPECIAL_NAME.upper()
        if fires_the_cannon(character, action):  # Power Shot, Triple Volley, Airburst
            if reflex:
                aim = "It locks the swinging angle once"  # however many shells it fires
            elif character.SPECIAL_SHELLS > 1:
                aim = "The dots show the center shell"  # M6.3
            else:
                aim = "It uses the current aim"
            return f"{name}: {character.SPECIAL_DESCRIPTION} {aim}; ends your turn."
        if isinstance(character, Medic):  # M6.3: who and how much, before the click
            target, amount = character.heal_target(
                self.battle.teams[self.battle.active_side]
            )
            return f"Heal {self.battle.active_side.upper()} {target.name} · +{amount} HP · ends turn"
        if isinstance(character, Engineer):
            return (
                f"{name}: up to {character.REPAIR_POOL} HP back for damaged cover, standing blocks only. "
                "At once; ends your turn."
            )
        return f"{name}: {character.SPECIAL_DESCRIPTION} At once; ends your turn."

    def action_note(self, action):
        """A word or two under an action button (M6.2): why it can't be used now, or what it adds.
        Nothing on the computer's turn or after the game."""
        if self.battle.is_over() or not self.is_human_side(self.battle.active_side):
            return ""
        if self.practice and action == "defend":
            return "shots only"  # M6.4
        locked = self.locked_shot
        if (
            locked is not None
            and locked.side == self.battle.active_side
            and locked.action == action
        ):
            return f"locked {locked.angle}°"
        if self.controls_locked():
            return "wait"
        character = self.selected_character()
        if self.battle.why_not_allowed(self.selected_index(), action) is None:
            if (
                action == "attack"
            ):  # the bonus, or else the key that fires (M6.2 rework)
                return (
                    "+25% ATK"
                    if character.guarded_strike_ready
                    else f"key {self.key_names()[2]}"
                )
            if action == "special" and isinstance(
                character, Medic
            ):  # M6.3: who would gain what
                target, amount = character.heal_target(
                    self.battle.teams[self.battle.active_side]
                )
                return f"{target.name} +{amount}"
            return ""
        if action == "defend":
            return "not twice"
        if character.special_cooldown > 0:
            return f"ready in {character.special_cooldown}"
        if isinstance(character, Medic):
            return "all full HP"  # the Medic's other reason (M6.3)
        return "nothing to repair"  # the Engineer's other reason

    def aim_values(self):
        """The active cannon's angle and power, the two biggest numbers in the panel (M6.2)."""
        cannon = self.battle.cannons[self.battle.active_side]
        return f"{cannon.angle}°", f"{cannon.power}"

    def aim_labels(self):
        """The small words over the two numbers: the keys of the team to move that change them."""
        angle_keys, power_keys, _ = self.key_names()
        angle = "ANGLE" if self.aim_mode == "reflex" else f"ANGLE · {angle_keys}"
        return angle, f"POWER · drag or {power_keys}"

    def hint_icon(self):
        """3 or 5 when the help line explains a Triple Volley or an Airburst (M6.3): a small picture of
        its shells goes before the line. Otherwise 0."""
        if (
            self.controls_locked()
            or self.focused_action(pygame.mouse.get_pos()) != "special"
        ):
            return 0
        shells = self.selected_character().SPECIAL_SHELLS
        return shells if shells > 1 else 0

    def button_font(self, button):
        """The font for a panel button's label: the small one when a long name (FIELD DRESSING) would
        not fit in the button (M6.3)."""
        return (
            self.font
            if self.font.size(button.label)[0] <= button.rect.width - 10
            else self.small_font
        )

    def path_label(self):
        """ "center shell" beside Classic Aim's dots when the chosen character's special fires several
        shells (M6.3): the dots follow the middle one, the shot of the current aim. Otherwise None."""
        if not self.path_points() or self.selected_character().SPECIAL_SHELLS < 2:
            return None
        return "center shell"

    @staticmethod
    def cannon_label(cannon):
        """The short aim label drawn under the active cannon."""
        return f"{cannon.angle}° / {cannon.power}"

    def phase_text(self):
        """What is happening in this turn, for the turn banner."""
        if self.battle.is_over():
            return "game over"
        if self.match_paused:
            return "paused"  # M6.4
        if self.battle.projectile is not None:
            return "shot in the air"
        if self.cannon_run.is_busy():
            if self.cannon_run.shot.side != self.battle.active_side:
                return "waiting"  # the last shooter is still running back
            return (
                "running to the cannon"
                if self.cannon_run.state == RUN_TO_CANNON
                else "running back"
            )
        if self.is_ai_turn():
            return "thinking..."
        return "time your shot" if self.aim_mode == "reflex" else "aim and act"

    def hud_turn_text(self):
        """The turn banner: the round, whose turn it is (and who plays it) and the phase."""
        if self.practice:  # M6.4: no rounds and no turns in the practice range
            return f"PRACTICE RANGE: {self.phase_text()}"
        heading = f"Round {self.battle.round_number} / {ROUND_LIMIT}   "
        if self.battle.is_over():
            return heading + "GAME OVER"
        side = self.battle.active_side
        player = ""
        if self.ai is not None:
            player = " (computer)" if side == self.ai.side else " (you)"
        return f"{heading}{side.upper()} TEAM'S TURN{player}: {self.phase_text()}"

    def cannon_run_text(self):
        """The panel line while a character runs to the cannon or back to its slot."""
        shot = self.cannon_run.shot
        name = f"{shot.side.upper()} {self.battle.teams[shot.side].characters[shot.actor_index].name}"
        if self.cannon_run.state == RUN_TO_CANNON:
            return f"{name} runs to the cannon to fire..."
        return f"{name} runs back to its place..."

    def log_header(self):
        """The combat log's heading, with the keys that work at any time."""
        if not self.sounds.available:
            sound = "no sound"
        else:
            sound = "M: sound off" if self.sounds.muted else "M: sound"
        if self.practice:  # M6.4
            return f"Practice range   (Backspace: back, R: reset, {sound})"
        return f"Combat log   (Esc: menu, R: rematch, {sound})"

    def result_title(self):
        if self.battle.winner == "draw":
            return "DRAW!"
        return f"{self.battle.winner.upper()} TEAM WINS!"

    def result_reason(self):
        """One line: why the match ended (from Battle.end_reason)."""
        reason = self.battle.end_reason
        if reason == "timeout":
            return f"Round limit: {ROUND_LIMIT} rounds and no team was eliminated."
        if reason == "both_lost":
            return "Both teams were defeated at the same time."
        loser = other_side(self.battle.winner).upper()
        return f"Every {loser} character was defeated."

    def result_rounds(self):
        """The round in which the match ended (it can end in the middle of a round)."""
        return f"Final round: {self.battle.round_number} / {ROUND_LIMIT}"

    def result_subtitle(self):
        """A few words under the result title, so a win and a draw read differently."""
        if self.battle.end_reason == "timeout":
            return "Time limit reached"
        if self.battle.end_reason == "both_lost":
            return "Both teams fell together"
        return "Victory by elimination"

    # ----- drawing: team selection ---------------------------------------------------------

    def draw(self):
        if self.state == "select":
            self.draw_selection()
        elif self.state == "cover":
            self.draw_cover_screen()
        else:
            self.draw_battlefield()
            self.draw_hud()
            self.draw_panel()
            if self.state == "battle" and not self.match_paused:
                self.draw_status_card(pygame.mouse.get_pos())  # M6.5
            if self.state == "result":
                self.draw_result()
            if self.match_paused:  # M6.4
                self.draw_pause_menu()
        if self.intro_playing():  # M6.2: over everything, until it ends or is skipped
            self.draw_intro()

    def aim_description(self):
        """One sentence under "Aim style" (M6.2), always shown, for the mode chosen now (two players
        have their own keys: M6.2 rework)."""
        descriptions = (
            AIM_DESCRIPTIONS if self.selection.vs_ai else TWO_PLAYER_AIM_DESCRIPTIONS
        )
        return descriptions[self.selection.aim_mode]

    def aim_description_rect(self):
        rect = pygame.Rect((0, 0), self.small_font.size(self.aim_description()))
        rect.center = (
            self.aim_buttons["classic"].rect.left + 160,
            172,
        )  # under the two buttons
        return rect

    def team_title(self, side):
        size = self.selection.team_size
        if side == "left":
            return f"LEFT TEAM   {len(self.selection.picks['left'])}/{size} chosen" + (
                "   (you)" if self.selection.vs_ai else ""
            )
        if self.selection.vs_ai:
            return f"RIGHT TEAM   the computer picks {size} and its cover"
        return f"RIGHT TEAM   {len(self.selection.picks['right'])}/{size} chosen"

    def team_title_rect(self, side):
        return pygame.Rect(
            (88 if side == "left" else 688, 192), self.font.size(self.team_title(side))
        )

    def draw_selection(self):
        self.screen.blit(self.menu_background, (0, 0))
        draw_text(
            self.screen,
            "CASTLE SIEGE",
            self.big_font,
            BRASS,
            center=(WINDOW_WIDTH // 2, 36),
        )
        for text, position in (
            ("Mode:", (280, 91)),
            ("Computer:", (790, 91)),
            ("Team size:", (280, 139)),
            ("Aim style", (790, 139)),
        ):
            draw_text(self.screen, text, self.font, LIGHT_TEXT, midright=position)
        buttons = (
            list(self.mode_buttons.values())
            + list(self.difficulty_buttons.values())
            + self.size_buttons
            + list(self.aim_buttons.values())
        )
        for button in buttons:
            button.draw(self.screen, self.font)
        draw_text(
            self.screen,
            self.aim_description(),
            self.small_font,
            BRASS,
            center=self.aim_description_rect().center,
        )
        for side, badge in (("left", (71, 202)), ("right", (671, 202))):
            draw_badge(self.screen, side, badge, 9)
            draw_text(
                self.screen,
                self.team_title(side),
                self.font,
                LIGHT_TEXT,
                topleft=self.team_title_rect(side).topleft,
            )
        for (side, role), rect in self.card_rects.items():
            self.draw_card(side, role, rect)
        mouse = pygame.mouse.get_pos()
        for side in (
            "left",
            "right",
        ):  # M6.3: what the specials do, under each team's cards
            self.draw_roster_info(side, mouse)
        draw_text(
            self.screen,
            self.message,
            self.small_font,
            BRASS,
            center=self.selection_message_rect().center,
        )
        self.start_button.draw(self.screen, self.font)
        self.practice_button.draw(self.screen, self.font)  # M6.4
        draw_text(
            self.screen,
            "Slot 1 stands at the front, behind the cover. Both teams have the same size. "
            "Enter = next, M = sound, Esc = quit.",
            self.small_font,
            LIGHT_TEXT,
            center=(WINDOW_WIDTH // 2, 648),
        )
        draw_text(
            self.screen,
            "Win by defeating every enemy character. Cover blocks only protect: "
            "destroying them does not win.",
            self.small_font,
            LIGHT_TEXT,
            center=(WINDOW_WIDTH // 2, 674),
        )

    def selection_message_rect(self):
        rect = pygame.Rect((0, 0), self.small_font.size(self.message))
        rect.center = (WINDOW_WIDTH // 2, SELECT_MESSAGE_Y)
        return rect

    def roster_info_rect(self, side):
        """The roster box under a team's six cards (M6.3), as wide as the cards."""
        left, _ = CARD_GRID[side]
        return pygame.Rect(
            left, ROSTER_BOX_TOP, 2 * CARD_STEP[0] + CARD_SIZE[0], ROSTER_BOX_HEIGHT
        )

    def roster_info_lines(self, side, mouse):
        """The roster box (M6.3): what the card under the mouse does, or else the team's picks in slot
        order, each with its special explained (a card only names it)."""
        if side == "right" and self.selection.vs_ai:
            return [
                f"The computer picks {self.selection.team_size} of the six roles when the battle starts.",
                "Its characters are named AI and two digits, e.g. AI87.",  # M6.5
            ]
        hovered = self.hovered_card(side, mouse)
        if hovered is not None and not self.roster_lists_picks(side, mouse):
            return [
                f"{hovered.__name__} · {hovered.SPECIAL_NAME}, cooldown {hovered.SPECIAL_COOLDOWN} rounds",
                hovered.SPECIAL_DESCRIPTION,
            ]
        picks = self.selection.picks[side]
        if not picks:
            return [
                "Click cards to add roles; the order is the slot order.",
                "Point at a card to read what its special does.",
            ]
        # M6.5: each row starts with the character's name ("Sir Bob (Knight)", or just the role).
        width = self.roster_info_rect(side).width - 16
        lines = []
        for slot, role in enumerate(picks, start=1):
            if self.name_edit == (side, slot - 1):
                lines.append(f"{slot} Name: {self.name_text}")
                continue
            name = display_name(self.selection.name_of(side, role), role.__name__)
            if name == role.__name__:
                text = f"{slot} {name} · {role.SPECIAL_NAME}: {role.SPECIAL_DESCRIPTION}"
            else:
                text = f"{slot} {name} · {role.SPECIAL_NAME}, cooldown {role.SPECIAL_COOLDOWN}"
            lines.append(fit_text(text, self.tiny_font, width))
        return lines

    def roster_info_text_rects(self, side, mouse):
        box = self.roster_info_rect(side)
        return [
            pygame.Rect((box.left + 8, box.top + 4 + 15 * i), self.tiny_font.size(line))
            for i, line in enumerate(self.roster_info_lines(side, mouse))
        ]

    def draw_roster_info(self, side, mouse):
        box = self.roster_info_rect(side)
        pygame.draw.rect(self.screen, PANEL_COLOR, box, border_radius=6)
        pygame.draw.rect(self.screen, PANEL_EDGE, box, 1, border_radius=6)
        if self.roster_lists_picks(side, mouse):  # M6.5: the names look like fields to click
            for slot in range(len(self.selection.picks[side])):
                field = self.name_field_rect(side, slot)
                editing = self.name_edit == (side, slot)
                if editing:
                    pygame.draw.rect(self.screen, (32, 44, 60), field, border_radius=3)
                pygame.draw.rect(self.screen, BRASS if editing else DIM_TEXT, field, 1, border_radius=3)
        for line, rect in zip(
            self.roster_info_lines(side, mouse),
            self.roster_info_text_rects(side, mouse),
        ):
            draw_text(
                self.screen, line, self.tiny_font, LIGHT_TEXT, topleft=rect.topleft
            )
        if self.name_edit is not None and self.name_edit[0] == side:
            _, slot = self.name_edit
            field = self.name_field_rect(side, slot)
            if not self.name_text:  # an empty name is the role's own name: shown faintly
                role = self.selection.picks[side][slot]
                draw_text(self.screen, role.__name__, self.tiny_font, DIM_TEXT,
                          midleft=(field.left + 2, field.centery))
            if pygame.time.get_ticks() // 500 % 2 == 0:  # the caret blinks
                x = field.left + 2 + self.tiny_font.size(self.name_text)[0]
                pygame.draw.line(self.screen, BRASS, (x, field.top + 2), (x, field.bottom - 3), 1)

    def card_band_rect(self, rect):
        """The band at the bottom of a card that says chosen / open / the computer's."""
        return pygame.Rect(rect.left + 6, rect.bottom - 24, rect.width - 12, 20)

    def card_items(self, role, rect):
        """The words on a compact role card (M6.3), as (text, font, colour, topleft): the name on top,
        HP / ATK / DEF beside the portrait, the special's name and cooldown under it."""
        name = pygame.Rect((0, 0), self.font.size(role.__name__))
        name.center = (rect.centerx, rect.top + 15)
        items = [(role.__name__, self.font, TEXT_COLOR, name.topleft)]
        for i, stat in enumerate(
            (f"HP {role.BASE_HP}", f"ATK {role.BASE_ATK}", f"DEF {role.BASE_DEF}")
        ):
            items.append(
                (
                    stat,
                    self.tiny_font,
                    TEXT_COLOR,
                    (rect.left + 88, rect.top + 36 + 16 * i),
                )
            )
        skill = f"{role.SPECIAL_NAME} · cooldown {role.SPECIAL_COOLDOWN}"
        line = pygame.Rect((0, 0), self.tiny_font.size(skill))
        line.center = (rect.centerx, rect.top + 96)
        items.append(
            (skill, self.tiny_font, None, line.topleft)
        )  # None: the team's label colour
        return items

    def card_text_rects(self, role, rect):
        return [
            pygame.Rect(topleft, font.size(text))
            for text, font, _, topleft in self.card_items(role, rect)
        ]

    def card_text_bottom(self, role, rect):
        """The lowest y the card's words reach (they must stay above the state band)."""
        return max(text_rect.bottom for text_rect in self.card_text_rects(role, rect))

    def card_state_text(self, side, role):
        """The band at the bottom of a card: chosen (its slot), open, or the computer's. M6.5-R1:
        a chosen card that has been given a name shows it with its slot ("1 · Sir Bob")."""
        if side == "right" and self.selection.vs_ai:
            return "THE COMPUTER PICKS"
        picks = self.selection.picks[side]
        if role in picks:
            slot = picks.index(role) + 1
            if role in self.selection.names[side]:
                return f"{slot} · {self.selection.name_of(side, role)}"
            return f"Slot {slot}" + (" · front" if slot == 1 else "")
        return "Click to add"

    def rename_rects(self):
        """M6.5-R1: {(side, role): the Rename button on that chosen card}, for the teams people
        name (both in two-player mode; LEFT against the computer)."""
        rects = {}
        for (side, role), rect in self.card_rects.items():
            if self.can_name(side) and role in self.selection.picks[side]:
                band = self.card_band_rect(rect)
                rects[(side, role)] = pygame.Rect(band.right - RENAME_WIDTH - 2, band.top + 2,
                                                  RENAME_WIDTH, band.height - 4)
        return rects

    def draw_rename_button(self, rect, editing):
        """A gold Rename button with a small pencil (M6.5-R1); "Typing" while its name is typed."""
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen, (255, 226, 150) if hovered or editing else BRASS, rect,
                         border_radius=4)
        pygame.draw.rect(self.screen, TEXT_COLOR, rect, 1, border_radius=4)
        x, y = rect.left + 6, rect.centery
        pygame.draw.line(self.screen, TEXT_COLOR, (x, y + 4), (x + 7, y - 3), 3)   # the pencil
        pygame.draw.polygon(self.screen, TEXT_COLOR, [(x - 1, y + 6), (x, y + 2), (x + 2, y + 4)])
        draw_text(self.screen, "Typing" if editing else "Rename", self.tiny_font, TEXT_COLOR,
                  midleft=(rect.left + 17, rect.centery))

    def draw_card(self, side, role, rect):
        """One role card on the selection screen (M6.2, made compact in M6.3): its name, a half-body
        portrait on navy, its stats, the special's name, and a band that says chosen / open / the
        computer's, by words and by shape (filled with the emblem, outlined, or grey)."""
        computer_team = side == "right" and self.selection.vs_ai
        chosen = role in self.selection.picks[side] and not computer_team
        hovered = not computer_team and rect.collidepoint(pygame.mouse.get_pos())
        background = (216, 222, 227) if computer_team else (246, 237, 218)
        if hovered:
            background = (255, 247, 226)
        pygame.draw.rect(self.screen, background, rect, border_radius=8)
        border = TEAM_COLORS[side] if chosen else BRASS if hovered else DIM_TEXT
        pygame.draw.rect(self.screen, border, rect, 4 if chosen else 2, border_radius=8)
        frame = pygame.Rect(
            rect.left + 8,
            rect.top + 30,
            CARD_PORTRAIT_SIZE[0] + 4,
            CARD_PORTRAIT_SIZE[1] + 4,
        )
        pygame.draw.rect(self.screen, PORTRAIT_BACK, frame, border_radius=5)
        self.screen.blit(
            card_portrait(role, direction(side)), (frame.left + 2, frame.top + 2)
        )
        items = self.card_items(role, rect)
        for text, font, color, topleft in items:
            draw_text(
                self.screen, text, font, color or LABEL_COLORS[side], topleft=topleft
            )
        if (
            role.SPECIAL_SHELLS > 1
        ):  # a Triple Volley or Airburst: a picture of its shells
            draw_spread_icon(
                self.screen,
                (rect.right - 22, rect.top + 52),
                role.SPECIAL_SHELLS,
                AIM_COLOR,
            )
        band = self.card_band_rect(rect)
        text = self.card_state_text(side, role)
        if computer_team:  # M4.1: say plainly that these cards can't be clicked
            pygame.draw.rect(self.screen, BUTTON_OFF, band, border_radius=4)
            draw_text(self.screen, text, self.tiny_font, LIGHT_TEXT, center=band.center)
        elif chosen:
            pygame.draw.rect(self.screen, TEAM_COLORS[side], band, border_radius=4)
            draw_emblem(self.screen, side, (band.left + 14, band.centery), 5)
            # M6.5-R1: the slot (or the name) on the left, the Rename button on the right. "Slot 1 ·
            # front" doesn't fit beside the button, so the band says "Slot 1" (the help line under
            # the buttons says slot 1 is the front).
            room = band.width - 24 - RENAME_WIDTH - 6
            slot = self.selection.picks[side].index(role)
            if self.tiny_font.size(text)[0] > room and role not in self.selection.names[side]:
                text = f"Slot {slot + 1}"
            draw_text(
                self.screen,
                fit_text(text, self.tiny_font, room),
                self.tiny_font,
                (255, 255, 255),
                center=(band.left + 24 + room // 2, band.centery),
            )
            self.draw_rename_button(self.rename_rects()[(side, role)], self.name_edit == (side, slot))
        else:
            pygame.draw.rect(self.screen, DIM_TEXT, band, 1, border_radius=4)
            draw_text(
                self.screen, text, self.tiny_font, (90, 96, 106), center=band.center
            )

    # ----- drawing: cover placement ------------------------------------------------

    def cover_title(self):
        return f"{self.placing.upper()} TEAM: PLACE YOUR COVER"

    def cover_title_color(self):
        return LABEL_COLORS[self.placing]

    def cover_text_plate_rect(self):
        """The light plate behind the placement screen's title, instructions and legend."""
        return pygame.Rect(
            140, 12, WINDOW_WIDTH - 280, self.cover_text_bottom() + 10 - 12
        )

    def cover_count_text(self):
        return f"Blocks: {len(self.setup.layouts[self.placing])} / {MAX_BLOCKS}"

    def budget_pip_rects(self):
        """MAX_BLOCKS small squares right of "Blocks: n / 6", one per block of the budget (M4.1)."""
        first_x = (
            WINDOW_WIDTH // 2 + self.font.size(self.cover_count_text())[0] // 2 + 14
        )
        return [pygame.Rect(first_x + i * 19, 79, 14, 14) for i in range(MAX_BLOCKS)]

    def cover_help_lines(self):
        return [
            "Click an empty slot to place a block (100 HP). Click a block to remove it.",
            f"Up to {MAX_BLOCKS} blocks. A raised block needs a block under it: "
            "removing that block also removes the one on top.",
            "Blocks stop enemy shots and shield the characters behind them.",
            "Destroying cover never wins: only defeating every enemy character does.",
        ]

    def cover_legend_y(self):
        """y of the middle of the legend row, just under the instructions."""
        return COVER_HELP_TOP + COVER_HELP_STEP * len(self.cover_help_lines()) + 14

    def cover_text_bottom(self):
        """The lowest y the placement screen's title, instructions and legend reach."""
        return self.cover_legend_y() + 12

    def cover_next_step(self):
        if self.placing == "right":
            return "Start Battle: the battle starts."
        if self.selection.vs_ai:
            return "Start Battle: the computer places its own cover, then the battle starts."
        return "Next: RIGHT places its cover, without seeing LEFT's."

    def cover_step_text(self):
        """Where the placing team is in the setup (M6.2): "1/2 · Left cover" in two-player mode,
        "1/1 · Left cover" against the computer (one step: the computer places its own)."""
        if self.selection.vs_ai:
            return f"1/1 · {self.placing.capitalize()} cover"
        return f"{1 if self.placing == 'left' else 2}/2 · {self.placing.capitalize()} cover"

    def cover_aim_text(self):
        return f"Aim: {self.selection.aim_mode.capitalize()}"

    def removal_preview(self, pos):
        """The slots a click at `pos` would empty (M6.2): the block there and any raised block on
        top of it. It only asks castle.remove_block() about a copy of the layout: nothing changes."""
        layout = self.setup.layouts[self.placing]
        for slot in layout:
            if slot_rect(self.placing, slot).collidepoint(pos):
                return remove_block(layout, slot)[1]
        return ()

    def cover_hover_text(self, pos):
        """A warning while the mouse is on a block that holds up another one, else None."""
        if len(self.removal_preview(pos)) > 1:
            return "Removing this block also removes the raised block on top."
        return None

    def draw_cover_screen(self):
        """One team's side of the battlefield: its characters, its cannon and its 8 cover
        slots, drawn exactly where they stand in the battle. The other team's cover stays hidden."""
        side = self.placing
        self.screen.blit(self.background, (0, 0))  # sky, scenery and ground (M4.2-A)
        plate = self.cover_text_plate_rect()
        draw_plate(self.screen, plate)  # the text stays readable on the sky
        draw_text(
            self.screen,
            self.cover_title(),
            self.title_font,
            self.cover_title_color(),
            center=(WINDOW_WIDTH // 2, 42),
        )
        # M6.2: the step in one corner, the chosen Aim style in the other.
        draw_text(
            self.screen,
            self.cover_step_text(),
            self.small_font,
            TEXT_COLOR,
            topleft=(plate.left + 16, plate.top + 12),
        )
        draw_text(
            self.screen,
            self.cover_aim_text(),
            self.small_font,
            TEXT_COLOR,
            topright=(plate.right - 16, plate.top + 12),
        )
        draw_text(
            self.screen,
            self.cover_count_text(),
            self.font,
            TEXT_COLOR,
            center=(WINDOW_WIDTH // 2, 86),
        )
        used = len(self.setup.layouts[side])
        for i, pip in enumerate(self.budget_pip_rects()):
            if i < used:
                pygame.draw.rect(self.screen, block_color(side, 1, 1), pip)
            pygame.draw.rect(self.screen, TEXT_COLOR if i < used else DIM_TEXT, pip, 1)
        for i, line in enumerate(self.cover_help_lines()):
            draw_text(
                self.screen,
                line,
                self.small_font,
                TEXT_COLOR,
                center=(WINDOW_WIDTH // 2, COVER_HELP_TOP + i * COVER_HELP_STEP),
            )
        self.draw_cover_legend(side)
        for index, role in enumerate(self.selection.picks[side]):
            center_x, top = SLOT_X[side][index], GROUND_Y - CHARACTER_HEIGHT
            draw_figure(
                self.screen,
                role,
                center_x,
                top,
                direction(side),
                TEAM_COLORS[side],
                side,
            )
            name = fit_text(self.selection.name_of(side, role), self.tiny_font, NAME_PLATE_TEXT)  # M6.5
            label = pygame.Rect(0, 0, self.tiny_font.size(name)[0] + 10, 18)
            label.center = (center_x, top - 14 - (18 if index == 1 else 0))
            keep_off_cover(side, label)  # M6.3: a long name stays clear of the slots
            draw_plate(self.screen, label)
            draw_text(
                self.screen,
                name,
                self.tiny_font,
                LABEL_COLORS[side],
                center=label.center,
            )
        self.draw_cannon(Cannon(side), is_active=False)
        # A frame around the 8 slots, so the small area to click stands out on the big screen.
        frame = pygame.Rect(
            min(COLUMN_X[side]) - 5,
            GROUND_Y - 2 * BLOCK_SIZE - 6,
            4 * BLOCK_SIZE + 10,
            2 * BLOCK_SIZE + 6,
        )
        pygame.draw.rect(self.screen, BRASS, frame, 2, border_radius=6)
        mouse = pygame.mouse.get_pos()
        preview = self.removal_preview(mouse)  # M6.2: what a click here would remove
        for slot in range(SLOT_COUNT):
            self.draw_slot(side, slot, self.setup.layouts[side], preview, mouse)
        draw_outlined_text(
            self.screen,
            "COVER SLOTS",
            self.tiny_font,
            LIGHT_TEXT,
            TEXT_COLOR,
            center=(frame.centerx, frame.top - 9),
        )
        warning = self.cover_hover_text(mouse)
        if warning is not None:
            draw_outlined_text(
                self.screen,
                warning,
                self.tiny_font,
                LIGHT_TEXT,
                TEXT_COLOR,
                center=(frame.centerx, frame.top - 30),
            )
        other = other_side(side)
        if side == "right":
            note = "LEFT's cover stays hidden until the battle starts."
        elif self.selection.vs_ai:
            note = "The computer places the RIGHT cover when the battle starts."
        else:
            note = "RIGHT places its own cover next, without seeing LEFT's."
        draw_outlined_text(
            self.screen,
            note,
            self.small_font,
            LIGHT_TEXT,
            TEXT_COLOR,
            center=(WINDOW_WIDTH // 4 * (3 if other == "right" else 1), 420),
        )
        pygame.draw.rect(
            self.screen,
            PANEL_COLOR,
            (0, PANEL_TOP, WINDOW_WIDTH, WINDOW_HEIGHT - PANEL_TOP),
        )
        draw_text(
            self.screen,
            self.message,
            self.small_font,
            LIGHT_TEXT,
            center=(WINDOW_WIDTH // 2, PANEL_TOP + 18),
        )
        for (
            name,
            button,
        ) in self.preset_buttons.items():  # M6.2: two layouts to start from
            button.draw(self.screen, self.font)
            draw_text(
                self.screen,
                PRESET_NOTES[name],
                self.tiny_font,
                DIM_TEXT,
                center=(button.rect.centerx, button.rect.bottom + 12),
            )
        self.back_button.draw(self.screen, self.font)
        self.confirm_button.draw(self.screen, self.font)
        draw_text(
            self.screen,
            f"{self.cover_next_step()}   Enter = {self.confirm_button.label}, "
            "Backspace = Back, Esc = quit.",
            self.tiny_font,
            DIM_TEXT,
            center=(WINDOW_WIDTH // 2, PANEL_TOP + 122),
        )

    def draw_cover_legend(self, side):
        """One row under the instructions: what the three kinds of slot look like."""
        items = [
            ("block", "Block: click to remove"),
            ("open", "Empty slot: click to place"),
            ("closed", "No block allowed here now"),
        ]
        widths = [30 + self.small_font.size(text)[0] for _, text in items]
        x = (WINDOW_WIDTH - sum(widths) - 50 * (len(items) - 1)) // 2
        y = self.cover_legend_y()
        for (kind, text), width in zip(items, widths):
            sample = pygame.Rect(x, y - 11, 22, 22)
            if kind == "block":
                pygame.draw.rect(self.screen, block_color(side, 1, 1), sample)
                pygame.draw.rect(self.screen, TEXT_COLOR, sample, 1)
            elif kind == "open":
                pygame.draw.rect(self.screen, OPEN_SLOT_COLOR, sample)
                pygame.draw.rect(self.screen, TEAM_COLORS[side], sample, 2)
            else:
                self.draw_closed_slot(sample)
            draw_text(
                self.screen, text, self.small_font, TEXT_COLOR, midleft=(x + 30, y)
            )
            x += width + 50

    def draw_slot(self, side, slot, layout, preview=(), mouse=(-1, -1)):
        """An occupied slot shows its block; a slot that can take a block is light with a "+";
        a slot that can't take one right now (castle.place_block says why) is only outlined.
        M6.2: the blocks a click would remove (`preview`) all get the same red outline."""
        rect = slot_rect(side, slot)
        if slot in layout:
            draw_block(self.screen, side, rect.x, rect.y, rect.width, 1, 1)
        elif place_block(layout, slot)[1] is None:
            pygame.draw.rect(self.screen, OPEN_SLOT_COLOR, rect)
            pygame.draw.rect(self.screen, TEAM_COLORS[side], rect, 2)
            draw_text(
                self.screen, "+", self.font, TEAM_COLORS[side], center=rect.center
            )
        else:
            self.draw_closed_slot(rect)
            return
        if slot in preview:
            pygame.draw.rect(self.screen, REMOVE_COLOR, rect, 3)
        elif rect.collidepoint(mouse):
            pygame.draw.rect(self.screen, BRASS, rect, 3)

    def draw_closed_slot(self, rect):
        """A slot that can't take a block right now: an outline with an "x" (M4.1: it was
        only a faint outline)."""
        pygame.draw.rect(self.screen, DIM_TEXT, rect, 1)
        inset = rect.width // 4
        pygame.draw.line(
            self.screen,
            CLOSED_SLOT_COLOR,
            (rect.left + inset, rect.top + inset),
            (rect.right - 1 - inset, rect.bottom - 1 - inset),
            2,
        )
        pygame.draw.line(
            self.screen,
            CLOSED_SLOT_COLOR,
            (rect.right - 1 - inset, rect.top + inset),
            (rect.left + inset, rect.bottom - 1 - inset),
            2,
        )

    # ----- drawing: the battlefield --------------------------------------------------

    def draw_battlefield(self):
        self.screen.blit(self.background, (0, 0))  # sky, scenery and ground (M4.2-A)
        for side, castle in self.battle.castles.items():
            for block in castle.blocks:
                on_ground = block.y + block.size >= GROUND_Y
                if block.is_destroyed():  # M4.1: show where cover used to be
                    draw_rubble_outline(
                        self.screen, block.x, block.y, block.size, on_ground
                    )
                else:
                    if on_ground:  # M6.2: it stands on the ground
                        draw_contact_shadow(
                            self.screen,
                            block.x + block.size / 2,
                            GROUND_Y,
                            block.size + 6,
                        )
                    draw_block(
                        self.screen,
                        side,
                        block.x,
                        block.y,
                        block.size,
                        block.hp,
                        block.max_hp,
                    )
            # Asked from the Battle on every frame, so it can never be out of date.
            if self.battle.castle_guarded(side):
                self.draw_castle_guard(side, castle)
        self.draw_characters()
        for side, cannon in self.battle.cannons.items():
            self.draw_cannon(
                cannon,
                is_active=(
                    side == self.battle.active_side and not self.battle.is_over()
                ),
            )
        if self.cannon_run.state == FIRE:  # starts on the frame the shot is launched
            self.draw_muzzle_flash(self.battle.cannons[self.cannon_run.shot.side])
        if self.battle.can_fire():
            cannon = self.battle.cannons[self.battle.active_side]
            if not self.controls_locked():
                self.draw_aim_arrow(cannon)
            points = self.path_points()
            draw_path_dots(self.screen, points)  # M6.2: Classic Aim only
            label = self.path_label()  # M6.3: "center shell" for a spread
            if label is not None:
                x, y = points[-1]
                draw_outlined_text(
                    self.screen,
                    label,
                    self.tiny_font,
                    LIGHT_TEXT,
                    OUTLINE,
                    midbottom=(round(x), round(y) - 8),
                )
            draw_text(
                self.screen,
                self.cannon_label(cannon),
                self.tiny_font,
                READY_COLOR,
                center=(cannon.x, GROUND_Y + 10),
            )
        mark = self.last_shot_mark()  # M6.4: where this team's last center shell landed
        if mark is not None:
            self.draw_last_mark(mark)
        gauge = self.swing_gauge()  # M6.2: Reflex Aim's gauge (or the lock mark)
        if gauge is not None:
            side, angle, locked = gauge
            cannon = self.battle.cannons[side]
            draw_swing_gauge(
                self.screen,
                (cannon.x, cannon.y),
                direction(side),
                SWING_LOW,
                SWING_HIGH,
                angle,
                SWING_MARK_RADIUS,
                locked,
            )
            if locked:
                label = arc_point(
                    (cannon.x, cannon.y),
                    direction(side),
                    SWING_HIGH,
                    SWING_MARK_RADIUS + 22,
                )
                draw_outlined_text(
                    self.screen,
                    f"LOCKED {angle}°",
                    self.tiny_font,
                    BRASS,
                    OUTLINE,
                    center=(round(label[0]), round(label[1])),
                )
        for points in self.trails.values():  # dots where each shell has just been
            for x, y in points[:-1]:
                pygame.draw.circle(self.screen, TRAIL_COLOR, (round(x), round(y)), 2)
        for x, y, age in self.split_flashes:  # M6.3: where an Airburst shell split
            draw_split_flash(
                self.screen, (round(x), round(y)), age / SPLIT_FLASH_FRAMES
            )
        for shell in self.battle.projectiles:
            self.draw_shell(shell)
        # An explosion is a circle that grows to its blast radius while fading from yellow to red.
        # It is see-through (M4.1), so the character it hits can still be seen. M6.3: each shell's
        # own radius (the small shells of a Triple Volley or Airburst have smaller blasts).
        for x, y, age, blast in self.explosions:
            progress = age / EXPLOSION_FRAMES
            radius = int(8 + (blast - 8) * progress)
            color = (255, int(220 - 150 * progress), int(80 - 60 * progress))
            alpha = int(EXPLOSION_ALPHA * (1 - 0.5 * progress))
            circle = pygame.Surface((2 * radius + 2, 2 * radius + 2), pygame.SRCALPHA)
            pygame.draw.circle(
                circle,
                color + (alpha,),
                (radius + 1, radius + 1),
                radius,
                0 if progress < 0.5 else 4,
            )
            self.screen.blit(circle, (round(x) - radius - 1, round(y) - radius - 1))
        for x, y, kind, age in self.impacts:  # M6.2: where the last shot landed
            self.draw_impact_mark(x, y, kind, age)
        for x, y, text, color, _ in self.floaters:  # "-28", "DEFEATED", "shielded"
            draw_outlined_text(
                self.screen,
                text,
                self.floater_font(text),
                color,
                (255, 255, 255),
                center=(x, round(y)),
            )

    def draw_shell(self, shell):
        """One flying shell: an Airburst shell before it splits is marked (M6.3); a Power Shot is bigger
        and orange; any other shell is dark with a light rim (M6.2), smaller for a Triple Volley and
        smallest after an Airburst split."""
        center = (round(shell.x), round(shell.y))
        if shell.split is not None:
            draw_marked_shell(self.screen, center)
        elif self.shot_style == "power":
            pygame.draw.circle(self.screen, FLASH_COLOR, center, 9)
            pygame.draw.circle(self.screen, POWER_SHOT_COLOR, center, 7)
        else:
            size = SHELL_SIZES[self.shot_style]
            pygame.draw.circle(self.screen, SHOT_RIM, center, size + 2)
            pygame.draw.circle(self.screen, SHOT_COLOR, center, size)

    def draw_castle_guard(self, side, castle):
        """Cover Guard is on: a blue outline on every standing block, and a GUARDED badge."""
        for block in castle.alive_blocks():
            pygame.draw.rect(
                self.screen, GUARD_COLOR, (block.x, block.y, block.size, block.size), 3
            )
        badge = guard_badge_rect(side)
        pygame.draw.rect(self.screen, GUARD_COLOR, badge, border_radius=5)
        draw_text(
            self.screen, "GUARDED", self.tiny_font, (255, 255, 255), center=badge.center
        )

    def draw_characters(self):
        """Each character at its Team slot, with its name, HP bar and special cooldown. A
        character running to or from the cannon is drawn where it runs instead (draw_runner)."""
        acting_side = self.battle.active_side
        chosen = self.selected_index() if self.state == "battle" else None
        for side, team in self.battle.teams.items():
            for index, character in enumerate(team.characters):
                rect = pygame.Rect(team.character_rect(index))
                # Neighbours stand 45 px apart, so the middle slot's plate sits higher (label_plate_rect).
                plate = self.label_plate_rect(side, index)
                running = character.is_alive() and self.cannon_run.moves(side, index)
                if character.is_alive():
                    shadow_x = self.cannon_run.actor_x() if running else rect.centerx
                    draw_contact_shadow(self.screen, shadow_x, GROUND_Y, 30)  # M6.2
                    if character.is_defending:
                        bubble = pygame.Surface((64, 64), pygame.SRCALPHA)
                        pygame.draw.circle(bubble, DEFEND_COLOR + (90,), (32, 32), 31)
                        pygame.draw.circle(
                            bubble, DEFEND_COLOR + (220,), (32, 32), 31, 2
                        )
                        self.screen.blit(bubble, bubble.get_rect(center=rect.center))
                    if running:
                        self.draw_runner(type(character), side, rect.top)
                    else:
                        draw_figure(
                            self.screen,
                            type(character),
                            rect.centerx,
                            rect.top,
                            direction(side),
                            TEAM_COLORS[side],
                            side,
                        )
                    name_color = LABEL_COLORS[side]
                else:
                    # Defeated: a grey shape lying on the ground.
                    pygame.draw.rect(
                        self.screen,
                        DEFEATED_COLOR,
                        (rect.left - 4, rect.bottom - 9, rect.width + 8, 9),
                        border_radius=4,
                    )
                    name_color = DEFEATED_COLOR
                draw_plate(self.screen, plate)  # M4.2-A: readable on any scenery
                if character.is_alive() and (
                    character.guarded_strike_pending or character.guarded_strike_ready
                ):
                    draw_guard_mark(
                        self.screen,
                        self.guard_mark_rect(side, index),
                        character.guarded_strike_ready,
                    )
                plate_x = plate.centerx  # M6.3: off the cover
                # M6.5-R1: the name, and the role under it (an unnamed character's name is its role).
                name, role = self.plate_lines(side, index)
                draw_text(
                    self.screen,
                    name,
                    self.tiny_font,
                    name_color,
                    center=(plate_x, plate.top + (8 if role else 12)),
                )
                if role:
                    draw_text(self.screen, role, self.role_font,
                              TEXT_COLOR if character.is_alive() else DEFEATED_COLOR,
                              center=(plate_x, plate.top + 19))
                bar = pygame.Rect(plate_x - 20, plate.top + 26, 40, 6)
                pygame.draw.rect(self.screen, (60, 60, 60), bar)
                pygame.draw.rect(
                    self.screen,
                    hp_bar_color(character),
                    (bar.left, bar.top, hp_bar_width(character, bar.width), bar.height),
                )
                pygame.draw.rect(
                    self.screen, TEXT_COLOR, bar.inflate(2, 2), 1
                )  # outline
                if character.is_alive():  # special cooldown, under the feet
                    if character.special_cooldown > 0:
                        draw_text(
                            self.screen,
                            f"wait {character.special_cooldown}",
                            self.tiny_font,
                            COOLDOWN_COLOR,
                            center=(rect.centerx, GROUND_Y + 10),
                        )
                    else:
                        draw_text(
                            self.screen,
                            "ready",
                            self.tiny_font,
                            READY_COLOR,
                            center=(rect.centerx, GROUND_Y + 10),
                        )
                if (
                    side == acting_side
                    and index == chosen
                    and character.is_alive()
                    and not running
                    and not self.ai_thinking()
                ):  # the computer hasn't chosen anyone yet
                    pygame.draw.rect(
                        self.screen, ACTIVE_RING_COLOR, rect.inflate(8, 8), 3
                    )
                    tip_y = plate.top - 2
                    pygame.draw.polygon(
                        self.screen,
                        ACTIVE_RING_COLOR,
                        [
                            (rect.centerx - 7, tip_y - 10),
                            (rect.centerx + 7, tip_y - 10),
                            (rect.centerx, tip_y),
                        ],
                    )

    # ----- M6.5: a status card for the character under the mouse ---------------------------

    def inspected_character(self, mouse):
        """(side, slot) of the character whose figure or name plate is under the mouse, or None."""
        if self.battle is None:
            return None
        for side, team in self.battle.teams.items():
            for index in range(len(team.characters)):
                figure = pygame.Rect(team.character_rect(index)).inflate(8, 8)
                if figure.collidepoint(mouse) or self.label_plate_rect(side, index).collidepoint(mouse):
                    return side, index
        return None

    def status_card_lines(self, side, index):
        """Everything about one character (either team): name, role, level, EXP, HP, ATK, DEF and
        its special's cooldown."""
        character = self.battle.teams[side].characters[index]
        if character.level == MAX_LEVEL:
            exp = "EXP max (top level)"
        else:
            exp = f"EXP {character.exp}/{character.exp_to_next_level()}"
        if not character.is_alive():
            special = "Defeated"
        elif character.special_cooldown:
            rounds = character.special_cooldown
            special = f"{character.SPECIAL_NAME}: ready in {rounds} round{'s' if rounds != 1 else ''}"
        else:
            special = f"{character.SPECIAL_NAME}: ready"
        if character.is_alive() and character.is_defending:
            special += " · defending"
        return [
            f"{side.upper()} · {character.name}",
            f"Role: {character.role}   Level {character.level}",
            f"HP {character.hp}/{character.max_hp}   ATK {character.atk}   DEF {character.defense}",
            f"{exp}   {special}",
        ]

    def status_card_rect(self, side, index):
        """Above the character's name plate, kept inside the battlefield."""
        lines = self.status_card_lines(side, index)
        width = max(self.small_font.size(line)[0] for line in lines) + 20
        rect = pygame.Rect(0, 0, width, 12 + 19 * len(lines))
        plate = self.label_plate_rect(side, index)
        rect.midbottom = (plate.centerx, plate.top - 6)
        return rect.clamp(pygame.Rect(4, 60, WINDOW_WIDTH - 8, PANEL_TOP - 64))

    def draw_status_card(self, mouse):
        target = self.inspected_character(mouse)
        if target is None:
            return
        side, index = target
        rect = self.status_card_rect(side, index)
        pygame.draw.rect(self.screen, PANEL_COLOR, rect, border_radius=6)
        pygame.draw.rect(self.screen, TEAM_COLORS[side], rect, 2, border_radius=6)
        for i, line in enumerate(self.status_card_lines(side, index)):
            draw_text(self.screen, line, self.small_font, BRASS if i == 0 else LIGHT_TEXT,
                      topleft=(rect.left + 10, rect.top + 7 + 19 * i))

    def draw_runner(self, role, side, top):
        """The attacking character on its way to the cannon, firing it, or on its way back.
        Only the figure moves: its name, HP bar and cooldown stay over its slot, where the
        Battle keeps the character (and where a shot could hit it)."""
        run = self.cannon_run
        x = round(run.actor_x())
        if run.state == FIRE:
            draw_firing_figure(
                self.screen, role, x, top, run.facing(), TEAM_COLORS[side], side
            )
        else:
            draw_running_figure(
                self.screen,
                role,
                x,
                top,
                run.facing(),
                TEAM_COLORS[side],
                run.frame,
                side,
            )

    def guard_mark_rect(self, side, index):
        """Where a character's Guarded Strike mark goes (M4.2-B): beside its name plate, on the
        side toward the middle of the field."""
        plate = self.label_plate_rect(side, index)
        mark = pygame.Rect(0, 0, 13, 13)
        mark.centery = plate.centery
        if side == "left":
            mark.left = plate.right + 2
        else:
            mark.right = plate.left - 2
        return mark

    def plate_lines(self, side, index):
        """M6.5-R1: (name, role) on a character's plate, e.g. ("AI87", "Knight"). The role is ""
        when the name is the role's own (an unnamed character); a long name is cut short."""
        character = self.battle.teams[side].characters[index]
        if character.name == character.role:
            return character.name, ""
        return fit_text(character.name, self.tiny_font, NAME_PLATE_TEXT), character.role

    def label_plate_rect(self, side, index):
        """The light plate behind a character's name, role and HP bar (M4.2-A; M6.5-R1: the role
        line made it taller). The middle slot's plate is one plate higher than its neighbours'.
        M6.5-R1: slot 2's plate moves toward the screen edge if it would touch slot 0's."""
        team = self.battle.teams[side]
        rect = pygame.Rect(team.character_rect(index))
        name, role = self.plate_lines(side, index)
        width = max(self.tiny_font.size(name)[0], self.role_font.size(role)[0]) + 12
        plate = pygame.Rect(0, 0, max(52, width), PLATE_HEIGHT)
        plate.midbottom = (rect.centerx, rect.top - PLATE_GAP - (PLATE_HEIGHT if index == 1 else 0))
        keep_off_cover(side, plate)
        if index == 2:
            front = self.label_plate_rect(side, 0)
            if side == "left":
                plate.right = min(plate.right, front.left - 2)
                plate.left = max(plate.left, 2)
            else:
                plate.left = max(plate.left, front.right + 2)
                plate.right = min(plate.right, WINDOW_WIDTH - 2)
        return plate

    def draw_muzzle_flash(self, cannon):
        """A short flash at the barrel's tip while the shot leaves it, shrinking over FIRE_FRAMES.
        The cannon itself never moves."""
        radius = round(12 - 7 * self.cannon_run.frame / FIRE_FRAMES)
        if self.shot_style == "power":
            radius = round(radius * 1.5)  # M4.1: a Power Shot gets a bigger flash
        center = muzzle_point(cannon)
        pygame.draw.circle(self.screen, FLASH_EDGE, center, radius)
        pygame.draw.circle(self.screen, FLASH_COLOR, center, max(2, radius // 2))

    def draw_last_mark(self, point):
        """M6.4: a see-through hollow ring (light, with a thin dark edge so it shows on any
        background) where the team's last center shell landed, and "last" beside it on the
        shooter's side, clear of the name plates above the characters."""
        x, y = round(point[0]), round(point[1])
        size = 2 * LAST_MARK_RADIUS + 6
        ring = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        pygame.draw.circle(ring, OUTLINE + (120,), center, LAST_MARK_RADIUS + 1, 4)
        pygame.draw.circle(ring, LIGHT_TEXT + (LAST_MARK_ALPHA,), center, LAST_MARK_RADIUS, 2)
        self.screen.blit(ring, (x - size // 2, y - size // 2))
        label = self.tiny_font.render("last", True, LIGHT_TEXT)
        label.set_alpha(LAST_MARK_ALPHA)
        gap = LAST_MARK_RADIUS + 4
        if self.battle.active_side == "left":  # LEFT shot from the left: the label on that side
            where = label.get_rect(midright=(x - gap, y))
        else:
            where = label.get_rect(midleft=(x + gap, y))
        self.screen.blit(label, where)

    def draw_impact_mark(self, x, y, kind, age):
        """M6.2: a ring that shrinks where a shot landed, in the colour of what it hit (a
        character, cover, the ground), with three bits of debris flying up. It fades with the
        floating numbers (FLOAT_FRAMES); only a picture."""
        progress = age / FLOAT_FRAMES
        radius = round(30 - 22 * progress)
        center = (round(x), round(y))
        pygame.draw.circle(self.screen, OUTLINE, center, radius, 4)
        pygame.draw.circle(self.screen, IMPACT_COLORS[kind], center, radius - 1, 2)
        for degrees in (60, 105, 150):  # debris, moving outward as the ring shrinks
            start = arc_point(center, 1, degrees, 12 + 24 * progress)
            end = arc_point(center, 1, degrees, 20 + 24 * progress)
            pygame.draw.line(self.screen, IMPACT_COLORS[kind], start, end, 2)

    def draw_cannon(self, cannon, is_active):
        # A wheel on the ground under the pivot; the barrel points along the cannon's angle.
        # M6.2: on a wooden carriage, with spokes; the pivot, barrel and muzzle are where they were.
        facing = direction(cannon.side)
        wheel = (cannon.x, GROUND_Y - 8)
        pygame.draw.ellipse(
            self.screen, TEXT_COLOR, (cannon.x - 16, GROUND_Y - 4, 32, 6)
        )
        carriage = [
            (cannon.x - facing * 17, GROUND_Y - 2),
            (cannon.x + facing * 6, GROUND_Y - 2),
            (cannon.x + facing * 3, cannon.y + 3),
            (cannon.x - facing * 7, cannon.y + 3),
        ]
        pygame.draw.polygon(self.screen, WOOD, carriage)
        pygame.draw.polygon(self.screen, OUTLINE, carriage, 2)
        pygame.draw.circle(self.screen, TEXT_COLOR, wheel, 9)
        pygame.draw.circle(self.screen, WOOD, wheel, 7)
        for degrees in (0, 60, 120):  # spokes
            a, b = (
                arc_point(wheel, 1, degrees, 6),
                arc_point(wheel, 1, degrees + 180, 6),
            )
            pygame.draw.line(self.screen, OUTLINE, a, b, 1)
        pygame.draw.circle(self.screen, BRASS, wheel, 2)
        radians = math.radians(cannon.angle)
        tip = (
            cannon.x + facing * 24 * math.cos(radians),
            cannon.y - 24 * math.sin(radians),
        )  # minus: up is smaller y
        pygame.draw.line(self.screen, TEXT_COLOR, (cannon.x, cannon.y), tip, 10)
        pygame.draw.line(self.screen, CANNON_COLOR, (cannon.x, cannon.y), tip, 7)
        pygame.draw.line(
            self.screen,
            (120, 124, 132),
            (cannon.x, cannon.y - 2),
            (tip[0], tip[1] - 2),
            1,
        )  # metal shine
        pygame.draw.circle(self.screen, BRASS, (round(tip[0]), round(tip[1])), 4, 2)
        pygame.draw.circle(self.screen, CANNON_COLOR, (cannon.x, cannon.y), 9)
        if is_active:
            pygame.draw.circle(
                self.screen, ACTIVE_RING_COLOR, (cannon.x, cannon.y), 14, 3
            )

    def draw_aim_arrow(self, cannon):
        """The current aim: angle sets direction and power sets arrow length."""
        pivot, facing = (cannon.x, cannon.y), direction(cannon.side)
        fraction = (cannon.power - MIN_POWER) / (MAX_POWER - MIN_POWER)
        length = AIM_ARROW_MIN + fraction * (AIM_ARROW_MAX - AIM_ARROW_MIN)
        start = arc_point(pivot, facing, cannon.angle, 26)
        tip = arc_point(pivot, facing, cannon.angle, length)
        head = (
            arc_point(tip, facing, cannon.angle - 145, 10),
            tip,
            arc_point(tip, facing, cannon.angle + 145, 10),
        )
        for color, width in ((OUTLINE, 5), (AIM_COLOR, 3)):
            pygame.draw.line(self.screen, color, start, tip, width)
            pygame.draw.lines(self.screen, color, False, head, width)

    def hud_team_line(self, side):
        """'LEFT  2/3': living characters / team size, read first (M6.2: the cover went below)."""
        team = self.battle.teams[side]
        name = "TARGETS" if self.practice and side != PRACTICE_SIDE else side.upper()  # M6.4
        return f"{name}  {len(team.alive_characters())}/{len(team.characters)}"

    def hud_detail_line(self, side):
        """The smaller line under it: 'standing · cover 5/6' (standing / placed blocks)."""
        castle = self.battle.castles[side]
        return f"standing · cover {len(castle.alive_blocks())}/{len(castle.blocks)}"

    def draw_hud(self):
        # Each team's line, after its badge (M4.2-A: the emblem tells the teams apart by shape).
        for side, centre in self.hud_emblem_centres().items():
            draw_badge(self.screen, side, centre, 11)
            draw_outlined_text(
                self.screen,
                self.hud_team_line(side),
                self.font,
                LIGHT_TEXT,
                TEXT_COLOR,
                **self.hud_side_position(side),
            )
            draw_outlined_text(
                self.screen,
                self.hud_detail_line(side),
                self.tiny_font,  # M6.2: smaller
                LIGHT_TEXT,
                TEXT_COLOR,
                **self.hud_side_position(side, 47),
            )
        # The turn banner (M4.1): white text on the colour of the team whose turn it is, saying
        # what is happening ("aim and act", "shot in the air", "thinking..."); grey once it's over.
        banner = self.hud_banner_rect()
        if self.battle.is_over():
            pygame.draw.rect(self.screen, (70, 74, 82), banner, border_radius=12)
        else:
            pygame.draw.rect(
                self.screen,
                TEAM_COLORS[self.battle.active_side],
                banner,
                border_radius=12,
            )
            draw_emblem(
                self.screen,
                self.battle.active_side,
                (banner.left + 16, banner.centery),
                5,
            )
        draw_text(
            self.screen,
            self.hud_turn_text(),
            self.banner_font,
            (255, 255, 255),
            center=(banner.centerx + 9, banner.centery),
        )
        draw_outlined_text(
            self.screen,
            self.message,
            self.small_font,
            LIGHT_TEXT,
            TEXT_COLOR,
            center=(WINDOW_WIDTH // 2, 62),
        )
        if self.above_marker() is not None:  # M6.4: shells above the window
            self.draw_above_marker()

    def draw_above_marker(self):
        """M6.4: a gold triangle pointing up, over the shells' x, and the words under it (a
        picture and words, so it reads the same with the sound off)."""
        rect = self.above_marker_rect()
        _, words = self.above_marker()
        x = rect.centerx
        triangle = [(x, ABOVE_Y), (x - 10, ABOVE_Y + 13), (x + 10, ABOVE_Y + 13)]
        pygame.draw.polygon(self.screen, ABOVE_COLOR, triangle)
        pygame.draw.polygon(self.screen, OUTLINE, triangle, 2)
        draw_outlined_text(
            self.screen,
            words,
            self.small_font,
            LIGHT_TEXT,
            TEXT_COLOR,
            midtop=(x, ABOVE_Y + 15),
        )

    def hud_banner_rect(self):
        """Where the turn banner is drawn: centred at the top, sized to its text and emblem."""
        width, height = self.banner_font.size(self.hud_turn_text())
        banner = pygame.Rect(0, 0, width + 46, height + 14)
        banner.center = (WINDOW_WIDTH // 2, 27)
        return banner

    @staticmethod
    def hud_emblem_centres():
        """Where each team's badge is drawn in the HUD, before its line."""
        return {"left": (30, 27), "right": (WINDOW_WIDTH - 30, 27)}

    @staticmethod
    def hud_side_position(side, y=27):
        return (
            {"midleft": (48, y)}
            if side == "left"
            else {"midright": (WINDOW_WIDTH - 48, y)}
        )

    def hud_side_rects(self):
        """The area of each team's HUD lines, badge included (the banner must stay clear of it)."""
        rects = {}
        for side, (x, y) in self.hud_emblem_centres().items():
            main_line = self.font.render(self.hud_team_line(side), True, TEXT_COLOR)
            detail = self.tiny_font.render(self.hud_detail_line(side), True, TEXT_COLOR)
            rects[side] = (
                main_line.get_rect(**self.hud_side_position(side))
                .union(detail.get_rect(**self.hud_side_position(side, 47)))
                .union(pygame.Rect(x - 11, y - 11, 22, 22))
            )
        return rects

    def panel_items(self):
        """Every text in the panel (M6.2), as (group, text, font, colour, topleft), so draw_panel
        and the layout test use the same list. The groups: who acts (left), what to do (middle:
        the buttons are drawn apart, then ANGLE and POWER in the biggest font, then one help
        line), and what happened (right: the last shot's result first, then the log)."""
        items = []
        actor = PANEL_GROUPS["actor"]
        x, width = actor.left + 12, actor.width - 24
        lines = self.selected_info_lines()
        title_font = (
            self.font if self.font.size(lines[0])[0] <= width else self.small_font
        )
        title_color = tuple(
            min(255, c + 70) for c in TEAM_COLORS[self.battle.active_side]
        )
        items.append(("actor", lines[0], title_font, title_color, (x, actor.top + 8)))
        items.append(
            ("actor", lines[1], self.small_font, LIGHT_TEXT, (x, actor.top + 48))
        )
        y = actor.top + 70
        for text, color in ((lines[2], LIGHT_TEXT), (lines[3], DIM_TEXT)):
            for part in wrap_text(text, self.tiny_font, width):
                items.append(("actor", part, self.tiny_font, color, (x, y)))
                y += 14
        last_shot = self.last_shot_line()  # M6.4: the team's last shot, in gold, last
        if last_shot is not None:
            items.append(("actor", last_shot, self.tiny_font, BRASS, (x, y)))
        if not self.battle.is_over():
            (angle_label, power_label), (angle, power) = (
                self.aim_labels(),
                self.aim_values(),
            )
            items += [
                (
                    "controls",
                    angle_label,
                    self.tiny_font,
                    DIM_TEXT,
                    (CONTROL_X, AIM_LABEL_Y),
                ),
                (
                    "controls",
                    angle,
                    self.aim_font,
                    LIGHT_TEXT,
                    (CONTROL_X, AIM_VALUE_Y),
                ),
                (
                    "controls",
                    power_label,
                    self.tiny_font,
                    DIM_TEXT,
                    (POWER_X, AIM_LABEL_Y),
                ),
                ("controls", power, self.aim_font, LIGHT_TEXT, (POWER_X, AIM_VALUE_Y)),
            ]
        y = HINT_Y
        x = CONTROL_X + (
            22 if self.hint_icon() else 0
        )  # M6.3: room for the picture of the shells
        for part in wrap_text(
            self.action_hint_lines()[0], self.tiny_font, HINT_WIDTH - (x - CONTROL_X)
        )[:2]:
            items.append(("controls", part, self.tiny_font, LIGHT_TEXT, (x, y)))
            y += 14
        log = PANEL_GROUPS["log"]
        x, width = log.left + 12, log.width - 24
        items.append(
            ("log", self.log_header(), self.tiny_font, DIM_TEXT, (x, log.top + 8))
        )
        y = log.top + 26
        result = self.last_result or "No shot has landed yet."
        for part in wrap_text(result, self.small_font, width)[:2]:
            items.append(
                (
                    "log",
                    part,
                    self.small_font,
                    BRASS if self.last_result else DIM_TEXT,
                    (x, y),
                )
            )
            y += 18
        if self.practice:  # M6.4: the practice buttons take the log's place
            return items
        lines = []  # long lines (the AI's reasons) are wrapped
        for line in self.log[-LOG_LINES:]:
            lines.extend(wrap_text(line, self.tiny_font, width))
        room = max(0, (log.bottom - 4 - (y + 4)) // 15)
        shown = lines[-room:] if room else []
        for i, line in enumerate(
            shown
        ):  # the newest line bright, the older ones dimmer
            color = LIGHT_TEXT if i == len(shown) - 1 else DIM_TEXT
            items.append(("log", line, self.tiny_font, color, (x, y + 4 + 15 * i)))
        return items

    def panel_chip(self):
        """The status chip beside the angle (aim_status), as (text, topleft, filled), or None."""
        status = self.aim_status()
        if not status:
            return None
        return status, (CONTROL_X + 60, AIM_VALUE_Y + 1), "LOCKED" in status

    def panel_text_rects(self):
        """Where each panel text lands, by group (for the layout test)."""
        rects = {name: [] for name in PANEL_GROUPS}
        for group, text, font, _, topleft in self.panel_items():
            rects[group].append(pygame.Rect(topleft, font.size(text)))
        chip = self.panel_chip()
        if chip is not None:
            rects["controls"].append(chip_rect(chip[0], self.small_font, chip[1]))
        return rects

    def draw_panel(self):
        pygame.draw.rect(
            self.screen,
            PANEL_COLOR,
            (0, PANEL_TOP, WINDOW_WIDTH, WINDOW_HEIGHT - PANEL_TOP),
        )
        pygame.draw.line(
            self.screen, PANEL_EDGE, (0, PANEL_TOP), (WINDOW_WIDTH, PANEL_TOP), 2
        )
        for (
            group
        ) in PANEL_GROUPS.values():  # M6.2: three groups, told apart by the gaps
            pygame.draw.rect(self.screen, GROUP_COLOR, group, border_radius=8)
        if not self.ai_thinking():  # the chosen character's HP, under its name
            character = self.selected_character()
            bar = pygame.Rect(
                PANEL_GROUPS["actor"].left + 12, PANEL_GROUPS["actor"].top + 34, 200, 8
            )
            pygame.draw.rect(self.screen, (60, 60, 60), bar)
            pygame.draw.rect(
                self.screen,
                hp_bar_color(character),
                (bar.left, bar.top, hp_bar_width(character, bar.width), bar.height),
            )
            pygame.draw.rect(self.screen, OUTLINE, bar.inflate(2, 2), 1)
        for button in self.action_buttons.values():
            button.draw(self.screen, self.button_font(button), self.tiny_font)
        if self.practice:  # M6.4
            for button in self.practice_buttons.values():
                button.draw(self.screen, self.small_font)
        icon = self.hint_icon()
        if icon:
            draw_spread_icon(self.screen, (CONTROL_X + 9, HINT_Y + 7), icon, AIM_COLOR)
        if not self.battle.is_over():
            power = self.battle.cannons[self.battle.active_side].power
            bar = self.power_bar
            pygame.draw.rect(self.screen, (55, 70, 82), bar, border_radius=5)
            filled = round(bar.width * (power - MIN_POWER) / (MAX_POWER - MIN_POWER))
            if filled:
                pygame.draw.rect(
                    self.screen,
                    AIM_COLOR,
                    (bar.left, bar.top, filled, bar.height),
                    border_radius=5,
                )
            hover = bar.inflate(14, 16).collidepoint(pygame.mouse.get_pos())
            if not self.controls_locked():
                color = BRASS if hover or self.dragging_power else LIGHT_TEXT
                pygame.draw.circle(
                    self.screen, color, (bar.left + filled, bar.centery), 6
                )
        chip = self.panel_chip()
        if chip is not None:
            draw_chip(self.screen, chip[0], self.small_font, chip[1], chip[2])
        for _, text, font, color, topleft in self.panel_items():
            draw_text(self.screen, text, font, color, topleft=topleft)

    def result_rows(self):
        """The result panel's rows from top to bottom (M6.2): who won, why, the round, what next."""
        banner = result_banner_rect()
        return [
            ("title", banner.top),
            ("reason", banner.bottom + 12),
            ("rounds", banner.bottom + 44),
            ("buttons", self.rematch_button.rect.top),
        ]

    def result_badge_center(self):
        """The winner's badge, left of the title (a neutral equals sign for a draw)."""
        banner = result_banner_rect()
        return banner.left + 50, banner.top + 38

    def draw_result(self):
        """M6.2: a solid panel over the battlefield. In order: the winner's badge and title on its
        colour (a draw gets its own word, colour and neutral badge), then the reason in gold,
        the round, and the next step (Rematch in the same warm gold as PLACE COVER)."""
        banner = result_banner_rect()
        panel = pygame.Rect(banner.left, banner.top, banner.width, 270)
        pygame.draw.rect(self.screen, PANEL_COLOR, panel, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_EDGE, panel, 2, border_radius=8)
        # M4.1: the title band has the winner's colour, or DRAW_COLOR, so a win and a draw
        # can't be mistaken for each other.
        winner = self.battle.winner
        fill = DRAW_COLOR if winner == "draw" else TEAM_COLORS[winner]
        pygame.draw.rect(
            self.screen,
            fill,
            banner,
            border_top_left_radius=8,
            border_top_right_radius=8,
        )
        draw_badge(self.screen, winner, self.result_badge_center(), RESULT_BADGE_RADIUS)
        pygame.draw.circle(
            self.screen,
            (255, 255, 255),
            self.result_badge_center(),
            RESULT_BADGE_RADIUS,
            2,
        )
        draw_text(
            self.screen,
            self.result_title(),
            self.big_font,
            (255, 255, 255),
            center=(WINDOW_WIDTH // 2 + 24, banner.top + 36),
        )
        draw_text(
            self.screen,
            self.result_subtitle(),
            self.small_font,
            (245, 245, 245),
            center=(WINDOW_WIDTH // 2, banner.bottom - 14),
        )
        rows = dict(self.result_rows())
        draw_text(
            self.screen,
            self.result_reason(),
            self.font,
            BRASS,
            center=(WINDOW_WIDTH // 2, rows["reason"] + 12),
        )
        draw_text(
            self.screen,
            self.result_rounds(),
            self.small_font,
            DIM_TEXT,
            center=(WINDOW_WIDTH // 2, rows["rounds"] + 10),
        )
        self.rematch_button.draw(self.screen, self.font)
        self.change_teams_button.draw(self.screen, self.font)
        draw_text(
            self.screen,
            "R = rematch     M = sound     Esc = main menu",
            self.small_font,
            (220, 220, 220),
            center=(WINDOW_WIDTH // 2, 368),
        )


    def draw_pause_menu(self):
        """Show the paused match under the three menu choices."""
        veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        veil.fill(PANEL_COLOR + (150,))
        self.screen.blit(veil, (0, 0))
        panel = pause_panel_rect()
        pygame.draw.rect(self.screen, PANEL_COLOR, panel, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_EDGE, panel, 2, border_radius=8)
        middle = panel.centerx
        draw_text(
            self.screen,
            "Match paused",
            self.title_font,
            LIGHT_TEXT,
            center=(middle, panel.top + 36),
        )
        draw_text(
            self.screen,
            "Restart or Main Menu ends this match.",
            self.font,
            BRASS,
            center=(middle, panel.top + 72),
        )
        self.continue_button.draw(self.screen, self.font)
        self.restart_button.draw(self.screen, self.font)
        self.main_menu_button.draw(self.screen, self.font)
        draw_text(
            self.screen,
            "Esc or Enter: Continue     R: Restart     Backspace: Main Menu",
            self.small_font,
            DIM_TEXT,
            center=(middle, panel.bottom - 22),
        )


def open_window():
    """Start Pygame, open the game window and set up the keyboard. Returns the screen."""
    pygame.mixer.pre_init(
        SAMPLE_RATE, -16, 1, BUFFER
    )  # small buffer: sounds start without delay
    pygame.init()  # a missing audio device is not an error here (see sound.py)
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Castle Siege")
    pygame.key.set_repeat(250, 40)  # holding an arrow key keeps changing the aim
    # Pygame starts in "text input" mode, which sends key presses through the
    # operating system's input method. With a Chinese input method active, R was
    # captured to type Chinese, and while it was waiting for more letters it also
    # captured the arrow keys and SPACE. The game only needs plain key presses,
    # so text input is switched off.
    pygame.key.stop_text_input()
    return screen


def main():
    screen = open_window()
    clock = pygame.time.Clock()
    # M6.2: the studio intro, once per launch. M6.5: each match is logged in logs/.
    game = Game(screen, intro=True, log_folder=LOG_FOLDER)
    veil = pygame.Surface(screen.get_size())
    veil.fill(PANEL_COLOR)
    previous_screen = (game.state, game.placing)
    transition_start = -150
    while game.running:
        for event in pygame.event.get():
            game.handle_event(event)
        game.update()
        game.draw()
        # Fade the new screen in without carrying the other player's cover across.
        now = pygame.time.get_ticks()
        current_screen = (game.state, game.placing)
        if current_screen != previous_screen:
            previous_screen = current_screen
            transition_start = now
        remaining = max(0, 1 - (now - transition_start) / 150)
        if remaining:
            veil.set_alpha(round(115 * remaining**2))
            screen.blit(veil, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()


if __name__ == "__main__":
    main()
```

### B.2 `battle.py` (772 lines)

```python
"""Cannons, projectiles, teams and the rules of a Castle Siege match.

Each side has a Team of 1-3 characters, the cover blocks it placed (its Castle) and
one shared cannon standing in front of the cover. On its turn a team picks one
living character and one action ("attack", "defend" or "special") with
perform_action(). Attack (and the Archer's Power Shot, the Gunner's Triple Volley and the
Bombardier's Airburst) fire the team's cannon with the acting character's stats.

Shots fly under gravity and explode on the first enemy block or enemy character
they touch, or on the ground. The explosion damages the enemy blocks and characters
within the blast radius, except that a standing block between the explosion and a
character shields that character (cover). The only way to win is to defeat every
enemy character. The LEFT side moves first unless the Battle is told otherwise
(first_side). A match that reaches the end of ROUND_LIMIT complete rounds without
an elimination is a draw.

M4.2-B adds two rules about Defend (each can be switched off): Guarded Strike (a basic Defend
makes the defender's normal Attack in its team's next turn use ATK x 1.25) and the anti-stall
rule (a team can't Defend two turns in a row). Defend itself still halves damage.

M6.3: one attack may fire several shells (the Gunner's Triple Volley fires three at once; the
Bombardier's Airburst shell splits into five at the top of its arc). They all belong to the one
attack: each shell explodes on its own, but the turn ends, the EXP is given and the winner is
checked only once, after the last shell has landed. A normal attack is a list of one shell.

Like castle.py and characters.py, this module uses only the standard library,
so the rules can be tested without opening a window. main.py draws the battle
and reads its events.
"""
import copy
import math

from castle import DEFAULT_LAYOUT, GROUND_Y, Castle
from characters import MAX_LEVEL, PROGRESSIONS

FIELD_WIDTH = 1280            # a shot that leaves 0..FIELD_WIDTH sideways is a miss

# Physics (docs/M0_design.md §4.6). Screen y grows downward, so gravity is positive.
GRAVITY = 400.0               # pixels per second, per second
SPEED_PER_POWER = 7           # launch speed in pixels per second for each point of power
DT = 1 / 60                   # seconds per physics step (one step per frame at 60 FPS)
MAX_STEPS = 600               # a shot still flying after 600 steps (10 s) is a miss

BLAST_RADIUS = 50             # blocks and characters whose centre is this close are hit

MIN_ANGLE, MAX_ANGLE, DEFAULT_ANGLE = 5, 80, 45      # degrees above horizontal
MIN_POWER, MAX_POWER, DEFAULT_POWER = 10, 100, 50

# Each team's cannon stands on the ground in front of its cover (the cover slots end at
# x 300 on the left and start at x 980 on the right), facing the enemy.
CANNON_PIVOT = {"left": (340, 544), "right": (940, 544)}

# Team combat.
MAX_TEAM_SIZE = 3
ACTIONS = ("attack", "defend", "special")
CHARACTER_WIDTH = 28          # each character is a 28 x 44 px rectangle standing on the ground
CHARACTER_HEIGHT = 44
# Centre x of each character slot. Slot 0 is the front one, nearest the team's cover,
# so the two sides are mirror images (left x = 1280 - right x).
SLOT_X = {"left": (140, 95, 50), "right": (1140, 1185, 1230)}
# EXP (docs/M6.5_spec_alignment.md). Each attack is settled once, after its last shell, by one of
# two progression systems (characters.PROGRESSIONS):
#   "classic" (the game's): the attacker gets EXP_FOR_HIT if any shell damaged a block or a
#             character, + EXP_FOR_DEFEAT for each enemy character it defeated. Defenders get nothing.
#   "spec" (M6.5, the newer specification's; evaluated and not adopted, kept as an experiment):
#     attacker: 1 EXP per HP of effective character damage (HP really lost, so no EXP for overkill),
#               summed over every shell, + EXP_FOR_DEFEAT for each enemy character it defeated.
#     defender: each enemy character the attack really hit (not shielded) and that is still standing
#               gets DEF x percent // 100 once, by the HP it lost to the whole attack: 120% if over
#               DEFENDER_BONUS_DAMAGE, 150% if 0 or less (damage is at least 1, so that never happens
#               in play), else 100%. A miss or a shielded character gets nothing.
# Both: EXP_FOR_SUPPORT_SPECIAL for Rally, Repair or Field Dressing; nothing for a basic Defend.
PROGRESSION = "classic"       # the system every Battle uses unless it is given another
EXP_FOR_HIT = 10              # classic: the attack damaged at least one enemy block or character
EXP_FOR_DEFEAT = 20           # extra, for each enemy character the attack defeated
EXP_FOR_SUPPORT_SPECIAL = 5   # Rally, Repair or Field Dressing (a basic Defend earns nothing)
DEFENDER_BONUS_DAMAGE = 10    # a defender that lost more HP than this to one attack: +20%
DEFENDER_HARD_HIT_PERCENT = 120
DEFENDER_NO_DAMAGE_PERCENT = 150


def attacker_exp(damage, defeats, hit=None, progression=None):
    """EXP for the character whose attack did `damage` effective HP of damage to enemy characters
    (all shells together) and defeated `defeats` of them. Classic: EXP_FOR_HIT if `hit` (any block
    or character damaged) instead of the damage. progression None: the game's (PROGRESSION)."""
    if (PROGRESSION if progression is None else progression) == "classic":
        return (EXP_FOR_HIT if hit else 0) + EXP_FOR_DEFEAT * defeats
    return damage + EXP_FOR_DEFEAT * defeats


def defender_exp(defense, damage):
    """Spec: EXP for a standing character with DEF `defense` that one attack really hit for `damage`
    HP in all (DEF x 100%, 120% over DEFENDER_BONUS_DAMAGE, 150% at 0 or less), rounded down."""
    if damage <= 0:
        percent = DEFENDER_NO_DAMAGE_PERCENT
    elif damage > DEFENDER_BONUS_DAMAGE:
        percent = DEFENDER_HARD_HIT_PERCENT
    else:
        percent = 100
    return defense * percent // 100
# Cover Guard (M3.2, called Castle Guard until M3.4): while one of a team's characters is
# defending (Defend or Rally), enemy shots do this much less damage to each of that team's
# blocks, rounded down (50 -> 25, 60 -> 30, 75 -> 37). It ends with the Defend, at the
# team's next turn.
CASTLE_GUARD_PERCENT = 50
# Round limit (our safety rule, not a course requirement): a match that reaches the end of
# this many COMPLETE rounds (both teams have acted) without an elimination is a draw.
ROUND_LIMIT = 30
# M4.2-B (approved after the design review in docs/M4.2-B_defend_design_review.md). Both are on
# in the game; a Battle can switch either off (the balance comparison does).
GUARDED_STRIKE = True         # a basic Defend gives Guarded Strike (characters.GUARDED_STRIKE_MULTIPLIER)
ANTI_STALL = True             # a team can't Defend two turns in a row (Rally doesn't count)


def clamp(value, low, high):
    """Keep value inside the range low..high."""
    return max(low, min(high, value))


def other_side(side):
    return "right" if side == "left" else "left"


def direction(side):
    """+1 if this side shoots toward larger x (the left side), -1 otherwise."""
    return 1 if side == "left" else -1


def segment_entry(x0, y0, x1, y1, rect):
    """How far along the straight move from (x0, y0) to (x1, y1) it first touches `rect`
    (left, top, width, height): a fraction from 0 (the start) to 1 (the end), or None if
    the move never touches the rectangle.

    For x, work out the part of the move during which x is inside the rectangle's
    left..right range; do the same for y. The move touches the rectangle exactly when
    those two parts overlap, and it enters where the later of the two parts begins.
    Because the whole move is checked, not only where it ends, a fast shot can't jump
    over a thin target between two steps.
    """
    left, top, width, height = rect
    enter, leave = 0.0, 1.0
    for start, change, low, high in ((x0, x1 - x0, left, left + width),
                                     (y0, y1 - y0, top, top + height)):
        if change == 0:                     # not moving along this axis
            if start < low or start > high:
                return None
            continue
        fraction_a = (low - start) / change
        fraction_b = (high - start) / change
        enter = max(enter, min(fraction_a, fraction_b))
        leave = min(leave, max(fraction_a, fraction_b))
    return enter if enter <= leave else None


class Projectile:
    """A cannonball flying under gravity."""

    def __init__(self, x, y, angle, power, side):
        speed = power * SPEED_PER_POWER
        radians = math.radians(angle)
        self.x = x
        self.y = y
        self.vx = direction(side) * speed * math.cos(radians)
        self.vy = -speed * math.sin(radians)     # negative = upward on screen
        self.side = side                         # the side that fired it
        self.steps = 0
        self.split = None    # M6.3 (Airburst): the speed factors of the shells it splits into, or None
        # M6.4: True for the shell that flies with the cannon's own aim (a plain shot's only shell,
        # a Triple Volley's middle shell, the Airburst shell that keeps its speed). Its landing
        # event says so, and the screen marks where that aim landed. The rules never read it.
        self.center = True

    def step(self):
        """Move forward by one time step DT.

        Gravity first changes the vertical speed, then the position moves with
        the new speed (the "semi-implicit Euler" method). The horizontal speed
        never changes, because there is no wind or air resistance.
        """
        self.vy += GRAVITY * DT
        self.x += self.vx * DT
        self.y += self.vy * DT
        self.steps += 1


class Cannon:
    """A team's fixed cannon. Its angle and power always stay inside the legal limits."""

    def __init__(self, side):
        self.side = side
        self.x, self.y = CANNON_PIVOT[side]
        self._angle = DEFAULT_ANGLE
        self._power = DEFAULT_POWER

    @property
    def angle(self):
        return self._angle

    @property
    def power(self):
        return self._power

    def adjust_angle(self, change):
        self._angle = clamp(self._angle + change, MIN_ANGLE, MAX_ANGLE)

    def adjust_power(self, change):
        self._power = clamp(self._power + change, MIN_POWER, MAX_POWER)

    def fire(self, angle_change=0, power_change=0):
        """Return a new projectile launched from the pivot with the current aim. M6.3: a Triple
        Volley's side shells change the aim a little; the result is kept inside the legal limits."""
        angle = clamp(self._angle + angle_change, MIN_ANGLE, MAX_ANGLE)
        power = clamp(self._power + power_change, MIN_POWER, MAX_POWER)
        return Projectile(self.x, self.y, angle, power, self.side)


class Team:
    """One side's characters (1 to 3, all different roles) and its cover (castle).

    A character's position in `characters` is its slot number on the battlefield.
    """

    def __init__(self, side, characters, castle):
        if not 1 <= len(characters) <= MAX_TEAM_SIZE:
            raise ValueError(f"a team needs 1 to {MAX_TEAM_SIZE} characters")
        roles = [type(character) for character in characters]
        if len(set(roles)) != len(roles):
            raise ValueError("a team can't have two characters of the same role")
        if any(character.side != side for character in characters):
            raise ValueError("every character must belong to the team's side")
        names = [character.name.casefold() for character in characters]
        if len(set(names)) != len(names):         # M6.5: the log and the screen tell them apart by name
            raise ValueError("two characters of a team can't have the same name")
        self.side = side
        self.characters = tuple(characters)
        self.castle = castle

    def alive_characters(self):
        return [character for character in self.characters if character.is_alive()]

    def has_lost(self):
        """True once every character is defeated (the only way to lose)."""
        return not self.alive_characters()

    def slot_center(self, index):
        """Centre point of the character standing in slot `index`."""
        return (SLOT_X[self.side][index], GROUND_Y - CHARACTER_HEIGHT // 2)

    def character_rect(self, index):
        """(left, top, width, height) of the character in slot `index`: it stands on the ground."""
        center_x, _ = self.slot_center(index)
        return (center_x - CHARACTER_WIDTH // 2, GROUND_Y - CHARACTER_HEIGHT,
                CHARACTER_WIDTH, CHARACTER_HEIGHT)

    def characters_near(self, px, py, radius):
        """Slots of the living characters whose centre is within `radius` of (px, py)."""
        near = []
        for index, character in enumerate(self.characters):
            center_x, center_y = self.slot_center(index)
            if character.is_alive() and math.hypot(center_x - px, center_y - py) <= radius:
                near.append(index)
        return near

    def is_covered(self, index, px, py):
        """True if one of this team's standing blocks is on the straight line from an
        explosion at (px, py) to the centre of the character in slot `index`."""
        center_x, center_y = self.slot_center(index)
        return any(segment_entry(px, py, center_x, center_y, block.rect()) is not None
                   for block in self.castle.alive_blocks())


class Battle:
    """The state and rules of one match: teams, their cover and cannons, whose turn
    it is, the shells in flight and the result.

    Things that happen (an action, a shot fired, an explosion, EXP, a new turn,
    the end of the game, a refused action) are recorded as small dictionaries in
    an event list. main.py collects them once per frame with take_events().
    """

    def __init__(self, roster, layouts=None, first_side="left", guarded_strike=None, anti_stall=None,
                 names=None, progression=None):
        """roster: {"left": [...], "right": [...]} with 1-3 character classes per side,
        e.g. {"left": [Knight, Archer], "right": [Engineer]}.

        names (M6.5): {"left": [...], "right": [...]}, one name per roster entry, in the same order;
        None (or a missing side) names every character after its role. A rematch keeps them.

        progression (M6.5): "classic" or "spec", how EXP is earned and spent; None uses PROGRESSION.

        layouts: {"left": slots, "right": slots}, the cover slots (0-7) each team placed
        blocks on (see castle.layout_problem). None gives both teams DEFAULT_LAYOUT.

        first_side: "left" or "right", the side that moves first in every round.

        guarded_strike, anti_stall: switch the M4.2-B rules on or off for this battle (None
        uses GUARDED_STRIKE / ANTI_STALL).
        """
        self.guarded_strike = GUARDED_STRIKE if guarded_strike is None else guarded_strike
        self.anti_stall = ANTI_STALL if anti_stall is None else anti_stall
        self.progression = PROGRESSION if progression is None else progression
        if self.progression not in PROGRESSIONS:
            raise ValueError(f"progression must be one of {PROGRESSIONS}, not {self.progression!r}")
        if layouts is None:
            layouts = {"left": DEFAULT_LAYOUT, "right": DEFAULT_LAYOUT}
        self._roster = roster
        names = names or {}
        self.names = {side: tuple(names.get(side) or [role.__name__ for role in roster[side]])
                      for side in ("left", "right")}
        for side in ("left", "right"):
            if len(self.names[side]) != len(roster[side]):
                raise ValueError(f"{side}: give one name for each character")
        self.layouts = {side: tuple(sorted(layouts[side])) for side in ("left", "right")}
        self.first_side = first_side
        self.reset()

    def reset(self, first_side=None):
        """Start a fresh match (also used for a rematch). Characters and cover are created
        anew from the same roster and layouts, so HP, EXP, levels, cooldowns and every
        block's HP start over.

        first_side: who moves first in the new match; None keeps the current first side.
        """
        if first_side is not None:
            self.first_side = first_side
        if self.first_side not in ("left", "right"):
            raise ValueError(f"first_side must be 'left' or 'right', not {self.first_side!r}")
        self.castles = {side: Castle(side, self.layouts[side]) for side in ("left", "right")}
        self.cannons = {"left": Cannon("left"), "right": Cannon("right")}
        self.teams = {}
        for side in ("left", "right"):
            characters = [role(name, side, self.progression)
                          for role, name in zip(self._roster[side], self.names[side])]
            self.teams[side] = Team(side, characters, self.castles[side])
        self.round_number = 1
        self.active_side = self.first_side
        self.projectiles = []           # M6.3: the shells of the attack in flight, in the order fired
        self._shooter = None            # the character who fired them
        self._shot_damage = None        # the ShotDamage of the attack (every shell hits this hard)
        self._attack_hit = False        # did a shell of this attack damage a block or a character?
        self._attack_damage = {}        # M6.5: slot -> effective HP each enemy hit lost to this attack
        self._attack_defeats = 0        # enemy characters this attack has defeated
        self.winner = None              # None while playing, then "left", "right" or "draw"
        # Why the match ended: "elimination", "both_lost" or "timeout" (the round limit);
        # None while playing.
        self.end_reason = None
        self._defended_last_turn = {"left": False, "right": False}   # for the anti-stall rule
        self._events = []

    def is_over(self):
        return self.winner is not None

    @property
    def projectile(self):
        """The first shell still flying, or None. Read-only: kept from before M6.3, when an attack
        had exactly one shell, so "battle.projectile is None" still means "nothing is flying"."""
        return self.projectiles[0] if self.projectiles else None

    def can_fire(self):
        """True when the active side may act: no shell is flying and the game isn't over."""
        return not self.is_over() and not self.projectiles

    # ----- acting --------------------------------------------------------------------

    def perform_action(self, actor_index, action):
        """The active team's character in slot `actor_index` does `action`.

        action is "attack", "defend" or "special". Attack (and a special that fires:
        Power Shot, Triple Volley, Airburst) fires the active cannon with its current aim; the
        turn ends when its last shell has landed. Defend, Rally, Repair and Field Dressing end
        the turn at once.
        Returns True if the action was carried out. If it isn't allowed, returns
        False, records an "invalid" event with the reason, and changes nothing else.
        """
        reason = self.why_not_allowed(actor_index, action)
        if reason is not None:
            self._events.append({"type": "invalid", "reason": reason})
            return False

        team = self.teams[self.active_side]
        actor = team.characters[actor_index]
        self._events.append({**self._who(actor_index), "type": "action", "action": action})
        self._defended_last_turn[self.active_side] = action == "defend"
        if action == "attack":
            shot = actor.attack_shot()                 # ATK x 1.25 if its Guarded Strike is ready
            if actor.guarded_strike_ready:
                actor.use_guarded_strike()
                self._events.append({**self._who(actor_index), "type": "guard_used"})
            self._launch(actor, shot)
        elif action == "defend":
            actor.defend()
            if self.guarded_strike:                    # M4.2-B: a stronger Attack next turn
                actor.grant_guarded_strike()
                self._events.append({**self._who(actor_index), "type": "guard_granted"})
            self._finish_turn(actor, 0)
        else:
            # Each role's use_special() does something different (polymorphism):
            # Rally makes the team defend, Repair fixes the cover, Field Dressing heals,
            # Power Shot, Triple Volley and Airburst return a shot for the cannon to fire.
            actor.start_cooldown()
            hp_before = [character.hp for character in team.characters]
            cover_before = team.castle.total_hp()
            message, shot = actor.use_special(team)
            self._events.append({**self._who(actor_index), "type": "special",
                                 "special": actor.SPECIAL_NAME, "message": message})
            for slot, (character, hp) in enumerate(zip(team.characters, hp_before)):
                if character.hp > hp:                  # M6.3: who was healed, for main.py
                    self._events.append({**self._who(slot), "type": "heal", "amount": character.hp - hp,
                                         "hp": character.hp, "max_hp": character.max_hp})
            if team.castle.total_hp() > cover_before:  # M6.5: a repair, for the match log
                self._events.append({**self._who(actor_index), "type": "repair",
                                     "amount": team.castle.total_hp() - cover_before})
            if shot is not None:
                self._launch(actor, shot)
            else:
                self._finish_turn(actor, EXP_FOR_SUPPORT_SPECIAL, "support")
        return True

    def _who(self, slot, side=None):
        """M6.5: the keys every event about one character has. "slot" and "role" say who it is
        (main.py finds the character by its slot); "name" is only for people to read."""
        side = self.active_side if side is None else side
        character = self.teams[side].characters[slot]
        return {"side": side, "slot": slot, "name": character.name, "role": character.role}

    def castle_guarded(self, side):
        """Cover Guard: True while one of `side`'s living characters is defending (Defend
        or Rally). Enemy shots then do CASTLE_GUARD_PERCENT less damage to its blocks."""
        return any(character.is_defending for character in self.teams[side].alive_characters())

    def why_not_allowed(self, actor_index, action):
        """None if the action may be performed now, otherwise the reason it can't.

        Only asks: nothing changes. The interface uses it to grey out buttons.
        """
        if not self.can_fire():
            return "wait: a shot is in the air or the game is over"
        team = self.teams[self.active_side]
        if not 0 <= actor_index < len(team.characters):
            return "there is no character in that slot"
        actor = team.characters[actor_index]
        if not actor.is_alive():
            return f"{actor.name} has been defeated and can't act"
        if action not in ACTIONS:
            return f"unknown action {action!r}"
        if action == "defend" and self.anti_stall and self._defended_last_turn[self.active_side]:
            return "your team defended last turn: DEFEND can't be used two turns in a row"
        if action == "special":
            return actor.special_blocked_reason(team)   # None if the special is available
        return None

    # ----- flight and explosions ------------------------------------------------

    def update(self):
        """Advance every shell in flight by one physics step. main.py calls this once per frame.

        M6.3: the shells move one after another, in the order they were fired. A shell that
        touches something explodes at once, so a later shell can already fly through a block an
        earlier shell destroyed in this frame. A shell that touched nothing and has just started
        to come down splits, if it is an Airburst shell. When the last shell has landed, the
        attack is over (_end_attack).
        """
        if not self.projectiles:
            return
        for shell in list(self.projectiles):        # a copy: shells are removed and added below
            start = (shell.x, shell.y)
            rising = shell.vy < 0
            shell.step()
            impact = self._find_impact(shell, *start)
            if impact is None and shell.steps >= MAX_STEPS:
                impact = ("timeout", shell.x, shell.y, None)
            if impact is not None:
                self.projectiles.remove(shell)
                self._explode(shell, impact)
            elif shell.split is not None and rising and shell.vy >= 0:
                self._split(shell)
        if not self.projectiles:
            self._end_attack()

    def take_events(self):
        """Return everything that happened since the last call, and empty the list."""
        events = self._events
        self._events = []
        return events

    def check_winner(self):
        """Set and return the winner if a team has been eliminated.

        Both teams are checked together: if both have lost, the result is a draw
        (docs/M0_design.md §2.4, rule 1).
        """
        left_lost = self.teams["left"].has_lost()
        right_lost = self.teams["right"].has_lost()
        if left_lost and right_lost:
            self.winner, self.end_reason = "draw", "both_lost"
        elif left_lost or right_lost:
            self.winner, self.end_reason = ("right" if left_lost else "left"), "elimination"
        return self.winner

    def _launch(self, shooter, shot_damage):
        """Fire the active cannon for `shooter`, the character whose stats the shot uses.

        M6.3: one shell for each entry of shot_damage.spread, all leaving the muzzle together,
        each with the cannon's aim changed by that entry and kept inside the legal limits (so near
        a limit two shells can share a path). A splitting shot's shell is marked with its split.
        """
        cannon = self.cannons[self.active_side]
        self.projectiles = []
        for angle_change, power_change in shot_damage.spread:
            shell = cannon.fire(angle_change, power_change)
            shell.split = shot_damage.split
            shell.center = (angle_change, power_change) == (0, 0)     # M6.4: fired with the aim itself
            self.projectiles.append(shell)
        self._shooter = shooter
        self._shot_damage = shot_damage
        self._attack_hit = False
        self._attack_damage = {}
        self._attack_defeats = 0
        self._events.append({"type": "fire", "side": self.active_side, "shells": len(self.projectiles),
                             "angle": cannon.angle, "power": cannon.power})   # M6.5: the aim, for the log

    def _split(self, shell):
        """Airburst (M6.3): `shell` becomes one small shell per speed factor in shell.split, at its
        place and in its place in the list. Each keeps its vertical speed and its flight time and
        multiplies its horizontal speed by the factor. The marked shell itself is gone."""
        small_shells = []
        for factor in shell.split:
            small = copy.copy(shell)                # the same position, speeds, side and steps
            small.vx = shell.vx * factor
            small.split = None                      # small shells never split again
            small.center = shell.center and factor == 1     # M6.4: it keeps the aim's own path
            small_shells.append(small)
        index = self.projectiles.index(shell)
        self.projectiles[index:index + 1] = small_shells
        self._events.append({"type": "split", "side": shell.side, "x": shell.x, "y": shell.y,
                             "shells": len(small_shells)})

    def _find_impact(self, shot, x0, y0):
        """What the shot touched first while moving from (x0, y0) to where it is now:
        (kind, x, y, slot), with kind "block", "character", "ground" or "offscreen" and
        slot the character's slot for a character hit, or None if it touched nothing.

        Only the ENEMY blocks and characters are checked, so a shot flies straight
        through its own side (no friendly fire). (x, y) is the exact point where the
        shot first touched the thing it hit; ties go to the earlier kind in that list.
        """
        touches = self._touches(other_side(shot.side), x0, y0, shot.x, shot.y)
        if not touches:
            return None
        fraction, _, kind, number = touches[0]
        x, y = self._touch_point(x0, y0, shot.x, shot.y, fraction, kind)
        return (kind, x, y, number if kind == "character" else None)

    def _touches(self, enemy_side, x0, y0, x1, y1):
        """Everything of `enemy_side` that the straight move from (x0, y0) to (x1, y1)
        touches, nearest first: (fraction of the move, order, kind, number), where number
        is the block's index in castle.blocks or the character's slot. The ground and the
        edge of the field are included too; order breaks ties (blocks first)."""
        enemy = self.teams[enemy_side]
        touches = []
        for index, block in enumerate(enemy.castle.blocks):
            if not block.is_destroyed():
                fraction = segment_entry(x0, y0, x1, y1, block.rect())
                if fraction is not None:
                    touches.append((fraction, 0, "block", index))
        for index, character in enumerate(enemy.characters):
            if character.is_alive():
                fraction = segment_entry(x0, y0, x1, y1, enemy.character_rect(index))
                if fraction is not None:
                    touches.append((fraction, 1, "character", index))
        if y1 >= GROUND_Y:
            touches.append(((GROUND_Y - y0) / (y1 - y0), 2, "ground", None))
        if x1 < 0 or x1 > FIELD_WIDTH:
            edge = 0 if x1 < 0 else FIELD_WIDTH
            touches.append(((edge - x0) / (x1 - x0), 3, "offscreen", None))
        touches.sort(key=lambda touch: touch[:2])
        return touches

    @staticmethod
    def _touch_point(x0, y0, x1, y1, fraction, kind):
        """The point `fraction` of the way along the move (on the ground surface for "ground")."""
        x = x0 + fraction * (x1 - x0)
        y = GROUND_Y if kind == "ground" else y0 + fraction * (y1 - y0)
        return x, y

    def path_contacts(self, side, angle, power):
        """A planning aid for the computer player (ai.py); it changes nothing.

        Flies a shot from `side`'s cannon with this aim as if it could pass through
        everything, and returns what its path touches, in order: (kind, number, x, y) for
        each enemy block ("block", its index in castle.blocks) and living enemy character
        ("character", its slot), ending with ("ground" or "offscreen", None, x, y) where
        the path ends. The first entry is exactly what a real shot with this aim would hit
        now; the later ones are what it would hit if the things before them were gone.
        """
        cannon = self.cannons[side]
        shot = Projectile(cannon.x, cannon.y, clamp(angle, MIN_ANGLE, MAX_ANGLE),
                          clamp(power, MIN_POWER, MAX_POWER), side)
        contacts, listed = [], set()
        for _ in range(MAX_STEPS):
            x0, y0 = shot.x, shot.y
            shot.step()
            for fraction, _, kind, number in self._touches(other_side(side), x0, y0, shot.x, shot.y):
                x, y = self._touch_point(x0, y0, shot.x, shot.y, fraction, kind)
                if kind in ("ground", "offscreen"):
                    contacts.append((kind, None, x, y))
                    return contacts
                if (kind, number) not in listed:
                    listed.add((kind, number))
                    contacts.append((kind, number, x, y))
        contacts.append(("timeout", None, shot.x, shot.y))
        return contacts

    def preview_path(self, side, steps, every):
        """Read-only (M6.2, Classic Aim's path dots): where a shot from `side`'s cannon, with its
        current aim, would be after every `every` physics steps during its first `steps` steps.

        It moves a new Projectile with the same step() a real shot uses and checks each move with
        the same _touches() a real shot uses, and it stops before the first move that touches
        anything, so no point lies past an impact. Nothing is fired: no event is recorded and
        the cannons, teams, cover and turn are not changed.
        """
        shot = self.cannons[side].fire()            # a new Projectile; the Battle never sees it
        points = []
        for step in range(1, steps + 1):
            x0, y0 = shot.x, shot.y
            shot.step()
            if self._touches(other_side(side), x0, y0, shot.x, shot.y):
                break
            if step % every == 0:
                points.append((shot.x, shot.y))
        return points

    def _explode(self, shell, impact):
        """Apply one landed shell's explosion (or miss). The attack goes on until its last shell
        has landed (_end_attack); this only notes whether the shell hit and what it defeated.

        Everything the explosion depends on is read once, at the moment of impact and
        before anything is damaged: Cover Guard, which characters the blast reaches,
        and which of them a standing block shields. So a block that this explosion
        destroys still shields the characters behind it from this explosion.
        """
        kind, x, y, target_slot = impact
        shooter, shot_damage = self._shooter, self._shot_damage
        enemy = other_side(shell.side)
        team = self.teams[enemy]

        if kind in ("offscreen", "timeout"):
            self._events.append({"type": "miss", "side": other_side(enemy),
                                 "reason": kind, "x": x, "y": y, "center": shell.center})
            return

        radius = BLAST_RADIUS if shot_damage.blast_radius is None else shot_damage.blast_radius
        guarded = self.castle_guarded(enemy)
        in_blast = team.characters_near(x, y, radius)
        if target_slot is not None and target_slot not in in_blast:
            in_blast.append(target_slot)            # a direct hit always counts
        # A directly hit character is never shielded: the shot reached it.
        covered = [i for i in in_blast if i != target_slot and team.is_covered(i, x, y)]

        block_damage = shot_damage.block_damage
        if guarded:
            block_damage = block_damage * (100 - CASTLE_GUARD_PERCENT) // 100
        blocks_hit, damage = team.castle.apply_blast(x, y, radius, block_damage)
        characters_hit = []
        for index in sorted(in_blast):
            if index in covered:
                continue
            target = team.characters[index]
            # take_hit returns the HP really lost (never more than it had): the effective damage.
            lost = target.take_hit(shooter, shot_damage.multiplier, shot_damage.ignores_def)
            characters_hit.append({"name": target.name, "slot": index, "role": target.role,
                                   "damage": lost, "defeated": not target.is_alive(),
                                   "hp": target.hp, "max_hp": target.max_hp})
            self._attack_damage[index] = self._attack_damage.get(index, 0) + lost
        self._events.append({
            "type": "explosion", "side": other_side(enemy), "kind": kind, "x": x, "y": y,
            "radius": radius, "center": shell.center,
            "target": None if target_slot is None else team.characters[target_slot].name,
            "target_slot": target_slot,
            "blocks_hit": blocks_hit, "damage": damage, "guarded": guarded,
            "characters_hit": characters_hit,
            "covered": [team.characters[i].name for i in sorted(covered)],
            "covered_slots": sorted(covered), "covered_roles": [team.characters[i].role for i in sorted(covered)]})
        if blocks_hit > 0 or characters_hit:
            self._attack_hit = True
        # A defeated character can't be hit again, so each defeat is counted once.
        self._attack_defeats += sum(1 for hit in characters_hit if hit["defeated"])

    def _end_attack(self):
        """The last shell of the attack has landed: settle its EXP once for all its shells (see
        attacker_exp and defender_exp, and the progression systems above), then end the turn."""
        shooter = self._shooter
        enemy = self.teams[other_side(shooter.side)]
        exp = attacker_exp(sum(self._attack_damage.values()), self._attack_defeats,
                           self._attack_hit, self.progression)
        # Every defender's award is worked out before anyone's EXP is given (a level-up changes DEF).
        defenders = []
        if self.progression == "spec":
            defenders = [(slot, defender_exp(enemy.characters[slot].defense, damage), damage)
                         for slot, damage in sorted(self._attack_damage.items())
                         if enemy.characters[slot].is_alive()]
        self._shooter = None
        self._shot_damage = None
        self._attack_damage = {}
        self._finish_turn(shooter, exp, "attack", defenders)

    def _give_exp(self, character, slot, amount, source, damage=None):
        """Give `amount` EXP to `character` (in `slot` of its team) and record it: "source" is
        "attack", "defense" or "support"; a defense award also says the HP it lost (`damage`)."""
        levels = character.gain_exp(amount)
        event = {**self._who(slot, character.side), "type": "exp", "amount": amount, "levels": levels,
                 "source": source, "level": character.level, "exp": character.exp,
                 "next": None if character.level == MAX_LEVEL else character.exp_to_next_level(),
                 "hp": character.hp, "max_hp": character.max_hp, "atk": character.atk,
                 "defense": character.defense}
        if damage is not None:
            event["damage"] = damage
        self._events.append(event)

    # ----- turns and rounds ------------------------------------------------------

    def _finish_turn(self, actor, exp, source="attack", defenders=()):
        """After an action has fully resolved: give EXP (the actor's first, as `source`; then each
        defender's: (slot, EXP, HP lost) of the enemy team), then end the game or pass the turn."""
        if exp > 0 and actor.is_alive():
            self._give_exp(actor, self.teams[actor.side].characters.index(actor), exp, source)
        enemy = self.teams[other_side(actor.side)]
        for slot, amount, damage in defenders:
            if amount > 0 and enemy.characters[slot].is_alive():
                self._give_exp(enemy.characters[slot], slot, amount, "defense", damage)
        # The turn is over: a Guarded Strike offered in it and not used is dropped (M4.2-B).
        for slot, character in enumerate(self.teams[self.active_side].characters):
            if character.expire_guarded_strike() and character.is_alive():
                self._events.append({**self._who(slot), "type": "guard_expired"})

        # An elimination always comes first, even on the last turn of the last round.
        if self.check_winner() is not None:
            self._events.append({"type": "game_over", "winner": self.winner, "reason": self.end_reason})
            return

        # The round is complete when the turn would go back to the side that moves first.
        round_complete = other_side(self.active_side) == self.first_side
        if round_complete and self.round_number >= ROUND_LIMIT:
            self.winner, self.end_reason = "draw", "timeout"
            self._events.append({"type": "game_over", "winner": self.winner, "reason": self.end_reason})
            return

        self.active_side = other_side(self.active_side)
        if round_complete:
            self._start_round()
        self._start_turn(self.active_side)
        self._events.append({"type": "turn", "side": self.active_side})

    def _start_round(self):
        """A new round (the first side is to move again): count it and tick every
        character's cooldown once. So cooldowns count rounds, never single turns."""
        self.round_number += 1
        for team in self.teams.values():
            for character in team.characters:
                character.tick_cooldown()
        self._events.append({"type": "round", "number": self.round_number})

    def _start_turn(self, side):
        """The start of a team's turn: its Defend (and Rally) from last turn ends now, and
        a Guarded Strike from that Defend becomes ready for this turn.

        So a Defend protects against exactly one enemy action: the turn in between.
        """
        for character in self.teams[side].characters:
            character.clear_defend()
            character.arm_guarded_strike()     # a Guarded Strike from last turn's Defend: usable now
```

### B.3 `characters.py` (474 lines)

```python
"""Characters for Castle Siege: the Character base class and its six roles, Knight, Archer,
Engineer and (M6.3) Gunner, Bombardier and Medic.

The base class holds every rule the roles share: health, damage, healing, defending,
the special-ability cooldown, EXP and levels. Each subclass only sets its own
numbers and its own special ability. Characters never manage the whole battle:
battle.py decides whose turn it is and fires the cannon. This module uses only
the Python standard library (no Pygame), so it can be tested without a window.
"""

MAX_LEVEL = 5
# M6.5: two progression systems (docs/M6.5_spec_alignment.md). The game plays "classic". "spec" is
# the newer specification's system: it was evaluated and not adopted (PM decision), because the
# seeded balance runs found it weakens the Medic and the Bombardier in 1v1. It stays built and
# tested as an experiment.
PROGRESSIONS = ("classic", "spec")
EXP_PER_LEVEL = 30          # classic: the next level needs 30 x the current level (30, 60, 90, 120)
PROMOTION_EXP = 100         # spec: every promotion needs 100 EXP, and those 100 are spent on it
LEVEL_UP_HP = 10            # each level-up: +10 max HP and +10 HP
LEVEL_UP_ATK = 3            #                +3 ATK
LEVEL_UP_DEF = 1            #                +1 DEF
# Guarded Strike (M4.2-B): a basic Defend makes the defender's normal Attack in its team's next
# turn use ATK x 1.25 (then DEF, as usual). Battle decides when it is granted, ready and dropped.
GUARDED_STRIKE_MULTIPLIER = 1.25


def calculate_damage(attack, defense, defending, multiplier=1.0, ignores_def=False):
    """Damage one hit does to a character.

        damage = attack x multiplier (rounded down), minus defense unless ignores_def
        damage = at least 1
        if the target is defending: damage = damage // 2, but still at least 1

    A normal Attack uses multiplier 1.0, so it is simply ATK - DEF. Archer's Power
    Shot uses multiplier 1.5 and ignores DEF. The minimum of 1 means a hit that
    connects always hurts a little. Halving rounds down (21 -> 10).

    The instructor's reference formula is ATK - DEF + a random number from -5 to 10.
    We leave out the random part on purpose: the same hit always does the same
    damage, so it can be tested with exact numbers. (On average the reference
    formula does 2.5 more damage per hit.)
    """
    damage = int(attack * multiplier)
    if not ignores_def:
        damage -= defense
    damage = max(1, damage)
    if defending:
        damage = max(1, damage // 2)
    return damage


class ShotDamage:
    """How hard one cannon shot hits: damage to each cover block in the blast, and
    how its damage to characters is worked out (see calculate_damage).

    M6.3 adds how many shells one shot is (every shell hits this hard):
      blast_radius  the blast of each shell in px; None = the normal blast (battle.BLAST_RADIUS)
      spread        one (angle change, power change) per shell fired at once, from the
                    cannon's aim; a normal shot is the one shell ((0, 0),)
      split         None, or the horizontal speed factors of the small shells each shell
                    splits into when it starts to come down (Airburst)
    """

    def __init__(self, block_damage, multiplier=1.0, ignores_def=False, blast_radius=None,
                 spread=((0, 0),), split=None):
        self.block_damage = block_damage
        self.multiplier = multiplier
        self.ignores_def = ignores_def
        self.blast_radius = blast_radius
        self.spread = spread
        self.split = split


class Character:
    """A fighter with HP, ATK, DEF, EXP and a level.

    Create a Knight, Archer or Engineer rather than a plain Character: the
    subclasses supply the starting numbers and the special ability.
    """

    # Set by each subclass.
    BASE_HP = None
    BASE_ATK = None
    BASE_DEF = None
    BLOCK_DAMAGE = None         # damage to each cover block hit by this character's Attack
    SPECIAL_NAME = None
    SPECIAL_COOLDOWN = 0        # rounds to wait after using the special
    SPECIAL_SHELLS = 0          # M6.3: shells the special fires (0 = it fires nothing: it happens at once)

    def __init__(self, name, side, progression="classic"):
        # M6.5: the name is only what people call it (a player may choose it); what the character
        # can do comes from its class, which `role` names. Nothing decides by the name.
        if progression not in PROGRESSIONS:
            raise ValueError(f"progression must be one of {PROGRESSIONS}, not {progression!r}")
        self.name = name
        self.side = side                       # "left" or "right"
        self.progression = progression         # M6.5: how much EXP a promotion needs (exp_to_next_level)
        # Private values (leading underscore). Other code reads them through the
        # read-only properties below and changes them only through methods, so
        # they can't be set to impossible values such as negative HP.
        self._max_hp = self.BASE_HP
        self._hp = self.BASE_HP
        self._atk = self.BASE_ATK
        self._defense = self.BASE_DEF          # "def" is a Python keyword, so: defense
        self._level = 1
        self._exp = 0
        self._is_defending = False
        self._special_cooldown = 0             # 0 means the special is ready
        # Guarded Strike (M4.2-B): None, "pending" (it defended this turn) or "ready" (its
        # team's turn after the Defend: this turn's Attack is stronger).
        self._guarded_strike = None

    # ----- read-only properties ------------------------------------------------

    @property
    def role(self):
        """The profession, from the class ("Knight", "Medic", ...), whatever the character is called."""
        return type(self).__name__

    @property
    def hp(self):
        return self._hp

    @property
    def max_hp(self):
        return self._max_hp

    @property
    def atk(self):
        return self._atk

    @property
    def defense(self):
        return self._defense

    @property
    def level(self):
        return self._level

    @property
    def exp(self):
        return self._exp

    @property
    def is_defending(self):
        return self._is_defending

    @property
    def special_cooldown(self):
        """Rounds left until the special can be used again (0 = ready)."""
        return self._special_cooldown

    # ----- health and damage ---------------------------------------------------

    def is_alive(self):
        return self._hp > 0

    def take_damage(self, amount):
        """Lose `amount` HP, never going below 0. Returns the HP actually lost."""
        if amount < 0:
            raise ValueError("damage cannot be negative")
        lost = min(amount, self._hp)
        self._hp -= lost
        return lost

    def take_hit(self, attacker, multiplier=1.0, ignores_def=False):
        """Be hit by `attacker`: work out the damage with calculate_damage(), then take it.

        The attacker's current ATK is used, so a level-up makes later hits stronger.
        """
        damage = calculate_damage(attacker.atk, self._defense, self._is_defending,
                                  multiplier, ignores_def)
        return self.take_damage(damage)

    def heal(self, amount):
        """Regain up to `amount` HP, never above max HP (M6.3, Field Dressing). Returns the HP
        actually regained. A defeated character regains nothing: healing never revives."""
        if amount < 0:
            raise ValueError("healing cannot be negative")
        if not self.is_alive():
            return 0
        gained = min(amount, self._max_hp - self._hp)
        self._hp += gained
        return gained

    def attack_shot(self):
        """The cannon shot this character fires with a normal Attack: ATK x 1.25 while its
        Guarded Strike is ready (M4.2-B). Block damage never changes."""
        if self.guarded_strike_ready:
            return ShotDamage(self.BLOCK_DAMAGE, GUARDED_STRIKE_MULTIPLIER)
        return ShotDamage(self.BLOCK_DAMAGE)

    # ----- Guarded Strike (M4.2-B) -----------------------------------------------------

    @property
    def guarded_strike_pending(self):
        """True from its Defend until its team's next turn starts."""
        return self._guarded_strike == "pending"

    @property
    def guarded_strike_ready(self):
        """True during its team's next turn after the Defend: its Attack is stronger."""
        return self._guarded_strike == "ready"

    def grant_guarded_strike(self):
        """A basic Defend: the bonus waits for the team's next turn. Never more than one."""
        self._guarded_strike = "pending"

    def arm_guarded_strike(self):
        """The team's next turn starts: a waiting bonus can be used now."""
        if self._guarded_strike == "pending":
            self._guarded_strike = "ready"

    def use_guarded_strike(self):
        """Its stronger Attack has been fired: the bonus is used up."""
        self._guarded_strike = None

    def expire_guarded_strike(self):
        """The end of a turn: a ready bonus that wasn't used is dropped (returns True then).
        One granted this turn waits for the next."""
        if self._guarded_strike == "ready":
            self._guarded_strike = None
            return True
        return False

    # ----- defending -----------------------------------------------------------

    def defend(self):
        self._is_defending = True

    def clear_defend(self):
        self._is_defending = False

    # ----- special ability cooldown ----------------------------------------------

    def special_ready(self):
        return self._special_cooldown == 0

    def start_cooldown(self):
        """Call when the special is used. It can be used again after SPECIAL_COOLDOWN round starts."""
        self._special_cooldown = self.SPECIAL_COOLDOWN

    def tick_cooldown(self):
        """Call once at the start of every round: one round less to wait (never below 0)."""
        self._special_cooldown = max(0, self._special_cooldown - 1)

    def special_blocked_reason(self, team):
        """None if the special may be used now, otherwise a short reason why not.

        Here only the cooldown matters; a subclass can add its own conditions.
        """
        if self._special_cooldown > 0:
            rounds = self._special_cooldown
            plural = "s" if rounds != 1 else ""
            return f"{self.SPECIAL_NAME} is recharging: ready in {rounds} round{plural}"
        return None

    def can_use_special(self, team):
        """True if the special may be used now."""
        return self.special_blocked_reason(team) is None

    def use_special(self, team):
        """Use this character's special ability for `team`. Every subclass replaces this.

        Returns (message, shot): a sentence for the combat log, and a ShotDamage if
        the battle should fire the cannon for this special (None if nothing is fired).
        The battle checks can_use_special() first and starts the cooldown.
        """
        raise NotImplementedError(f"{type(self).__name__} has no special ability")

    # ----- EXP and levels ----------------------------------------------------------

    def exp_to_next_level(self):
        """EXP needed to go from the current level to the next: 30, 60, 90, 120 (classic), or
        always PROMOTION_EXP (spec, M6.5)."""
        if self.progression == "spec":
            return PROMOTION_EXP
        return EXP_PER_LEVEL * self._level

    def gain_exp(self, amount):
        """Add EXP and level up as many times as it allows. Returns the number of levels gained.

        Each promotion spends the EXP it needed and the rest carries over, so with the spec system
        230 EXP at level 1 give two promotions and leave 30.
        A defeated character gains nothing (and so is never revived by a level-up),
        and a character at MAX_LEVEL has nothing left to earn.
        """
        if amount < 0:
            raise ValueError("EXP cannot be negative")
        if not self.is_alive() or self._level == MAX_LEVEL:
            return 0
        self._exp += amount
        levels_gained = 0
        # One big award can be enough for several levels, so keep checking.
        # Leftover EXP carries over to the next level.
        while self._level < MAX_LEVEL and self._exp >= self.exp_to_next_level():
            self._exp -= self.exp_to_next_level()
            self._level_up()
            levels_gained += 1
        if self._level == MAX_LEVEL:
            self._exp = 0                      # nothing more to earn at the top level
        return levels_gained

    def _level_up(self):
        """Private: only gain_exp() calls this, so EXP is the only way to level up."""
        self._level += 1
        self._max_hp += LEVEL_UP_HP
        self._hp += LEVEL_UP_HP                # heals by the same amount, so HP stays <= max HP
        self._atk += LEVEL_UP_ATK
        self._defense += LEVEL_UP_DEF


class Knight(Character):
    """Defensive role: lots of HP and DEF."""
    BASE_HP = 140
    BASE_ATK = 30
    BASE_DEF = 12
    BLOCK_DAMAGE = 50
    SPECIAL_NAME = "Rally"
    SPECIAL_COOLDOWN = 4
    SPECIAL_DESCRIPTION = "All living allies defend until your next turn."

    def use_special(self, team):
        """Rally: every living ally, the Knight included, defends. Nothing is fired."""
        allies = team.alive_characters()
        for ally in allies:
            ally.defend()
        return f"{self.name} uses Rally: {len(allies)} allies are defending.", None


class Archer(Character):
    """Offensive role: the highest ATK, but little HP and DEF."""
    BASE_HP = 90
    BASE_ATK = 40
    BASE_DEF = 4
    BLOCK_DAMAGE = 50
    SPECIAL_NAME = "Power Shot"
    SPECIAL_COOLDOWN = 3
    SPECIAL_SHELLS = 1
    SPECIAL_DESCRIPTION = "Aimed shot: 1.5x ATK, ignores DEF, 75 per block."
    POWER_SHOT_MULTIPLIER = 1.5          # character damage = ATK x 1.5, ignoring DEF
    POWER_SHOT_BLOCK_DAMAGE = 75

    def use_special(self, team):
        """Power Shot: an aimed cannon shot that hits harder. The battle fires it."""
        shot = ShotDamage(self.POWER_SHOT_BLOCK_DAMAGE, self.POWER_SHOT_MULTIPLIER, ignores_def=True)
        return f"{self.name} uses Power Shot!", shot


class Engineer(Character):
    """Support role: balanced stats, can repair the team's cover blocks."""
    BASE_HP = 110
    BASE_ATK = 34
    BASE_DEF = 8
    BLOCK_DAMAGE = 60
    SPECIAL_NAME = "Repair"
    SPECIAL_COOLDOWN = 4
    SPECIAL_DESCRIPTION = "Restores up to 150 HP to damaged cover blocks, most damaged first."
    REPAIR_POOL = 150                    # block HP restored by one Repair, at most
                                         # (75 until M3.2, see docs/M3.2_balance_report.md)

    def special_blocked_reason(self, team):
        """Repair also needs something to repair (a damaged block that still stands)."""
        reason = super().special_blocked_reason(team)
        if reason is None and not team.castle.is_damaged():
            reason = "Repair: nothing to repair (no standing cover block is damaged)"
        return reason

    def use_special(self, team):
        """Repair: up to REPAIR_POOL HP back for the team's damaged blocks (destroyed blocks
        stay destroyed). Nothing is fired."""
        restored = team.castle.repair(self.REPAIR_POOL)
        return f"{self.name} uses Repair: the cover regains {restored} HP.", None


# ----- M6.3: three more roles (docs/M6.3_six_role_design.md, first-round numbers) ---------------

class Gunner(Character):
    """Offensive role: Triple Volley fires three lighter shells at once in a fixed fan, a wider
    chance to hit for less damage per shell."""
    BASE_HP = 115
    BASE_ATK = 35
    BASE_DEF = 7
    BLOCK_DAMAGE = 50
    SPECIAL_NAME = "Triple Volley"
    SPECIAL_COOLDOWN = 3
    SPECIAL_SHELLS = 3
    SPECIAL_DESCRIPTION = "Three shells in a fixed fan: 0.6x ATK, 18 per block each."
    VOLLEY_SPREAD = ((-6, -4), (0, 0), (6, 4))   # (angle, power) change of each shell from the aim
    VOLLEY_MULTIPLIER = 0.60
    VOLLEY_BLOCK_DAMAGE = 18
    VOLLEY_BLAST_RADIUS = 32

    def use_special(self, team):
        """Triple Volley: one shot of three shells, each hitting like a light Attack. The battle fires it."""
        shot = ShotDamage(self.VOLLEY_BLOCK_DAMAGE, self.VOLLEY_MULTIPLIER,
                          blast_radius=self.VOLLEY_BLAST_RADIUS, spread=self.VOLLEY_SPREAD)
        return f"{self.name} uses Triple Volley!", shot


class Bombardier(Character):
    """Offensive role: Airburst fires one marked shell that splits into five small ones at the top
    of its arc, so it can pass over a wall and then spread over the enemy."""
    BASE_HP = 100
    BASE_ATK = 32
    BASE_DEF = 6
    BLOCK_DAMAGE = 50
    SPECIAL_NAME = "Airburst"
    SPECIAL_COOLDOWN = 4
    SPECIAL_SHELLS = 5
    SPECIAL_DESCRIPTION = "Splits into 5 shells at the top: 0.45x ATK, 16 per block each."
    AIRBURST_SPLIT = (0.76, 0.88, 1.00, 1.12, 1.24)   # horizontal speed factor of each small shell
    AIRBURST_MULTIPLIER = 0.45
    AIRBURST_BLOCK_DAMAGE = 16
    AIRBURST_BLAST_RADIUS = 24

    def use_special(self, team):
        """Airburst: one shell that splits; it and each small shell hit like a small shell."""
        shot = ShotDamage(self.AIRBURST_BLOCK_DAMAGE, self.AIRBURST_MULTIPLIER,
                          blast_radius=self.AIRBURST_BLAST_RADIUS, split=self.AIRBURST_SPLIT)
        return f"{self.name} uses Airburst!", shot


class Medic(Character):
    """Support role: Field Dressing heals the living teammate who gains the most HP. The Engineer
    saves the cover; the Medic saves the people."""
    BASE_HP = 105
    BASE_ATK = 28
    BASE_DEF = 6
    BLOCK_DAMAGE = 45
    SPECIAL_NAME = "Field Dressing"
    SPECIAL_COOLDOWN = 4
    SPECIAL_DESCRIPTION = "Heals the ally who gains most: up to 32 HP (24 on itself)."
    ALLY_HEAL = 32                       # HP another living teammate regains, at most
    SELF_HEAL = 24                       # HP the Medic regains when it treats itself, at most

    def heal_amount(self, character):
        """HP `character` would really regain from Field Dressing now (0 if full or defeated)."""
        if not character.is_alive():
            return 0
        limit = self.SELF_HEAL if character is self else self.ALLY_HEAL
        return min(limit, character.max_hp - character.hp)

    def heal_target(self, team):
        """(character, HP it would regain) for the living teammate who would regain the most,
        or None if nobody would regain anything. On a tie another teammate goes before the Medic
        itself, then the earlier slot. The preview (main.py) and the heal use this same choice."""
        best, best_amount = None, 0
        for character in team.characters:              # slot order: on a tie the first one stays ...
            amount = self.heal_amount(character)
            if amount > best_amount or (amount == best_amount and amount > 0 and best is self):
                best, best_amount = character, amount   # ... unless the one kept is the Medic itself
        return None if best is None else (best, best_amount)

    def special_blocked_reason(self, team):
        """Field Dressing also needs someone to heal (a living teammate below full HP)."""
        reason = super().special_blocked_reason(team)
        if reason is None and self.heal_target(team) is None:
            reason = "Field Dressing: nothing to heal (every living ally is at full HP)"
        return reason

    def use_special(self, team):
        """Field Dressing: heal heal_target() by its amount. Nothing is fired. (The battle never
        calls it with nobody to heal, but like Repair it then simply does nothing.)"""
        choice = self.heal_target(team)
        if choice is None:
            return f"{self.name} uses Field Dressing: nobody needs it.", None
        target, amount = choice
        gained = target.heal(amount)
        return f"{self.name} uses Field Dressing: {target.name} +{gained} HP.", None


# The six roles, in the order the team-selection screen shows them.
ARCHETYPES = [Knight, Archer, Engineer, Gunner, Bombardier, Medic]
```

### B.4 `castle.py` (213 lines)

```python
"""Cover blocks for Castle Siege: Block, the cover slots and Castle.

Each team builds its own cover (its "castle") before the battle: up to MAX_BLOCKS
blocks on the SLOT_COUNT fixed slots in front of its characters. layout_problem() is
the one place that decides whether a layout is legal; place_block() and remove_block()
are the placement screen's clicks. Enemy shots hit
the blocks, and a standing block between an explosion and a character shields
that character (battle.py applies that rule). Blocks never decide who wins:
only defeating every enemy character does.

This module uses only the Python standard library, so it can be tested without
opening a Pygame window. Screen coordinates are used throughout: x grows to the
right and y grows DOWN, so a smaller y means higher on the screen.
"""
import math

GROUND_Y = 560          # y of the ground surface
BLOCK_SIZE = 32         # blocks are 32 x 32 pixel squares
BLOCK_HP = 100          # health of a brand-new block
MAX_BLOCKS = 6          # a team may place up to 6 blocks ...
SLOT_COUNT = 8          # ... on its 8 cover slots

# The slots form 4 columns and 2 rows between a team's characters and its cannon.
# x of the left edge of each column, the column next to the team's characters first.
# The right side is the mirror image of the left (x' = 1280 - x - 32).
COLUMN_X = {"left": (172, 204, 236, 268), "right": (1076, 1044, 1012, 980)}
# Slots 0-3 are the bottom row, on the ground (slot 0 next to the characters).
# Slots 4-7 are the raised row: slot 4 sits on top of slot 0, slot 5 on slot 1, ...
RAISED = 4
# The layout the placement screen starts with (and the one tests use when they don't
# say otherwise): the whole bottom row plus two raised blocks next to the characters.
DEFAULT_LAYOUT = (0, 1, 2, 3, 4, 5)


def slot_position(side, slot):
    """Top-left corner (x, y) of cover slot `slot` (0-7) on `side`."""
    column, row = slot % RAISED, slot // RAISED
    return COLUMN_X[side][column], GROUND_Y - (row + 1) * BLOCK_SIZE


def layout_problem(layout):
    """None if `layout` (the slot numbers that get a block) is legal, otherwise the reason.

    Legal: slots 0 to 7, each used once, at most MAX_BLOCKS blocks, and a raised
    block only on top of a block (no block floats in the air when the battle starts).
    """
    slots = list(layout)
    if any(type(slot) is not int or not 0 <= slot < SLOT_COUNT for slot in slots):
        return f"cover slots are numbered 0 to {SLOT_COUNT - 1}"
    if len(set(slots)) != len(slots):
        return "a slot can hold only one block"
    if len(slots) > MAX_BLOCKS:
        return f"a team can place at most {MAX_BLOCKS} blocks"
    if floating_blocks(slots):
        return "a raised block needs a block under it"
    return None


def floating_blocks(slots):
    """The raised slots in `slots` that have no block under them (slot 4 stands on slot 0, ...)."""
    return [slot for slot in slots if slot >= RAISED and slot - RAISED not in slots]


def place_block(layout, slot):
    """A click on the empty slot `slot` of the placement screen (M3.4-B).

    Returns (new layout, None) if the block may go there, or (the unchanged layout, the
    reason) if layout_problem() refuses the result. Layouts are tuples in slot order, so
    the caller's layout is never changed.
    """
    candidate = tuple(sorted(tuple(layout) + (slot,)))
    problem = layout_problem(candidate)
    if problem is not None:
        return tuple(layout), problem
    return candidate, None


def remove_block(layout, slot):
    """A click on the occupied slot `slot` of the placement screen (M3.4-B).

    Removes that block, and then every block left floating (the raised block that was on
    top of it), so a legal layout stays legal (layout_problem).
    Returns (new layout, the slots removed). An empty slot changes nothing.
    """
    remaining = [s for s in layout if s != slot]
    if len(remaining) == len(tuple(layout)):
        return tuple(layout), ()
    while floating_blocks(remaining):         # removing a block can only leave blocks floating
        floating = floating_blocks(remaining)
        remaining = [s for s in remaining if s not in floating]
    removed = tuple(sorted(set(layout) - set(remaining)))
    return tuple(sorted(remaining)), removed


class Block:
    """One square cover block that can be damaged and destroyed."""

    def __init__(self, x, y, size=BLOCK_SIZE, max_hp=BLOCK_HP):
        self.x = x              # top-left corner
        self.y = y
        self.size = size
        self.max_hp = max_hp
        self._hp = max_hp       # private: only changed through take_damage() and restore()

    @property
    def hp(self):
        """Current health (read-only from outside the class)."""
        return self._hp

    def is_destroyed(self):
        return self._hp <= 0

    def center(self):
        return (self.x + self.size / 2, self.y + self.size / 2)

    def rect(self):
        """(left, top, width, height) of the block's square."""
        return (self.x, self.y, self.size, self.size)

    def contains(self, px, py):
        """True if the point (px, py) is inside this block's square."""
        return (self.x <= px < self.x + self.size
                and self.y <= py < self.y + self.size)

    def take_damage(self, amount):
        """Lose up to `amount` HP (never below 0). Returns the damage actually dealt."""
        dealt = min(amount, self._hp)
        self._hp -= dealt
        return dealt

    def restore(self, amount):
        """Regain up to `amount` HP (never above max_hp). Returns the HP actually regained.

        A destroyed block stays destroyed: repairs can't bring it back.
        """
        if self.is_destroyed():
            return 0
        gained = min(amount, self.max_hp - self._hp)
        self._hp += gained
        return gained


class Castle:
    """One team's cover: a full block on each slot of its layout.

    layout: the slot numbers (0-7) that get a block, e.g. (0, 1, 4); see layout_problem().
    The blocks are kept in slot order. A rematch builds a new Castle from the same
    layout, so every block starts at full HP again.
    """

    def __init__(self, side, layout=DEFAULT_LAYOUT):
        problem = layout_problem(layout)
        if problem is not None:
            raise ValueError(problem)
        self.side = side
        self.layout = tuple(sorted(layout))
        self._blocks = [Block(*slot_position(side, slot)) for slot in self.layout]
        self.max_hp = sum(block.max_hp for block in self._blocks)

    @property
    def blocks(self):
        """All blocks, including destroyed ones (a tuple, so callers can't add or remove blocks)."""
        return tuple(self._blocks)

    def alive_blocks(self):
        return [block for block in self._blocks if not block.is_destroyed()]

    def block_at(self, px, py):
        """The surviving block that contains point (px, py), or None.

        Destroyed blocks are ignored, so shots fly straight through the gaps they leave.
        """
        for block in self.alive_blocks():
            if block.contains(px, py):
                return block
        return None

    def apply_blast(self, px, py, radius, damage):
        """Damage every surviving block whose centre is within `radius` of (px, py).

        Returns (number of blocks hit, total damage dealt).
        """
        blocks_hit = 0
        total_damage = 0
        for block in self.alive_blocks():
            center_x, center_y = block.center()
            if math.hypot(center_x - px, center_y - py) <= radius:
                blocks_hit += 1
                total_damage += block.take_damage(damage)
        return blocks_hit, total_damage

    def is_damaged(self):
        """True if some surviving block has lost HP, so a repair would do something."""
        return any(block.hp < block.max_hp for block in self.alive_blocks())

    def repair(self, pool):
        """Share out up to `pool` HP among damaged surviving blocks. Returns the HP restored.

        The most damaged block (lowest HP) is repaired first; for equal HP the lower
        slot number goes first (sorted() keeps the slot order for ties), so the two
        sides are repaired alike. HP that no block needs is lost.
        """
        restored = 0
        for block in sorted(self.alive_blocks(), key=lambda b: b.hp):
            if pool <= 0:
                break
            gained = block.restore(pool)
            pool -= gained
            restored += gained
        return restored

    def total_hp(self):
        return sum(block.hp for block in self._blocks)
```

### B.5 `ai.py` (647 lines)

```python
"""The computer opponent for Player vs AI (Milestone 3.1; cover-aware since M3.4-B).

Before a battle, an AIController places its team's cover (choose_layout). On its turn it:
1. decides whether to Defend. A character below half HP makes that more likely
   (a course requirement), but it never defends two turns in a row, so it keeps
   making progress;
2. otherwise "imagines" shots: it tries aims on a COPY of the battle
   (copy.deepcopy) and looks at what the explosion does there. The copy runs the
   real rules, so this file repeats none of them, and the real battle is not touched;
3. rates every aim it tried (see shot_value):
   - damage: how much closer the shot brings it to winning (enemy HP removed, defeats);
   - cover: how much of the cover that stands between its cannon and a living enemy
     the shot breaks. To find that cover it traces the whole path of each aim that
     ends on a block (Battle.path_contacts): if a living enemy stands behind the
     blocks, those blocks are "in the way" of a shot at that enemy (a route). A block
     that is in nobody's way is worth nothing to break;
   and because it knows its own aiming error, it rates an aim by the average of the
   aims around it that it might really fire (a narrow gap over the cover is worth
   less than a wide one, so a protected enemy makes breaking the cover attractive);
4. picks one of the best aims (Easy picks less carefully), adds its aiming error, and
   carries the plan out with Battle.perform_action(), the method the ATTACK / DEFEND /
   SPECIAL buttons call. So it has to follow every rule a human follows.

M6.3: a special that fires (Power Shot, and now Triple Volley and Airburst: the role's
SPECIAL_SHELLS) is imagined on the copy like an Attack, so the real rules decide how much its
shells are worth. When a Triple Volley or Airburst could be fired, every shooter is also tried at
the aims of the next EXTRA_AIMS best targets, and every option is rated by its average over the
AI's own power error (as expected_score does for targets): a spread of shells is worth having
because a slightly wrong aim still hits. A Medic's Field Dressing is chosen instead when the HP it
restores is worth more than the shot (heal_plan); with nobody hurt it is never chosen.

M6.4: the rules have no chance in them, so an imagined shot always ends the same way. Within one
decision the AIController remembers every shot it has imagined (AIController.imagine), so none is
imagined twice. And thinking_ahead() imagines, one shot per step, the shots the next decision will
ask for: main.py runs a few steps in each frame of the computer's pause, so the decision itself
finds them in the memory and the window keeps answering. Neither rolls dice or changes a score, so
every decision is exactly the one the AI made before.

The difficulty (DIFFICULTY_SETTINGS) changes only these choices and the aiming error,
never the damage, the cooldowns, the cover budget or which actions are allowed. The AI
sees only what a player sees: the battlefield, the HP bars and its own aiming skill.

Only the Python standard library is used: no Pygame and no machine learning.
"""
import copy
import random

from battle import FIELD_WIDTH, MAX_ANGLE, MAX_POWER, MAX_STEPS, MIN_ANGLE, MIN_POWER, clamp, other_side
from castle import MAX_BLOCKS, SLOT_COUNT, place_block
from characters import ARCHETYPES, Engineer, Knight, Medic, calculate_damage

# How each difficulty plays. All of them follow exactly the same game rules.
#   angle_error, power_error  the most the final aim can be off (degrees, power points)
#   top_choices               choose at random among this many of the best options (1 = always the best)
#   special_chance            chance per turn that Rally, Power Shot and Repair are considered at all
#   defend_chance             chance to Defend when every character has at least half its HP
#   hurt_defend_chance        chance to Defend when a character is below half its HP
# Easy aimed with 6 / 8 / 5 until M3.4-B.1. With cover that error was wider than the gap in
# which a shot can reach a character, so even Easy's best aim damaged one only about 4 times in
# 10, and most Easy-vs-Easy 3v3 matches ran out of rounds. 4 / 5 / 4 still misses far more than
# Normal (docs/M0_design.md, "M3.4-B.1 notes").
DIFFICULTY_SETTINGS = {
    "easy": {"angle_error": 4, "power_error": 5, "top_choices": 4,
             "special_chance": 0.25, "defend_chance": 0.10, "hurt_defend_chance": 0.40},
    "normal": {"angle_error": 3, "power_error": 4, "top_choices": 3,
               "special_chance": 0.50, "defend_chance": 0.05, "hurt_defend_chance": 0.50},
    "hard": {"angle_error": 1, "power_error": 2, "top_choices": 1,
             "special_chance": 1.00, "defend_chance": 0.00, "hurt_defend_chance": 0.60},
}

SCAN_ANGLES = (30, 45, 60)       # the aims tried: a low, a middle and a high arc ...
SCAN_POWER_STEP = 2              # ... each with every second power: 100, 98, 96, ...
FALLBACK_AIM = (45, 70)          # used only if no aim at all would help
DEFEAT_BONUS = 0.25              # extra score for each enemy an option would defeat
WIN_BONUS = 10                   # an option that wins the game beats everything else
# Breaking cover pays off one turn later at the earliest (and the enemy may Repair it), so
# opening a shot at an enemy counts half as much as hitting that enemy now.
COVER_WEIGHT = 0.5
TOWER = (0, 4)                   # the AI's cover always starts with these two slots (see choose_layout)
# M6.3: when a Triple Volley or Airburst could be fired, every shooter is also tried at the aims of this
# many more of the best targets (a spread of shells may do best at another aim than one shell).
EXTRA_AIMS = 2


class Plan:
    """One decision: who acts (their slot), what they do, and the aim if the action fires."""

    def __init__(self, actor_index, action, angle=None, power=None, score=0.0,
                 reason="", defensive=False, goal=None):
        self.actor_index = actor_index
        self.action = action            # "attack", "defend" or "special"
        self.angle = angle              # None if the action fires nothing
        self.power = power
        self.score = score              # how much closer to winning (see shot_value())
        self.reason = reason            # a short sentence for the combat log
        self.defensive = defensive      # Defend or Rally
        # What the action is for: "damage" (hit a character), "cover" (break cover in
        # front of one), "defend", "repair", "heal" (M6.3), or None (the fallback aim).
        self.goal = goal

    def fires_a_shot(self):
        return self.angle is not None


# ----- looking ahead on a copy of the battle ---------------------------------------

def aim_cannon(cannon, angle, power):
    """Turn a cannon to (angle, power) with its own methods, which keep the aim legal."""
    cannon.adjust_angle(angle - cannon.angle)
    cannon.adjust_power(power - cannon.power)


def imagine(battle, actor_index, action, angle=None, power=None):
    """Try an action on a copy of the battle and let any shot land.

    Returns (the copy afterwards, the events the action produced). The real battle
    is not changed.
    """
    trial = copy.deepcopy(battle)
    if angle is not None:
        aim_cannon(trial.cannons[trial.active_side], angle, power)
    trial.take_events()                          # forget anything from before this action
    trial.perform_action(actor_index, action)
    for _ in range(MAX_STEPS):                   # every shot lands within MAX_STEPS steps
        if trial.projectile is None:
            break
        trial.update()
    return trial, trial.take_events()


def team_hp(team):
    return sum(character.hp for character in team.characters)


def progress(before, after, side):
    """How much closer `side` is to winning in `after` than in `before` (0 = no progress).

      elimination:  enemy HP removed / enemy HP that was left (+ a bonus per defeat)
      Repair:       our block HP restored / our cover's full HP (more cover protects us)
    """
    enemy = other_side(side)
    score = 0.0
    enemy_hp = team_hp(before.teams[enemy])
    if enemy_hp > 0:
        score += (enemy_hp - team_hp(after.teams[enemy])) / enemy_hp
    defeated = (len(before.teams[enemy].alive_characters())
                - len(after.teams[enemy].alive_characters()))
    score += DEFEAT_BONUS * defeated
    repaired = after.castles[side].total_hp() - before.castles[side].total_hp()
    score += max(0, repaired) / max(1, before.castles[side].max_hp)
    if after.winner == side:
        score += WIN_BONUS
    return score


def heal_value(battle, side, gained):
    """What restoring `gained` HP to one of `side`'s characters is worth (M6.3, Field Dressing), on
    the same scale as progress(): the HP restored / our team's HP left. It is the mirror of the
    damage part of progress() (enemy HP removed / enemy HP left), so the less HP the team has left,
    the more a heal is worth."""
    return gained / max(1, team_hp(battle.teams[side]))


def first_explosion(events):
    """The explosion event of an imagined shot, or None if it flew off the field."""
    for event in events:
        if event["type"] == "explosion":
            return event
    return None


def landed_on_own_half(events, side):
    """True if the imagined shot came down on the shooter's own half of the field."""
    for event in events:
        if event["type"] in ("explosion", "miss"):
            middle = FIELD_WIDTH / 2
            return event["x"] < middle if side == "left" else event["x"] > middle
    return False


def scan_aims(battle, scout_index, imagine_shot=None):
    """Imagine an Attack by the active team's character in `scout_index` at every scan aim.

    Returns [(angle, power, the copy afterwards, its events), ...]. Strong shots come
    first; once a shot comes down on our own half of the field, every weaker shot at
    that angle lands even shorter, so the scan of that angle stops there.
    imagine_shot: the function that imagines one shot (None: imagine). M6.4: an AIController
    passes its own, which remembers the shots of one decision (AIController.imagine).
    """
    return list(scanning(battle, scout_index, imagine_shot))


def scanning(battle, scout_index, imagine_shot=None):
    """scan_aims(), one aim at a time (M6.4): a generator that gives each scanned aim as soon as it
    is imagined, so the work can be spread over several frames (AIController.thinking_ahead)."""
    imagine_shot = imagine_shot or imagine
    side = battle.active_side
    for angle in SCAN_ANGLES:
        for power in range(MAX_POWER, MIN_POWER - 1, -SCAN_POWER_STEP):
            trial, events = imagine_shot(battle, scout_index, "attack", angle, power)
            yield angle, power, trial, events
            if landed_on_own_half(events, side):
                break


# ----- cover: which enemy blocks are in the way of a shot at a living enemy ------------

def hit_value(battle, side, target_slot):
    """What one direct hit on the enemy in `target_slot` would be worth to `side`, on the
    same scale as progress(): its HP removed / the enemy HP left, plus DEFEAT_BONUS if
    the hit would defeat it. The shooter is `side`'s first living character, and the
    target's Defend is ignored, because it ends before the next turn."""
    shooter = battle.teams[side].alive_characters()[0]
    enemy_team = battle.teams[other_side(side)]
    target = enemy_team.characters[target_slot]
    damage = calculate_damage(shooter.atk, target.defense, defending=False)
    value = min(damage, target.hp) / team_hp(enemy_team)
    if damage >= target.hp:
        value += DEFEAT_BONUS
    return value


def find_routes(battle, side, scan):
    """The shots at living enemies that enemy cover is blocking right now.

    For every scanned aim whose shot comes down on an enemy block, the whole path is
    traced (Battle.path_contacts, the same flight and collision code as a real shot).
    If the path reaches a living enemy character behind the blocks, that is a route:
    those blocks are in the way of a shot at that character. Returns
    [(the character's slot, (indices of the blocks in the way, in castle.blocks), the
    route's value = hit_value of that character), ...], one entry per different route.
    """
    routes = {}
    for angle, power, _, events in scan:
        explosion = first_explosion(events)
        if explosion is None or explosion["kind"] != "block":
            continue
        in_the_way = []
        for kind, number, _, _ in battle.path_contacts(side, angle, power):
            if kind == "block":
                in_the_way.append(number)
                continue
            if kind == "character" and (number, tuple(in_the_way)) not in routes:
                routes[(number, tuple(in_the_way))] = hit_value(battle, side, number)
            break                                    # a character, the ground or the edge
    return [(target, blockers, value) for (target, blockers), value in routes.items()]


def cover_value(battle, trial, side, routes):
    """What an imagined shot does to the cover in the way of the routes.

    For each route, the shot removes a share of the HP of the blocks in its way (1 when
    they are all destroyed); that share times the route's value is how far the shot
    opens that route. Returns (the best of those, the target's slot, True if that
    route is now fully open), or (0.0, None, False) if the shot opens nothing.
    A block that stands in no route is worth nothing, however much it is damaged.
    """
    enemy = other_side(side)
    before, after = battle.castles[enemy].blocks, trial.castles[enemy].blocks
    best = (0.0, None, False)
    for target, blockers, value in routes:
        blocking = sum(before[i].hp for i in blockers)
        removed = sum(before[i].hp - after[i].hp for i in blockers)
        if removed > 0 and value * removed / blocking > best[0]:
            best = (value * removed / blocking, target, removed == blocking)
    return best


def shot_value(battle, trial, side, routes):
    """The score of an imagined shot: progress() (character damage, defeats, a win) plus
    COVER_WEIGHT x cover_value() (how far it opens a shot at a living enemy)."""
    return progress(battle, trial, side) + COVER_WEIGHT * cover_value(battle, trial, side, routes)[0]


def describe_shot(battle, trial, events, side, routes):
    """(goal, description) of an imagined shot, for the plan and the combat log:
    ("damage", "the RIGHT Knight"), ("cover", "the cover in front of the RIGHT Knight"),
    or (None, "") for a shot that helps with neither."""
    enemy = other_side(side)
    explosion = first_explosion(events)
    if explosion is not None and explosion["characters_hit"]:
        names = " and ".join(hit["name"] for hit in explosion["characters_hit"])
        return "damage", f"the {enemy.upper()} {names}"
    value, target, _ = cover_value(battle, trial, side, routes)
    if value > 0:
        return "cover", f"the cover in front of the {enemy.upper()} {battle.teams[enemy].characters[target].name}"
    return None, ""


# ----- the controller ------------------------------------------------------------------

class AIController:
    """Plays one team ("right" in Player vs AI) at one difficulty.

    seed: give a number to make its random choices repeatable (the tests do this).
    """

    def __init__(self, side="right", difficulty="normal", seed=None):
        if difficulty not in DIFFICULTY_SETTINGS:
            raise ValueError(f"difficulty must be one of {', '.join(DIFFICULTY_SETTINGS)}")
        self.side = side
        self.difficulty = difficulty
        self.settings = DIFFICULTY_SETTINGS[difficulty]
        self.rng = random.Random(seed)
        self.defended_last_turn = False
        # M6.4: the shots imagined for the decision being made, and the battle they belong to
        # (see imagine): {(slot, action, angle, power): (the copy afterwards, its events)}.
        self.memory = {}
        self.memory_battle = None

    def new_match(self):
        """Call when a new match starts with this controller."""
        self.defended_last_turn = False
        self.forget()

    # ----- M6.4: a memory of imagined shots, and thinking ahead ---------------------------

    def forget(self):
        """Empty the memory of imagined shots: after each decision, and when a match starts again."""
        self.memory = {}
        self.memory_battle = None

    def imagine(self, battle, actor_index, action, angle=None, power=None):
        """imagine(), remembered for one decision. The rules have no chance in them, so the same
        action with the same aim on the same battle always ends the same way: it is imagined once,
        and when it is asked for again the result comes from the memory. The aim is first kept
        inside the cannon's limits (as aim_cannon does), so power 104 and power 100 are one shot.
        Shots imagined on another Battle object are never used."""
        if battle is not self.memory_battle:
            self.forget()
            self.memory_battle = battle
        if angle is not None:
            angle = clamp(angle, MIN_ANGLE, MAX_ANGLE)
            power = clamp(power, MIN_POWER, MAX_POWER)
        key = (actor_index, action, angle, power)
        if key not in self.memory:
            self.memory[key] = imagine(battle, actor_index, action, angle, power)
        return self.memory[key]

    def thinking_ahead(self, battle):
        """Imagine now, one shot per step, the shots the next decision on `battle` will ask for, so
        they are in the memory when choose() asks. A generator: main.py runs a few steps in each
        frame of the computer's pause, so the decision itself takes only a moment and the window
        keeps answering. It rolls no dice and changes nothing else, so the decision is exactly the
        one choose() would make without it.

        The steps: the scan (an attack plan always starts with it); then every option the attack
        plan could rate: the aims of the best targets it may choose from (and FALLBACK_AIM if there
        are none), each living shooter, Attack and a special that fires, at the aim's power and, if
        a Triple Volley or Airburst is ready, at both ends of the power error; then a Repair. The
        dice decide which of these the decision really uses; the others cost only time in which
        the computer was waiting anyway."""
        team = battle.teams[self.side]
        living = [i for i, c in enumerate(team.characters) if c.is_alive()]
        if battle.active_side != self.side or not battle.can_fire() or not living:
            return
        scan = []
        for scanned in scanning(battle, living[0], self.imagine):
            scan.append(scanned)
            yield
        routes = find_routes(battle, self.side, scan)
        targets = self.rank_targets(battle, scan, routes)
        yield
        choices = max(self.settings["top_choices"], EXTRA_AIMS + 1)      # see attack_plan
        aims = [(angle, power) for _, angle, power, _, _ in targets[:choices]] or [FALLBACK_AIM]
        error = self.settings["power_error"]
        changes = (-error, 0, error) if self.spread_ready(battle, living) else (0,)
        for angle, power in aims:
            for index in living:
                for action in self.firing_actions(battle, index, True):
                    for change in changes:
                        self.imagine(battle, index, action, angle, power + change)
                        yield
        for index, character in enumerate(team.characters):             # see repair_plan
            if isinstance(character, Engineer) and battle.why_not_allowed(index, "special") is None:
                self.imagine(battle, index, "special")
                yield

    def spread_ready(self, battle, living):
        """True if one of the living characters (slots) could fire a Triple Volley or an Airburst now."""
        team = battle.teams[self.side]
        return any(team.characters[i].SPECIAL_SHELLS > 1 and battle.why_not_allowed(i, "special") is None
                   for i in living)

    def firing_actions(self, battle, index, use_specials):
        """The actions that fire which slot `index` may choose: Attack, and its special if it fires
        shells, specials are considered this turn and the special is ready."""
        actions = ["attack"]
        character = battle.teams[self.side].characters[index]
        if use_specials and character.SPECIAL_SHELLS > 0 and battle.why_not_allowed(index, "special") is None:
            actions.append("special")
        return actions

    def pick_team(self, size):
        """A legal team for this AI: `size` different roles in random slot order."""
        return self.rng.sample(ARCHETYPES, size)

    def choose_layout(self):
        """This AI's cover for a new battle (M3.4-B): a legal layout of MAX_BLOCKS blocks.

        It always builds a two-block tower on the slots next to its characters (TOWER),
        where enemy shots come down on its front character, then puts each remaining
        block on a random slot where a block is allowed (place_block asks layout_problem,
        the same check as a player's click). It never looks at the enemy's cover.
        """
        layout = ()
        for slot in TOWER:
            layout, _ = place_block(layout, slot)
        while len(layout) < MAX_BLOCKS:
            allowed = [slot for slot in range(SLOT_COUNT) if place_block(layout, slot)[1] is None]
            if not allowed:
                break
            layout, _ = place_block(layout, self.rng.choice(allowed))
        return layout

    # ----- one turn ------------------------------------------------------------------

    def take_turn(self, battle):
        """Choose and carry out this turn's action at once. Returns the Plan, or None if the
        AI may not act now (not its turn, a shot in the air, or the game is over).

        The tests and benchmarks use this. The game (main.py) calls choose() and carry_out()
        separately instead: since M3.4-C it first shows the character running to the cannon,
        and carries out a firing plan only when the character gets there."""
        plan = self.choose(battle)
        if plan is None:
            return None
        return self.carry_out(battle, plan)

    def carry_out(self, battle, plan):
        """Carry out a Plan from choose(): aim the cannon if the plan fires, then call
        Battle.perform_action(), the method the ATTACK / DEFEND / SPECIAL buttons call.
        Returns the plan, or None if the plan is no longer allowed (then nothing changes)."""
        if battle.why_not_allowed(plan.actor_index, plan.action) is not None:
            return None                          # not in play: choose() checked the plan
        if plan.fires_a_shot():
            aim_cannon(battle.cannons[self.side], plan.angle, plan.power)
        battle.perform_action(plan.actor_index, plan.action)
        self.defended_last_turn = plan.defensive
        return plan

    def choose(self, battle):
        """Decide this turn's action without changing the battle (None if it isn't our turn)."""
        if battle.teams is None or battle.active_side != self.side or not battle.can_fire():
            return None
        team = battle.teams[self.side]
        use_specials = self.rng.random() < self.settings["special_chance"]
        if self.wants_to_defend(team):
            plan = self.defensive_plan(battle, use_specials)
            if battle.why_not_allowed(plan.actor_index, plan.action) is not None:
                # M4.2-B: Defend is refused right after the team's own Defend (anti-stall).
                # The AI never plans that itself; a new controller mid-match might.
                plan = self.attack_plan(battle, use_specials)
        else:
            plan = self.attack_plan(battle, use_specials)
        if battle.why_not_allowed(plan.actor_index, plan.action) is not None:
            plan = self.safety_plan(battle)          # it should never be needed
        self.forget()                                # M6.4: the memory served this decision only
        return plan

    def safety_plan(self, battle):
        """A plan the Battle is sure to accept, for when the chosen one was refused.

        Defend by the first living character if Defend is allowed; otherwise (since M4.2-B the
        anti-stall rule forbids a Defend right after the team's own Defend) a normal Attack
        with FALLBACK_AIM by the first living character. Both are checked with
        Battle.why_not_allowed; on our turn a living character may always Attack, so this
        always finds a plan and the turn can't get stuck."""
        for index, character in enumerate(battle.teams[self.side].characters):
            if not character.is_alive():
                continue
            why = "the planned action was not allowed"
            if battle.why_not_allowed(index, "defend") is None:
                return Plan(index, "defend", defensive=True, goal="defend",
                            reason=f"{character.name} defends (safety net: {why})")
            if battle.why_not_allowed(index, "attack") is None:
                angle, power = FALLBACK_AIM
                return Plan(index, "attack", angle, power,
                            reason=f"{character.name} attacks (safety net: {why})")
        return None                                   # not our turn after all (choose() checked)

    def wants_to_defend(self, team):
        """Roll the dice for a defensive turn.

        A character below half its HP makes defending more likely. Never two
        defensive turns in a row, so the AI can't stall the game.
        """
        if self.defended_last_turn:
            return False
        hurt = any(character.hp * 2 < character.max_hp for character in team.alive_characters())
        chance = self.settings["hurt_defend_chance"] if hurt else self.settings["defend_chance"]
        return self.rng.random() < chance

    def defensive_plan(self, battle, use_specials):
        """Rally if the Knight can protect two or more allies, otherwise the weakest character defends."""
        team = battle.teams[self.side]
        living = [(i, c) for i, c in enumerate(team.characters) if c.is_alive()]
        weakest_index, weakest = min(living, key=lambda pair: pair[1].hp / pair[1].max_hp)
        hurt = weakest.hp * 2 < weakest.max_hp
        if use_specials and len(living) >= 2:
            for index, character in living:
                if isinstance(character, Knight) and battle.why_not_allowed(index, "special") is None:
                    why = f"{weakest.name} is below half HP, so " if hurt else ""
                    return Plan(index, "special", defensive=True, goal="defend",
                                reason=f"{why}{character.name} uses Rally to protect the team")
        reason = f"{weakest.name} is below half HP, so it defends" if hurt else f"{weakest.name} defends"
        return Plan(weakest_index, "defend", reason=reason, defensive=True, goal="defend")

    def attack_plan(self, battle, use_specials):
        """Pick a target (a character, or the cover in front of one), the character (and
        Attack or a special that fires) to fire at it, then add the aiming error. A Repair or
        (M6.3) a Field Dressing is chosen instead if it would be worth more.

        M6.3: if a Triple Volley or Airburst could be fired this turn, every shooter is also tried
        at the aims of up to EXTRA_AIMS more of the best targets, every option is rated by its
        average over this AI's power error (option_value), and the best (shooter, action, aim) is
        chosen. Otherwise only the chosen target's aim is tried, exactly as before."""
        team = battle.teams[self.side]
        living = [i for i, c in enumerate(team.characters) if c.is_alive()]
        scan = scan_aims(battle, living[0], self.imagine)
        routes = find_routes(battle, self.side, scan)
        targets = self.rank_targets(battle, scan, routes)
        if targets:
            _, angle, power, description, goal = self.rng.choice(targets[:self.settings["top_choices"]])
        else:
            (angle, power), goal = FALLBACK_AIM, None
            description = f"the {other_side(self.side).upper()} side"

        aims = [(angle, power, description, goal)]
        spread_ready = self.spread_ready(battle, living)
        if use_specials and spread_ready:                 # M6.3: a few more aims for the shells to try
            for _, other_angle, other_power, other_description, other_goal in targets:
                if len(aims) > EXTRA_AIMS:
                    break
                if (other_angle, other_power) != (angle, power):
                    aims.append((other_angle, other_power, other_description, other_goal))

        shooters = []                                  # (score, slot, action, aim)
        for option in aims:
            for index in living:
                for action in self.firing_actions(battle, index, use_specials):
                    value = self.option_value(battle, routes, index, action, option[0], option[1],
                                              averaged=use_specials and spread_ready)
                    shooters.append((value, index, action, option))
        shooters.sort(key=lambda option: option[0], reverse=True)    # stable: ties keep aim and slot order
        score, index, action, (angle, power, description, goal) = self.rng.choice(
            shooters[:self.settings["top_choices"]])
        character = team.characters[index]
        verb = f"uses {character.SPECIAL_NAME} on" if action == "special" else "attacks"
        plan = Plan(index, action, angle, power, score, f"{character.name} {verb} {description}", goal=goal)

        if use_specials:
            best = plan
            for support in (self.repair_plan(battle), self.heal_plan(battle)):
                if support is not None and support.score > best.score:
                    best = support
            if best is not plan:
                return best
        return self.with_aiming_error(plan)

    def option_value(self, battle, routes, index, action, angle, power, averaged):
        """shot_value() of `action` by slot `index` fired at (angle, power), imagined on a copy.

        averaged (M6.3, only when a Triple Volley or Airburst could be fired): the average at the
        power itself and at the two ends of this AI's power error (the most its real shot can be
        off), so an option that still does well when the aim is a little off is rated higher.
        Three tries, not every power in between, keep the extra thinking time small."""
        if not averaged:
            trial, _ = self.imagine(battle, index, action, angle, power)
            return shot_value(battle, trial, self.side, routes)
        error = self.settings["power_error"]
        values = []
        for change in (-error, 0, error):
            trial, _ = self.imagine(battle, index, action, angle, clamp(power + change, MIN_POWER, MAX_POWER))
            values.append(shot_value(battle, trial, self.side, routes))
        return sum(values) / len(values)

    def find_targets(self, battle, scout_index):
        """What the active team can usefully aim at, best first (see rank_targets)."""
        scan = scan_aims(battle, scout_index)
        return self.rank_targets(battle, scan, find_routes(battle, battle.active_side, scan))

    def rank_targets(self, battle, scan, routes):
        """Turn a scan into a list of targets, best first.

        Returns [(expected score, angle, power, description, goal), ...] with one entry
        for each different target: a character (or several) a shot hits, or the cover
        in front of a character. Shots that help with neither are left out. For each
        target the aim with the best expected score is kept (see expected_score).
        """
        side = battle.active_side
        scores, labels = {}, {}
        for angle, power, trial, events in scan:
            scores[(angle, power)] = shot_value(battle, trial, side, routes)
            labels[(angle, power)] = describe_shot(battle, trial, events, side, routes)
        best = {}
        for (angle, power), score in scores.items():
            goal, description = labels[(angle, power)]
            if score <= 0 or goal is None:
                continue
            expected = self.expected_score(scores, angle, power)
            if description not in best or expected > best[description][0]:
                best[description] = (expected, angle, power, description, goal)
        return sorted(best.values(), key=lambda target: target[0], reverse=True)

    def expected_score(self, scores, angle, power):
        """The average score of the scanned aims this AI may really fire when it aims at
        (angle, power): the same angle, with every scanned power within its power error
        (clamped to the cannon's limits, like the error itself). Aims that weren't scanned
        land on our own half and score 0. So a wide gap scores higher than a narrow one,
        and the less accurate the AI, the more it values wide targets such as cover."""
        steps = self.settings["power_error"] // SCAN_POWER_STEP
        values = [scores.get((angle, clamp(power + k * SCAN_POWER_STEP, MIN_POWER, MAX_POWER)), 0.0)
                  for k in range(-steps, steps + 1)]
        return sum(values) / len(values)

    def repair_plan(self, battle):
        """A Repair by a living Engineer whose special is ready, or None."""
        team = battle.teams[self.side]
        for index, character in enumerate(team.characters):
            if isinstance(character, Engineer) and battle.why_not_allowed(index, "special") is None:
                trial, _ = self.imagine(battle, index, "special")
                castle = battle.castles[self.side]
                missing = castle.max_hp - castle.total_hp()
                return Plan(index, "special", score=progress(battle, trial, self.side), goal="repair",
                            reason=f"{character.name} uses Repair ({missing} cover HP missing)")
        return None

    def heal_plan(self, battle):
        """A Field Dressing by a living Medic whose special is ready (M6.3), or None. Its score is
        heal_value() of the HP it would really restore, to the same target the heal will choose
        (Medic.heal_target). With nobody hurt the special is refused, so this is None."""
        team = battle.teams[self.side]
        for index, character in enumerate(team.characters):
            if isinstance(character, Medic) and battle.why_not_allowed(index, "special") is None:
                target, amount = character.heal_target(team)
                return Plan(index, "special", score=heal_value(battle, self.side, amount), goal="heal",
                            reason=f"{character.name} uses Field Dressing on {target.name} (+{amount} HP)")
        return None

    def with_aiming_error(self, plan):
        """Add a random error to the plan's aim, kept within the cannon's legal limits."""
        if plan.fires_a_shot():
            angle_error, power_error = self.settings["angle_error"], self.settings["power_error"]
            plan.angle = clamp(plan.angle + self.rng.randint(-angle_error, angle_error), MIN_ANGLE, MAX_ANGLE)
            plan.power = clamp(plan.power + self.rng.randint(-power_error, power_error), MIN_POWER, MAX_POWER)
        return plan
```

### B.6 `animation.py` (130 lines)

```python
"""The run to the cannon (M3.4-C): an attacking character runs to its team's cannon, fires
it and runs back. This is a visual effect only.

Each team has one shared cannon. When a character attacks (ATTACK, or a special that fires:
Power Shot, Triple Volley, Airburst), main.py does not fire straight away. A CannonRun goes through four states:

    IDLE -> RUN_TO_CANNON -> FIRE -> RETURN_TO_SLOT -> IDLE

step() advances the run one frame and returns True on exactly one frame: the one on which
the character reaches the cannon. main.py fires the real shot then, with Battle.perform_action(),
so the shot is fired once, at the moment it is drawn leaving the cannon.

A CannonRun never touches the Battle. The Battle keeps every character in its slot, so hit
boxes, collisions, damage and turns never depend on where the runner is drawn. The Battle
also still decides when the turn ends: when the shot lands. While a run is going, main.py
ignores combat input and the computer waits.

Like the rule modules, this file uses only the Python standard library (no Pygame), so it
can be tested without opening a window.
"""
from battle import CANNON_PIVOT, direction

IDLE = "idle"
RUN_TO_CANNON = "run to cannon"
FIRE = "fire"
RETURN_TO_SLOT = "return to slot"

# Frame counts at 60 FPS, the same frames the Battle moves a shot in.
RUN_FRAMES = 20         # 1/3 s from the slot to the cannon
FIRE_FRAMES = 12        # 1/5 s of firing pose and muzzle flash
RETURN_FRAMES = 20      # 1/3 s back to the slot
# The firing spot is this far behind the cannon's pivot: in the gap between the cover (it
# ends at x 300 on the left) and the cannon's wheel (it starts at x 332).
FIRING_OFFSET = 24


def firing_x(side):
    """Centre x of the spot where `side`'s characters stand to fire their cannon."""
    return CANNON_PIVOT[side][0] - direction(side) * FIRING_OFFSET


def fires_the_cannon(character, action):
    """True if `action` by `character` fires the team's cannon: every Attack, and a special that
    fires shells (M6.3: the role's SPECIAL_SHELLS, so Power Shot, Triple Volley and Airburst).
    Defend, Rally, Repair and Field Dressing fire nothing, so they happen at once."""
    return action == "attack" or (action == "special" and character.SPECIAL_SHELLS > 0)


class PendingShot:
    """An attack waiting for its character to reach the cannon. It is kept exactly as it was
    asked for: the side and slot of the character, "attack" or "special", the aim at that
    moment, and the computer's Plan if the computer chose it (None for a person)."""

    def __init__(self, side, actor_index, action, angle, power, plan=None):
        self.side = side
        self.actor_index = actor_index
        self.action = action
        self.angle = angle
        self.power = power
        self.plan = plan


class CannonRun:
    """Where the attacking character is drawn while it runs to the cannon and back.

    It only counts frames: the state, the frames spent in it, and the pending shot.
    """

    def __init__(self):
        self.cancel()

    def cancel(self):
        """Stop at once and forget the shot (a rematch, new teams, the game closing).
        Nothing is fired: a shot that was already fired belongs to the Battle."""
        self.state = IDLE
        self.shot = None
        self.frame = 0           # frames spent in the current state
        self.slot_x = None       # where the runner starts and ends (its slot's centre x)
        self.cannon_x = None     # where it fires (firing_x)

    def is_busy(self):
        return self.state != IDLE

    def start(self, shot, slot_x):
        """Send the character of `shot` (a PendingShot) from its slot, centre x `slot_x`,
        toward its cannon. main.py checks is_busy() first, so only one run goes at a time."""
        if self.is_busy():
            raise RuntimeError("a character is already running to the cannon")
        self.state = RUN_TO_CANNON
        self.shot = shot
        self.frame = 0
        self.slot_x = slot_x
        self.cannon_x = firing_x(shot.side)

    def step(self):
        """Advance one frame. Returns True only on the frame the character reaches the
        cannon: main.py fires the shot on that frame, while the FIRE pose starts."""
        if self.state == IDLE:
            return False
        self.frame += 1
        if self.state == RUN_TO_CANNON and self.frame == RUN_FRAMES:
            self.state, self.frame = FIRE, 0
            return True
        if self.state == FIRE and self.frame == FIRE_FRAMES:
            self.state, self.frame = RETURN_TO_SLOT, 0
        elif self.state == RETURN_TO_SLOT and self.frame == RETURN_FRAMES:
            self.cancel()        # back in its slot
        return False

    def moves(self, side, index):
        """True if the character in slot `index` of `side` is the runner, so it is drawn at
        actor_x() instead of in its slot."""
        return self.is_busy() and (self.shot.side, self.shot.actor_index) == (side, index)

    def actor_x(self):
        """Centre x at which to draw the runner now: a straight line between its slot and
        the firing spot, covered at an even speed."""
        if self.state == RUN_TO_CANNON:
            return self.slot_x + (self.cannon_x - self.slot_x) * self.frame / RUN_FRAMES
        if self.state == FIRE:
            return self.cannon_x
        if self.state == RETURN_TO_SLOT:
            return self.cannon_x + (self.slot_x - self.cannon_x) * self.frame / RETURN_FRAMES
        return self.slot_x

    def facing(self):
        """+1 to look right, -1 to look left: toward the cannon while running there and
        firing (which is also toward the enemy), toward its slot on the way back."""
        toward_cannon = direction(self.shot.side)
        return -toward_cannon if self.state == RETURN_TO_SLOT else toward_cannon
```

### B.7 `battle_feedback.py` (309 lines)

```python
"""Convert Battle events into battle-log text and the previous-shot display."""
from battle import other_side


# M6.2: the result of a shot, by where it landed (the "kind" of Battle's explosion event).
IMPACT_TITLES = {
    "character": "DIRECT HIT",
    "block": "COVER HIT",
    "ground": "GROUND IMPACT",
}

LANDING_WORDS = (
    ("character", "direct"),
    ("block", "cover"),
    ("ground", "ground"),
    ("out", "out"),
)


def person(name, role=None):
    """M6.5-R1: a character in the screen's log: "AI87 (Knight)", or just "Knight" for an unnamed one."""
    return name if role is None or name == role else f"{name} ({role})"


def describe_event(event):
    """Turn one battle event into combat-log lines (an empty list if it isn't worth logging).
    M6.5-R1: a named character is shown with its role, e.g. "RIGHT AI87 (Knight) attacks."."""
    kind = event["type"]
    who_ = person(event["name"], event.get("role")) if "name" in event else None
    if kind == "action" and event["action"] != "special":
        verb = "attacks" if event["action"] == "attack" else "defends"
        return [f"{event['side'].upper()} {who_} {verb}."]
    if kind == "special":
        message = event["message"]
        if "role" in event and message.startswith(event["name"]):   # "AI19 uses ..." -> "AI19 (Archer) uses ..."
            message = person(event["name"], event["role"]) + message[len(event["name"]):]
        return [f"{event['side'].upper()} {message}"]
    if kind == "explosion":
        lines = []
        if event["blocks_hit"]:
            plural = "s" if event["blocks_hit"] != 1 else ""
            lines.append(
                f"Explosion: {event['blocks_hit']} cover block{plural}, "
                f"{event['damage']} damage."
            )
            if event.get("guarded"):
                lines.append("Cover Guard halved the damage to the blocks.")
        target_side = other_side(event["side"]).upper()
        roles = event.get("covered_roles", [None] * len(event["covered"]))
        for name, role in zip(event["covered"], roles):
            lines.append(f"{target_side} {person(name, role)} was shielded by cover.")
        for hit in event["characters_hit"]:
            ending = " and is defeated!" if hit["defeated"] else "."
            lines.append(
                f"{target_side} {person(hit['name'], hit.get('role'))} takes {hit['damage']} damage{ending}"
            )
        return lines or ["Explosion: nothing was close enough."]
    if kind == "miss":
        return ["The shot flew off the battlefield."]
    if kind == "split":
        return [f"Airburst: the shell splits into {event['shells']}."]
    if kind == "exp":
        if event["levels"] == 0:
            return [f"{who_} gains {event['amount']} EXP."]
        return [f"{who_} gains {event['amount']} EXP and levels up!"]
    if kind == "round":
        return [f"--- Round {event['number']} ---"]
    if kind == "invalid":
        return [f"Not allowed: {event['reason']}."]
    if kind == "guard_granted":
        return [
            f"{event['side'].upper()} {who_}: Guarded Strike next turn (+25% ATK)."
        ]
    if kind == "guard_used":
        return [
            f"{event['side'].upper()} {who_} uses Guarded Strike: ATK x1.25."
        ]
    if kind == "guard_expired":
        return [
            f"{event['side'].upper()} {who_}'s Guarded Strike expired unused."
        ]
    if kind == "game_over":
        lines = []
        if event["reason"] == "timeout":
            lines.append("Round limit reached: no team was eliminated.")
        if event["winner"] == "draw":
            return lines + ["It's a draw!"]
        return lines + [f"{event['winner'].upper()} wins!"]
    return []  # "fire" and "turn" are shown by the HUD instead


def display_name(name, role):
    """M6.5: a character as people see it: "Sir Bob (Knight)", or just "Knight" for an unnamed one."""
    return name if name == role else f"{name} ({role})"


def who(event):
    """The side and character an event is about, e.g. "LEFT Sir Bob (Knight)"."""
    return f"{event['side'].upper()} {display_name(event['name'], event.get('role', event['name']))}"


def character_line(slot, character):
    """One line of the match log's team list: name, role and starting numbers."""
    return (f"  Slot {slot + 1}: {display_name(character.name, character.role)} · Level {character.level}"
            f" · HP {character.hp}/{character.max_hp} · ATK {character.atk} · DEF {character.defense}"
            f" · EXP {character.exp}/{character.exp_to_next_level()}"
            f" · {character.SPECIAL_NAME} (cooldown {character.SPECIAL_COOLDOWN})")


def match_header_lines(battle, mode, players, aim_mode, rematch=False):
    """M6.5: the first lines of a match log: the mode and difficulty (`mode`, e.g. "Player vs AI,
    computer Normal"), who plays each side (`players`: side -> "player", "computer"...), the aim
    style, each team's characters with their names, roles and starting numbers, and its cover."""
    size = len(battle.teams["left"].characters)
    lines = ["Castle Siege match log",
             f"Match: {'rematch with the same teams and cover' if rematch else 'new teams'}",
             f"Mode: {mode}",
             f"Team size: {size} v {size} · Aim: {aim_mode.capitalize()} · "
             f"First to move: {battle.first_side.upper()}"]
    for side in ("left", "right"):
        team = battle.teams[side]
        lines.append(f"{side.upper()} team ({players[side]}):")
        lines += [character_line(slot, character) for slot, character in enumerate(team.characters)]
        slots = ", ".join(str(slot) for slot in battle.layouts[side])
        lines.append(f"  Cover: {len(battle.layouts[side])} blocks on slots {slots}")
    lines.append("--- Round 1 ---")
    return lines


def log_lines(event):
    """M6.5: the match-log lines for one battle event (more detail than describe_event, which the
    screen's short log uses): the aim of each shot, who was hit and the HP left, every EXP award
    and promotion, healing, repairs, turns and the result."""
    kind = event["type"]
    if kind == "action":
        if event["action"] == "special":
            return []  # the "special" event that follows says what it did
        return [f"{who(event)} {'attacks' if event['action'] == 'attack' else 'defends'}."]
    if kind == "fire":
        shells = event["shells"]
        return [f"{event['side'].upper()} cannon fires {shells} shell{'s' if shells != 1 else ''}: "
                f"angle {event['angle']}°, power {event['power']}."]
    if kind == "special":
        message = event["message"]
        if message.startswith(event["name"]):  # "Sir Bob uses Rally" -> "Sir Bob (Knight) uses Rally"
            message = display_name(event["name"], event["role"]) + message[len(event["name"]):]
        return [f"{event['side'].upper()} {message}"]
    if kind == "explosion":
        target_side = other_side(event["side"]).upper()
        lines = [f"{IMPACT_TITLES[event['kind']]} at x {round(event['x'])}."]
        if event["blocks_hit"]:
            plural = "s" if event["blocks_hit"] != 1 else ""
            lines.append(f"{target_side} cover: {event['blocks_hit']} block{plural} hit, "
                         f"{event['damage']} damage in all.")
            if event.get("guarded"):
                lines.append("Cover Guard halved the damage to the blocks.")
        for name, role in zip(event["covered"], event.get("covered_roles", event["covered"])):
            lines.append(f"{target_side} {display_name(name, role)} was shielded by cover (no damage).")
        for hit in event["characters_hit"]:
            ending = " and is defeated!" if hit["defeated"] else "."
            lines.append(f"{target_side} {display_name(hit['name'], hit.get('role', hit['name']))} takes "
                         f"{hit['damage']} damage (HP {hit['hp']}/{hit['max_hp']}){ending}")
        if len(lines) == 1:
            lines.append("Nothing was close enough to be damaged.")
        return lines
    if kind == "miss":
        if event.get("reason") == "timeout":
            return ["The shell was still in the air when its flight time ran out: no damage."]
        return ["The shell flew off the battlefield: no damage."]
    if kind == "heal":
        return [f"{who(event)} regains {event['amount']} HP (HP {event['hp']}/{event['max_hp']})."]
    if kind == "repair":
        return [f"{event['side'].upper()} cover regains {event['amount']} HP "
                f"(repaired by {display_name(event['name'], event['role'])})."]
    if kind == "exp":
        reason = {"attack": "for its attack", "support": "for its special",
                  "defense": f"for taking a hit ({event.get('damage', 0)} HP lost)"}[event["source"]]
        progress = "max level" if event["next"] is None else f"EXP {event['exp']}/{event['next']}"
        lines = [f"{who(event)} gains {event['amount']} EXP {reason} ({progress})."]
        if event["levels"]:
            times = "" if event["levels"] == 1 else f" ({event['levels']} promotions at once)"
            lines.append(f"{who(event)} is promoted to level {event['level']}{times}: HP "
                         f"{event['hp']}/{event['max_hp']}, ATK {event['atk']}, DEF {event['defense']}.")
        return lines
    if kind == "turn":
        return [f"{event['side'].upper()} team's turn."]
    if kind == "game_over":
        if event["reason"] == "timeout":
            return ["Result: draw. The round limit was reached and no team was eliminated."]
        if event["winner"] == "draw":
            return ["Result: draw. Both teams were eliminated by the same shot."]
        loser = other_side(event["winner"]).upper()
        return [f"Result: {event['winner'].upper()} wins. Every {loser} character was defeated."]
    return describe_event(event)  # round, split, invalid, Guarded Strike: as on screen


def impact_summary(event, destroyed=0):
    """One short line on what a shot did (M6.2), from its "explosion" or "miss" event: where it
    landed (DIRECT HIT, COVER HIT, GROUND IMPACT or OUT OF FIELD), then what that did. Several hurt
    characters are only counted here; the log names them. `destroyed`: blocks the shot destroyed
    (the event only counts the blocks it reached), so "block destroyed, Archer shielded" can be said."""
    if event["type"] == "miss":
        return "OUT OF FIELD · no damage"
    parts = []
    if destroyed:
        parts.append(f"{destroyed} block{'s' if destroyed > 1 else ''} destroyed")
    hits = event["characters_hit"]
    if len(hits) == 1:
        hit = hits[0]
        parts.append(
            f"{hit['name']} -{hit['damage']} HP"
            + (", defeated" if hit["defeated"] else "")
        )
    elif hits:
        defeated = sum(1 for hit in hits if hit["defeated"])
        parts.append(
            f"{len(hits)} hit, -{sum(hit['damage'] for hit in hits)} HP"
            + (f", {defeated} defeated" if defeated else "")
        )
    covered = event["covered"]
    if covered:
        parts.append(
            f"{covered[0]} shielded"
            if len(covered) == 1
            else f"{len(covered)} shielded"
        )
    if not parts and event["blocks_hit"]:  # only cover was hit: how much in all
        blocks = event["blocks_hit"]
        parts.append(
            f"{blocks} block{'s' if blocks > 1 else ''}, -{event['damage']} HP"
        )
    return f"{IMPACT_TITLES[event['kind']]} · {', '.join(parts) or 'no damage'}"


def attack_summary(events, destroyed=0, name=None):
    """The short result of a whole attack (M6.3), from the "explosion" and "miss" events of its shells.
    A one-shell attack (name None) reads as before (impact_summary). For a Triple Volley or Airburst
    (name: "TRIPLE VOLLEY" or "AIRBURST"): where its shells landed, then what they did together: each
    hurt character's total, who was shielded and never hit, and the blocks destroyed (or else the
    damage to the cover). `destroyed`: the blocks the whole attack destroyed."""
    if name is None:
        return impact_summary(events[-1], destroyed)
    places = landing_places(events)
    damage, defeated = {}, set()
    for event in events:
        for hit in event.get("characters_hit", ()):
            damage[hit["name"]] = damage.get(hit["name"], 0) + hit["damage"]
            if hit["defeated"]:
                defeated.add(hit["name"])
    parts = [
        f"{who} -{hp} HP" + (", defeated" if who in defeated else "")
        for who, hp in damage.items()
    ]
    shielded = [
        who for event in events for who in event.get("covered", ()) if who not in damage
    ]
    if shielded:
        parts.append(f"{', '.join(dict.fromkeys(shielded))} shielded")
    if destroyed:
        parts.append(f"{destroyed} block{'s' if destroyed > 1 else ''} destroyed")
    cover_damage = sum(event.get("damage", 0) for event in events)
    if not parts and cover_damage:
        parts.append(f"cover -{cover_damage} HP")
    return f"{name} · {places} · {', '.join(parts) or 'no damage'}"


def landing_places(events):
    """Where the shells of one attack landed, counted (M6.3), from their "explosion" and "miss"
    events: "2 direct, 1 out". (M6.4: the last-shot line uses it too.)"""
    landed = ["out" if event["type"] == "miss" else event["kind"] for event in events]
    return ", ".join(
        f"{landed.count(kind)} {word}" for kind, word in LANDING_WORDS if kind in landed
    )


class ShotRecord:
    """M6.4: one team's last shot that has landed, so that team can see it on its next turn.

    It keeps the aim the shot was fired with (the cannon's own aim: for a Triple Volley or an
    Airburst, the aim of the center shell) and the "explosion" and "miss" events of its shells.
    It is only read: nothing is aimed or fired from it.
    """

    def __init__(self, side, angle, power):
        self.side = side
        self.angle = angle
        self.power = power
        self.landings = []  # the "explosion" and "miss" events of its shells, in landing order

    def text(self):
        """The panel line, e.g. "Last shot · 45° / 83 · COVER HIT". With several shells: where
        they landed, counted ("2 direct, 1 ground")."""
        if len(self.landings) == 1:
            landing = self.landings[0]
            if landing["type"] == "miss":
                result = "OUT OF FIELD"
            else:
                result = IMPACT_TITLES[landing["kind"]]
        else:
            result = landing_places(self.landings)
        return f"Last shot · {self.angle}° / {self.power} · {result}"

    def mark(self):
        """Where the center shell landed (Battle marks that shell's event), or None: that shell
        left the field (words only), or no landing is known to be the center shell's."""
        for landing in self.landings:
            if landing.get("center") and landing["type"] == "explosion":
                return landing["x"], landing["y"]
        return None
```

### B.8 `setup_choices.py` (169 lines)

```python
"""Keep the roster and cover choices made before a Castle Siege match."""
from battle import MAX_TEAM_SIZE
from castle import DEFAULT_LAYOUT, layout_problem, place_block, remove_block
from characters import ARCHETYPES

DEFAULT_TEAM_SIZE = 3  # M6.5: 3 v 3 unless the players choose 1 v 1 or 2 v 2
# M6.5: a character's name. Letters, digits, spaces and the printable ASCII signs only: the game's
# font has no other characters (so a name typed with a Chinese input method is not taken).
MAX_NAME_LENGTH = 12
ROLE_NAMES = {role.__name__.casefold() for role in ARCHETYPES}


def clean_name(text):
    """`text` as a name: printable ASCII only, spaces at the ends removed, runs of spaces made
    one, at most MAX_NAME_LENGTH characters. May return "" (then the role's name is used)."""
    kept = "".join(c for c in text if " " <= c <= "~")
    return " ".join(kept.split())[:MAX_NAME_LENGTH].strip()


def ai_names(count, rng):
    """`count` different computer names "AI" + two random digits (AI07, AI87), from `rng`."""
    return [f"AI{number:02d}" for number in rng.sample(range(100), count)]


AIM_MODES = (
    "classic",
    "reflex",
)  # M6.1: how a person aims (Reflex Aim is experimental)

# M6.2: two cover layouts to start from. Both are legal, both use 6 blocks, both stay editable.
COVER_PRESETS = {"Inner Wall": (0, 1, 2, 3, 4, 5), "Outer Wall": (0, 1, 2, 3, 6, 7)}
PRESET_NOTES = {
    "Inner Wall": "High wall near the team",
    "Outer Wall": "High wall near the cannon",
}


class TeamSelection:
    """The choices made on the team-selection screen. (No drawing happens here.)

    Each team picks `team_size` different roles. The order of the picks is the
    slot order: the first pick stands at the front, behind the team's cover. Against the
    computer (vs_ai) only the LEFT team is picked here; the AI builds its own.
    """

    def __init__(self):
        self.vs_ai = True  # Player vs AI is the main mode
        self.difficulty = "normal"
        self.team_size = DEFAULT_TEAM_SIZE
        self.picks = {"left": [], "right": []}
        self.names = {"left": {}, "right": {}}  # M6.5: role -> the name a player gave it
        self.aim_mode = (
            "classic"  # M6.1: "classic" (arrow keys) or "reflex" (the barrel swings)
        )

    def set_mode(self, vs_ai):
        self.vs_ai = vs_ai

    def set_aim_mode(self, aim_mode):
        if aim_mode not in AIM_MODES:
            raise ValueError(
                f"the aim mode must be one of {AIM_MODES}, not {aim_mode!r}"
            )
        self.aim_mode = aim_mode

    def set_team_size(self, size):
        if not 1 <= size <= MAX_TEAM_SIZE:
            raise ValueError(f"team size must be 1 to {MAX_TEAM_SIZE}")
        self.team_size = size
        for side, picks in self.picks.items():
            for role in picks[size:]:  # a smaller team keeps its first picks ...
                self.names[side].pop(role, None)  # ... and only their names
            del picks[size:]

    def name_of(self, side, role):
        """The name of `side`'s `role`: the one a player gave it, or else the role's own name."""
        return self.names[side].get(role, role.__name__)

    def team_names(self, side):
        """The names of `side`'s picks, in slot order (what Battle(names=...) expects)."""
        return [self.name_of(side, role) for role in self.picks[side]]

    def set_name(self, side, role, text):
        """Name `side`'s picked `role` (M6.5). Returns None, or why the name is refused.

        The text is cleaned (clean_name); an empty name gives the role's own name back. A name
        can't be another role's name (a Knight called "Archer" would mislead), nor a teammate's."""
        name = clean_name(text)
        if not name or name.casefold() == role.__name__.casefold():
            self.names[side].pop(role, None)
            return None
        if name.casefold() in ROLE_NAMES:
            return f'"{name}" is the name of another role. Choose another name.'
        teammates = [self.name_of(side, other) for other in self.picks[side] if other is not role]
        if name.casefold() in (other.casefold() for other in teammates):
            return f'"{name}" is already the name of a teammate. Choose another name.'
        self.names[side][role] = name
        return None

    def toggle(self, side, role):
        """Add `role` to the team, or remove it if it is already there.

        Returns None, or a message if the pick is refused (the team is full, or it
        is the computer's team). A role can't be picked twice, so there are never duplicates.
        """
        if side == "right" and self.vs_ai:
            return "The computer picks the RIGHT team when the battle starts."
        picks = self.picks[side]
        if role in picks:
            picks.remove(role)
            self.names[side].pop(role, None)  # M6.5: picked again, it starts with its role's name
            return None
        if len(picks) >= self.team_size:
            return (
                f"{side.upper()} team already has {self.team_size} - "
                f"click a chosen character to remove it first."
            )
        picks.append(role)
        return None

    def is_complete(self):
        """True when every team picked here has exactly team_size characters."""
        sides = ["left"] if self.vs_ai else ["left", "right"]
        return all(len(self.picks[side]) == self.team_size for side in sides)

    def roster(self):
        """The picks in the form Battle(roster=...) expects."""
        return {side: list(picks) for side, picks in self.picks.items()}


class CoverSetup:
    """The cover layouts chosen on the placement screens (no drawing happens here).

    Each side keeps its own layout: a tuple of slot numbers, so the two sides can never
    share one list. Both start as DEFAULT_LAYOUT. Clicks go through castle.place_block()
    and castle.remove_block(), which check with castle.layout_problem(), so a layout
    stays legal and no rule is repeated here. Cover slots never depend on the team size
    or roles (no character stands on one), so the layouts are kept when teams change.
    """

    def __init__(self):
        self.layouts = {"left": DEFAULT_LAYOUT, "right": DEFAULT_LAYOUT}

    def click_slot(self, side, slot):
        """A click on cover slot `slot` of `side`: place a block on an empty slot, or remove
        the block on an occupied one. Returns a short message for the status line."""
        layout = self.layouts[side]
        if slot in layout:
            self.layouts[side], removed = remove_block(layout, slot)
            if len(removed) > 1:
                return (
                    "Block removed, and the raised block on top of it too "
                    "(a raised block needs a block under it)."
                )
            return "Block removed."
        self.layouts[side], problem = place_block(layout, slot)
        if problem is not None:
            return f"No block there: {problem}."
        return "Block placed."

    def apply_preset(self, side, name):
        """Give `side` one of the COVER_PRESETS (M6.2). It is checked with layout_problem() like
        any layout, and it stays editable slot by slot. Returns a short message."""
        layout = COVER_PRESETS[name]
        problem = layout_problem(layout)
        if problem is not None:  # both presets are legal; this is a safety net
            return f"{name} can't be used: {problem}."
        self.layouts[side] = layout
        return f"{name} ({PRESET_NOTES[name]}). Click blocks to change it."
```

### B.9 `match_log.py` (89 lines)

```python
"""M6.5: a plain-text log file for each real match, with a time stamp on every line.

Only main.py's Game uses this, with the events of the match being played: the rules (battle.py)
never touch files, and the computer's imagined shots (ai.py, on copies of the Battle) never reach
a log. The files go in LOG_FOLDER, the "logs" folder next to this file, whatever folder the game
is started from. A file that can't be written never stops the game: the log just ends, and
`problem` says why.
"""
import datetime
from pathlib import Path

LOG_FOLDER = Path(__file__).resolve().parent / "logs"
STAMP = "%Y-%m-%d %H:%M:%S"


class MatchLog:
    """One match's log file. start() creates it; write() adds lines; close() ends it.

    folder: where the file goes (created if missing). clock: gives the time of each line (the
    tests pass a fixed one).
    """

    def __init__(self, folder=LOG_FOLDER, clock=datetime.datetime.now):
        self.folder = Path(folder)
        self.clock = clock
        self.path = None  # the file, once start() has created it
        self.problem = None  # why the log stopped (a file error), or None
        self._file = None

    @property
    def active(self):
        """True between a successful start() and close() (or the first file error)."""
        return self._file is not None

    def start(self, lines):
        """Create a new file named after the time, e.g. match_2026-11-28_15-07-42.txt (with _2, _3
        if a match already started in that second), and write `lines`. Returns True if it worked."""
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            base = self.clock().strftime("match_%Y-%m-%d_%H-%M-%S")
            for number in range(1, 100):
                path = self.folder / (base + ("" if number == 1 else f"_{number}") + ".txt")
                try:
                    self._file = open(path, "x", encoding="utf-8")  # "x": never overwrite a log
                    break
                except FileExistsError:
                    continue
            else:
                raise OSError(f"too many logs named {base}")
            self.path = path
        except OSError as error:
            self._fail(error)
            return False
        return self.write(lines)

    def write(self, lines):
        """Add `lines`, each after the current time. Returns False if the log is not active."""
        if self._file is None:
            return False
        stamp = self.clock().strftime(STAMP)
        try:
            for line in lines:
                self._file.write(f"[{stamp}] {line}\n")
            self._file.flush()  # a crash later still leaves everything written so far
        except OSError as error:
            self._fail(error)
            return False
        return True

    def close(self, lines=()):
        """Write the last `lines` and close the file. Closing twice is harmless."""
        if self._file is None:
            return
        self.write(lines)
        try:
            if self._file is not None:
                self._file.close()
        except OSError as error:
            self.problem = str(error)
        self._file = None

    def _fail(self, error):
        self.problem = str(error) or type(error).__name__
        if self._file is not None:
            try:
                self._file.close()
            except OSError:
                pass
        self._file = None
```

### B.10 `reflex_aim.py` (62 lines)

```python
"""Reflex Aim (M6.1, an experimental prototype): the cannon's angle swings by itself.

In Classic Aim a person sets the angle with the arrow keys. In Reflex Aim the barrel swings
up and down between two limits, and the person times the shot: ATTACK or SPACE locks the
angle shown at that moment. Power is still set with the arrow keys. The computer opponent
never uses this: it keeps its own aim search (ai.py).

An AimSwing only counts frames. The angle on each frame follows a cosine, so the barrel
slows down into each limit, turns round and speeds up again, like a pendulum: there is no
jump and no sudden change of speed at either end. The motion is the same every time (no
randomness), one frame per step at 60 FPS, like the shot's flight in battle.py.

main.py steps the active team's swing once per frame while that team may act, and turns
the real cannon to angle() with the cannon's own methods. While the controls are locked
(a run to the cannon, a shot in the air, the computer's turn, the game over), main.py does
not step it, so the barrel stays at the locked angle until that team's next turn.

Like the rule modules, this file uses only the Python standard library (no Pygame).
"""
import math

from battle import MAX_ANGLE, MIN_ANGLE

SWING_LOW = 20               # degrees above horizontal: the bottom of the swing ...
SWING_HIGH = 75              # ... and the top
SWING_PERIOD_FRAMES = 180    # one full swing, up and back down: 3 s at 60 FPS


class AimSwing:
    """The swinging angle of one team's cannon.

    low, high: the limits in degrees (inside the cannon's own MIN_ANGLE..MAX_ANGLE).
    period: frames for one full swing, low -> high -> low. It must be even, so the swing
    is exactly at `high` on one frame (half way).
    """

    def __init__(self, low=SWING_LOW, high=SWING_HIGH, period=SWING_PERIOD_FRAMES):
        if not MIN_ANGLE <= low < high <= MAX_ANGLE:
            raise ValueError(f"the swing needs {MIN_ANGLE} <= low < high <= {MAX_ANGLE}, not {low}..{high}")
        if not isinstance(period, int) or period < 2 or period % 2:
            raise ValueError(f"the period must be an even whole number of frames, not {period!r}")
        self.low = low
        self.high = high
        self.period = period
        self.reset()

    def reset(self):
        """Back to the start of a swing: at `low`, about to rise (a new match or a rematch)."""
        self.frame = 0

    def step(self):
        """One frame later. After `period` frames the swing starts again."""
        self.frame = (self.frame + 1) % self.period

    def exact_angle(self):
        """The angle on this frame, in degrees, before rounding."""
        progress = (1 - math.cos(2 * math.pi * self.frame / self.period)) / 2    # 0 -> 1 -> 0
        return self.low + (self.high - self.low) * progress

    def angle(self):
        """The angle shown and fired on this frame: whole degrees, like the arrow keys give."""
        return round(self.exact_angle())
```

### B.11 `drawing.py` (713 lines)

```python
"""Shared look of the Castle Siege screens: colours, text, character figures and buttons.

Moved out of main.py unchanged in M3.4-B, so main.py can stay focused on the screens and
their input. M3.4-C added the running and firing poses; M4.1 the cracked and destroyed
blocks, HP-bar colours, outlined text and button hover. M6.2 added the Reflex swing gauge, the
path dots, the studio seal, the role portraits, contact shadows, chipped blocks and button
notes. M6.3 added the Gunner, Bombardier and Medic figures and portraits, the small card
portraits, the three-line / five-line special icons, the marked Airburst shell and its split
flash. Everything here only draws: nothing changes a rule. Uses Pygame, so (like main.py) it is
not imported by the game-rule modules.
"""
import math
from pathlib import Path

import pygame

from characters import Archer, Bombardier, Engineer, Gunner, Knight, Medic

SKY_COLOR = (160, 205, 235)
GROUND_COLOR = (66, 58, 44)           # M6.2: dark soil under the grass line (was green)
MENU_COLOR = (225, 232, 240)
PANEL_COLOR = (21, 30, 39)
PANEL_EDGE = (67, 86, 99)
BRASS = (246, 202, 119)
TEXT_COLOR = (25, 25, 35)
LIGHT_TEXT = (235, 238, 242)
DIM_TEXT = (160, 166, 176)
CANNON_COLOR = (55, 55, 60)
ACTIVE_RING_COLOR = (255, 215, 0)
AIM_COLOR = (255, 192, 85)
SHOT_COLOR = (20, 20, 20)
SHOT_RIM_LIGHT = (245, 245, 240)   # a light ring round a shell, so it shows on dark scenery
TEAM_COLORS = {"left": (60, 100, 200), "right": (200, 70, 60)}
STONE_COLORS = {"left": (150, 162, 195), "right": (196, 156, 142)}   # an undamaged block
SKIN = (240, 205, 170)
STEEL = (175, 180, 190)
WOOD = (130, 85, 45)
HARD_HAT = (240, 200, 40)
HOOD = (60, 130, 60)
DEFEATED_COLOR = (120, 120, 120)
DEFEND_COLOR = (90, 170, 255)
GUARD_COLOR = (30, 110, 235)       # Cover Guard: outline on the blocks and the GUARDED badge
COOLDOWN_COLOR = (255, 225, 120)  # these two are drawn on the green ground strip
READY_COLOR = (235, 240, 235)
BUTTON_COLOR = (70, 95, 130)
BUTTON_CHOSEN = (225, 170, 40)
BUTTON_OFF = (95, 98, 105)
OPEN_SLOT_COLOR = (226, 240, 252)   # an empty cover slot that can take a block
FLASH_COLOR = (255, 236, 120)       # the muzzle flash (M3.4-C): a yellow centre ...
FLASH_EDGE = (255, 150, 40)         # ... with an orange edge
RUN_LIFT = 6                        # a running figure is drawn this much higher, so its legs show
# M4.1 (cosmetic only).
LABEL_COLORS = {"left": (30, 60, 150), "right": (150, 40, 30)}   # names on the sky: darker, easier to read
HP_GOOD, HP_HURT, HP_LOW = (60, 190, 70), (230, 150, 40), (215, 50, 40)   # HP bar: > 1/2, > 1/4, the rest
BUTTON_HOVER = (95, 125, 170)       # a button under the mouse is a little lighter
BUTTON_CHOSEN_HOVER = (240, 192, 80)
CRACK_COLOR = (45, 45, 50)          # cracks on a damaged block
RUBBLE_COLOR = (105, 112, 122)      # the dashed outline where a block was destroyed
CLOSED_SLOT_COLOR = (150, 156, 166)  # the "x" on a cover slot that can't take a block now
POWER_SHOT_COLOR = (225, 85, 20)    # a Power Shot is bigger and orange
TRAIL_COLOR = (120, 128, 140)       # the dots a shot leaves behind it
DAMAGE_COLOR = (200, 30, 30)        # floating damage numbers
DRAW_COLOR = (150, 120, 50)         # the result banner of a draw (a win uses the winner's colour)
# Crack lines inside a 32 px block: the first appears below 80 % HP, the second below 40 %.
CRACKS = (((8, 4), (15, 14), (11, 24)), ((24, 6), (19, 17), (26, 28)))
# M4.2-A (drawing only). The battlefield background: a sky that lightens toward the horizon,
# pale far hills with two distant castles, nearer green hills, the ground and each team's flag.
SKY_TOP, SKY_HORIZON = (112, 164, 218), (196, 225, 242)
CLOUD_COLOR = (255, 255, 255, 70)     # see-through
HILL_FAR, CASTLE_FAR = (172, 198, 216), (158, 184, 206)   # pale: far away, not part of the battle
HILL_NEAR = (118, 152, 112)
GRASS_EDGE = (128, 176, 92)           # the lighter top line of the ground
# Team emblems, so the teams differ by shape as well as colour: LEFT a circle, RIGHT a diamond.
EMBLEM_COLOR = (255, 255, 255)
EMBLEM_Y = 19                          # the emblem's centre, from the top of a figure's 28 x 44 box
PLATE_COLOR = (255, 255, 255, 224)    # the see-through plate behind each name and HP bar
VALLEY_ART = Path(__file__).resolve().parent / "assets" / "siege-valley.jpg"
GUARD_STRIKE_COLOR = (235, 170, 20)   # M4.2-B: the Guarded Strike mark and its "+25%"
EXPIRED_COLOR = (105, 112, 124)       # the "expired" word when an unused Guarded Strike is lost
# M6.2 (drawing only).
OUTLINE = TEXT_COLOR                  # the one dark outline every foreground object uses
STONE_LAYER = (98, 90, 74)            # the narrow stony band just under the ground line
DEPTH_SHADE = (16, 24, 34)            # darkens the scenery behind the characters and the cover
SHADOW = (0, 0, 0, 100)               # contact shadows on the ground
PRIMARY_COLOR, PRIMARY_HOVER = BRASS, (255, 222, 156)   # the main button of a screen (warm gold)
HATCH_COLOR = (80, 83, 90)            # stripes on a button that can't be used now
PORTRAIT_BACK = (30, 44, 62)          # navy behind a role portrait on its card
CLOTH = (86, 98, 116)                 # a portrait's neutral clothes (the team shows on the card)
SEAL_EDGE = (170, 124, 52)            # the darker rim of the studio's gold seal
INTRO_COLOR = (12, 22, 40)            # the studio intro's deep blue
PATH_DOT = (250, 250, 245)            # Classic Aim's path dots
# M6.3 (drawing only): the three new roles, the Airburst shell and the heal number.
GUNNER_CAP = (70, 78, 52)             # the Gunner's flat cap
LEATHER = (120, 78, 44)               # the Bombardier's leather cap
BOMB_COLOR = (44, 44, 52)             # the split bomb on the Bombardier's back (and the Airburst shell)
BANDAGE = (244, 240, 228)             # the Medic's cap, strap and bag
MEDIC_CROSS = (210, 40, 40)
HEAL_COLOR = (30, 150, 60)            # the floating "+26" of a heal
CARD_PORTRAIT_SIZE = (66, 55)         # the small portrait on a selection card


def block_color(side, hp, max_hp):
    """A block gets darker as it loses HP, so every hit is visible.

    Full health keeps 100 % of the colour; a block with almost no HP left keeps 40 %.
    """
    shade = 0.4 + 0.6 * hp / max_hp
    return tuple(int(channel * shade) for channel in STONE_COLORS[side])


def hp_bar_width(character, full_width):
    """Length of a character's HP bar: full when unhurt, 0 when defeated."""
    return int(full_width * character.hp / character.max_hp)


def hp_bar_color(character):
    """Green above half HP, orange above a quarter, red at a quarter or less."""
    if character.hp * 2 > character.max_hp:
        return HP_GOOD
    if character.hp * 4 > character.max_hp:
        return HP_HURT
    return HP_LOW


def block_cracks(hp, max_hp):
    """How many cracks a block shows: none from 80 % of its HP up, one from 40 %, two below."""
    if hp * 10 >= 8 * max_hp:
        return 0
    if hp * 10 >= 4 * max_hp:
        return 1
    return 2


def block_outline(x, y, size, cracks):
    """The corners of a block (M6.2): a square, with a corner chipped off for each crack, so a
    damaged block also has a different shape (it still reads in grey). Only the picture changes:
    the block's hit box is always the full square."""
    chip = size // 5
    top_left = [(x, y)] if cracks < 2 else [(x, y + chip), (x + chip, y)]
    top_right = [(x + size - 1, y)] if cracks < 1 else [(x + size - 1 - chip, y), (x + size - 1, y + chip)]
    return top_left + top_right + [(x + size - 1, y + size - 1), (x, y + size - 1)]


def draw_block(screen, side, x, y, size, hp, max_hp):
    """A standing cover block: darker as it loses HP (block_color), with stone joints, cracks
    (block_cracks) and, once damaged, chipped corners (block_outline)."""
    base = block_color(side, hp, max_hp)
    cracks = block_cracks(hp, max_hp)
    outline = block_outline(x, y, size, cracks)
    pygame.draw.polygon(screen, base, outline)
    highlight = tuple(min(255, c + 27) for c in base)
    mortar = tuple(round(c * 0.72) for c in base)
    for row, joint in ((1, 11), (2, 22)):
        seam_y = y + row * size // 3
        joint_x = x + joint * size // 32
        pygame.draw.line(screen, mortar, (x + 2, seam_y), (x + size - 3, seam_y))
        pygame.draw.line(screen, mortar, (joint_x, seam_y - size // 3 + 2), (joint_x, seam_y))
    inset = 2 + (size // 5 if cracks else 0)      # the light top edge stops before a chipped corner
    pygame.draw.line(screen, highlight, (x + inset, y + 2), (x + size - 1 - inset, y + 2))
    pygame.draw.polygon(screen, OUTLINE, outline, 1)
    for crack in CRACKS[:cracks]:
        points = [(x + px * size // 32, y + py * size // 32) for px, py in crack]
        pygame.draw.lines(screen, CRACK_COLOR, False, points, 2)


def draw_rubble_outline(screen, x, y, size, on_ground=False):
    """A dashed outline where a block was destroyed, and (M6.2) a low heap of broken stone if it
    stood on the ground. Only a picture: it stops no shot."""
    last = size - 1
    for start in range(0, size, 10):
        end = min(start + 6, last)
        for a, b in (((start, 0), (end, 0)), ((start, last), (end, last)),
                     ((0, start), (0, end)), ((last, start), (last, end))):
            pygame.draw.line(screen, RUBBLE_COLOR, (x + a[0], y + a[1]), (x + b[0], y + b[1]))
    if on_ground:                                   # three broken stones in the bottom third
        for left, width, height in ((3, 11, 7), (12, 10, 9), (20, 9, 6)):
            stone = [(x + left, y + last), (x + left + 2, y + last - height),
                     (x + left + width, y + last - height + 2), (x + left + width, y + last)]
            pygame.draw.polygon(screen, RUBBLE_COLOR, stone)
            pygame.draw.polygon(screen, OUTLINE, stone, 1)


def draw_text(screen, text, font, color, **position):
    """Draw text placed by one keyword, e.g. center=(x, y) or topleft=(x, y)."""
    image = font.render(text, True, color)
    screen.blit(image, image.get_rect(**position))


def draw_outlined_text(screen, text, font, color, outline, **position):
    """Like draw_text, with a 1 px outline all round, so it can be read on any background."""
    image = font.render(text, True, color)
    rect = image.get_rect(**position)
    edge = font.render(text, True, outline)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        screen.blit(edge, rect.move(dx, dy))
    screen.blit(image, rect)


def fit_text(text, font, max_width):
    """M6.5: `text` if it fits in max_width pixels, else as much of it as fits, ending in "..."."""
    if font.size(text)[0] <= max_width:
        return text
    while text and font.size(text + "...")[0] > max_width:
        text = text[:-1]
    return text.rstrip() + "..."


def wrap_text(text, font, max_width):
    """Split text into lines that each fit in max_width pixels."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font.size(candidate)[0] > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


def draw_emblem(screen, side, center, size):
    """The team emblem at `center`: a circle for LEFT, a diamond for RIGHT (M4.2-A), so a
    player who can't tell red from blue can still tell the teams apart."""
    x, y = center
    if side == "left":
        pygame.draw.circle(screen, EMBLEM_COLOR, center, size)
    else:
        reach = size + 1                   # a diamond looks smaller than a circle of the same size
        pygame.draw.polygon(screen, EMBLEM_COLOR, [(x, y - reach), (x + reach, y), (x, y + reach), (x - reach, y)])


def draw_guard_mark(screen, rect, ready):
    """The Guarded Strike mark (M4.2-B): a four-pointed star, hollow while it waits for the
    team's next turn, filled when this turn's Attack is stronger."""
    x, y = rect.center
    left, top, right, bottom = rect.left, rect.top, rect.right - 1, rect.bottom - 1
    points = [(x, top), (x + 2, y - 2), (right, y), (x + 2, y + 2), (x, bottom), (x - 2, y + 2), (left, y), (x - 2, y - 2)]
    pygame.draw.polygon(screen, GUARD_STRIKE_COLOR, points, 0 if ready else 1)


def draw_badge(screen, side, center, radius):
    """The team emblem on a disc of the team's colour, for light backgrounds (HUD, flags).
    side "draw" (M6.2, the result of a draw) gives a neutral disc with an equals sign."""
    if side == "draw":
        pygame.draw.circle(screen, DRAW_COLOR, center, radius)
        x, y = center
        for dy in (-radius // 4, radius // 4):
            pygame.draw.line(screen, EMBLEM_COLOR, (x - radius // 2, y + dy), (x + radius // 2, y + dy), 3)
        return
    pygame.draw.circle(screen, TEAM_COLORS[side], center, radius)
    draw_emblem(screen, side, center, radius // 2)


_plates = {}


def draw_plate(screen, rect):
    """A see-through light plate (behind a name and its HP bar), so they read on any scenery."""
    size = (rect.width, rect.height)
    if size not in _plates:               # made once per size, then only copied
        plate = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.rect(plate, PLATE_COLOR, plate.get_rect(), border_radius=5)
        _plates[size] = plate
    screen.blit(_plates[size], rect.topleft)


def opaque_surface(size):
    """A surface with no alpha channel on every computer, for a picture that fills the screen.

    pygame.Surface(size) copies the window's pixel format. On macOS the window has an alpha
    channel, so the surface got one too, and blending a see-through layer onto it (the menu
    tint, the clouds, the depth shade) set that alpha to 0. Text drawn over such a picture then
    filled its whole box with the text colour. Asking for 32 bits gives red, green and blue
    with no alpha, the same format as on Windows."""
    return pygame.Surface(size, 0, 32)


def make_background(width, height, ground_y, art=None):
    """The battlefield behind everything (M4.2-A), drawn once when the game starts: a sky
    gradient, a few clouds, far hills with two small castles, near hills, the ground and a
    flag for each team. Only a picture: nothing in it stops a shot or moves anything."""
    surface = opaque_surface((width, height))
    for y in range(ground_y):
        t = y / (ground_y - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(SKY_TOP, SKY_HORIZON))
        pygame.draw.line(surface, color, (0, y), (width - 1, y))
    clouds = pygame.Surface((width, ground_y), pygame.SRCALPHA)
    for x, y, w, h in ((210, 150, 190, 40), (270, 134, 120, 34), (760, 112, 230, 46), (850, 96, 140, 34),
                       (1080, 190, 170, 34)):
        pygame.draw.ellipse(clouds, CLOUD_COLOR, (x - w // 2, y - h // 2, w, h))
    surface.blit(clouds, (0, 0))
    far = [(x, ground_y - 78 - 22 * math.sin(x / 160) - 12 * math.sin(x / 57 + 1.3)) for x in range(0, width + 8, 8)]
    pygame.draw.polygon(surface, HILL_FAR, [(0, ground_y)] + far + [(width, ground_y)])
    for center_x in (520, 770):           # two distant castles on the far hills, in the open middle
        base = ground_y - 70
        for dx, w, h in ((-22, 12, 34), (-10, 20, 24), (10, 12, 30)):
            pygame.draw.rect(surface, CASTLE_FAR, (center_x + dx, base - h, w, h + 40))
            for notch in range(0, w, 6):  # battlements
                pygame.draw.rect(surface, CASTLE_FAR, (center_x + dx + notch, base - h - 4, 3, 4))
    near = [(x, ground_y - 34 - 14 * math.sin(x / 110 + 2.0) - 6 * math.sin(x / 37)) for x in range(0, width + 8, 8)]
    pygame.draw.polygon(surface, HILL_NEAR, [(0, ground_y)] + near + [(width, ground_y)])
    if art is not None:
        surface.blit(art, (0, 0), (0, 0, width, ground_y))
    shade_depth(surface, width, ground_y)
    draw_ground(surface, width, height, ground_y)
    for side, pole_x in (("left", 14), ("right", width - 15)):     # a flag behind each team
        pygame.draw.line(surface, WOOD, (pole_x, ground_y - 164), (pole_x, ground_y), 3)
        reach = 32 if side == "left" else -32
        cloth = [(pole_x, ground_y - 162), (pole_x + reach, ground_y - 152), (pole_x, ground_y - 138)]
        pygame.draw.polygon(surface, TEAM_COLORS[side], cloth)
        draw_emblem(surface, side, (pole_x + reach // 3, ground_y - 151), 3)
    return surface


def shade_depth(surface, width, ground_y, top=440, strongest=150):
    """M6.2: darken the scenery from y `top` down to the ground, where the characters, cover and
    cannons stand, so the busy trees behind them fade back and the units stand out."""
    band = pygame.Surface((width, ground_y - top), pygame.SRCALPHA)
    for row in range(ground_y - top):
        alpha = round(strongest * (row / (ground_y - top - 1)) ** 1.4)
        pygame.draw.line(band, DEPTH_SHADE + (alpha,), (0, row), (width - 1, row))
    surface.blit(band, (0, top))


def draw_ground(surface, width, height, ground_y):
    """M6.2: the ground the shots hit (y = ground_y and below): a grass line with gaps, a narrow
    stony band under it, then dark soil. The line is exactly where the rules put the ground."""
    pygame.draw.rect(surface, GROUND_COLOR, (0, ground_y, width, height - ground_y))
    pygame.draw.rect(surface, STONE_LAYER, (0, ground_y + 2, width, 4))
    for x in range(5, width, 29):                  # pebbles along the stony band
        pygame.draw.ellipse(surface, GROUND_COLOR, (x, ground_y + 3, 7, 3))
    for x in range(0, width, 24):                  # grass in short pieces, with small gaps
        pygame.draw.line(surface, GRASS_EDGE, (x, ground_y), (x + 18, ground_y), 2)
    for x in range(11, width, 47):                 # a few stones lower down
        pygame.draw.ellipse(surface, STONE_LAYER, (x, height - 6, 9, 4))


_shadows = {}


def draw_contact_shadow(screen, center_x, ground_y, width):
    """M6.2: a short dark oval where something stands on the ground (a character, a block)."""
    if width not in _shadows:                      # made once per width, then only copied
        oval = pygame.Surface((width, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(oval, SHADOW, oval.get_rect())
        _shadows[width] = oval
    screen.blit(_shadows[width], (round(center_x - width / 2), ground_y - 3))


def load_valley_art(width, height):
    """Load the scenery once. The drawn landscape is also usable without the image."""
    try:
        art = pygame.image.load(VALLEY_ART.as_posix())
    except (FileNotFoundError, pygame.error):
        return None
    return pygame.transform.smoothscale(art, (width, height))


def make_menu_background(width, height, art, fallback):
    """Reuse the valley with a tint that keeps the setup labels readable."""
    surface = opaque_surface((width, height))
    surface.blit(art if art is not None else pygame.transform.smoothscale(fallback, (width, height)), (0, 0))
    tint = pygame.Surface((width, height), pygame.SRCALPHA)
    tint.fill((9, 18, 27, 176))
    surface.blit(tint, (0, 0))
    return surface


def draw_figure(screen, role, center_x, top, facing, body_color, team=None):
    """A simple figure for a character role, standing in the 28 x 44 box whose top is `top`.

    `facing` is +1 (looking right) or -1 (looking left); the shield, bow or hammer
    is held on that side. `team` ("left" / "right") adds the team emblem on the chest.
    """
    front = center_x + facing * 11
    if role is Bombardier:                       # M6.3: the split bomb on its back, behind the body
        bomb = (center_x - facing * 10, top + 23)
        spark = (bomb[0] - facing * 3, top + 11)
        pygame.draw.line(screen, OUTLINE, (bomb[0], bomb[1] - 6), spark, 2)            # the fuse
        pygame.draw.circle(screen, FLASH_COLOR, spark, 2)
        pygame.draw.circle(screen, BOMB_COLOR, bomb, 7)
        pygame.draw.circle(screen, OUTLINE, bomb, 7, 1)
        pygame.draw.line(screen, STEEL, (bomb[0] - 5, bomb[1]), (bomb[0] + 5, bomb[1]), 1)   # split seams
        pygame.draw.line(screen, STEEL, (bomb[0], bomb[1] - 5), (bomb[0], bomb[1] + 5), 1)
    pygame.draw.rect(screen, body_color, (center_x - 9, top + 15, 18, 29), border_radius=4)
    pygame.draw.rect(screen, TEXT_COLOR, (center_x - 9, top + 15, 18, 29), 1, border_radius=4)
    pygame.draw.line(screen, TEXT_COLOR, (center_x - 7, top + 35), (center_x + 7, top + 35), 2)
    for dx in (-5, 5):
        pygame.draw.line(screen, TEXT_COLOR, (center_x + dx - 2, top + 43),
                         (center_x + dx + 2, top + 43), 3)
    pygame.draw.circle(screen, SKIN, (center_x, top + 8), 7)
    pygame.draw.circle(screen, OUTLINE, (center_x, top + 8), 7, 1)                      # M6.2: outlined
    if role is Knight:
        pygame.draw.rect(screen, STEEL, (center_x - 7, top, 14, 7),
                         border_top_left_radius=6, border_top_right_radius=6)           # helmet
        pygame.draw.line(screen, TEXT_COLOR, (center_x - 5, top + 6), (center_x + 5, top + 6), 2)
        pygame.draw.rect(screen, STEEL, (front - 5, top + 18, 10, 16), border_radius=3)  # shield
        pygame.draw.rect(screen, TEXT_COLOR, (front - 5, top + 18, 10, 16), 1, border_radius=3)
        pygame.draw.line(screen, BRASS, (front, top + 21), (front, top + 30), 2)
    elif role is Archer:
        pygame.draw.polygon(screen, HOOD, [(center_x - 8, top + 8), (center_x + 8, top + 8),
                                           (center_x, top - 3)])                        # hood
        bow = pygame.Rect(front - 6, top + 12, 12, 26)
        if facing > 0:
            pygame.draw.arc(screen, WOOD, bow, -math.pi / 2, math.pi / 2, 3)
        else:
            pygame.draw.arc(screen, WOOD, bow, math.pi / 2, 3 * math.pi / 2, 3)
        pygame.draw.line(screen, LIGHT_TEXT, (front, top + 12), (front, top + 38), 1)    # string
    elif role is Engineer:
        pygame.draw.rect(screen, HARD_HAT, (center_x - 8, top, 16, 6),
                         border_top_left_radius=7, border_top_right_radius=7)           # hard hat
        pygame.draw.line(screen, WOOD, (front, top + 20), (front, top + 40), 3)          # hammer
        pygame.draw.rect(screen, STEEL, (front - 5, top + 16, 10, 6))
        pygame.draw.line(screen, WOOD, (center_x - 8, top + 6), (center_x + 8, top + 6), 2)
    elif role is Gunner:                         # M6.3: flat cap, double shoulder guards, three-shell badge
        pygame.draw.rect(screen, GUNNER_CAP, (center_x - 7, top, 14, 5),
                         border_top_left_radius=4, border_top_right_radius=4)
        pygame.draw.line(screen, GUNNER_CAP, (center_x, top + 4), (center_x + facing * 10, top + 5), 2)   # brim
        for dx in (-12, 6):
            for dy in (14, 19):
                pygame.draw.rect(screen, STEEL, (center_x + dx, top + dy, 6, 5), border_radius=2)
                pygame.draw.rect(screen, OUTLINE, (center_x + dx, top + dy, 6, 5), 1, border_radius=2)
        for dx, dy in ((-4, 30), (0, 28), (4, 30)):
            pygame.draw.circle(screen, BOMB_COLOR, (center_x + dx, top + dy), 2)
    elif role is Bombardier:                     # leather cap and goggles (the bomb is behind the body)
        pygame.draw.rect(screen, LEATHER, (center_x - 7, top, 14, 6),
                         border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.circle(screen, BRASS, (center_x + facing * 3, top + 5), 2)
    elif role is Medic:                          # white cap with a cross, a strap across the body, a bag
        pygame.draw.rect(screen, BANDAGE, (center_x - 7, top, 14, 5),
                         border_top_left_radius=5, border_top_right_radius=5)
        pygame.draw.line(screen, MEDIC_CROSS, (center_x - 2, top + 2), (center_x + 2, top + 2), 1)
        pygame.draw.line(screen, MEDIC_CROSS, (center_x, top), (center_x, top + 4), 1)
        pygame.draw.line(screen, BANDAGE, (center_x - facing * 8, top + 16), (front - facing * 2, top + 31), 3)
        bag = pygame.Rect(front - 5, top + 29, 10, 9)
        pygame.draw.rect(screen, BANDAGE, bag, border_radius=2)
        pygame.draw.rect(screen, OUTLINE, bag, 1, border_radius=2)
        pygame.draw.line(screen, MEDIC_CROSS, (bag.centerx - 3, bag.centery), (bag.centerx + 3, bag.centery), 2)
        pygame.draw.line(screen, MEDIC_CROSS, (bag.centerx, bag.centery - 3), (bag.centerx, bag.centery + 3), 2)
    if team is not None:
        draw_emblem(screen, team, (center_x, top + EMBLEM_Y), 3)


def draw_running_figure(screen, role, center_x, top, facing, body_color, frame, team=None):
    """A figure running to or from the cannon (M3.4-C). `top` is where the standing figure's
    top would be. The body is lifted a little so two legs show under it; every 5 frames the
    legs swap and the body bobs up or down 2 px."""
    phase = (frame // 5) % 2
    stride = 5 if phase else -5
    ground = top + 44
    for hip_x, step in ((center_x - 3, stride), (center_x + 3, -stride)):
        pygame.draw.line(screen, TEXT_COLOR, (hip_x, ground - 12), (hip_x + step, ground - 1), 3)
    draw_figure(screen, role, center_x, top - RUN_LIFT - 2 * phase, facing, body_color, team)


def draw_firing_figure(screen, role, center_x, top, facing, body_color, team=None):
    """A figure firing the cannon (M3.4-C): standing, one arm stretched out to the cannon."""
    draw_figure(screen, role, center_x, top, facing, body_color, team)
    pygame.draw.line(screen, SKIN, (center_x + facing * 6, top + 19), (center_x + facing * 17, top + 26), 3)


# ----- M6.2: aiming aids, the studio seal and the role portraits ----------------------------

def arc_point(pivot, facing, degrees, radius):
    """The point `radius` px from `pivot` at `degrees` above the horizon, on the `facing` side."""
    radians = math.radians(degrees)
    return (pivot[0] + facing * radius * math.cos(radians), pivot[1] - radius * math.sin(radians))


def draw_swing_gauge(screen, pivot, facing, low, high, angle, radius, locked):
    """Reflex Aim's gauge around a cannon: an arc from the swing's low to its high limit with a
    short tick at each end, and a pointer at `angle`. Everything has a dark outline, so it reads
    on the sky and on the trees. A locked pointer is gold and sits in a notch across the arc."""
    arc = [arc_point(pivot, facing, a, radius) for a in range(low, high, 2)] + [arc_point(pivot, facing, high, radius)]
    pygame.draw.lines(screen, OUTLINE, False, arc, 7)
    pygame.draw.lines(screen, AIM_COLOR, False, arc, 3)
    for end in (low, high):
        pygame.draw.line(screen, OUTLINE, arc_point(pivot, facing, end, radius - 9),
                         arc_point(pivot, facing, end, radius + 9), 6)
        pygame.draw.line(screen, LIGHT_TEXT, arc_point(pivot, facing, end, radius - 8),
                         arc_point(pivot, facing, end, radius + 8), 2)
    tip = arc_point(pivot, facing, angle, radius + 2)
    if locked:
        pygame.draw.line(screen, OUTLINE, arc_point(pivot, facing, angle, radius - 12),
                         arc_point(pivot, facing, angle, radius + 12), 6)
        pygame.draw.line(screen, BRASS, arc_point(pivot, facing, angle, radius - 11),
                         arc_point(pivot, facing, angle, radius + 11), 2)
    pygame.draw.circle(screen, OUTLINE, (round(tip[0]), round(tip[1])), 8)
    pygame.draw.circle(screen, BRASS if locked else LIGHT_TEXT, (round(tip[0]), round(tip[1])), 6)


def draw_path_dots(screen, points):
    """Classic Aim's path dots: small light dots with a dark rim, so they read on any scenery."""
    for x, y in points:
        center = (round(x), round(y))
        pygame.draw.circle(screen, OUTLINE, center, 4)
        pygame.draw.circle(screen, PATH_DOT, center, 3)


def chip_rect(text, font, topleft):
    """The box draw_chip draws for `text`: 8 px of room left and right, 4 above and below."""
    width, height = font.size(text)
    return pygame.Rect(topleft, (width + 16, height + 8))


def draw_chip(screen, text, font, topleft, filled):
    """A short status in a rounded box (the Reflex status, THINKING, the path switch). A filled
    chip (gold, dark text) means "settled"; an outlined one (light text) means "going on"."""
    rect = chip_rect(text, font, topleft)
    if filled:
        pygame.draw.rect(screen, BRASS, rect, border_radius=7)
    pygame.draw.rect(screen, BRASS, rect, 2, border_radius=7)
    draw_text(screen, text, font, TEXT_COLOR if filled else LIGHT_TEXT, center=rect.center)
    return rect


def draw_six_seal(screen, center, size):
    """The studio's seal: a warm gold square with rounded corners and six dark pips, like the
    six on a die (two of them: Double Six)."""
    rect = pygame.Rect(0, 0, size, size)
    rect.center = center
    pygame.draw.rect(screen, BRASS, rect, border_radius=size // 6)
    pygame.draw.rect(screen, SEAL_EDGE, rect, 3, border_radius=size // 6)
    for dx in (-0.22, 0.22):
        for dy in (-0.27, 0, 0.27):
            pip = (round(center[0] + dx * size), round(center[1] + dy * size))
            pygame.draw.circle(screen, INTRO_COLOR, pip, max(3, size // 11))


PORTRAIT_SIZE = (120, 100)
_portraits = {}


def portrait(role, facing):
    """A half-body portrait of a role, 120 x 100 px, drawn once in code and then reused (flipped
    for the RIGHT team). The shapes say the role: the Knight's broad shoulder plates and shield,
    the Archer's pointed hood and slanted bow, the Engineer's low hard hat and short hammer, and
    (M6.3) the Gunner's double shoulder guards and three-shell badge, the Bombardier's split bomb
    on its back, the Medic's bag on a strap across the body. The clothes are neutral, so one
    portrait serves both teams; the card shows the team."""
    key = (role, facing)
    if key not in _portraits:
        image = pygame.Surface(PORTRAIT_SIZE, pygame.SRCALPHA)
        draw_bust(image, role)
        _portraits[key] = image if facing > 0 else pygame.transform.flip(image, True, False)
    return _portraits[key]


def card_portrait(role, facing):
    """The portrait made smaller for a selection card (M6.3: six cards per team), made once."""
    key = (role, facing, "card")
    if key not in _portraits:
        _portraits[key] = pygame.transform.smoothscale(portrait(role, facing), CARD_PORTRAIT_SIZE)
    return _portraits[key]


def shape(surface, color, points, edge=2):
    """A filled polygon with the dark outline."""
    pygame.draw.polygon(surface, color, points)
    pygame.draw.polygon(surface, OUTLINE, points, edge)


def draw_bust(surface, role):
    """The portrait itself, facing right, on a 120 x 100 surface (see portrait)."""
    shape(surface, CLOTH, [(16, 100), (22, 74), (40, 63), (80, 63), (98, 74), (104, 100)])   # shoulders
    pygame.draw.lines(surface, BRASS, False, [(80, 64), (97, 75), (102, 99)], 2)   # warm rim light
    pygame.draw.rect(surface, SKIN, (52, 50, 16, 14))                              # neck
    pygame.draw.circle(surface, SKIN, (60, 38), 16)
    pygame.draw.circle(surface, OUTLINE, (60, 38), 16, 2)
    pygame.draw.circle(surface, OUTLINE, (67, 37), 2)                              # an eye, looking ahead
    if role is Knight:
        shape(surface, STEEL, [(42, 38), (44, 24), (54, 18), (66, 18), (76, 24), (78, 38), (78, 44), (42, 44)])
        pygame.draw.line(surface, OUTLINE, (56, 36), (78, 36), 3)                  # the visor slit
        for box in ((10, 60, 38, 22), (72, 60, 38, 22)):                         # broad shoulder plates
            pygame.draw.ellipse(surface, STEEL, box)
            pygame.draw.ellipse(surface, OUTLINE, box, 2)
        shape(surface, STEEL, [(78, 66), (108, 66), (108, 84), (93, 99), (78, 84)])   # kite shield
        pygame.draw.line(surface, BRASS, (93, 69), (93, 93), 3)
        pygame.draw.line(surface, BRASS, (82, 76), (104, 76), 3)
    elif role is Archer:
        shape(surface, HOOD, [(40, 60), (40, 36), (48, 22), (62, 4), (68, 20), (80, 34), (80, 60), (70, 52),
                              (72, 36), (60, 28), (48, 36), (50, 52)])         # the pointed hood
        pygame.draw.line(surface, WOOD, (30, 66), (84, 99), 4)                    # quiver strap
        # The bow: a line slanting from (74, 10) to (110, 96), bent outward by up to 12 px.
        bow = [(74 + 36 * t + 11 * math.sin(math.pi * t), 10 + 86 * t - 4.6 * math.sin(math.pi * t))
               for t in (i / 10 for i in range(11))]
        pygame.draw.lines(surface, OUTLINE, False, bow, 6)
        pygame.draw.lines(surface, WOOD, False, bow, 3)                           # the slanted bow ...
        pygame.draw.line(surface, LIGHT_TEXT, bow[0], bow[-1], 1)                 # ... and its string
    elif role is Engineer:
        shape(surface, HARD_HAT, [(42, 34), (44, 24), (52, 18), (68, 18), (76, 24), (78, 34)])
        shape(surface, HARD_HAT, [(34, 33), (88, 33), (88, 39), (34, 39)])         # the low, wide brim
        pygame.draw.rect(surface, WOOD, (22, 88, 76, 7))                          # tool belt
        pygame.draw.rect(surface, OUTLINE, (22, 88, 76, 7), 1)
        pygame.draw.line(surface, OUTLINE, (80, 99), (98, 64), 7)
        pygame.draw.line(surface, WOOD, (80, 99), (98, 64), 4)                    # a short hammer
        shape(surface, STEEL, [(86, 58), (108, 68), (104, 76), (82, 66)])
    elif role is Gunner:                                                          # M6.3
        for box in ((8, 58, 38, 18), (12, 70, 34, 16), (74, 58, 38, 18), (74, 70, 34, 16)):
            pygame.draw.ellipse(surface, STEEL, box)                              # double shoulder guards
            pygame.draw.ellipse(surface, OUTLINE, box, 2)
        shape(surface, GUNNER_CAP, [(43, 31), (45, 22), (56, 17), (70, 18), (78, 24), (79, 31)])   # flat cap ...
        shape(surface, GUNNER_CAP, [(76, 28), (94, 30), (94, 35), (76, 34)])     # ... with its brim forward
        pygame.draw.circle(surface, BRASS, (60, 86), 10)                          # the three-shell badge
        pygame.draw.circle(surface, OUTLINE, (60, 86), 10, 2)
        for dx, dy in ((-5, 3), (0, -3), (5, 3)):
            pygame.draw.circle(surface, BOMB_COLOR, (60 + dx, 86 + dy), 3)
    elif role is Bombardier:
        pygame.draw.line(surface, OUTLINE, (26, 32), (34, 18), 3)                 # the fuse ...
        pygame.draw.circle(surface, FLASH_COLOR, (35, 16), 4)                     # ... and its spark
        pygame.draw.circle(surface, BOMB_COLOR, (24, 50), 19)                     # the split bomb on its back
        pygame.draw.circle(surface, OUTLINE, (24, 50), 19, 2)
        for start, end in (((8, 50), (40, 50)), ((24, 34), (24, 66)), ((13, 39), (35, 61))):
            pygame.draw.line(surface, STEEL, start, end, 2)                        # seams where it splits
        pygame.draw.line(surface, LEATHER, (34, 66), (90, 99), 5)                 # its strap
        shape(surface, LEATHER, [(43, 33), (45, 22), (55, 17), (67, 17), (76, 23), (78, 33)])   # leather cap
        pygame.draw.line(surface, OUTLINE, (44, 31), (78, 31), 4)                 # goggles strap ...
        for center in ((56, 30), (70, 30)):
            pygame.draw.circle(surface, BRASS, center, 6)                         # ... and lenses
            pygame.draw.circle(surface, OUTLINE, center, 6, 2)
    elif role is Medic:
        shape(surface, BANDAGE, [(43, 32), (45, 22), (55, 17), (67, 17), (76, 23), (78, 32)])   # white cap
        pygame.draw.line(surface, MEDIC_CROSS, (54, 25), (66, 25), 4)
        pygame.draw.line(surface, MEDIC_CROSS, (60, 19), (60, 31), 4)
        pygame.draw.line(surface, OUTLINE, (30, 64), (88, 98), 8)
        pygame.draw.line(surface, BANDAGE, (30, 64), (88, 98), 5)                 # the strap across the body
        bag = pygame.Rect(76, 76, 34, 24)
        pygame.draw.rect(surface, BANDAGE, bag, border_radius=4)                  # the bag, with a red cross
        pygame.draw.rect(surface, OUTLINE, bag, 2, border_radius=4)
        pygame.draw.line(surface, MEDIC_CROSS, (bag.centerx - 7, bag.centery), (bag.centerx + 7, bag.centery), 4)
        pygame.draw.line(surface, MEDIC_CROSS, (bag.centerx, bag.centery - 7), (bag.centerx, bag.centery + 7), 4)


def draw_spread_icon(screen, center, shells, color):
    """A small picture of a special's shells (M6.3), about 16 px: three straight lines in a fan for
    the Triple Volley (shells=3), or one line rising to a point and five short lines falling from it
    for the Airburst (shells=5). Drawn with the dark outline under it, so it reads on any colour."""
    x, y = center
    if shells == 3:
        lines = [((x - 8, y + 7), arc_point((x - 8, y + 7), 1, degrees, 17)) for degrees in (20, 42, 64)]
    else:
        top = (x - 1, y - 6)
        lines = [((x - 8, y + 7), top)] + [(top, arc_point(top, 1, degrees, 11)) for degrees in (-10, -35, -60, -85, -110)]
    for width, line_color in ((4, OUTLINE), (2, color)):
        for start, end in lines:
            pygame.draw.line(screen, line_color, start, end, width)


def draw_marked_shell(screen, center):
    """The Airburst shell before it splits (M6.3): bigger and darker, with a gold ring and five
    notches round it, one for each small shell it will become."""
    pygame.draw.circle(screen, SHOT_RIM_LIGHT, center, 9)
    pygame.draw.circle(screen, BOMB_COLOR, center, 7)
    pygame.draw.circle(screen, BRASS, center, 7, 2)
    for degrees in range(90, 450, 72):
        notch = arc_point(center, 1, degrees, 11)
        pygame.draw.circle(screen, BRASS, (round(notch[0]), round(notch[1])), 2)


def draw_split_flash(screen, center, progress):
    """Where the Airburst shell split (M6.3): a gold ring that grows and five rays that fade,
    `progress` going from 0 (the moment of the split) to 1."""
    radius = round(6 + 18 * progress)
    width = max(1, round(4 * (1 - progress)))
    pygame.draw.circle(screen, OUTLINE, center, radius + 1, width + 2)
    pygame.draw.circle(screen, FLASH_COLOR, center, radius, width)
    for degrees in (-30, -60, -90, -120, -150):
        start = arc_point(center, 1, degrees, radius + 3)
        end = arc_point(center, 1, degrees, radius + 3 + round(8 * (1 - progress)))
        pygame.draw.line(screen, FLASH_EDGE, start, end, 2)


class Button:
    """A clickable rectangle with a label. A disabled button is greyed out and ignores clicks.

    M6.2: a `primary` button (the main step of a screen: PLACE COVER, ATTACK, Rematch) is warm
    gold. A `note` (a few words, e.g. "ready in 2") is written small under the label, and a
    disabled button is also striped, so "can't use it now" is a shape as well as a colour.
    """

    def __init__(self, x, y, width, height, label, primary=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.label = label
        self.enabled = True
        self.chosen = False         # drawn highlighted (e.g. the chosen team size)
        self.primary = primary
        self.note = ""

    def is_clicked(self, pos):
        return self.enabled and self.rect.collidepoint(pos)

    def draw(self, screen, font, note_font=None):
        hovered = self.enabled and self.rect.collidepoint(pygame.mouse.get_pos())   # M4.1
        if not self.enabled:
            fill, text_color = BUTTON_OFF, DIM_TEXT
        elif self.chosen:
            fill, text_color = (BUTTON_CHOSEN_HOVER if hovered else BUTTON_CHOSEN), TEXT_COLOR
        elif self.primary:
            fill, text_color = (PRIMARY_HOVER if hovered else PRIMARY_COLOR), TEXT_COLOR
        else:
            fill, text_color = (BUTTON_HOVER if hovered else BUTTON_COLOR), LIGHT_TEXT
        pygame.draw.rect(screen, fill, self.rect, border_radius=6)
        if not self.enabled:                       # diagonal stripes, kept inside the button
            screen.set_clip(self.rect)
            for x in range(self.rect.left - self.rect.height, self.rect.right, 10):
                pygame.draw.line(screen, HATCH_COLOR, (x, self.rect.bottom), (x + self.rect.height, self.rect.top), 3)
            screen.set_clip(None)
        pygame.draw.rect(screen, TEXT_COLOR, self.rect, 2, border_radius=6)
        if self.note and note_font is not None:
            draw_text(screen, self.label, font, text_color, center=(self.rect.centerx, self.rect.centery - 6))
            draw_text(screen, self.note, note_font, text_color, center=(self.rect.centerx, self.rect.bottom - 9))
        else:
            draw_text(screen, self.label, font, text_color, center=self.rect.center)
```

### B.12 `sound.py` (164 lines)

```python
"""Sound effects for Castle Siege (M4.2-A), made in code: there are no sound files.

Each effect is a list of numbers between -1 and 1 (the samples), built from sine waves
(tones) and random noise (bangs), shaped by envelopes that fade them out. SoundBoard turns
them into pygame.mixer.Sound objects once, when the game starts.

The game never depends on sound: if the computer has no audio device, or the mixer can't
be started, SoundBoard is simply silent (available is False) and play() does nothing.
main.py plays a sound when it reads a Battle event (a shot fired, an explosion, a Defend or
Rally, a level-up, the end of the game); nothing here changes a rule.
"""
import array
import functools
import math
import random

import pygame

SAMPLE_RATE = 22050            # samples per second: plenty for short effects
BUFFER = 512                   # mixer buffer: about 23 ms, so a sound starts with no noticeable delay
VOLUME = 0.6
SOUND_NAMES = ("fire", "explosion", "cover_hit", "cover_destroyed", "defend", "level_up", "victory", "defeat",
               "draw")
PEAK = 0.9                     # every effect is scaled to this loudest sample
FADE_OUT = 0.01                # the last 10 ms fade to silence, so no effect ends with a click


def _bang(rate, seconds, noise_decay, noise_smooth, tone_start, tone_end, tone_decay, tone_level, rng):
    """Noise that dies away (the bang), on top of a falling low tone (the thump).

    noise_smooth (0-1): the noise is smoothed by a one-pole low-pass filter; smaller is deeper.
    """
    samples, smoothed, phase = [], 0.0, 0.0
    count = int(rate * seconds)
    for i in range(count):
        t = i / rate
        smoothed += noise_smooth * (rng.uniform(-1, 1) - smoothed)
        frequency = tone_start + (tone_end - tone_start) * i / count
        phase += 2 * math.pi * frequency / rate
        attack = min(1.0, t / 0.004)                     # 4 ms rise, so the start doesn't click
        samples.append(attack * (smoothed * math.exp(-t * noise_decay)
                                 + tone_level * math.sin(phase) * math.exp(-t * tone_decay)))
    return samples


def _crumble(rate, rng):
    """Cover breaking: a few short bursts of rubble one after another, and a low thud."""
    samples, smoothed = [], 0.0
    bursts = (0.0, 0.07, 0.15, 0.24, 0.33)
    for i in range(int(rate * 0.5)):
        t = i / rate
        smoothed += 0.3 * (rng.uniform(-1, 1) - smoothed)
        rubble = sum((0.8 ** n) * math.exp(-(t - start) * 30) for n, start in enumerate(bursts) if t >= start)
        thud = 0.4 * math.sin(2 * math.pi * 110 * t) * math.exp(-t * 8)
        samples.append(min(1.0, t / 0.004) * (smoothed * rubble + thud))
    return samples


def _clang(rate, rng):
    """Defend (M5.2-A): a shield is raised. A short scrape of noise, then a metallic ring: two
    tones that are not whole multiples of each other, which is what makes it sound like metal."""
    samples, smoothed = [], 0.0
    for i in range(int(rate * 0.4)):
        t = i / rate
        smoothed += 0.6 * (rng.uniform(-1, 1) - smoothed)
        scrape = smoothed * math.exp(-t * 40)
        ring = (math.sin(2 * math.pi * 620 * t) + 0.6 * math.sin(2 * math.pi * 1490 * t)) * math.exp(-t * 9)
        samples.append(min(1.0, t / 0.004) * (0.5 * scrape + 0.5 * ring))
    return samples


def _melody(rate, notes, harmonics, decay):
    """Notes one after another: each (frequency in Hz, seconds), a sine plus some overtones."""
    samples = []
    for frequency, seconds in notes:
        count = int(rate * seconds)
        for i in range(count):
            t = i / rate
            envelope = min(1.0, t / 0.008) * math.exp(-t * decay) * min(1.0, (count - i) / (rate * 0.02))
            samples.append(envelope * sum(level * math.sin(2 * math.pi * frequency * n * t)
                                          for n, level in harmonics))
    return samples


@functools.lru_cache(maxsize=None)
def synthesize(name, rate):
    """The samples of the effect `name` at `rate` samples per second, as a tuple of numbers
    from -1 to 1. Always the same for the same name (the noise has a fixed seed). Made once
    per run (cached), because it is pure Python arithmetic."""
    rng = random.Random(name)
    if name == "fire":                    # the cannon: a sharp bang with a short low thump
        samples = _bang(rate, 0.32, 25, 0.35, 95, 45, 11, 0.9, rng)
    elif name == "explosion":             # the impact: deeper and longer
        samples = _bang(rate, 0.7, 5.5, 0.12, 60, 35, 6, 0.6, rng)
    elif name == "cover_hit":             # a block is hit: a short "thock"
        samples = _bang(rate, 0.16, 40, 0.5, 220, 140, 30, 0.8, rng)
    elif name == "cover_destroyed":       # a block breaks: rubble
        samples = _crumble(rate, rng)
    elif name == "defend":                # Defend or Rally: a metal shield rings
        samples = _clang(rate, rng)
    elif name == "level_up":              # three quick rising notes
        samples = _melody(rate, ((784, 0.12), (988, 0.12), (1319, 0.2)), ((1, 1.0), (2, 0.3)), 6)
    elif name == "victory":               # C - E - G - high C
        samples = _melody(rate, ((523.25, 0.15), (659.25, 0.15), (783.99, 0.15), (1046.5, 0.5)),
                          ((1, 1.0), (2, 0.35), (3, 0.15)), 3)
    elif name == "defeat":                # G - E flat - C, falling and slower
        samples = _melody(rate, ((392.0, 0.25), (311.13, 0.25), (261.63, 0.45)),
                          ((1, 1.0), (3, 0.3)), 2.5)
    elif name == "draw":                  # two neutral notes, D then A
        samples = _melody(rate, ((587.33, 0.25), (440.0, 0.45)), ((1, 1.0), (2, 0.2)), 3)
    else:
        raise ValueError(f"no sound called {name!r}")
    loudest = max(abs(s) for s in samples)
    fade = int(rate * FADE_OUT)
    count = len(samples)
    return tuple(PEAK * s / loudest * min(1.0, (count - 1 - i) / fade) for i, s in enumerate(samples))


def to_bytes(samples, size, channels):
    """Samples as the raw bytes pygame.mixer.Sound(buffer=...) expects for the mixer's format:
    size -16 (signed 16-bit) or 32 (32-bit float), repeated for each channel. Other formats
    raise ValueError (then the game is silent)."""
    if size == -16:
        data = array.array("h", (round(s * 32767) for s in samples for _ in range(channels)))
    elif size == 32:
        data = array.array("f", (s for s in samples for _ in range(channels)))
    else:
        raise ValueError(f"unsupported mixer sample size {size}")
    return data.tobytes()


class SoundBoard:
    """The game's sound effects, ready to play. Silent (available False) without a mixer."""

    def __init__(self):
        self.sounds = {}
        self.muted = False
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(SAMPLE_RATE, -16, 1, BUFFER)
            rate, size, channels = pygame.mixer.get_init()
            for name in SOUND_NAMES:
                effect = pygame.mixer.Sound(buffer=to_bytes(synthesize(name, rate), size, channels))
                effect.set_volume(VOLUME)
                self.sounds[name] = effect
        except (pygame.error, ValueError, TypeError):
            self.sounds = {}              # no audio device, or a format we can't fill: stay silent
        self.available = bool(self.sounds)

    def play(self, name):
        """Start the effect `name` (it plays alongside any others). Nothing if muted or silent."""
        if self.available and not self.muted:
            self.sounds[name].play()

    def stop(self):
        """Stop every sound now (a rematch, new teams, quitting), so nothing old keeps playing."""
        if self.available:
            pygame.mixer.stop()

    def toggle_mute(self):
        """M: sound off (stopping what plays) or back on."""
        self.muted = not self.muted
        if self.muted:
            self.stop()
```

## Appendix C — Supporting experiment code

Supporting experiment code, 225 lines, copied and checked the same way from commit `bc75e51`. It is not part of the game: it plays seeded computer-versus-computer matches with the real rules to compare the two EXP progressions (section 6.4).

| | File | Lines | SHA-256 of the file | Contents |
|---|---|---|---|---|
| C.1 | `tools/exp_balance.py` | 225 | `b5543dd962bf7b4aa3dbcf09cf140ac60ed1171c7bcb104bb924cb298de48dd9` | The seeded EXP balance experiment (not part of the game) |

### C.1 `tools/exp_balance.py` (225 lines)

```python
"""M6.5: compare two progression systems with seeded AI-vs-AI matches (no window, no Pygame).

    python tools/exp_balance.py run --code . --progression classic --out classic.jsonl --seeds 20
    python tools/exp_balance.py run --code . --progression spec --out spec.jsonl --seeds 20
    python tools/exp_balance.py report classic.jsonl spec.jsonl

`run` imports battle.py, ai.py and characters.py from --code (this folder, or for example the M6.4
baseline exported with `git archive 197d96a`) and plays the matchups below with the real Battle
and AIController, both sides on Normal. Every seed plays once with LEFT first and once with RIGHT
first. The same seeds give the same matches, so two runs are compared match for match. `report`
prints Markdown tables for the two result files (docs/M6.5_spec_alignment.md has the M6.5 run).
"""
import argparse
import importlib
import json
import multiprocessing
import os
import sys
from collections import defaultdict

ROLES = "Knight Archer Engineer Gunner Bombardier Medic".split()
LETTER = {role[0]: role for role in ROLES}
SUPPORT_SPECIALS = {"Knight", "Engineer", "Medic"}      # their specials fire nothing
MULTI_SHELL = {"Triple Volley", "Airburst"}
# The M6.3 balance record's fixed matchups (docs/M6.3_balance_results.md), plus AI-picked teams.
FIXED = ["K-K", "A-A", "M-M", "M-K", "M-A", "G-A", "G-K", "B-A", "B-K", "E-M",
         "KAE-KAE", "GBM-KAE", "KAB-KAE", "KAG-KAE", "KAM-KAE", "GBM-GBM"]
MIXED = [("mixed 1v1", 1), ("mixed 3v3", 3)]
MAX_TURNS = 400                                          # a safety net only (30 rounds = 60 turns)


def load(code):
    sys.path.insert(0, os.path.abspath(code))
    return (importlib.import_module("battle"), importlib.import_module("ai"),
            importlib.import_module("characters"))


def jobs(seeds, groups=None):
    if groups:                                           # only these fixed matchups (e.g. "M-K,B-K")
        for group in groups.split(","):
            for seed in range(seeds):
                for first in ("left", "right"):
                    yield group, None, seed, first
        return
    for group in FIXED:
        for seed in range(seeds):
            for first in ("left", "right"):
                yield group, None, seed, first
    for group, size in MIXED:
        for seed in range(2 * seeds):                    # twice the matches: the teams vary too
            for first in ("left", "right"):
                yield group, size, seed, first


def play(args):
    code, progression, (group, size, seed, first) = args
    battle_module, ai_module, characters = load(code)
    classes = {role: getattr(characters, role) for role in ROLES}
    ais = {side: ai_module.AIController(side, "normal", seed=1000 * seed + (1 if side == "left" else 2)
                                        + (500 if size else 0))
           for side in ("left", "right")}
    if size is None:
        left, right = group.split("-")
        roster = {"left": [classes[LETTER[c]] for c in left], "right": [classes[LETTER[c]] for c in right]}
    else:
        roster = {side: ais[side].pick_team(size) for side in ("left", "right")}
    layouts = {side: ais[side].choose_layout() for side in ("left", "right")}
    options = {} if progression is None else {"progression": progression}   # (code before M6.5 has none)
    battle = battle_module.Battle(roster=roster, layouts=layouts, first_side=first, **options)
    battle.take_events()
    record = {"group": group, "seed": seed, "first": first, "levels": 0,
              "roster": {side: [c.__name__ for c in roster[side]] for side in roster},
              "exp": defaultdict(lambda: defaultdict(int)),        # role -> source -> EXP
              "level_ups": defaultdict(int), "turns": defaultdict(int),
              "uses": defaultdict(lambda: [0, 0, 0])}               # kind -> [uses, actor EXP, damage]
    for _ in range(MAX_TURNS):
        if battle.is_over():
            break
        side = battle.active_side
        plan = ais[side].take_turn(battle)
        if plan is None:
            raise RuntimeError(f"{group} seed {seed}: the AI found no move")
        actor = battle.teams[side].characters[plan.actor_index]
        role = type(actor).__name__
        kind = {"attack": "Attack", "defend": "Defend"}.get(plan.action, actor.SPECIAL_NAME)
        record["turns"][role] += 1
        events = battle.take_events()
        while battle.projectiles:
            battle.update()
            events += battle.take_events()
        use = record["uses"][kind]
        use[0] += 1
        for event in events:
            if event["type"] == "explosion":
                use[2] += sum(hit["damage"] for hit in event["characters_hit"])
            if event["type"] != "exp":
                continue
            who = event.get("role", event["name"])               # before M6.5 the name was the role
            source = event.get("source")
            if source is None:                                   # before M6.5: only the actor earned EXP
                source = "support" if plan.action == "special" and role in SUPPORT_SPECIALS else "attack"
            record["exp"][who][source] += event["amount"]
            record["level_ups"][who] += event["levels"]
            record["levels"] += event["levels"]
            if source in ("attack", "support") and event["side"] == side:
                use[1] += event["amount"]
    record.update(rounds=battle.round_number, winner=battle.winner, reason=battle.end_reason,
                  first_won=battle.winner == first)
    return json.loads(json.dumps(record))


def run(options):
    tasks = [(options.code, options.progression, job) for job in jobs(options.seeds, options.groups)]
    with multiprocessing.Pool(options.workers) as pool, open(options.out, "w", encoding="utf-8") as out:
        for done, record in enumerate(pool.imap_unordered(play, tasks, chunksize=2), start=1):
            out.write(json.dumps(record) + "\n")
            if done % 50 == 0:
                print(f"{done}/{len(tasks)} matches", flush=True)


def read(path):
    with open(path, encoding="utf-8") as lines:
        return [json.loads(line) for line in lines]


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def report(options):
    systems = {"baseline": read(options.baseline), "proposed": read(options.proposed)}
    print("## Matches by group\n")
    print("| Group | n | Rounds (base → new) | Timeout (base → new) | Level-ups per match (base → new) "
          "| LEFT wins (base → new) |")
    print("|---|---:|---:|---:|---:|---:|")
    groups = list(dict.fromkeys(r["group"] for r in systems["baseline"]))
    for group in groups + ["ALL 1v1", "ALL 3v3", "ALL"]:
        def pick(records):
            if group == "ALL":
                return records
            if group.startswith("ALL "):
                size = int(group[4])
                return [r for r in records if len(r["roster"]["left"]) == size]
            return [r for r in records if r["group"] == group]
        base, new = pick(systems["baseline"]), pick(systems["proposed"])
        cells = []
        for measure, fmt in ((lambda r: r["rounds"], "{:.1f}"), (lambda r: r["reason"] == "timeout", "{:.0%}"),
                             (lambda r: r["levels"], "{:.2f}"), (lambda r: r["winner"] == "left", "{:.0%}")):
            cells.append(f"{fmt.format(mean(map(measure, base)))} → {fmt.format(mean(map(measure, new)))}")
        print(f"| {group} | {len(base)} | " + " | ".join(cells) + " |")

    print("\n## EXP and level-ups by role (all matches)\n")
    print("| Role | Turns | EXP per turn (base → new) | of which defense (new) | Level-ups per 100 turns "
          "(base → new) |")
    print("|---|---:|---:|---:|---:|")
    for role in ROLES:
        row = {}
        for name, records in systems.items():
            turns = sum(r["turns"].get(role, 0) for r in records)
            exp = sum(sum(r["exp"].get(role, {}).values()) for r in records)
            defense = sum(r["exp"].get(role, {}).get("defense", 0) for r in records)
            ups = sum(r["level_ups"].get(role, 0) for r in records)
            row[name] = (turns, exp / max(turns, 1), defense / max(turns, 1), 100 * ups / max(turns, 1))
        print(f"| {role} | {row['baseline'][0]} | {row['baseline'][1]:.1f} → {row['proposed'][1]:.1f} | "
              f"{row['proposed'][2]:.1f} | {row['baseline'][3]:.1f} → {row['proposed'][3]:.1f} |")

    print("\n## Actor EXP per use, by action (all matches)\n")
    print("| Action | Shells | Uses (base / new) | Character damage per use (base → new) "
          "| Actor EXP per use (base → new) |")
    print("|---|---|---:|---:|---:|")
    kinds = ["Attack", "Power Shot", "Triple Volley", "Airburst", "Rally", "Repair", "Field Dressing", "Defend"]
    for kind in kinds:
        totals = {}
        for name, records in systems.items():
            uses = sum(r["uses"].get(kind, [0, 0, 0])[0] for r in records)
            exp = sum(r["uses"].get(kind, [0, 0, 0])[1] for r in records)
            damage = sum(r["uses"].get(kind, [0, 0, 0])[2] for r in records)
            totals[name] = (uses, damage / max(uses, 1), exp / max(uses, 1))
        shells = "3" if kind == "Triple Volley" else "1 → 5" if kind == "Airburst" else (
            "1" if kind in ("Attack", "Power Shot") else "0")
        b, n = totals["baseline"], totals["proposed"]
        print(f"| {kind} | {shells} | {b[0]} / {n[0]} | {b[1]:.1f} → {n[1]:.1f} | {b[2]:.1f} → {n[2]:.1f} |")

    print("\n## Offensive and defensive roles (all matches)\n")
    print("| Roles | EXP per turn (base → new) | Level-ups per 100 turns (base → new) |")
    print("|---|---:|---:|")
    for label, members in (("Offensive (Archer, Gunner, Bombardier)", ("Archer", "Gunner", "Bombardier")),
                           ("Defensive/support (Knight, Engineer, Medic)", ("Knight", "Engineer", "Medic"))):
        cells = []
        for measure in ("exp", "ups"):
            values = []
            for records in systems.values():
                turns = sum(r["turns"].get(role, 0) for r in records for role in members)
                if measure == "exp":
                    total = sum(sum(r["exp"].get(role, {}).values()) for r in records for role in members)
                    values.append(f"{total / max(turns, 1):.1f}")
                else:
                    total = sum(r["level_ups"].get(role, 0) for r in records for role in members)
                    values.append(f"{100 * total / max(turns, 1):.1f}")
            cells.append(" → ".join(values))
        print(f"| {label} | " + " | ".join(cells) + " |")


def main():
    sys.stdout.reconfigure(encoding="utf-8")                 # the tables use "→" (Windows consoles)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run")
    run_parser.add_argument("--code", required=True)
    run_parser.add_argument("--out", required=True)
    run_parser.add_argument("--seeds", type=int, default=10)
    run_parser.add_argument("--groups", help="only these fixed matchups, e.g. M-K,B-K (default: all)")
    run_parser.add_argument("--progression", choices=("classic", "spec"),
                            help="the EXP system (M6.5 code only; default: the code's own PROGRESSION)")
    run_parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    report_parser = commands.add_parser("report")
    report_parser.add_argument("baseline")
    report_parser.add_argument("proposed")
    options = parser.parse_args()
    run(options) if options.command == "run" else report(options)


if __name__ == "__main__":
    main()
```
<!-- source-appendix:end -->

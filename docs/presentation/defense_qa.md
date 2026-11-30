# Castle Siege — Defense Q&A

Short answers to questions the instructor may ask after the talk. Every fact comes from the final
report (`docs/M5_final_report.md`) and the frozen code (commit `bc75e51`). Say the short answer first;
use the "If they ask more" line only when needed.

**Student-owned answers:** questions 17 and 18 are about you. They are marked
**[STUDENT TO COMPLETE]**: answer them from your own experience. Nothing there is written for you.

---

## Object-oriented design

**1. Where do you use inheritance?**
The six roles (Knight, Archer, Engineer, Gunner, Bombardier, Medic) inherit from the `Character`
base class. Health, damage, Defend, cooldowns, EXP and levels are written once in `Character`; each
subclass sets its own numbers and overrides `use_special()`.
*If they ask more:* `Engineer` and `Medic` also extend `special_blocked_reason()` with `super()`, for
"nothing to repair" and "nobody to heal" (`characters.py`).

**2. Show me polymorphism.**
`Battle.perform_action` calls `actor.use_special(team)` without checking the role. The same call makes
a Knight's allies defend, returns a shot for the Archer, Gunner or Bombardier, repairs cover for the
Engineer and heals for the Medic.

**3. How do you use encapsulation?**
Internal state is protected through read-only properties and controlled methods. Important values
use Python's leading-underscore convention for internal state (Python does not enforce privacy): a
character's `_hp`, `_exp`, `_level` and special cooldown; a block's `_hp`; the cannon's `_angle` and
`_power`. Other code reads them through read-only properties, which have no setters, and changes them
only through methods that keep them valid (HP never below 0 or above its maximum, levels only through
`gain_exp()`, the cannon's aim always clamped to the legal range).

**4. How are the classes connected?**
A `Battle` owns two `Team`s, two `Castle`s (the cover) and two `Cannon`s. A `Team` owns its one to
three characters; a `Castle` owns up to six `Block`s. `Game` owns the current `Battle`, the `MatchLog`
of a real match and, against the computer, an `AIController`. The full diagram has 26 classes
(report Appendix A).

## Game loop and GUI

**5. How does the game loop work?**
`main()` runs 60 times a second: `pygame.event.get()` → `Game.handle_event()` → `Game.update()` →
`Game.draw()` → `pygame.display.flip()` → `clock.tick(60)`. The current screen ("select", "cover",
"battle" or "result") decides what a key or click does.

**6. How do the rules talk to the screen?**
Through events. `Battle` never imports Pygame; it records what happened (a shot, an explosion, EXP,
the end of the game) as small dictionaries. Each frame `Game.update()` takes them with
`take_events()`, and `show_event()` turns each one into a combat-log line, floating numbers, a sound
and a match-log line. Health bars, the panel and the status card are drawn from the Battle's state.
*If they ask more:* before every frame, `refresh_buttons()` asks `Battle.why_not_allowed()` about each
action, so a button is enabled exactly when the rules allow it.

## Projectile physics

**7. How does a shell move?**
Speed = power × 7 pixels per second, split into x and y by the angle. Every 1/60 s the vertical speed
grows by gravity (400 × 1/60), then the position moves (semi-implicit Euler with a fixed step). A fixed
step means the same aim always gives the same flight. A shell still flying after 600 steps is a miss.

**8. Why can't a fast shell pass through a thin block?**
Swept collision: `segment_entry()` tests the whole line segment the shell moves along in one step
against every enemy block and character rectangle, not just the end point. All touches are sorted, and
the first one is the hit.

**9. How is damage calculated?**
Damage = int(ATK × multiplier) − DEF, at least 1, then halved if the target defends. The multiplier is
1.0 for Attack, 1.25 for Guarded Strike and 1.5 for Power Shot (which ignores DEF). There is no random
part, so tests can check exact numbers. A standing block between the explosion and a character shields
it; a direct hit is never shielded.

**10. What happens with several shells in one attack?**
A Triple Volley fires three shells; an Airburst shell splits into five. Each shell explodes on its own
and is removed from `Battle.projectiles`. Only when the list is empty (all projectiles resolved) does
`_end_attack()` settle the attack once: one EXP award, one winner check, one change of turn. The classic
EXP award (checked against `bc75e51`): +10 if any shell damaged an enemy character or an enemy cover
block (damaging cover alone is enough), +20 more for each enemy character defeated; a miss earns
nothing.

## AI decision-making

**11. How does the computer choose a move?**
It simulates. For each option it makes a copy of the battle (`copy.deepcopy`), plays the shot with the
real rules on the copy and scores the result: enemy HP removed as a share of the HP left, a bonus for
each defeat and +10 for a win; breaking cover that hides an enemy counts half. Then it picks one of the
best options and adds an aiming error. It acts only through `perform_action()`, like a player, so it
cannot break the rules.

**12. What do the difficulty levels change?**
How carefully it chooses and how well it aims. Easy picks among the best 4 options with up to ±4° and
±5 power error; Normal among 3 with ±3° / ±4; Hard always picks the best with ±1° / ±2. Specials are
considered on 25 %, 50 % or every turn.
*If they ask more (memoization and generators):* because the rules have no randomness, the same shot
always ends the same way, so `AIController.imagine()` remembers each imagined shot during one decision
(memoization). `thinking_ahead()` is a generator: during the computer's 40-frame pause it runs for at
most 10 ms per frame, so the window stays responsive. A test checks that the decision is the same with
or without thinking ahead.

## Testing

**13. How did you test the game?**
707 automated `unittest` tests in 14 files, all passing on the final commit (0 failed, 0 errors,
0 skipped; "Ran 707 tests in 262.296s"). They include unit tests of the rules and characters,
integration tests of whole turns and complete computer-vs-computer matches, and interface tests that
click and press keys in the real `Game` on a hidden display. The project owner also tested the final
features by hand (default 3 v 3, names, status card, logs).
*If they ask more:* run `python -m unittest discover tests`. The AI takes a random seed, so its tests
repeat exactly. Boundary cases include HP never below 0, the level-5 cap, an elimination on the last turn
of round 30, and three shells giving one EXP award.

**14. Does it work on macOS?**
It has **not** been verified by a person on a real Mac. A macOS bug (text drawn as solid bars) was
fixed, and an emulation test checks the Mac window format on Windows, but that is not a run on a Mac.

## Logging

**15. What does the match log contain, and why does Game own it?**
Every real match writes `logs/match_YYYY-MM-DD_HH-MM-SS.txt`, with a time on every line: the mode and
level, both teams (names, roles, starting stats) and cover, then every turn, shot, damage, EXP,
healing, repair, defeat and the result. `MatchLog` belongs to `Game`, not to `Battle`, so the AI's
imagined copies of the battle can never write to it. If the file can't be written, the game keeps
running and says so once.

## Design differences from the specification

**16. Where does your game differ from the specification?**
These differences are deliberate, and the report does not claim exact compliance:
- **One selected character acts per team turn**, not every character.
- **Projectile-based targeting:** the player aims a shared cannon (angle and power) instead of choosing
  a target, so shots can miss and cover can shield.
- **Simulation-based AI** instead of fixed rules.
- **Classic EXP:** the newer specification's EXP rules (100 EXP per level, EXP from damage, defender
  EXP) were built and tested but **not adopted**. In seeded AI-vs-AI matches (800 per system, plus
  1,200 per system for the Medic and Bombardier 1v1 matchups), they weakened the Medic and the
  Bombardier in all six of their 1v1 matchups. The game keeps `PROGRESSION = "classic"`.
- Damage is deterministic (ATK − DEF, at least 1) instead of the course's random reference formula.
- Our additions (cover, Guarded Strike, the anti-stall rule, the 30-round draw, two-player mode,
  Reflex Aim, names, logs) have not been approved by the instructor.

## AI-assisted development and your contribution

**17. Did you use AI tools? Who did what?**
Answer honestly, as in the report's AI disclosure (section 9):
- ChatGPT acted as the project manager: milestone plans, briefs, constraints, reviews and approvals.
- Claude Code (an AI coding assistant) wrote the Python code and the tests, ran them, and wrote the
  documentation, the diagrams, the screenshots and the report PDF.
- The project owner tested the game by hand, reported problems and accepted each milestone.

**[STUDENT TO COMPLETE]** Add what you designed, decided, tested or wrote yourself, in your own words.
Check the course's AI policy first (the report marks this as **[STUDENT TO CONFIRM]**).

**18. What was the hardest part, and what did you learn?**
**[STUDENT TO COMPLETE]** Answer from your own experience. Do not use an answer written for you. If it
helps, the project's main technical topics were object-oriented design, the game loop and event-driven
GUI, projectile physics with swept collision, the simulation-based AI and automated testing.

## Other likely questions

**19. What are the known limitations?**
Native macOS not verified by a person; names after a rematch or a new match checked only by automated
tests; balance measured with AI-vs-AI simulations, not human players; the `Game` class is large
(`main.py` has 3,728 lines) and was not refactored after the feature freeze; the specification's EXP
rules are not enabled.

**20. Was the victory screenshot a real game?**
Yes: a complete, unmodified match against the computer at commit `bc75e51`. A script entered the LEFT
team's moves through the game's normal controls, and the game's built-in AI chose those moves. No HP or
other value was changed. The other screenshots on the slides are "scripted": moves chosen to show a
screen. The two short videos (Slides 1 and 4) were recorded from the real game in the same way, with
scripted inputs; the recording tool checks that their frames match the committed screenshots 04 and 09.

**21. How do you win, and can a match end in a draw?**
A team wins by defeating every enemy character; destroying cover never wins by itself. If round 30
ends with both teams alive, the match is a draw ("Time limit reached").

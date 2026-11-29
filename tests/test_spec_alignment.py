"""Tests for M6.5, the alignment with the newer Turn-Based Battle Game specification
(docs/M6.5_spec_alignment.md): 3 v 3 by default, character names (chosen by people, AI + two
digits for the computer), a status card, a log file for each match, and the specification's EXP
rules (a fixed 100 EXP per promotion, attacker EXP from effective damage, defender EXP from DEF).

The game plays the classic EXP rules (battle.PROGRESSION). The specification's rules were evaluated
and not adopted (PM decision): the seeded balance runs found they weaken the Medic and the
Bombardier in 1v1. They stay as a tested experiment; their tests below ask for progression="spec".

The rules tests use only the standard library. The screen tests need Pygame (they are skipped
without it) and use SDL's "dummy" drivers, as tests/test_main.py does.
"""
import copy
import datetime
import os
import random
import re
import shutil
import tempfile
import unittest
import unittest.mock

import test_main
from test_main import FRONT_CHARACTER as OVER_THE_COVER   # the slot-0 enemy, behind the default cover
from test_main import HARMLESS, aim, end_match_now, finish_shot, load_sdl, restart_with_r
from test_combat import FRONT_CHARACTER, ON_THE_FRONT_BLOCK, act   # FRONT_CHARACTER: in an open field
from ai import AIController
from test_six_roles import AIRBURST_ON_FRONT, FRONT_THREE, OPEN, VOLLEY_ON_FRONT, combat, fly, of_type
from test_six_roles import aim as aim_battle
from battle import (DEFENDER_BONUS_DAMAGE, EXP_FOR_DEFEAT, EXP_FOR_HIT, EXP_FOR_SUPPORT_SPECIAL, PROGRESSION,
                    Battle, attacker_exp, defender_exp)
from battle_feedback import describe_event, log_lines
from characters import (LEVEL_UP_ATK, LEVEL_UP_DEF, LEVEL_UP_HP, MAX_LEVEL, PROMOTION_EXP, Archer, Bombardier,
                        Engineer, Gunner, Knight, Medic)
from match_log import MatchLog
from setup_choices import DEFAULT_TEAM_SIZE, MAX_NAME_LENGTH, TeamSelection, ai_names, clean_name

pygame = test_main.pygame
if pygame is not None:
    import drawing
    import main

OUT_OF_FIELD = (40, 88)            # from LEFT over everything and off the right edge
STAMP = r"^\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\] "
AI_NAME = re.compile(r"^AI\d\d$")


def exp_events(events):
    return [(e["side"], e["role"], e["source"], e["amount"]) for e in of_type(events, "exp")]


# ----- EXP and promotions (characters.py, battle.py) ------------------------------------------

class ProgressionChoiceTest(unittest.TestCase):
    def test_the_game_keeps_the_classic_rules(self):
        self.assertEqual(PROGRESSION, "classic")
        battle = combat([Knight], [Archer], layouts=OPEN)
        self.assertEqual(battle.progression, "classic")
        self.assertEqual(battle.teams["left"].characters[0].exp_to_next_level(), 30)
        _, events = act(battle, 0, "attack", FRONT_CHARACTER)        # 26 damage
        self.assertEqual(exp_events(events), [("left", "Knight", "attack", EXP_FOR_HIT)])   # no defender EXP
        battle.reset()
        self.assertEqual(battle.progression, "classic")              # a rematch keeps the system

    def test_each_battle_may_choose_and_nothing_else_is_accepted(self):
        battle = combat([Knight], [Archer], progression="spec")
        self.assertEqual([c.exp_to_next_level() for c in battle.teams["left"].characters], [100])
        with self.assertRaises(ValueError):
            combat([Knight], [Archer], progression="random")
        with self.assertRaises(ValueError):
            Knight("K", "left", "fast")

    def test_both_systems_give_20_per_defeat_and_5_for_support(self):
        self.assertEqual(attacker_exp(26, 1, hit=True, progression="classic"), EXP_FOR_HIT + EXP_FOR_DEFEAT)
        self.assertEqual(attacker_exp(0, 0, hit=False, progression="classic"), 0)
        self.assertEqual(attacker_exp(26, 1, progression="spec"), 26 + EXP_FOR_DEFEAT)
        battle = combat([Knight, Archer], [Knight], layouts=OPEN)
        _, events = act(battle, 0, "special")                        # Rally
        self.assertEqual(exp_events(events), [("left", "Knight", "support", EXP_FOR_SUPPORT_SPECIAL)])


class PromotionTest(unittest.TestCase):
    def test_a_promotion_needs_100_exp_and_spends_them(self):
        knight = Knight("K", "left", "spec")
        self.assertEqual(PROMOTION_EXP, 100)
        self.assertEqual(knight.gain_exp(99), 0)
        self.assertEqual((knight.level, knight.exp, knight.exp_to_next_level()), (1, 99, 100))
        self.assertEqual(knight.gain_exp(1), 1)
        self.assertEqual((knight.level, knight.exp, knight.exp_to_next_level()), (2, 0, 100))

    def test_one_award_can_give_several_promotions_and_the_rest_carries_over(self):
        archer = Archer("A", "left", "spec")
        self.assertEqual(archer.gain_exp(230), 2)
        self.assertEqual((archer.level, archer.exp), (3, 30))

    def test_promotions_stop_at_the_top_level(self):
        knight = Knight("K", "left", "spec")
        self.assertEqual(knight.gain_exp(1000), MAX_LEVEL - 1)
        self.assertEqual((knight.level, knight.exp), (MAX_LEVEL, 0))
        self.assertEqual(knight.gain_exp(100), 0)

    def test_each_promotion_keeps_the_old_bonuses(self):
        knight = Knight("K", "left", "spec")
        knight.take_damage(40)
        knight.gain_exp(200)
        self.assertEqual((knight.max_hp, knight.hp), (140 + 2 * LEVEL_UP_HP, 100 + 2 * LEVEL_UP_HP))
        self.assertEqual((knight.atk, knight.defense), (30 + 2 * LEVEL_UP_ATK, 12 + 2 * LEVEL_UP_DEF))

    def test_a_defeated_character_is_never_revived_by_exp(self):
        medic = Medic("M", "right", "spec")
        medic.take_damage(500)
        self.assertEqual(medic.gain_exp(500), 0)
        self.assertEqual((medic.hp, medic.level), (0, 1))


class ExpFormulaTest(unittest.TestCase):
    def test_attacker_exp_is_the_effective_damage_plus_20_per_defeat(self):
        self.assertEqual(attacker_exp(27, 0, progression="spec"), 27)
        self.assertEqual(attacker_exp(30, 1, progression="spec"), 30 + EXP_FOR_DEFEAT)
        self.assertEqual(attacker_exp(0, 0, progression="spec"), 0)
        self.assertEqual(attacker_exp(26, 0, hit=True), EXP_FOR_HIT)    # left out: the game's (classic)

    def test_defender_exp_is_def_with_20_percent_over_10_damage(self):
        self.assertEqual(DEFENDER_BONUS_DAMAGE, 10)
        self.assertEqual(defender_exp(12, 10), 12)          # 10 is not over 10
        self.assertEqual(defender_exp(12, 11), 14)          # 14.4, rounded down
        self.assertEqual(defender_exp(4, 26), 4)            # 4.8, rounded down
        self.assertEqual(defender_exp(7, 1), 7)

    def test_defender_exp_is_150_percent_for_no_damage(self):
        # Damage is at least 1 in play (calculate_damage), so only the formula can be given 0.
        self.assertEqual(defender_exp(6, 0), 9)
        self.assertEqual(defender_exp(12, -3), 18)


class BattleExpTest(unittest.TestCase):
    def test_one_shell_attack_gives_the_damage_to_the_attacker_and_def_to_the_defender(self):
        battle = combat([Knight], [Archer], layouts=OPEN, progression="spec")
        _, events = act(battle, 0, "attack", FRONT_CHARACTER)        # 30 - 4 = 26 damage
        self.assertEqual(exp_events(events), [("left", "Knight", "attack", 26),
                                              ("right", "Archer", "defense", 4)])   # 4 x 1.2 = 4.8 -> 4
        defense = of_type(events, "exp")[1]
        self.assertEqual((defense["damage"], defense["exp"], defense["next"]), (26, 4, 100))
        self.assertEqual(log_lines(defense),
                         ["RIGHT Archer gains 4 EXP for taking a hit (26 HP lost) (EXP 4/100)."])

    def test_triple_volley_is_settled_once_for_its_three_shells(self):
        battle = combat([Gunner], FRONT_THREE, layouts=OPEN, progression="spec")
        aim_battle(battle, "left", *VOLLEY_ON_FRONT)
        battle.perform_action(0, "special")
        events = battle.take_events() + fly(battle)
        self.assertEqual(len(of_type(events, "explosion")), 3)       # three hits of 9 on the Knight
        self.assertEqual(exp_events(events), [("left", "Gunner", "attack", 27),
                                              ("right", "Knight", "defense", 14)])  # once, not three times
        types = [e["type"] for e in events]
        self.assertEqual(types.count("turn"), 1)
        self.assertLess(max(i for i, t in enumerate(types) if t == "exp"), types.index("turn"))

    def test_airburst_defender_exp_counts_the_whole_attack_once(self):
        battle = combat([Bombardier], FRONT_THREE, layouts=OPEN, progression="spec")
        aim_battle(battle, "left", *AIRBURST_ON_FRONT)
        battle.perform_action(0, "special")
        events = battle.take_events() + fly(battle)
        self.assertEqual([e["kind"] for e in of_type(events, "explosion")].count("character"), 3)
        # 3 x 2 = 6 damage in all: not over 10, so the Knight gets its DEF (12) once.
        self.assertEqual(exp_events(events), [("left", "Bombardier", "attack", 6),
                                              ("right", "Knight", "defense", 12)])

    def test_overkill_earns_nothing_and_a_defeated_defender_gets_no_exp(self):
        battle = combat([Bombardier], [Archer], layouts=OPEN, progression="spec")
        archer = battle.teams["right"].characters[0]
        archer.take_damage(archer.hp - 5)                            # one small shell (10) defeats it
        aim_battle(battle, "left", *AIRBURST_ON_FRONT)
        battle.perform_action(0, "special")
        events = battle.take_events() + fly(battle)
        self.assertEqual(exp_events(events), [("left", "Bombardier", "attack", 5 + EXP_FOR_DEFEAT)])
        self.assertEqual(archer.hp, 0)

    def test_a_shielded_character_and_a_miss_get_nothing(self):
        battle = combat([Knight], [Knight], layouts={"left": (), "right": (0,)}, progression="spec")
        _, events = act(battle, 0, "attack", ON_THE_FRONT_BLOCK)    # the block shields the Knight
        self.assertEqual(of_type(events, "explosion")[0]["covered"], ["Knight"])
        self.assertEqual(of_type(events, "exp"), [])                 # cover damage gives no EXP now
        for aim_at in (HARMLESS, OUT_OF_FIELD):
            with self.subTest(aim=aim_at):
                battle = combat([Knight], [Archer], layouts=OPEN, progression="spec")
                _, events = act(battle, 0, "attack", aim_at)
                self.assertEqual(of_type(events, "exp"), [])

    def test_support_specials_still_give_5(self):
        battle = combat([Knight, Archer], [Knight], layouts=OPEN, progression="spec")
        _, events = act(battle, 0, "special")                        # Rally
        self.assertEqual(exp_events(events), [("left", "Knight", "support", EXP_FOR_SUPPORT_SPECIAL)])

    def test_a_big_attack_can_promote_twice_and_a_defender_promotes_too(self):
        battle = combat([Knight], [Archer], layouts=OPEN, progression="spec")
        knight, archer = battle.teams["left"].characters[0], battle.teams["right"].characters[0]
        knight.gain_exp(190)                                         # level 2, 90 EXP
        archer.gain_exp(97)                                          # 3 short of a promotion
        _, events = act(battle, 0, "attack", FRONT_CHARACTER)        # 33 - 4 = 29 damage
        attack, defense = of_type(events, "exp")
        self.assertEqual((attack["amount"], attack["levels"], attack["level"], attack["exp"]), (29, 1, 3, 19))
        self.assertEqual((defense["amount"], defense["levels"], defense["level"]), (4, 1, 2))
        self.assertEqual((archer.hp, archer.max_hp), (90 - 29 + LEVEL_UP_HP, 90 + LEVEL_UP_HP))


# ----- names and roles (battle.py, setup_choices.py) ------------------------------------------

class NameRulesTest(unittest.TestCase):
    def test_3v3_is_the_default(self):
        self.assertEqual(DEFAULT_TEAM_SIZE, 3)
        self.assertEqual(TeamSelection().team_size, 3)

    def test_a_name_is_cleaned(self):
        self.assertEqual(clean_name("  Sir   Bob  "), "Sir Bob")
        self.assertEqual(clean_name("骑士Max"), "Max")               # the font has no Chinese
        self.assertEqual(len(clean_name("A" * 40)), MAX_NAME_LENGTH)
        self.assertEqual(clean_name("   "), "")

    def test_set_name_falls_back_to_the_role_and_refuses_confusing_names(self):
        selection = TeamSelection()
        for role in (Knight, Archer):
            selection.toggle("left", role)
        self.assertIsNone(selection.set_name("left", Knight, "Sir Bob"))
        self.assertEqual(selection.team_names("left"), ["Sir Bob", "Archer"])
        self.assertIn("teammate", selection.set_name("left", Archer, "sir bob"))
        self.assertIn("another role", selection.set_name("left", Archer, "Medic"))
        self.assertIsNone(selection.set_name("left", Knight, "  "))  # empty: the role's name again
        self.assertEqual(selection.team_names("left"), ["Knight", "Archer"])

    def test_names_go_with_their_picks(self):
        selection = TeamSelection()
        for role in (Knight, Archer, Medic):
            selection.toggle("left", role)
        selection.set_name("left", Medic, "Doc")
        selection.set_name("left", Archer, "Robin")
        selection.toggle("left", Archer)                             # removed: its name goes too
        self.assertEqual(selection.team_names("left"), ["Knight", "Doc"])
        selection.toggle("left", Archer)
        self.assertEqual(selection.team_names("left"), ["Knight", "Doc", "Archer"])
        selection.set_team_size(1)
        self.assertEqual((selection.team_names("left"), selection.names["left"]), (["Knight"], {}))

    def test_computer_names_are_ai_and_two_digits_and_differ_in_a_team(self):
        for seed in range(200):
            names = ai_names(3, random.Random(seed))
            self.assertTrue(all(AI_NAME.match(name) for name in names), names)
            self.assertEqual(len(set(names)), 3)

    def test_a_battle_uses_the_names_and_keeps_them_for_a_rematch(self):
        battle = Battle({"left": [Knight, Medic], "right": [Archer]},
                        names={"left": ["Sir Bob", "Doc"], "right": ["AI42"]})
        battle.reset(first_side="right")
        self.assertEqual([c.name for c in battle.teams["left"].characters], ["Sir Bob", "Doc"])
        self.assertEqual([(c.name, c.role) for c in battle.teams["right"].characters], [("AI42", "Archer")])

    def test_a_team_never_has_two_characters_with_one_name(self):
        with self.assertRaises(ValueError):
            Battle({"left": [Knight, Medic], "right": [Archer]}, names={"left": ["Max", "max"]})
        with self.assertRaises(ValueError):
            Battle({"left": [Knight, Medic], "right": [Archer]}, names={"left": ["Max"]})

    def test_the_role_decides_what_a_character_does_never_its_name(self):
        # A Knight called "Medic" still rallies; a Medic called "Knight" still heals.
        battle = Battle({"left": [Knight, Medic], "right": [Archer]}, layouts=OPEN,
                        names={"left": ["Medic", "Knight"], "right": ["Engineer"]})
        knight, medic = battle.teams["left"].characters
        _, events = act(battle, 0, "special")
        self.assertTrue(knight.is_defending and medic.is_defending)
        special = of_type(events, "special")[0]
        self.assertEqual((special["slot"], special["role"], special["special"]), (0, "Knight", "Rally"))
        self.assertIn("Medic (Knight) uses Rally", log_lines(special)[0])

    def test_the_screens_log_shows_a_named_character_with_its_role(self):
        # M6.5-R1: "AI87 (Knight)"; an unnamed character reads as before ("Knight").
        attack = {"type": "action", "side": "right", "slot": 0, "name": "AI87", "role": "Knight",
                  "action": "attack"}
        self.assertEqual(describe_event(attack), ["RIGHT AI87 (Knight) attacks."])
        self.assertEqual(describe_event({**attack, "side": "left", "name": "Knight"}), ["LEFT Knight attacks."])
        battle = Battle({"left": [Knight], "right": [Archer]}, layouts=OPEN, names={"right": ["AI42"]})
        _, events = act(battle, 0, "attack", FRONT_CHARACTER)
        self.assertIn("RIGHT AI42 (Archer) takes 26 damage.", describe_event(of_type(events, "explosion")[0]))
        battle.teams["left"].characters[0].take_damage(10)             # (nothing else matters here)
        _, events = act(battle, 0, "special")                          # RIGHT's Archer: Power Shot
        self.assertEqual(describe_event(of_type(events, "special")[0]), ["RIGHT AI42 (Archer) uses Power Shot!"])

    def test_the_log_names_a_shielded_character_with_its_role_and_says_why_a_shell_missed(self):
        battle = Battle({"left": [Knight], "right": [Knight]}, layouts={"left": (), "right": (0,)},
                        names={"right": ["Bulwark"]})
        _, events = act(battle, 0, "attack", ON_THE_FRONT_BLOCK)
        self.assertIn("RIGHT Bulwark (Knight) was shielded by cover (no damage).",
                      log_lines(of_type(events, "explosion")[0]))
        self.assertIn("flight time ran out", log_lines({"type": "miss", "reason": "timeout"})[0])
        self.assertIn("flew off the battlefield", log_lines({"type": "miss", "reason": "offscreen"})[0])

    def test_the_computer_decides_the_same_way_whatever_the_names(self):
        plans = []
        for names in (None, {"left": ["Sir Bob", "Doc", "Ace"], "right": ["AI01", "AI02", "AI03"]}):
            battle = Battle({"left": [Knight, Medic, Archer], "right": [Engineer, Gunner, Medic]}, names=names)
            battle.teams["right"].characters[1].take_damage(50)       # someone to heal
            battle.active_side = "right"
            plan = AIController("right", "hard", seed=7).choose(battle)
            plans.append((plan.actor_index, plan.action, plan.angle, plan.power))
        self.assertEqual(plans[0], plans[1])


# ----- the match log file (match_log.py) -------------------------------------------------------

class MatchLogFileTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.clock = lambda: datetime.datetime(2026, 11, 28, 15, 7, 42)

    def test_every_line_has_the_time_and_two_matches_in_one_second_get_two_files(self):
        first, second = MatchLog(self.folder, self.clock), MatchLog(self.folder, self.clock)
        self.assertTrue(first.start(["Castle Siege match log"]))
        self.assertTrue(second.start(["Castle Siege match log"]))
        self.assertEqual((first.path.name, second.path.name),
                         ("match_2026-11-28_15-07-42.txt", "match_2026-11-28_15-07-42_2.txt"))
        first.write(["LEFT team's turn."])
        first.close(["Result: draw."])
        second.close()
        with open(first.path, encoding="utf-8") as file:
            self.assertEqual(file.read().splitlines(), ["[2026-11-28 15:07:42] Castle Siege match log",
                                                        "[2026-11-28 15:07:42] LEFT team's turn.",
                                                        "[2026-11-28 15:07:42] Result: draw."])
        self.assertFalse(first.write(["late"]))                    # closed: nothing more is written
        first.close()                                               # closing twice is harmless

    def test_a_folder_that_cannot_be_made_is_reported_not_raised(self):
        blocker = os.path.join(self.folder, "not_a_folder")
        with open(blocker, "w", encoding="utf-8"):
            pass
        log = MatchLog(blocker, self.clock)
        self.assertFalse(log.start(["header"]))
        self.assertFalse(log.active)
        self.assertIsNotNone(log.problem)

    def test_a_write_error_ends_the_log_quietly(self):
        log = MatchLog(self.folder, self.clock)
        log.start(["header"])
        with unittest.mock.patch.object(log._file, "write", side_effect=OSError("disk full")):
            self.assertFalse(log.write(["a line"]))
        self.assertFalse(log.active)
        self.assertEqual(log.problem, "disk full")


# ----- the screens (main.py) ------------------------------------------------------------------

@unittest.skipIf(pygame is None, "Pygame is not installed")
class NamingScreenTest(test_main.MainTestCase):
    def type_keys(self, *items):
        """Strings arrive as typed text (TEXTINPUT), numbers as key presses (KEYDOWN, then KEYUP)."""
        for item in items:
            if isinstance(item, str):
                self.game.handle_event(pygame.event.Event(pygame.TEXTINPUT, text=item))
            else:
                self.game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=item, mod=0))
                self.game.handle_event(pygame.event.Event(pygame.KEYUP, key=item, mod=0))

    def pick_left(self, roles=(Knight, Archer, Medic)):
        for role in roles:
            self.click(self.game.card_rects[("left", role)])

    def name(self, side, slot, *keys):
        self.click(self.game.roster_row_rects(side)[slot])
        self.type_keys(*keys)

    def test_the_selection_starts_at_3v3(self):
        self.assertEqual(self.game.selection.team_size, 3)
        self.pick_left()
        self.assertTrue(self.game.selection.is_complete())

    def test_click_a_row_type_a_name_and_press_enter(self):
        self.pick_left()
        self.assertIn("Press Rename on its card", self.game.message)
        self.click(self.game.roster_row_rects("left")[0])
        self.assertEqual(self.game.name_edit, ("left", 0))
        sdl = load_sdl()
        if sdl is not None:
            self.assertEqual(sdl.SDL_IsTextInputActive(), 1)          # text input only while typing
        self.type_keys("Sir ", "Bob", pygame.K_RETURN)
        self.assertIsNone(self.game.name_edit)
        if sdl is not None:
            self.assertEqual(sdl.SDL_IsTextInputActive(), 0)          # the input-method fix is back
        self.assertEqual(self.game.selection.team_names("left"), ["Sir Bob", "Archer", "Medic"])
        self.assertTrue(self.game.roster_info_lines("left", (0, 0))[0].startswith("1 Sir Bob (Knight)"))
        self.game.draw()

    # ----- M6.5-R1: the Rename button on each chosen card --------------------------------------

    def test_every_chosen_card_of_a_person_has_a_rename_button_and_the_computers_none(self):
        self.pick_left()
        self.assertEqual(set(self.game.rename_rects()), {("left", Knight), ("left", Archer), ("left", Medic)})
        self.click(self.game.mode_buttons["pvp"].rect)                 # two players: both teams
        for role in (Gunner, Engineer):
            self.click(self.game.card_rects[("right", role)])
        self.assertEqual({side for side, _ in self.game.rename_rects()}, {"left", "right"})
        self.assertIn(("right", Gunner), self.game.rename_rects())
        for (side, role), button in self.game.rename_rects().items():
            card = self.game.card_rects[(side, role)]
            self.assertTrue(self.game.card_band_rect(card).contains(button))
        self.game.draw()                                               # gold, so it stands out
        button = self.game.rename_rects()[("left", Knight)]
        self.assertEqual(tuple(self.screen.get_at((button.left + 2, button.centery)))[:3], drawing.BRASS)

    def test_the_rename_button_types_a_name_and_keeps_the_pick(self):
        self.pick_left()
        self.click(self.game.rename_rects()[("left", Archer)])
        self.assertEqual(self.game.name_edit, ("left", 1))
        self.assertEqual(self.game.selection.picks["left"], [Knight, Archer, Medic])   # not removed
        self.assertIn("Type a name for LEFT slot 2 (Archer)", self.game.message)
        self.type_keys("Robin")
        self.click(self.game.rename_rects()[("left", Archer)])        # its button again: done
        self.assertIsNone(self.game.name_edit)
        self.assertEqual(self.game.card_state_text("left", Archer), "2 · Robin")
        self.assertTrue(self.game.roster_info_lines("left", (0, 0))[1].startswith("2 Robin (Archer)"))
        self.assertEqual(self.game.card_state_text("left", Knight), "Slot 1 · front")    # unnamed: as before
        self.game.draw()

    def test_keys_while_typing_belong_to_the_name(self):
        self.pick_left()
        muted = self.game.sounds.muted
        self.name("left", 1, "Ann", pygame.K_BACKSPACE, pygame.K_m, "m")   # M types an m, no sound change
        self.assertEqual((self.game.name_text, self.game.sounds.muted), ("Anm", muted))
        self.type_keys(pygame.K_ESCAPE)                                   # Esc cancels, never quits
        self.assertTrue(self.game.running)
        self.assertIsNone(self.game.name_edit)
        self.assertEqual(self.game.selection.team_names("left")[1], "Archer")

    def test_long_and_foreign_text_is_limited(self):
        self.pick_left()
        self.name("left", 0, "ABCDEFGHIJKLMNOP")
        self.assertEqual(len(self.game.name_text), MAX_NAME_LENGTH)
        self.type_keys(pygame.K_BACKSPACE, "骑")
        self.assertIn("English letters", self.game.message)
        self.assertEqual(self.game.name_text, "ABCDEFGHIJK")

    def test_an_empty_name_is_the_role_and_a_teammates_name_is_refused(self):
        self.pick_left()
        self.name("left", 0, "Max", pygame.K_RETURN)
        self.name("left", 1, "MAX", pygame.K_RETURN)                      # refused: typing goes on
        self.assertEqual(self.game.name_edit, ("left", 1))
        self.assertIn("teammate", self.game.message)
        self.type_keys(pygame.K_BACKSPACE, pygame.K_BACKSPACE, pygame.K_BACKSPACE, pygame.K_TAB)
        self.assertEqual(self.game.name_edit, ("left", 2))                 # Tab: on to the next pick
        self.type_keys(pygame.K_RETURN)
        self.assertEqual(self.game.selection.team_names("left"), ["Max", "Archer", "Medic"])

    def test_an_input_methods_enter_finishes_its_text_not_the_name(self):
        self.pick_left()
        self.name("left", 0, "Li")
        self.game.handle_event(pygame.event.Event(pygame.TEXTEDITING, text="ming", start=4, length=0))
        self.type_keys(pygame.K_RETURN, pygame.K_BACKSPACE)            # the input method's keys
        self.assertEqual((self.game.name_edit, self.game.name_text), (("left", 0), "Li"))
        self.type_keys("明")                                            # its text: refused (not ASCII)
        self.assertIn("English letters", self.game.message)
        self.type_keys(pygame.K_RETURN)                                 # now Enter is ours again
        self.assertIsNone(self.game.name_edit)
        self.assertEqual(self.game.selection.team_names("left")[0], "Li")

    def test_the_enter_that_confirms_a_name_does_not_also_start(self):
        self.pick_left()
        self.click(self.game.roster_row_rects("left")[0])
        self.type_keys("Bo")
        down = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0)
        self.game.handle_event(down)                                      # confirms the name
        self.game.handle_event(down)                                      # key repeat: still held
        self.assertEqual(self.game.state, "select")
        self.game.handle_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN, mod=0))
        self.game.handle_event(down)                                      # a new press: next screen
        self.assertEqual(self.game.state, "cover")

    def test_two_players_name_both_teams_and_the_battle_uses_the_names(self):
        self.click(self.game.mode_buttons["pvp"].rect)
        self.pick_left()
        for role in (Gunner, Bombardier, Engineer):
            self.click(self.game.card_rects[("right", role)])
        self.name("left", 2, "Doc", pygame.K_RETURN)
        self.name("right", 0, "Boom", pygame.K_RETURN)
        self.click(self.game.start_button.rect)
        self.click(self.game.confirm_button.rect)
        self.click(self.game.confirm_button.rect)
        teams = self.game.battle.teams
        self.assertEqual([(c.name, c.role) for c in teams["left"].characters],
                         [("Knight", "Knight"), ("Archer", "Archer"), ("Doc", "Medic")])
        self.assertEqual([c.name for c in teams["right"].characters], ["Boom", "Bombardier", "Engineer"])

    def test_the_computer_gets_new_names_for_a_new_match_and_keeps_them_in_a_rematch(self):
        self.game = main.Game(self.screen, ai_seed=4)
        self.pick_left()
        self.name("left", 0, "Sir Bob", pygame.K_RETURN)
        self.click(self.game.start_button.rect)
        self.click(self.game.confirm_button.rect)
        right = [(c.name, c.role) for c in self.game.battle.teams["right"].characters]
        self.assertTrue(all(AI_NAME.match(name) for name, _ in right), right)
        self.assertEqual(len({name for name, _ in right}), 3)
        # M6.5-R1: on the battlefield each plate shows the computer's name and the role under it.
        self.assertEqual([self.game.plate_lines("right", i) for i in range(3)], right)
        end_match_now(self)
        self.click(self.game.rematch_button.rect)
        self.assertEqual([(c.name, c.role) for c in self.game.battle.teams["right"].characters], right)
        self.assertEqual(self.game.battle.teams["left"].characters[0].name, "Sir Bob")
        self.game.return_to_menu()                                        # (the computer moves first now)
        self.click(self.game.start_button.rect)
        self.click(self.game.confirm_button.rect)
        names = [c.name for c in self.game.battle.teams["right"].characters]
        self.assertNotEqual(names, [name for name, _ in right])           # a new match: new names
        self.assertEqual(self.game.battle.teams["left"].characters[0].name, "Sir Bob")   # people's kept


@unittest.skipIf(pygame is None, "Pygame is not installed")
class NamedBattleTest(test_main.MainTestCase):
    def setUp(self):
        super().setUp()
        # A Knight called "Medic" and an Archer called "Knight": only the class may decide anything.
        self.game.start_battle({"left": [Knight, Archer], "right": [Engineer, Medic]},
                               {"left": (), "right": ()},
                               names={"left": ["Medic", "Knight"], "right": ["Wrench", "Doc"]})

    def test_rally_sound_floaters_and_drawing_follow_the_class(self):
        with unittest.mock.patch.object(self.game.sounds, "play") as play:
            self.click(self.game.action_buttons["special"].rect)          # slot 0: the Knight's Rally
        self.assertIn(unittest.mock.call("defend"), play.call_args_list)
        self.game.draw()
        pass_turn = test_main.pass_turn
        pass_turn(self.game)                                              # RIGHT
        self.game.select_actor(1)                                         # the Archer called "Knight"
        aim(self.game, *FRONT_CHARACTER)
        self.click(self.game.action_buttons["attack"].rect)
        finish_shot(self.game)
        wrench = self.game.battle.teams["right"].characters[0]
        self.assertLess(wrench.hp, wrench.max_hp)
        slot_x = pygame.Rect(self.game.battle.teams["right"].character_rect(0)).centerx
        self.assertIn(slot_x, [x for x, _, text, _, _ in self.game.floaters if text.startswith("-")])
        self.game.draw()

    def test_each_plate_shows_the_name_and_under_it_the_role(self):
        # M6.5-R1: the plates read "Medic" over "Knight" (a Knight called Medic), "Doc" over "Medic".
        self.assertEqual([self.game.plate_lines(side, i) for side in ("left", "right") for i in range(2)],
                         [("Medic", "Knight"), ("Knight", "Archer"), ("Wrench", "Engineer"), ("Doc", "Medic")])
        self.game.battle = Battle({"left": [Knight, Archer, Bombardier], "right": [Engineer, Gunner, Medic]},
                                  names={"left": ["Sir Lancelot", "Archer", "Bombardier"],
                                         "right": ["AI07", "AI88", "AI42"]})
        self.assertEqual(self.game.plate_lines("left", 1), ("Archer", ""))     # unnamed: one line
        for side in ("left", "right"):
            plates = [self.game.label_plate_rect(side, i) for i in range(3)]
            for i in range(3):
                self.assertEqual(plates[i].height, main.PLATE_HEIGHT)
                self.assertLess(plates[i].bottom, self.game.battle.teams[side].character_rect(i)[1])
                for j in range(i + 1, 3):
                    self.assertFalse(plates[i].colliderect(plates[j]), (side, i, j))
        self.game.draw()

    def test_the_panel_and_the_status_card_show_name_and_role(self):
        self.assertIn("LEFT TEAM: Medic (Knight)", self.game.selected_info_lines()[0])
        lines = self.game.status_card_lines("right", 1)
        self.assertEqual(lines[0], "RIGHT · Doc")
        self.assertIn("Role: Medic   Level 1", lines[1])
        self.assertIn("HP 105/105   ATK 28   DEF 6", lines[2])
        self.assertIn("EXP 0/30", lines[3])                               # classic: 30 for level 2
        self.assertIn("Field Dressing: ready", lines[3])
        self.game.battle.teams["right"].characters[1].start_cooldown()
        self.assertIn("Field Dressing: ready in 4 rounds", self.game.status_card_lines("right", 1)[3])

    def test_pointing_at_any_character_shows_its_card(self):
        team = self.game.battle.teams["right"]
        point = pygame.Rect(team.character_rect(1)).center
        self.assertEqual(self.game.inspected_character(point), ("right", 1))
        self.assertIsNone(self.game.inspected_character((640, 200)))
        self.game.draw()
        before = pygame.image.tobytes(self.screen, "RGB")
        self.game.draw_status_card(point)
        self.assertNotEqual(pygame.image.tobytes(self.screen, "RGB"), before)
        card = self.game.status_card_rect("right", 1)
        self.assertTrue(pygame.Rect(0, 0, main.WINDOW_WIDTH, main.PANEL_TOP).contains(card))


@unittest.skipIf(pygame is None, "Pygame is not installed")
class MatchLogGameTest(test_main.MainTestCase):
    def setUp(self):
        super().setUp()
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.game = main.Game(self.screen, ai_seed=2, log_folder=self.folder)
        self.addCleanup(lambda: self.game.end_match_log())             # (runs before the folder goes)

    def logs(self):
        result = []
        for name in sorted(os.listdir(self.folder)):
            with open(os.path.join(self.folder, name), encoding="utf-8") as file:
                result.append(file.read().splitlines())
        return result

    def test_a_match_is_logged_from_its_teams_to_its_result(self):
        self.start([Knight, Archer], [Archer, Engineer])
        aim(self.game, *OVER_THE_COVER)
        self.click(self.game.action_buttons["attack"].rect)
        finish_shot(self.game)
        end_match_now(self)
        (lines,) = self.logs()
        self.assertTrue(all(re.match(STAMP, line) for line in lines), lines)
        text = "\n".join(re.sub(STAMP, "", line) for line in lines)
        for expected in ("Castle Siege match log", "Match: new teams", "Mode: Two players on one computer",
                         "Team size: 2 v 2 · Aim: Classic · First to move: LEFT", "LEFT team (player 1):",
                         "Slot 1: Knight · Level 1 · HP 140/140 · ATK 30 · DEF 12 · EXP 0/30 · Rally (cooldown 4)",
                         "Cover: 6 blocks on slots", "--- Round 1 ---", "LEFT Knight attacks.",
                         "LEFT cannon fires 1 shell: angle 45°, power 83.", "DIRECT HIT at x",
                         "RIGHT Archer takes 26 damage (HP 64/90).", "RIGHT Engineer takes 22 damage (HP 88/110).",
                         "LEFT Knight gains 10 EXP for its attack (EXP 10/30).",           # the classic rules
                         "RIGHT team's turn.", "Result: RIGHT wins. Every LEFT character was defeated.",
                         "Rounds played: 1."):
            self.assertIn(expected, text)
        self.assertNotIn("for taking a hit", text)                       # classic: no defender EXP
        self.assertIsNone(self.game.match_log)

    def test_the_computer_match_log_has_its_level_names_and_the_players_result(self):
        self.game.selection.difficulty = "hard"
        self.start_vs_ai([Knight, Archer, Medic])
        end_match_now(self)
        text = "\n".join(self.logs()[0])
        self.assertIn("Mode: Player vs AI, computer Hard", text)
        self.assertIn("RIGHT team (computer):", text)
        self.assertRegex(text, r"Slot 1: AI\d\d \((Knight|Archer|Engineer|Gunner|Bombardier|Medic)\)")
        self.assertIn("Player result: victory.", text)

    def test_every_match_gets_its_own_file_and_a_restart_is_logged_as_abandoned(self):
        self.start([Knight], [Archer])
        end_match_now(self)
        self.click(self.game.rematch_button.rect)                      # a second match
        restart_with_r(self.game)                                      # a third, the second unfinished
        self.assertEqual(self.game.state, "battle")
        self.game.return_to_menu()                                     # the third is abandoned too
        logs = self.logs()
        self.assertEqual(len(logs), 3)
        self.assertIn("Match: rematch with the same teams and cover", logs[1][1])
        self.assertTrue(logs[1][-1].endswith("Match restarted before it ended: abandoned."))
        self.assertTrue(logs[2][-1].endswith("Match abandoned: back to the main menu."))

    def test_closing_the_game_mid_match_and_practice(self):
        self.start([Knight], [Archer])
        self.game.quit()
        self.assertTrue(self.logs()[0][-1].endswith("Match abandoned: the game was closed."))
        self.game.running = True
        self.game.return_to_menu()
        self.click(self.game.practice_button.rect)                      # practice is not a match
        self.assertTrue(self.game.practice)
        self.assertEqual(len(self.logs()), 1)

    def test_the_computers_imagined_shots_never_reach_the_log(self):
        self.start_vs_ai([Knight, Archer, Medic])
        self.click(self.game.action_buttons["defend"].rect)            # now the computer's turn
        before, files = self.logs(), os.listdir(self.folder)
        ai, battle = self.game.ai, self.game.battle
        for _ in ai.thinking_ahead(battle):                            # every shot it imagines
            pass
        copy.deepcopy(battle)                                          # a copy has no log file inside
        ai.choose(battle)
        self.assertEqual((self.logs(), os.listdir(self.folder)), (before, files))
        self.assertNotIn(self.game.match_log, vars(battle).values())
        for _ in range(main.AI_DELAY_FRAMES + 2):                      # its real decision is logged
            self.game.update()
        self.assertIn("Computer's decision", "\n".join(self.logs()[0]))

    def test_a_folder_that_cannot_be_made_never_stops_the_game(self):
        blocker = os.path.join(self.folder, "file")
        with open(blocker, "w", encoding="utf-8"):
            pass
        self.game = main.Game(self.screen, log_folder=blocker)
        self.start([Knight], [Archer])
        self.assertIsNone(self.game.match_log)
        self.assertIn("could not be saved", self.game.log[-1])
        end_match_now(self)

    def test_a_log_that_cannot_be_closed_is_still_reported_after_a_restart_or_on_the_menu(self):
        self.start([Knight], [Archer])
        with unittest.mock.patch.object(self.game.match_log._file, "write", side_effect=OSError("disk full")):
            restart_with_r(self.game)                                  # the abandoned log can't be closed
        self.assertEqual(self.game.log[:2], ["--- Round 1 ---", "RIGHT team moves first."])
        self.assertIn("The match log could not be saved (disk full).", self.game.log)
        with unittest.mock.patch.object(self.game.match_log._file, "write", side_effect=OSError("disk full")):
            self.game.return_to_menu()
        self.assertIn("could not be saved (disk full)", self.game.message)

    def test_a_write_error_mid_match_ends_the_log_and_the_match_goes_on(self):
        self.start([Knight], [Archer])
        with unittest.mock.patch.object(self.game.match_log._file, "write", side_effect=OSError("disk full")):
            aim(self.game, *HARMLESS)
            self.click(self.game.action_buttons["attack"].rect)
            finish_shot(self.game)
        self.assertIsNone(self.game.match_log)
        self.assertIn("could not be saved (disk full)", " ".join(self.game.log))
        self.assertEqual(self.game.battle.active_side, "right")
        end_match_now(self)


if __name__ == "__main__":
    unittest.main()

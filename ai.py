"""The computer opponent for Player vs AI.

Before a battle, an AIController places its team's cover (choose_layout). On its turn it:
1. may Defend: more likely when a character is below half HP (a course requirement), but
   never two turns in a row, so it keeps making progress;
2. otherwise imagines shots: it tries aims on a copy.deepcopy of the battle. The copy runs
   the real rules, so this file repeats none of them and the real battle is untouched;
3. scores each aim (shot_value): progress (share of enemy HP removed, defeats, a win) plus
   COVER_WEIGHT x the cover it breaks in the way of a route (a shot at a living enemy), found
   by tracing the path of each aim that ends on a block (Battle.path_contacts). An aim is
   rated by its average over the AI's own aiming error, so a narrow gap is worth less;
4. picks among the top_choices best aims, adds its aiming error and acts only through
   Battle.perform_action() (what the buttons call), so it follows every rule a human does.

A special that fires is imagined like an Attack. When a Triple Volley or Airburst is ready,
each shooter is also tried at EXTRA_AIMS more aims, every option averaged over the power error.
A Medic's Field Dressing is chosen when the heal is worth more than the shot (heal_plan).

The rules have no chance in them, so a remembered imagined shot ends the same way as a new one:
an AIController remembers the shots imagined for one decision (AIController.imagine), and
thinking_ahead() imagines the next decision's shots ahead, a few per frame, so the window keeps
answering. Neither changes the decision.

The difficulty (DIFFICULTY_SETTINGS) changes only these choices and the aiming error, never
the rules. The AI sees only what a player sees. Standard library only: no Pygame, no machine
learning.
"""
import copy
import random

from battle import FIELD_WIDTH, MAX_ANGLE, MAX_POWER, MAX_STEPS, MIN_ANGLE, MIN_POWER, clamp, other_side
from castle import MAX_BLOCKS, SLOT_COUNT, place_block
from characters import ARCHETYPES, Engineer, Knight, Medic, calculate_damage

# How each difficulty plays. All of them follow exactly the same game rules.
#   angle_error, power_error  the most the final aim can be off (degrees, power points)
#   top_choices               choose at random among this many of the best options (1 = always the best)
#   special_chance            chance per turn that the specials (any of the six) are considered at all
#   defend_chance             chance to Defend when every character has at least half its HP
#   hurt_defend_chance        chance to Defend when a character is below half its HP
# Easy once aimed with 6 / 8 / 5. With cover that error was wider than the gap in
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
# When a Triple Volley or Airburst could be fired, every shooter is also tried at the aims of this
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
        # front of one), "defend", "repair", "heal", or None (the fallback aim).
        self.goal = goal

    def fires_a_shot(self):
        return self.angle is not None


# ----- looking ahead on a copy of the battle ---------------------------------------

def aim_cannon(cannon, angle, power):
    """Turn a cannon to (angle, power) with its own methods, which keep the aim legal."""
    cannon.adjust_angle(angle - cannon.angle)
    cannon.adjust_power(power - cannon.power)


def imagine(battle, actor_index, action, angle=None, power=None):
    """Try an action on a deep copy of the battle and let any shot land; returns (copy, events)."""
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

    It counts the enemy HP share removed, defeats, a win, and our own cover repaired."""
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
    """A heal of `gained` HP on progress()'s scale: HP restored / our team's HP left."""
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
    """Imagine an Attack by slot `scout_index` at every scan aim: [(angle, power, copy, events), ...]."""
    return list(scanning(battle, scout_index, imagine_shot))


def scanning(battle, scout_index, imagine_shot=None):
    """scan_aims() as a generator, one aim at a time, so the work can be spread over frames.

    Strong shots come first: once a shot lands on our own half, every weaker shot at that
    angle lands even shorter, so the scan of that angle stops."""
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
    """What one direct hit on the enemy in `target_slot` is worth to `side`, on progress()'s scale.

    The target's Defend is ignored because it ends before the next turn."""
    shooter = battle.teams[side].alive_characters()[0]
    enemy_team = battle.teams[other_side(side)]
    target = enemy_team.characters[target_slot]
    damage = calculate_damage(shooter.atk, target.defense, defending=False)
    value = min(damage, target.hp) / team_hp(enemy_team)
    if damage >= target.hp:
        value += DEFEAT_BONUS
    return value


def find_routes(battle, side, scan):
    """The routes (see module docstring): [(enemy slot, indices of blocks in the way, hit_value)]."""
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
    """Best route a shot opens: (value x share of blocking HP removed, slot, True if fully open)."""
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
    """The score of an imagined shot: progress() + COVER_WEIGHT x cover_value()."""
    return progress(battle, trial, side) + COVER_WEIGHT * cover_value(battle, trial, side, routes)[0]


def describe_shot(battle, trial, events, side, routes):
    """(goal, description) of an imagined shot for the combat log; goal is "damage", "cover" or None."""
    enemy = other_side(side)
    explosion = first_explosion(events)
    if explosion is not None and explosion["characters_hit"]:
        names = " and ".join(hit["name"] for hit in explosion["characters_hit"])
        return "damage", f"the {enemy.upper()} {names}"
    value, target, _ = cover_value(battle, trial, side, routes)
    if value > 0:
        return "cover", (f"the cover in front of the {enemy.upper()} "
                         f"{battle.teams[enemy].characters[target].name}")
    return None, ""


# ----- the controller ------------------------------------------------------------------

class AIController:
    """Plays one team at one difficulty; a `seed` makes its random choices repeatable (for tests)."""

    def __init__(self, side="right", difficulty="normal", seed=None):
        if difficulty not in DIFFICULTY_SETTINGS:
            raise ValueError(f"difficulty must be one of {', '.join(DIFFICULTY_SETTINGS)}")
        self.side = side
        self.difficulty = difficulty
        self.settings = DIFFICULTY_SETTINGS[difficulty]
        self.rng = random.Random(seed)
        self.defended_last_turn = False
        # The shots imagined for the decision being made, and the battle they belong to
        # (see imagine): {(slot, action, angle, power): (the copy afterwards, its events)}.
        self.memory = {}
        self.memory_battle = None

    def new_match(self):
        """Call when a new match starts with this controller."""
        self.defended_last_turn = False
        self.forget()

    # ----- a memory of imagined shots, and thinking ahead ---------------------------------

    def forget(self):
        """Empty the memory of imagined shots."""
        self.memory = {}
        self.memory_battle = None

    def imagine(self, battle, actor_index, action, angle=None, power=None):
        """imagine(), remembered for one decision (the memory is emptied for another Battle).

        The aim is first clamped, as aim_cannon would, so power 104 and power 100 are one shot."""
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
        """Generator: imagine, one shot per step, every shot the next choose() on `battle` may ask for.

        It rolls no dice and changes nothing else, so the decision is exactly the same. main.py runs
        a few steps per frame of the computer's pause; shots left unused cost only waiting time."""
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
        """The firing actions slot `index` may choose: Attack, plus its shell-firing special if usable."""
        actions = ["attack"]
        character = battle.teams[self.side].characters[index]
        if use_specials and character.SPECIAL_SHELLS > 0 and battle.why_not_allowed(index, "special") is None:
            actions.append("special")
        return actions

    def pick_team(self, size):
        """A legal team for this AI: `size` different roles in random slot order."""
        return self.rng.sample(ARCHETYPES, size)

    def choose_layout(self):
        """A legal layout of MAX_BLOCKS blocks: the TOWER first, then random allowed slots.

        The tower stands next to its characters, where enemy shots come down on its front
        character. It never looks at the enemy's cover.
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
        """choose() and carry_out() at once; returns the Plan, or None if the AI may not act now."""
        plan = self.choose(battle)
        if plan is None:
            return None
        return self.carry_out(battle, plan)

    def carry_out(self, battle, plan):
        """Aim if the plan fires, then Battle.perform_action(); returns the plan, or None if refused."""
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
                # Defend is refused right after the team's own Defend (anti-stall).
                # The AI never plans that itself; a new controller mid-match might.
                plan = self.attack_plan(battle, use_specials)
        else:
            plan = self.attack_plan(battle, use_specials)
        if battle.why_not_allowed(plan.actor_index, plan.action) is not None:
            plan = self.safety_plan(battle)          # it should never be needed
        self.forget()                                # the memory served this decision only
        return plan

    def safety_plan(self, battle):
        """A plan the Battle is sure to accept: Defend if allowed, else Attack at FALLBACK_AIM.

        On our turn a living character may always Attack, so a plan is always found and the
        turn can't get stuck."""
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
        """Roll for a defensive turn: likelier when hurt, never two in a row (so it can't stall)."""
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
        """A firing plan with aiming error added, or a Repair / Field Dressing if worth more."""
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
        if use_specials and spread_ready:                 # a few more aims for the shells to try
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
        """shot_value() of `action` by slot `index` at (angle, power); if `averaged`, over the power error.

        Averaging tries only the aim and the two ends of the error, to keep thinking time small."""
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
        """One (expected score, angle, power, description, goal) per target in the scan, best first."""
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
        """The average score of the scanned powers within this AI's power error of (angle, power).

        Unscanned aims landed on our own half and score 0. So a wide gap beats a narrow one, and
        the less accurate the AI, the more it values wide targets such as cover."""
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
        """A Field Dressing by a ready Medic, scored by heal_value() of its real heal, or None.

        With nobody hurt the special is refused, so heal_target() never returns None here."""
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

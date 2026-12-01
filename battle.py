"""Cannons, projectiles, teams and the rules of a Castle Siege match.

Each side has a Team of 1-3 characters, its cover blocks (its Castle) and one shared cannon in
front of the cover. On its turn a team picks one living character and one action ("attack",
"defend" or "special") with perform_action(), the only way to act. Attack and the firing specials
(Power Shot, Triple Volley, Airburst) fire the team's cannon with the actor's stats.

Shots fly under gravity and explode on the first enemy block or character they touch, or on the
ground, damaging enemy blocks and characters within the blast radius. A standing block between the
explosion and a character shields that character (cover). The only way to win is to defeat every
enemy character. LEFT moves first unless first_side says otherwise; a match that reaches the end of
ROUND_LIMIT complete rounds without an elimination is a draw.

Defend halves damage. Two switchable rules concern it: Guarded Strike (a basic Defend makes the
defender's normal Attack in its team's next turn use ATK x 1.25) and anti-stall (a team can't
Defend two turns in a row).

One attack may fire several shells (Triple Volley fires three; an Airburst shell splits into five
at the top of its arc). Each shell explodes on its own, but the turn ends, EXP is given and the
winner is checked only once, after the last shell has landed. A normal attack is a list of one shell.

Standard library only, so the rules can be tested without a window. main.py draws the battle and
reads its events.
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
#   "spec" (the newer specification's; evaluated and not adopted, kept as an experiment):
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
    """The attacker's EXP for one whole attack (see the EXP rules above); None uses PROGRESSION."""
    if (PROGRESSION if progression is None else progression) == "classic":
        return (EXP_FOR_HIT if hit else 0) + EXP_FOR_DEFEAT * defeats
    return damage + EXP_FOR_DEFEAT * defeats


def defender_exp(defense, damage):
    """Spec only: a defender's EXP for the HP it lost to one whole attack (see the EXP rules above)."""
    if damage <= 0:
        percent = DEFENDER_NO_DAMAGE_PERCENT
    elif damage > DEFENDER_BONUS_DAMAGE:
        percent = DEFENDER_HARD_HIT_PERCENT
    else:
        percent = 100
    return defense * percent // 100
# Cover Guard (once called Castle Guard, hence the name below): while one of a team's characters is
# defending (Defend or Rally), enemy shots do this much less damage to each of that team's
# blocks, rounded down (50 -> 25, 60 -> 30, 75 -> 37). It ends with the Defend, at the
# team's next turn.
CASTLE_GUARD_PERCENT = 50
# Round limit (our safety rule, not a course requirement): a match that reaches the end of
# this many COMPLETE rounds (both teams have acted) without an elimination is a draw.
ROUND_LIMIT = 30
# The two Defend rules (see docs/M4.2-B_defend_design_review.md). Both are on in the game;
# a Battle can switch either off (the balance comparison does).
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
    """Fraction (0-1) of the move (x0, y0) -> (x1, y1) at which it first touches `rect`, or None.

    Swept test: find the part of the move during which x is inside the rect's range, and the same
    for y; the move touches the rect where the two parts overlap, entering where the later begins.
    The whole move is checked, so a fast shot can't jump over a thin target between two steps.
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
        self.split = None    # Airburst: the speed factors of the shells it splits into, or None
        # True for the shell that flies with the cannon's own aim (a plain shot's only shell,
        # a Triple Volley's middle shell, the Airburst shell that keeps its speed). Its landing
        # event says so, and the screen marks where that aim landed. The rules never read it.
        self.center = True

    def step(self):
        """Move one step DT: semi-implicit Euler (velocity, then position), no wind or drag."""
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
        """Return a projectile fired with the current aim plus the changes, kept inside the limits."""
        angle = clamp(self._angle + angle_change, MIN_ANGLE, MAX_ANGLE)
        power = clamp(self._power + power_change, MIN_POWER, MAX_POWER)
        return Projectile(self.x, self.y, angle, power, self.side)


class Team:
    """One side's 1-3 characters (different roles) and its cover; a character's index is its slot."""

    def __init__(self, side, characters, castle):
        if not 1 <= len(characters) <= MAX_TEAM_SIZE:
            raise ValueError(f"a team needs 1 to {MAX_TEAM_SIZE} characters")
        roles = [type(character) for character in characters]
        if len(set(roles)) != len(roles):
            raise ValueError("a team can't have two characters of the same role")
        if any(character.side != side for character in characters):
            raise ValueError("every character must belong to the team's side")
        names = [character.name.casefold() for character in characters]
        if len(set(names)) != len(names):         # the log and the screen tell them apart by name
            raise ValueError("two characters of a team can't have the same name")
        self.side = side
        self.characters = tuple(characters)
        self.castle = castle

    def alive_characters(self):
        return [character for character in self.characters if character.is_alive()]

    def has_lost(self):
        """True once every character is defeated."""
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
        """True if a standing block of this team is between (px, py) and the centre of slot `index`."""
        center_x, center_y = self.slot_center(index)
        return any(segment_entry(px, py, center_x, center_y, block.rect()) is not None
                   for block in self.castle.alive_blocks())


class Battle:
    """One match's state and rules; what happens is recorded as event dicts (see take_events())."""

    def __init__(self, roster, layouts=None, first_side="left", guarded_strike=None, anti_stall=None,
                 names=None, progression=None):
        """Check the settings and start the first match.

        roster: {"left": [...], "right": [...]} with 1-3 character classes per side; names has the
        same shape, one name per character (None or a missing side: role names). layouts: each
        side's cover slots (see castle.layout_problem). For layouts, progression, guarded_strike
        and anti_stall, None means the module default.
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
        """Start a fresh match (or rematch): characters and cover are rebuilt from scratch."""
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
        self.projectiles = []           # the shells of the attack in flight, in the order fired
        self._shooter = None            # the character who fired them
        self._shot_damage = None        # the ShotDamage of the attack (every shell hits this hard)
        self._attack_hit = False        # did a shell of this attack damage a block or a character?
        self._attack_damage = {}        # slot -> effective HP each enemy hit lost to this attack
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
        """The first shell in flight, or None; kept for the older "projectile is None" check."""
        return self.projectiles[0] if self.projectiles else None

    def can_fire(self):
        """True when the active side may act: no shell is flying and the game isn't over."""
        return not self.is_over() and not self.projectiles

    # ----- acting --------------------------------------------------------------------

    def perform_action(self, actor_index, action):
        """The active team's character in slot `actor_index` does `action`.

        Returns True if done; else records an "invalid" event, changes nothing else and returns False.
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
            if self.guarded_strike:                    # a stronger Attack next turn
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
                if character.hp > hp:                  # who was healed, for main.py
                    self._events.append({**self._who(slot), "type": "heal", "amount": character.hp - hp,
                                         "hp": character.hp, "max_hp": character.max_hp})
            if team.castle.total_hp() > cover_before:  # a repair, for the match log
                self._events.append({**self._who(actor_index), "type": "repair",
                                     "amount": team.castle.total_hp() - cover_before})
            if shot is not None:
                self._launch(actor, shot)
            else:
                self._finish_turn(actor, EXP_FOR_SUPPORT_SPECIAL, "support")
        return True

    def _who(self, slot, side=None):
        """Event keys for one character: main.py finds it by "slot"; "name" is only for display."""
        side = self.active_side if side is None else side
        character = self.teams[side].characters[slot]
        return {"side": side, "slot": slot, "name": character.name, "role": character.role}

    def castle_guarded(self, side):
        """Cover Guard: True while a living `side` character defends (see CASTLE_GUARD_PERCENT)."""
        return any(character.is_defending for character in self.teams[side].alive_characters())

    def why_not_allowed(self, actor_index, action):
        """None if the action is allowed now, otherwise the reason why not. Changes nothing."""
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
        """Advance every shell in flight one physics step (once per frame).

        Shells move in firing order and one that touches something explodes at once, so a later
        shell can pass a block an earlier one destroyed this frame. An Airburst shell splits when it
        starts to come down. After the last shell lands, the attack ends (_end_attack).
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
        """Set and return the winner if a team has been eliminated; both teams lost is a draw."""
        left_lost = self.teams["left"].has_lost()
        right_lost = self.teams["right"].has_lost()
        if left_lost and right_lost:
            self.winner, self.end_reason = "draw", "both_lost"
        elif left_lost or right_lost:
            self.winner, self.end_reason = ("right" if left_lost else "left"), "elimination"
        return self.winner

    def _launch(self, shooter, shot_damage):
        """Start `shooter`'s attack: the active cannon fires one shell per shot_damage.spread entry."""
        cannon = self.cannons[self.active_side]
        self.projectiles = []
        for angle_change, power_change in shot_damage.spread:
            shell = cannon.fire(angle_change, power_change)
            shell.split = shot_damage.split
            shell.center = (angle_change, power_change) == (0, 0)     # fired with the aim itself
            self.projectiles.append(shell)
        self._shooter = shooter
        self._shot_damage = shot_damage
        self._attack_hit = False
        self._attack_damage = {}
        self._attack_defeats = 0
        self._events.append({"type": "fire", "side": self.active_side, "shells": len(self.projectiles),
                             "angle": cannon.angle, "power": cannon.power})   # the aim, for the log

    def _split(self, shell):
        """Airburst: replace `shell` in place by one copy per shell.split factor, vx scaled by it."""
        small_shells = []
        for factor in shell.split:
            small = copy.copy(shell)                # the same position, speeds, side and steps
            small.vx = shell.vx * factor
            small.split = None                      # small shells never split again
            small.center = shell.center and factor == 1     # it keeps the aim's own path
            small_shells.append(small)
        index = self.projectiles.index(shell)
        self.projectiles[index:index + 1] = small_shells
        self._events.append({"type": "split", "side": shell.side, "x": shell.x, "y": shell.y,
                             "shells": len(small_shells)})

    def _find_impact(self, shot, x0, y0):
        """(kind, x, y, slot) of what the shot first touched since (x0, y0), or None.

        Only enemy objects are checked (no friendly fire); slot is set only for a character hit.
        """
        touches = self._touches(other_side(shot.side), x0, y0, shot.x, shot.y)
        if not touches:
            return None
        fraction, _, kind, number = touches[0]
        x, y = self._touch_point(x0, y0, shot.x, shot.y, fraction, kind)
        return (kind, x, y, number if kind == "character" else None)

    def _touches(self, enemy_side, x0, y0, x1, y1):
        """Enemy blocks and characters, the ground and the field edge the move touches, nearest first.

        Tuples (fraction, order, kind, number); ties go in that order. number: block index or slot.
        """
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
        """Read-only: what a shot with this aim would touch if it could pass through everything.

        (kind, number, x, y) per enemy block and character in path order, then the end point
        ("ground", "offscreen" or "timeout"). Uses the same step and collision code as a real shot.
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
        """Read-only: Classic Aim's path dots, one every `every` steps of the first `steps`.

        Same step and collision code as a real shot; it stops before the first move that touches
        anything, so no dot lies past an impact.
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
        """Apply one landed shell's explosion (or miss); _end_attack settles the attack later.

        Cover Guard, blast reach and shielding are read once, before any damage, so a block this
        explosion destroys still shields the characters behind it.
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
            "covered_slots": sorted(covered),
            "covered_roles": [team.characters[i].role for i in sorted(covered)]})
        if blocks_hit > 0 or characters_hit:
            self._attack_hit = True
        # A defeated character can't be hit again, so each defeat is counted once.
        self._attack_defeats += sum(1 for hit in characters_hit if hit["defeated"])

    def _end_attack(self):
        """The last shell has landed: give the attack's EXP once, for all shells, and end the turn."""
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
        """Give `amount` EXP and record it; `damage` (HP lost) is set only for a defense award."""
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
        """Give the actor's and `defenders`' EXP, then end the game or pass the turn."""
        if exp > 0 and actor.is_alive():
            self._give_exp(actor, self.teams[actor.side].characters.index(actor), exp, source)
        enemy = self.teams[other_side(actor.side)]
        for slot, amount, damage in defenders:
            if amount > 0 and enemy.characters[slot].is_alive():
                self._give_exp(enemy.characters[slot], slot, amount, "defense", damage)
        # The turn is over: a Guarded Strike offered in it and not used is dropped.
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
        """Count a new round and tick every cooldown once, so cooldowns count rounds, not turns."""
        self.round_number += 1
        for team in self.teams.values():
            for character in team.characters:
                character.tick_cooldown()
        self._events.append({"type": "round", "number": self.round_number})

    def _start_turn(self, side):
        """Start `side`'s turn: its last Defend (or Rally) ends and its Guarded Strike becomes ready.

        So a Defend protects against exactly one enemy action.
        """
        for character in self.teams[side].characters:
            character.clear_defend()
            character.arm_guarded_strike()

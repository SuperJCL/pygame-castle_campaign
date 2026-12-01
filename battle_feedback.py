"""Convert Battle events into log text (screen and match log), shot summaries and the last-shot line."""
from battle import other_side


# The result of a shot, by where it landed (the "kind" of Battle's explosion event).
IMPACT_TITLES = {"character": "DIRECT HIT", "block": "COVER HIT", "ground": "GROUND IMPACT"}

LANDING_WORDS = (
    ("character", "direct"),
    ("block", "cover"),
    ("ground", "ground"),
    ("out", "out"),
)


def person(name, role=None):
    """A character in the screen's log: "AI87 (Knight)", or just the name if unnamed or role is None."""
    return name if role is None or name == role else f"{name} ({role})"


def describe_event(event):
    """The screen's combat-log lines for one battle event (an empty list if it isn't worth logging)."""
    kind = event["type"]
    who_ = person(event["name"], event.get("role")) if "name" in event else None
    if kind == "action" and event["action"] != "special":
        verb = "attacks" if event["action"] == "attack" else "defends"
        return [f"{event['side'].upper()} {who_} {verb}."]
    if kind == "special":
        message = event["message"]
        # "AI19 uses ..." -> "AI19 (Archer) uses ..."
        if "role" in event and message.startswith(event["name"]):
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
        return [f"{event['side'].upper()} {who_}: Guarded Strike next turn (+25% ATK)."]
    if kind == "guard_used":
        return [f"{event['side'].upper()} {who_} uses Guarded Strike: ATK x1.25."]
    if kind == "guard_expired":
        return [f"{event['side'].upper()} {who_}'s Guarded Strike expired unused."]
    if kind == "game_over":
        lines = []
        if event["reason"] == "timeout":
            lines.append("Round limit reached: no team was eliminated.")
        if event["winner"] == "draw":
            return lines + ["It's a draw!"]
        return lines + [f"{event['winner'].upper()} wins!"]
    return []  # the HUD shows "fire" and "turn"; the "special" line covers "heal" and "repair"


def display_name(name, role):
    """A character as people see it: "Sir Bob (Knight)", or just "Knight" for an unnamed one."""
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
    """The match log's first lines: mode, players, aim style, and each team's characters and cover."""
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
    """The match-log lines for one battle event, with more detail than the screen's describe_event."""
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
    """One short line on what a shot did, from its "explosion" or "miss" event.

    `destroyed` is given separately, because the event counts only the blocks the shot reached."""
    if event["type"] == "miss":
        return "OUT OF FIELD · no damage"
    parts = []
    if destroyed:
        parts.append(f"{destroyed} block{'s' if destroyed > 1 else ''} destroyed")
    hits = event["characters_hit"]
    if len(hits) == 1:
        hit = hits[0]
        parts.append(f"{hit['name']} -{hit['damage']} HP" + (", defeated" if hit["defeated"] else ""))
    elif hits:
        defeated = sum(1 for hit in hits if hit["defeated"])
        parts.append(
            f"{len(hits)} hit, -{sum(hit['damage'] for hit in hits)} HP"
            + (f", {defeated} defeated" if defeated else "")
        )
    covered = event["covered"]
    if covered:
        parts.append(f"{covered[0]} shielded" if len(covered) == 1 else f"{len(covered)} shielded")
    if not parts and event["blocks_hit"]:  # only cover was hit: how much in all
        blocks = event["blocks_hit"]
        parts.append(f"{blocks} block{'s' if blocks > 1 else ''}, -{event['damage']} HP")
    return f"{IMPACT_TITLES[event['kind']]} · {', '.join(parts) or 'no damage'}"


def attack_summary(events, destroyed=0, name=None):
    """The short result of a whole attack, from its shells' "explosion" and "miss" events.

    One shell (name None) reads like impact_summary. A multi-shell special gives where the shells
    landed, each hurt character's total, who was shielded and never hit, and the blocks destroyed;
    if none of that applies, the total damage to the cover."""
    if name is None:
        return impact_summary(events[-1], destroyed)
    places = landing_places(events)
    damage, defeated = {}, set()
    for event in events:
        for hit in event.get("characters_hit", ()):
            damage[hit["name"]] = damage.get(hit["name"], 0) + hit["damage"]
            if hit["defeated"]:
                defeated.add(hit["name"])
    parts = [f"{who} -{hp} HP" + (", defeated" if who in defeated else "") for who, hp in damage.items()]
    shielded = [who for event in events for who in event.get("covered", ()) if who not in damage]
    if shielded:
        parts.append(f"{', '.join(dict.fromkeys(shielded))} shielded")
    if destroyed:
        parts.append(f"{destroyed} block{'s' if destroyed > 1 else ''} destroyed")
    cover_damage = sum(event.get("damage", 0) for event in events)
    if not parts and cover_damage:
        parts.append(f"cover -{cover_damage} HP")
    return f"{name} · {places} · {', '.join(parts) or 'no damage'}"


def landing_places(events):
    """Where an attack's shells landed, counted, e.g. "2 direct, 1 out"."""
    landed = ["out" if event["type"] == "miss" else event["kind"] for event in events]
    return ", ".join(f"{landed.count(kind)} {word}" for kind, word in LANDING_WORDS if kind in landed)


class ShotRecord:
    """One team's last landed shot, shown to that team on its next turn.

    It keeps the cannon's aim (for a multi-shell special, the center shell's) and where each shell landed.
    """

    def __init__(self, side, angle, power):
        self.side = side
        self.angle = angle
        self.power = power
        self.landings = []  # the "explosion" and "miss" events of its shells, in landing order

    def text(self):
        """The panel line, e.g. "Last shot · 45° / 83 · COVER HIT"."""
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
        """(x, y) where the center shell landed, or None if it left the field or isn't known."""
        for landing in self.landings:
            if landing.get("center") and landing["type"] == "explosion":
                return landing["x"], landing["y"]
        return None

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

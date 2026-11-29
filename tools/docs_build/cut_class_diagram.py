"""Cut docs/M5_class_diagram.mmd into five readable parts (docs/M5_class_diagram_part_2..6.mmd).

    python tools/docs_build/cut_class_diagram.py [--out-dir <folder>]

Class blocks and relationship lines are copied unchanged. Each relationship is drawn in exactly one
part (the part of the class it points to, except the two listed in OWNER_PART). A class that belongs
to another part is drawn there as an empty box marked <<in A.x>>. Without --out-dir the parts are
written to docs/, next to the complete diagram.
"""
import argparse
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent.parent / "docs"
PARTS = {
    2: ("Game and its screens", ["Game", "TeamSelection", "CoverSetup", "Button", "SoundBoard", "AimSwing",
                                 "ShotRecord", "MatchLog"]),
    3: ("The run to the cannon and the computer opponent", ["CannonRun", "PendingShot", "AIController", "Plan"]),
    4: ("The battle, its teams, cannons and shells", ["Battle", "Team", "Cannon", "Projectile"]),
    5: ("The cover", ["Castle", "Block"]),
    6: ("The characters", ["Character", "Knight", "Archer", "Engineer", "Gunner", "Bombardier", "Medic",
                           "ShotDamage"]),
}
OWNER_PART = {("Game", "Battle"): 2, ("AIController", "Battle"): 3}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(DOCS))
    out_dir = Path(parser.parse_args().out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    part_of = {name: number for number, (_, names) in PARTS.items() for name in names}
    source = (DOCS / "M5_class_diagram.mmd").read_text(encoding="utf-8")
    blocks = {m.group(1): m.group(0) for m in re.finditer(r"    class (\w+) \{\n.*?\n    \}", source, re.S)}
    relations = [line for line in source.splitlines() if re.match(r"    \w+ .*(<\|--|\*--|-->|\.\.>)", line)]
    if set(blocks) != set(part_of):
        raise SystemExit(f"classes in the diagram and in PARTS differ: {sorted(set(blocks) ^ set(part_of))}")
    placed = {number: [] for number in PARTS}
    for line in relations:
        names = re.findall(r"\b([A-Z]\w+)\b", line.split(":")[0])
        left, right = names[0], names[-1]
        placed[OWNER_PART.get((left, right), part_of[right])].append(line)
    for number, (title, names) in PARTS.items():
        used = set(names)
        for line in placed[number]:
            used.update(re.findall(r"\b([A-Z]\w+)\b", line.split(":")[0]))
        out = ["classDiagram",
               f"    %% Castle Siege - complete class diagram, part A.{number}: {title} (M5.5, commit bc75e51).",
               "    %% Cut automatically from docs/M5_class_diagram.mmd so the text is readable on a page:",
               "    %% the class blocks and relationships are copied unchanged; each relationship is drawn in",
               "    %% exactly one part. A class drawn as an empty box marked <<in A.x>> is shown with its",
               "    %% members in that part.",
               "    direction LR", ""]
        for name in names:
            out += [blocks[name], ""]
        for name in sorted(used - set(names), key=lambda n: (part_of[n], n)):
            out += [f"    class {name} {{", f"        <<in A.{part_of[name]}>>", "    }", ""]
        out += placed[number]
        (out_dir / f"M5_class_diagram_part_{number}.mmd").write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"part {number}: {len(names)} classes, {len(placed[number])} relationships")
    print(f"total: {len(blocks)} classes, {len(relations)} relationships")
    return 0


if __name__ == "__main__":
    sys.exit(main())

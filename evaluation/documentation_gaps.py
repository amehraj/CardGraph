"""Use case F (documentation quality feedback): which compliance-relevant fields each real card leaves out.

For every real card with a gold entry and every schema field: what the card addresses according to the gold set,
and what the extraction found. A field counts as documented by the card when the gold set has an item for it.
Read-only; no model calls. Writes evaluation/results/<run>/documentation_gaps.md.
Usage: .venv/bin/python -m evaluation.documentation_gaps <run-name>
"""
import json
import sys
from pathlib import Path

from evaluation.score import field_of

HERE = Path(__file__).resolve().parent


def report(run_name: str):
    golds = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "gold").glob("*.json"))]
    fields = list(golds[0]["fields"])
    cards_dir = HERE / "runs" / run_name / "cards"
    head = "| Field | " + " | ".join(g["card_id"] for g in golds) + " | Cards documenting it |"
    lines = [f"# Documentation gaps in the real cards ({run_name})", "",
             "Cell: G = the card addresses the field (gold), E = the extraction found a value, - = neither.", "",
             head, "|" + "---|" * (len(golds) + 2)]
    per_card = {g["card_id"]: 0 for g in golds}
    for field in fields:
        cells, documented = [], 0
        for g in golds:
            card_file = cards_dir / f"{g['card_id']}.json"
            claims = json.loads(card_file.read_text(encoding="utf-8"))["claims"] if card_file.exists() else []
            gold = bool(g["fields"][field])
            extracted = any(field_of(c["relationship"]) == field for c in claims)
            cells.append(("G" if gold else "") + ("E" if extracted else "") or "-")
            documented += gold
            per_card[g["card_id"]] += gold
        lines.append(f"| {field} | " + " | ".join(cells) + f" | {documented}/{len(golds)} |")
    lines += ["", "Fields documented per card (gold): " +
              ", ".join(f"{c} {n}/{len(fields)}" for c, n in per_card.items())]
    out = HERE / "results" / run_name
    out.mkdir(parents=True, exist_ok=True)
    (out / "documentation_gaps.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[4:]))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m evaluation.documentation_gaps <run-name>")
    report(sys.argv[1])

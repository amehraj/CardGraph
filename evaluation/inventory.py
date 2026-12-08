"""Use cases A (AI inventory) and E (audit evidence): what every system uses now, with what each card documents and
the quote for each value. Read-only; no model calls. (The graph keeps link dates; the paper reports no date-based
analysis, so the inventory is taken at the current time only.)

Writes evaluation/results/<run>/inventory.md.
Usage: .venv/bin/python -m evaluation.inventory <run-name>
"""
import sys
from collections import defaultdict
from pathlib import Path

from cardgraph.compliance import chat
from cardgraph.times import now_iso

HERE = Path(__file__).resolve().parent

IN_USE = """
MATCH (s:Software_System)-[l]->(n) WHERE l.link_id IS NOT NULL
  AND l.valid_from <= datetime($asof) AND (l.valid_to IS NULL OR l.valid_to > datetime($asof))
RETURN s.software_system AS system, labels(n)[0] AS label, n.card_id AS card, n.name AS name
ORDER BY system, label, card"""
CLAIMS = """
MATCH (n {card_id: $card})-[r]->(v) WHERE r.quote IS NOT NULL AND v.card_id IS NULL
RETURN type(r) AS rel, coalesce(v.use_type, v.domain_name, v.user_type, v.bias_type, v.mitigation_type,
       v.severity, v.factor, v.function_type, v.software_user_role) AS value, r.quote AS quote ORDER BY rel, value"""


def report(run_name: str):
    driver = chat.connect()
    run = chat.make_runner(driver)
    lines = [f"# Inventory and audit evidence ({run_name})", ""]
    try:
        claims_cache = {}
        asof = now_iso()
        rows = run(IN_USE, asof=asof)
        lines += [f"## In use (checked {asof[:10]})", ""]
        by_system = defaultdict(list)
        for r in rows:
            by_system[r["system"]].append(r)
        for system, items in by_system.items():
            lines += [f"### {system}", "", "| Card | Type | Documented values (with quote) |", "|---|---|---|"]
            for r in items:
                if r["card"] not in claims_cache:
                    claims_cache[r["card"]] = run(CLAIMS, card=r["card"])
                claims = claims_cache[r["card"]]
                doc = "; ".join(f"{c['rel'].replace('AI_MODEL_', '').replace('DATA_', '').lower()}: {c['value']} "
                                f"(\"{(c['quote'] or '')[:80]}\")" for c in claims[:6])
                more = f"; +{len(claims) - 6} more" if len(claims) > 6 else ""
                lines.append(f"| {r['name']} | {r['label']} | {(doc + more) or 'nothing documented'} |")
            lines.append("")
    finally:
        driver.close()
    out = HERE / "results" / run_name
    out.mkdir(parents=True, exist_ok=True)
    (out / "inventory.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out / 'inventory.md'}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m evaluation.inventory <run-name>")
    report(sys.argv[1])

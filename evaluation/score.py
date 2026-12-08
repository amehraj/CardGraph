"""Score one exported run against the gold set.

Matching is by word overlap, because gold items paraphrase the card while extracted values are short
terms with the card's own sentence as quote. A gold item counts as found when at least half of its
content words occur in an extracted value or its quote of the same field; an extracted value counts as
correct when it finds a gold item of that field. Everything unmatched is listed in review.md for a
manual decision; decisions go into evaluation/adjudication.json and override the automatic match:
  {"<card_id>|<field>|<extracted value>": {"decision": true|false, "reason": "..."}}   (extracted value correct or not)
  {"<run>|<card_id>|<field>|gold:<gold item>": {"decision": true|false, "reason": "..."}}  (gold item extracted by
  that run or not; per run, because it depends on the run's output)
  {"<card_id>|<field>|gold:<gold item>": {"decision": "excluded", "reason": "..."}}  removes a gold item that the card
  text used here does not contain (the gold came from a fuller page); the same for every run.

Writes evaluation/results/<run>/{extraction.csv, trust.csv, summary.json, review.md}.
Usage: .venv/bin/python -m evaluation.score <run-name>
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOP = set("""a an and are as at be by can for from has have in into is it its may of on or that the their
these this to use used using was were which with within not no other such than also be will would should""".split())
FIELDS = {
    "INTENDED_USE_TYPE": "intended_use.use_types", "INTENDED_USE_DOMAIN": "intended_use.domains",
    "INTENDED_USER": "intended_use.user_types", "MISUSE_TYPE": "misuse.use_types",
    "MISUSE_DOMAIN": "misuse.domains", "MISUSE_USER": "misuse.user_types", "BIAS_TYPE": "bias.bias_types",
    "BIAS_MITIGATION_TYPE": "bias.mitigation_types", "RISK_SEVERITY": "risk.severity",
    "RISK_FACTOR": "risk.factors", "RISK_MITIGATION_TYPE": "risk.mitigation_types",
}



def load_adjudication() -> dict:
    """Manual decisions by key; a value is true, false or "excluded"."""
    path = HERE / "adjudication.json"
    raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {k: (v["decision"] if isinstance(v, dict) else v) for k, v in raw.items()}


def gold_cards() -> list:
    """The per-card gold entries without the items adjudicated as "excluded" (not in the card text used here);
    gold/structure.json (identity and relationships) is not a card entry."""
    adj = load_adjudication()
    golds = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "gold").glob("*.json"))
             if p.name != "structure.json"]
    for g in golds:
        g["fields"] = {field: [i for i in items if adj.get(f"{g['card_id']}|{field}|gold:{i['item']}") != "excluded"]
                       for field, items in g["fields"].items()}
    return golds

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOP}


def field_of(relationship):
    return FIELDS.get(re.sub(r"^(AI_MODEL|DATA)_", "", relationship))


def found(gold_item, value, quote):
    g = words(gold_item)
    if not g:
        return False
    text = words(value) | words(quote)
    v = words(value)
    return len(g & text) / len(g) >= 0.5 or (bool(v) and len(v & g) / len(v) >= 0.6)


def score(run):
    cards_dir = HERE / "runs" / run / "cards"
    out = HERE / "results" / run
    out.mkdir(parents=True, exist_ok=True)
    adj = load_adjudication()
    rows, review, trust = [], [], []
    totals = defaultdict(lambda: {"tp_extracted": 0, "extracted": 0, "gold_found": 0, "gold": 0})

    for gold in gold_cards():
        card_id = gold["card_id"]
        card_file = cards_dir / f"{card_id}.json"
        if not card_file.exists():
            review.append(f"- **{card_id}**: not in this run (not loaded or failed)")
            continue
        card = json.loads(card_file.read_text(encoding="utf-8"))
        extracted = defaultdict(list)
        for c in card["claims"]:
            field = field_of(c["relationship"])
            if field:
                extracted[field].append(c)
        p = card["properties"]
        trust.append({"card_id": card_id, "type": card["label"], "c1_valid": p.get("c1_valid"),
                      "c1_new_terms": len(p.get("c1_new_terms") or []), "c2_claims": p.get("c2_claims"),
                      "c2_unsupported": p.get("c2_unsupported"),
                      "c2_dropped": " || ".join(p.get("c2_unsupported_items") or []), "c3_agreement": p.get("c3_agreement"),
                      "c3_flagged": ";".join(p.get("c3_flagged") or []),
                      "failed_sections": ";".join(p.get("failed_sections") or [])})
        for field, gold_items in gold["fields"].items():
            items = [g["item"] for g in gold_items]
            values = extracted.get(field, [])
            ok_values = 0
            for v in values:
                key = f"{card_id}|{field}|{v['value']}"
                ok = adj[key] if key in adj else any(found(g, v["value"], v["quote"]) for g in items)
                ok_values += ok
                if not ok and key not in adj:
                    review.append(f"- **{card_id}** `{field}` extracted not in gold: \"{v['value']}\" (quote: \"{v['quote']}\")")
            ok_gold = 0
            for g in items:
                key = f"{run}|{card_id}|{field}|gold:{g}"  # whether a gold item was extracted depends on the run
                ok = adj[key] if key in adj else any(found(g, v["value"], v["quote"]) for v in values)
                ok_gold += ok
                if not ok and key not in adj:
                    review.append(f"- **{card_id}** `{field}` gold item not found: \"{g}\"")
            flagged = field in (p.get("c3_flagged") or [])
            rows.append({"card_id": card_id, "type": card["label"], "field": field, "gold": len(items),
                         "gold_found": ok_gold, "extracted": len(values), "extracted_correct": ok_values,
                         "c3_flagged": flagged})
            for bucket in ("all", card["label"], field):
                t = totals[bucket]
                t["tp_extracted"] += ok_values
                t["extracted"] += len(values)
                t["gold_found"] += ok_gold
                t["gold"] += len(items)

    def prf(t):
        precision = t["tp_extracted"] / t["extracted"] if t["extracted"] else None
        recall = t["gold_found"] / t["gold"] if t["gold"] else None
        f1 = (2 * precision * recall / (precision + recall)) if precision and recall else None
        return {**t, "precision": precision, "recall": recall, "f1": f1}

    # Fields a card does not address (empty gold) where values were still extracted.
    invented = sum(r["extracted"] - r["extracted_correct"] for r in rows if r["gold"] == 0)
    flagged_rows = [r for r in rows if r["c3_flagged"]]
    errors = lambda rs: sum((r["extracted"] - r["extracted_correct"]) + (r["gold"] - r["gold_found"]) for r in rs)
    # Wrong extracted values in fields C3 flagged (fewer than 60 % of the runs agree; with k = 3, no two runs) and in
    # the other fields (at least two of three runs agree), counted over extracted values (paper, Table tab:c3).
    c3_values = {name: {"values": sum(r["extracted"] for r in rs), "wrong": sum(r["extracted"] - r["extracted_correct"] for r in rs)}
                 for name, rs in (("flagged", flagged_rows), ("not_flagged", [r for r in rows if not r["c3_flagged"]]))}
    summary = {"run": run, "totals": {k: prf(v) for k, v in totals.items()},
               "values_in_unaddressed_fields": invented,
               "c3_flagged_fields": len(flagged_rows), "errors_in_c3_flagged_fields": errors(flagged_rows),
               "errors_in_other_fields": errors([r for r in rows if not r["c3_flagged"]]),
               "c3_wrong_values_real_cards": c3_values,
               "unreviewed_items": len([x for x in review if "not in this run" not in x])}

    with open(out / "extraction.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["card_id"])
        w.writeheader()
        w.writerows(rows)
    with open(out / "trust.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(trust[0]) if trust else ["card_id"])
        w.writeheader()
        w.writerows(trust)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out / "review.md").write_text(f"# Items to review ({run})\n\n" + "\n".join(review) + "\n", encoding="utf-8")
    a = summary["totals"].get("all", {})
    print(f"{run}: precision={a.get('precision')} recall={a.get('recall')} f1={a.get('f1')} "
          f"to review={summary['unreviewed_items']} -> {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m evaluation.score <run-name>")
    score(sys.argv[1])

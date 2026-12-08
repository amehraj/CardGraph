"""Score identity (name, organisation) and relationships against evaluation/gold/structure.json.

Relationships: functions, access roles, accessed models and data, user roles and assigned user of the authored
cards, and training-data links of the real model cards. A relationship counts when its type and target match exactly
(values ignoring case). The relationships are also grouped by what they are: the attribute values of the software
component cards (functions, access roles) and of the software user cards (roles), and the references between cards.
If evaluation.score has been run first, the attribute values of all cards (real cards from summary.json plus the
component and user values) are totalled as well. Writes evaluation/results/<run>/structure.json and structure.md.
Usage: .venv/bin/python -m evaluation.score_structure <run-name>
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

from cardgraph.cards import _name_form

HERE = Path(__file__).resolve().parent
KEYS = ("gold", "found", "extracted", "correct")
# Relationships by what they are: attribute values of the authored card types, and references between cards.
GROUPS = {
    "Software_Component values (functions, access roles)": ("HAS_FUNCTION", "HAS_ACCESS"),
    "Software_User values (roles)": ("SOFTWARE_USER_ROLE_TYPE_OF",),
    "References between cards": ("ACCESS_AI_MODEL", "ACCESS_DATA", "ASSIGNED_USER", "TRAINED_ON"),
}
# Card field (as named in c3_flagged) of each attribute relationship of the authored cards.
C3_FIELD = {"HAS_FUNCTION": "functions", "HAS_ACCESS": "access_roles", "SOFTWARE_USER_ROLE_TYPE_OF": "roles"}


def _pr(t):
    p = t["correct"] / t["extracted"] if t["extracted"] else None
    r = t["found"] / t["gold"] if t["gold"] else None
    return p, r


def _relations(card):
    rel = defaultdict(set)
    for c in card["claims"]:
        if c["relationship"] in ("HAS_FUNCTION", "SOFTWARE_USER_ROLE_TYPE_OF"):
            rel[c["relationship"]].add(c["value"].lower())
    for r in card["references"]:
        rel[r["relationship"]].add(r["target"])
    for r in card["access_roles"]:
        rel["HAS_ACCESS"].add(r["role"].lower())
    return rel


def score(run_name):
    gold = json.loads((HERE / "gold" / "structure.json").read_text(encoding="utf-8"))
    cards_dir = HERE / "runs" / run_name / "cards"
    cards = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in cards_dir.glob("*.json")}
    ident, lines = [], [f"# Identity and relationships ({run_name})", "", "## Identity", "",
                         "| Card | Extracted name | Name ok | Extracted organisation | Organisation ok |", "|---|---|---|---|---|"]
    for cid, g in gold["identity"].items():
        c = cards.get(cid)
        if not c:
            continue
        name_ok = _name_form(c["name"] or "") == _name_form(g["name"])
        org_ok = None
        if "organization" in g:
            org_ok = (c["organization"] or "").lower() in {o.lower() for o in g["organization"]}
        ident.append({"card_id": cid, "name": c["name"], "name_ok": name_ok, "organization": c["organization"], "organization_ok": org_ok})
        lines.append(f"| {cid} | {c['name']} | {'yes' if name_ok else 'no'} | {c['organization'] or '-'} | "
                     f"{'-' if org_ok is None else 'yes' if org_ok else 'no'} |")
    per_type = defaultdict(lambda: {"gold": 0, "found": 0, "extracted": 0, "correct": 0})
    c3 = {name: {"values": 0, "wrong": 0} for name in ("flagged", "not_flagged")}
    details = []
    for cid, g in gold["relationships"].items():
        c = cards.get(cid)
        if not c:
            continue
        got = _relations(c)
        flags = set(c["properties"].get("c3_flagged") or [])
        for rel, field in C3_FIELD.items():
            want = {v.lower() for v in g.get(rel, [])}
            have = got.get(rel, set())
            bucket = c3["flagged" if field in flags else "not_flagged"]
            bucket["values"] += len(have)
            bucket["wrong"] += len(have - want)
        for rel in sorted(set(g) | {r for r in got if r in {"HAS_FUNCTION", "HAS_ACCESS", "ACCESS_AI_MODEL", "ACCESS_DATA",
                                                              "SOFTWARE_USER_ROLE_TYPE_OF", "ASSIGNED_USER", "TRAINED_ON"}}):
            want = {v.lower() if rel in ("HAS_FUNCTION", "HAS_ACCESS", "SOFTWARE_USER_ROLE_TYPE_OF") else v for v in g.get(rel, [])}
            have = got.get(rel, set())
            t = per_type[rel]
            t["gold"] += len(want)
            t["found"] += len(want & have)
            t["extracted"] += len(have)
            t["correct"] += len(have & want)
            for v in sorted(want - have):
                details.append(f"- {cid} {rel}: missing {v}")
            for v in sorted(have - want):
                details.append(f"- {cid} {rel}: extra {v}")
    total = {k: sum(t[k] for t in per_type.values()) for k in KEYS}
    groups = {name: {k: sum(per_type[r][k] for r in rels if r in per_type) for k in KEYS} for name, rels in GROUPS.items()}
    real_file = HERE / "results" / run_name / "summary.json"
    if real_file.exists():
        real = json.loads(real_file.read_text(encoding="utf-8"))["totals"]["all"]
        real = {"gold": real["gold"], "found": real["gold_found"], "extracted": real["extracted"],
                "correct": real["tp_extracted"]}
        authored = [groups[n] for n in GROUPS if not n.startswith("References")]
        groups["Attribute values, all cards (real cards from summary.json)"] = {
            k: real[k] + sum(g[k] for g in authored) for k in KEYS}

    def table(title, first, items):
        out = ["", f"## {title}", "", f"| {first} | Gold | Found | Extracted | Correct | Precision | Recall |",
               "|---|---|---|---|---|---|---|"]
        for name, t in items:
            p, r = _pr(t)
            out.append(f"| {name} | {t['gold']} | {t['found']} | {t['extracted']} | {t['correct']} | "
                       f"{'-' if p is None else round(p, 2)} | {'-' if r is None else round(r, 2)} |")
        return out

    lines += table("Relationships", "Relationship", sorted(per_type.items()) + [("all", total)])
    lines += table("By group", "Group", list(groups.items()))
    lines += ["", "## Wrong attribute values of the authored cards by C3 flag", "",
              "Flagged: fewer than 60 % of the runs agree on the field (with k = 3, no two runs); not flagged: at least two "
              "of three runs agree.", "", "| Fields | Wrong values |", "|---|---|"]
    lines += [f"| {name.replace('_', ' ')} | {t['wrong']} of {t['values']} |" for name, t in c3.items()]
    lines += ["", "Differences:", ""] + (details or ["- none"])
    names = sum(i["name_ok"] for i in ident)
    orgs = [i["organization_ok"] for i in ident if i["organization_ok"] is not None]
    summary = {"names_correct": f"{names}/{len(ident)}", "organizations_correct": f"{sum(orgs)}/{len(orgs)}",
               "relationships": dict(per_type), "relationships_total": total, "groups": groups, "c3_wrong_values_authored_cards": c3, "differences": details, "identity": ident}
    out = HERE / "results" / run_name
    out.mkdir(parents=True, exist_ok=True)
    (out / "structure.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "structure.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"names {summary['names_correct']}, organisations {summary['organizations_correct']}, "
          f"relationships {total['found']}/{total['gold']} found, {total['correct']}/{total['extracted']} correct")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m evaluation.score_structure <run-name>")
    score(sys.argv[1])

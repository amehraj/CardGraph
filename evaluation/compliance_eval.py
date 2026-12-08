"""Run the compliance requirement set against the graph.

evaluation/compliance/requirements.json holds, per requirement: id, text (the natural-language
requirement), provision (the legal provision it relates to), rule (the reference rule, written by the
authors), mode ("systems" or "catalog"), asof (for systems mode), and expected (status and, optionally,
the violating / not documented elements). For each requirement the reference rule is checked
(verdict accuracy); with --translate the text is also translated into a rule by the language model and
compared with the reference rule (translation accuracy), and the translated rule is checked too.

Writes evaluation/results/<run>/compliance.json and compliance.csv. With --earlier-dates it checks instead the
requirements at an earlier date (compliance/requirements_earlier_dates.json; not reported in the paper) and writes
compliance_earlier_dates.json and .csv.
Usage: .venv/bin/python -m evaluation.compliance_eval <run-name> [--translate] [--earlier-dates]
"""
import csv
import json
import sys
from pathlib import Path

from cardgraph.compliance import chat
from cardgraph.compliance.translator import _signature

from evaluation.requirements import load_requirements

HERE = Path(__file__).resolve().parent


def _names(items):
    return sorted({f"{e['element']}" for e in items})


def run_set(run_name: str, translate: bool, earlier_dates: bool = False) -> None:
    reqs = load_requirements(run_name, earlier_dates)
    stem = "compliance_earlier_dates" if earlier_dates else "compliance"
    out = HERE / "results" / run_name
    out.mkdir(parents=True, exist_ok=True)
    driver = chat.connect()
    runner = chat.make_runner(driver)
    values = chat.known_values(runner) if translate else None
    rows = []
    try:
        for r in reqs:
            res = chat.check_rule(runner, r["rule"], r.get("mode", "systems"), r.get("asof"))
            exp = r["expected"]
            row = {"id": r["id"], "provision": r["provision"], "mode": r.get("mode", "systems"), "asof": r.get("asof"),
                   "status": res.status, "expected_status": exp["status"],
                   "violators": _names(res.violators), "not_documented": _names(res.not_documented),
                   "satisfying": _names(res.satisfying), "warnings": res.warnings}
            row["verdict_correct"] = res.status == exp["status"] and all(
                sorted(exp[k]) == row[k] for k in ("violators", "not_documented") if k in exp)
            if translate:
                try:
                    proposed = chat.propose_rule(r["text"], values)
                    rule = proposed.get("rule", proposed)
                    row["translated_rule"] = rule
                    row["translation_exact"] = _signature(rule) == _signature(r["rule"])
                    row["translated_status"] = chat.check_rule(runner, rule, r.get("mode", "systems"), r.get("asof")).status
                except Exception as exc:  # a refused or failed translation is a result, not a crash
                    row["translated_rule"] = None
                    row["translation_exact"] = False
                    row["translation_error"] = f"{type(exc).__name__}: {exc}"
            rows.append(row)
            print(f"{r['id']}: {res.status} (expected {exp['status']}) {'OK' if row['verdict_correct'] else 'MISMATCH'}"
                  + (f" | translation exact={row['translation_exact']}" if translate else ""))
    finally:
        driver.close()
    (out / f"{stem}.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    with open(out / f"{stem}.csv", "w", newline="", encoding="utf-8") as f:
        cols = ["id", "provision", "mode", "asof", "status", "expected_status", "verdict_correct"] + \
               (["translation_exact", "translated_status"] if translate else [])
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"verdicts correct: {sum(r['verdict_correct'] for r in rows)}/{len(rows)}"
          + (f"; translations exact: {sum(r['translation_exact'] for r in rows)}/{len(rows)}" if translate else ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m evaluation.compliance_eval <run-name> [--translate] [--earlier-dates]")
    run_set(sys.argv[1], "--translate" in sys.argv[2:], "--earlier-dates" in sys.argv[2:])

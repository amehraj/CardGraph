"""Evaluate the chat translation of requirements into rules (the natural-language part of the compliance check).

For every requirement text and its paraphrases (evaluation/compliance/requirements.json), the requirement is
translated exactly as the chat does (k runs, majority, guards). Each run is recorded: the rule it produced or the
error that ended it, and how many model calls it took. The accepted rule (if any) is compared with the reference
rule: "exact" (same rule), "equivalent" (different rule, same verdict and same elements as the reference rule at the
same mode and date), "wrong" (accepted but a different verdict or elements) or "refused" (no rule accepted).

Writes evaluation/results/<run>/translation.json (one record per text, written after each text) and
translation_summary.json. Requirements already in translation.json are skipped, so an interrupted run can be resumed.
Usage: .venv/bin/python -m evaluation.translation_eval <run-name> [--rescore]
--rescore makes no model call: it re-checks the stored rules and classifies each text as exact, same decision (same
verdict and same violating elements as the reference rule; the not-documented or satisfying lists may differ),
different decision, or refused, and records the reason of each refusal.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import cardgraph.extraction.local_client as local_client
from cardgraph.compliance import chat, translator
from cardgraph.compliance.translator import RegulatoryTranslationError, _signature

HERE = Path(__file__).resolve().parent
CALLS = {"n": 0}
_create = local_client._create


def _counting_create(*args, **kwargs):
    CALLS["n"] += 1
    return _create(*args, **kwargs)


local_client._create = _counting_create


def _elements(result):
    return {k: sorted(e["element"] for e in getattr(result, k)) for k in ("violators", "not_documented", "satisfying")}


def evaluate(run_name: str):
    reqs = [r for r in json.loads((HERE / "compliance" / "requirements.json").read_text(encoding="utf-8"))
            if not r["id"].endswith("-early")]
    out_dir = HERE / "results" / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "translation.json"
    records = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else []
    done = {(r["id"], r["variant"]) for r in records}
    driver = chat.connect()
    runner = chat.make_runner(driver)
    values = chat.known_values(runner)
    original = translator.translate_rule
    try:
        for req in reqs:
            reference = chat.check_rule(runner, req["rule"], req["mode"], req.get("asof"))
            texts = [("original", req["text"])] + [(f"paraphrase {i + 1}", t) for i, t in enumerate(req.get("paraphrases", []))]
            for variant, text in texts:
                if (req["id"], variant) in done:
                    continue
                runs = []

                def recording(question, known):
                    before = CALLS["n"]
                    try:
                        rule = original(question, known)
                        runs.append({"rule": rule, "calls": CALLS["n"] - before})
                        return rule
                    except RegulatoryTranslationError as exc:
                        runs.append({"error": str(exc), "calls": CALLS["n"] - before})
                        raise

                translator.translate_rule = recording
                rec = {"id": req["id"], "variant": variant, "text": text}
                try:
                    rule = translator.translate_rule_consistent(text, values, 3)
                    rec["rule"] = rule
                    if _signature(rule) == _signature(req["rule"]):
                        rec["outcome"] = "exact"
                    else:
                        got = chat.check_rule(runner, rule, req["mode"], req.get("asof"))
                        same = got.status == reference.status and _elements(got) == _elements(reference)
                        rec["outcome"] = "equivalent" if same else "wrong"
                        rec["verdict"] = got.status
                except RegulatoryTranslationError as exc:
                    rec["outcome"] = "refused"
                    rec["refusal"] = str(exc)
                except Exception as exc:  # quota exhausted, network: record and stop
                    rec["outcome"] = "error"
                    rec["refusal"] = f"{type(exc).__name__}: {exc}"
                finally:
                    translator.translate_rule = original
                valid = [_signature(r["rule"]) for r in runs if "rule" in r]
                rec["runs"] = runs
                rec["valid_runs"] = len(valid)
                rec["agreeing_runs"] = Counter(valid).most_common(1)[0][1] if valid else 0
                rec["model_calls"] = sum(r["calls"] for r in runs)
                records.append(rec)
                out_file.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                print(f"{req['id']} {variant}: {rec['outcome']} (valid runs {rec['valid_runs']}/3, "
                      f"agreeing {rec['agreeing_runs']}, calls {rec['model_calls']})", flush=True)
                if rec["outcome"] == "error":
                    print("stopped: " + rec["refusal"][:200])
                    return
    finally:
        translator.translate_rule = original
        driver.close()
    summary = {"by_variant": {}, "total": dict(Counter(r["outcome"] for r in records)),
               "model_calls": sum(r["model_calls"] for r in records)}
    for v in sorted({r["variant"] for r in records}):
        summary["by_variant"][v] = dict(Counter(r["outcome"] for r in records if r["variant"] == v))
    (out_dir / "translation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


def _refusal_reason(rec):
    errors = " ".join(r.get("error", "") for r in rec["runs"])
    if rec["valid_runs"] >= 1:
        return "runs disagreed (no majority)"
    if "not mentioned in the requirement text" in errors:
        return "value not stated literally in the requirement"
    if "about misuse" in errors:
        return "misuse relationship without the word misuse"
    return "invalid rule (schema or path)"


def rescore(run_name: str):
    out_dir = HERE / "results" / run_name
    records = json.loads((out_dir / "translation.json").read_text(encoding="utf-8"))
    reqs = {r["id"]: r for r in json.loads((HERE / "compliance" / "requirements.json").read_text(encoding="utf-8"))}
    driver = chat.connect()
    runner = chat.make_runner(driver)
    try:
        for rec in records:
            req = reqs[rec["id"]]
            if rec["outcome"] in ("refused", "error"):
                rec["category"] = "refused"
                rec["refusal_reason"] = _refusal_reason(rec)
                continue
            if _signature(rec["rule"]) == _signature(req["rule"]):
                rec["category"] = "exact"
                continue
            ref = chat.check_rule(runner, req["rule"], req["mode"], req.get("asof"))
            got = chat.check_rule(runner, rec["rule"], req["mode"], req.get("asof"))
            rec["reference_elements"], rec["elements"] = _elements(ref), _elements(got)
            same = got.status == ref.status and rec["elements"]["violators"] == rec["reference_elements"]["violators"]
            rec["category"] = "same decision" if same else "different decision"
    finally:
        driver.close()
    (out_dir / "translation.json").write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary = {"by_variant": {v: dict(Counter(r["category"] for r in records if r["variant"] == v))
                              for v in sorted({r["variant"] for r in records})},
               "total": dict(Counter(r["category"] for r in records)),
               "refusal_reasons": dict(Counter(r["refusal_reason"] for r in records if r["category"] == "refused")),
               "model_calls": sum(r["model_calls"] for r in records)}
    (out_dir / "translation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m evaluation.translation_eval <run-name> [--rescore]")
    if "--rescore" in sys.argv[2:]:
        rescore(sys.argv[1])
    else:
        evaluate(sys.argv[1])

"""Change handling, requirement change: all checks are timed, then R2 is tightened and re-checked. Model calls are counted
(there should be none: a changed requirement needs no re-extraction).
Usage: .venv/bin/python -m evaluation.requirement_change <run-name>
"""
import copy, json, time, sys

import cardgraph.extraction.local_client as lc
calls = {"n": 0}
orig = lc._create
def counting(*a, **k):
    calls["n"] += 1
    return orig(*a, **k)
lc._create = counting
from cardgraph.compliance import chat
from evaluation.requirements import load_requirements
R = {r["id"]: r for r in load_requirements(sys.argv[1])}
d = chat.connect(); run = chat.make_runner(d)
out = []
try:
    t0 = time.perf_counter()
    for r in R.values():
        chat.check_rule(run, r["rule"], r["mode"], r.get("asof"))
    full = time.perf_counter() - t0
    # change: R2 tightened, datasets listing PII must now also offer a PII removal form
    old = R["R2"]; new = copy.deepcopy(old)
    new["rule"]["must"].append({"targetNode": "Mitigation_Type", "targetRelationship": "DATA_RISK_MITIGATION_TYPE",
                                "targetProperty": "mitigation_type", "targetValue": "PII removal form"})
    t1 = time.perf_counter()
    before = chat.check_rule(run, old["rule"], old["mode"], old["asof"])
    after = chat.check_rule(run, new["rule"], new["mode"], new["asof"])
    one = time.perf_counter() - t1
    res = {"checks": len(R), "all_checks_seconds": round(full, 2), "changed_requirement": "R2 tightened: must also have 'PII removal form' as risk mitigation",
           "R2_before": before.status, "R2_after": after.status,
           "R2_after_violators": [v["element"] for v in after.violators], "R2_after_warnings": after.warnings,
           "recheck_seconds_both_versions": round(one, 2), "model_calls": calls["n"]}
finally:
    d.close()
json.dump(res, open(f"evaluation/results/{sys.argv[1]}/requirement_change.json", "w"), indent=2)
print(json.dumps(res, indent=2))

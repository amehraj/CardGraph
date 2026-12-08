"""The compliance requirements of the scenario, with each reference rule's values in the wording of one run's graph.

Each model writes values in its own words (for example 'physical robots causing damage' instead of 'physical robots
can cause damage'), so a reference rule with fixed value strings would fail on wording alone. For a run, the file
evaluation/compliance/rule_values/<run>.json maps, per requirement id, a reference value to the value with the same
meaning in that run's graph; the mapping is decided by a person from the graph and reported. A reference value can map
to a list when the run split it into several values (for example 'anonymization of email addresses and public IP
addresses' into an email and an IP value); the condition is then repeated once per value, so all of them are required
in the same block. Without the file, the rules are used as written in requirements.json.

requirements_earlier_dates.json holds two of the requirements checked at an earlier date (R1-early, R6-early), which
the paper does not report; they are evaluated only on request (compliance_eval --earlier-dates).
"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_requirements(run_name: str, earlier_dates: bool = False) -> list:
    name = "requirements_earlier_dates.json" if earlier_dates else "requirements.json"
    reqs = json.loads((HERE / "compliance" / name).read_text(encoding="utf-8"))
    values_file = HERE / "compliance" / "rule_values" / f"{run_name}.json"
    if not values_file.exists():
        return reqs
    mapping = json.loads(values_file.read_text(encoding="utf-8"))
    out = []
    for r in reqs:
        r = copy.deepcopy(r)
        values = mapping.get(r["id"].removesuffix("-early"), {})
        for block in ("applies_to", "must", "must_not"):
            conds = []
            for cond in r["rule"].get(block, []):
                target = values.get(cond["targetValue"], cond["targetValue"])
                conds += [{**cond, "targetValue": t} for t in (target if isinstance(target, list) else [target])]
            r["rule"][block] = conds
        out.append(r)
    return out

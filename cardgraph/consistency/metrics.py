"""The C1 / C2 / C3 numbers stored on every card version and shown in the interface."""
from typing import Any, Dict, Optional

from ..extraction.extractor import ExtractionResult
from .arbiter import AgreementReport
from .validator import C1Report


def card_metrics(result: ExtractionResult, c1: C1Report, agreement: Optional[AgreementReport]) -> Dict[str, Any]:
    """C1: schema valid, new terms. C2: claims whose quote was found vs dropped, share of
    fields the card documents. C3: share of fields on which all k runs agreed (AI model
    and data cards with k > 1; None otherwise)."""
    fields = list(result.provenance.values())
    claimed = sum(len(fp.spans) for fp in fields)
    unsupported = len(result.unsupported_items)
    return {
        "c1_valid": c1.valid,
        "c1_new_terms": [f"{path}: {value}" for path, value in c1.new_terms],
        "c2_claims": claimed,
        "c2_unsupported": unsupported,
        # the dropped claims themselves, so an evaluation can check whether the quote check dropped correct values
        "c2_unsupported_items": [f"{u.field_path}: {u.claimed_value} | quote: {u.claimed_quote}" for u in result.unsupported_items],
        "c2_unsupported_rate": round(unsupported / (claimed + unsupported), 3) if claimed + unsupported else 0.0,
        "c2_documented_fields": round(sum(fp.status == "DOCUMENTED" for fp in fields) / len(fields), 3) if fields else None,
        "c3_agreement": round(agreement.exact_agreement_rate, 3) if agreement else None,
        "c3_k": agreement.k if agreement else None,
        "c3_flagged": list(agreement.flagged_fields) if agreement else [],
        # stored as text on the card node (Neo4j properties hold lists of strings, not of maps)
        "c3_run_failures": [f"run {i}: {section + ': ' if section else ''}{reason}"
                            for i, section, reason in (agreement.run_failures if agreement else [])],
        "failed_sections": [f"{section}: {reason}" for section, reason in result.failed_sections.items()],
    }

"""
Reference values, card schemas, and how an extracted value is matched (point 6).

Every value-node label (Severity, Use_Type, Function_Type, ...) has reference
values (the starting vocabulary in schemas/vocabularies.json, with synonyms) and
learned values (schemas/learned_vocabularies.json: every value a written card
brought that was in neither file; values are only ever added, never removed).
An extracted value is resolved in this order; the first hit wins:
  1. reference value: exact (case-insensitive, trimmed) or a listed synonym,
     then similar enough (similarity() >= MERGE_THRESHOLD)
  2. learned value: exact, then similar enough
  3. a new value met earlier in the same card: exact, then similar (two similar new
     values of one card become one)
  4. otherwise the value is new and becomes a new node
Steps 1-2 run inside extraction (match_reference); step 3 when the card is written
(match_known). The graph's value nodes are not consulted: every written value is also
learned, so the learned file is the one record of known values, and a reload matches
as the previous load did even after the graph was emptied (owner, 2026-11-15; before,
graph values were step 3). Nothing is ever deleted: an unknown value is kept.

Card JSON Schemas name their vocabulary with "x-vocab" / "x-vocab-nullable"
markers; load_card_schema() turns them into strings. Every vocabulary is open: a
value outside the reference and graph values is accepted and reported as a new
term (C1), never refused.
"""
import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

_DIR = Path(__file__).parent / "schemas"

with open(_DIR / "vocabularies.json", "r", encoding="utf-8") as _f:
    _DOC = json.load(_f)

VOCABULARIES: Dict[str, Any] = _DOC["vocabularies"]
TEMPLATE_VERSION: str = _DOC["template_version"]

LEARNED_PATH = _DIR / "learned_vocabularies.json"
_LEARNED_DESCRIPTION = ("Values learned from cards: every value of a card written to the graph that was neither a "
                        "reference value (vocabularies.json) nor already learned. Written by the application; values "
                        "are only added, never removed. Matched after the reference values.")
LEARNED: Dict[str, List[str]] = {}


def _read_learned() -> Dict[str, List[str]]:
    if not LEARNED_PATH.exists():
        return {}
    with open(LEARNED_PATH, "r", encoding="utf-8") as f:
        return {vocab: list(entry.get("values", [])) for vocab, entry in json.load(f).get("vocabularies", {}).items()}


def reload_learned() -> None:
    """Re-read the learned file (another process, the interface or the loader, may have added values)."""
    global LEARNED
    LEARNED = _read_learned()


def learned_values(vocab: str) -> List[str]:
    return list(LEARNED.get(vocab, []))


def add_learned(values: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """Add every value that is neither a reference value nor already learned; returns what was added.
    The file is re-read just before writing so additions from another process are kept, and replaced
    in one step (a crash never leaves half a file)."""
    current = _read_learned()
    added: Dict[str, List[str]] = {}
    for vocab, vals in values.items():
        known = {v.lower() for v in reference_values(vocab) + current.get(vocab, [])}
        for value in vals:
            if value and value.lower() not in known:
                known.add(value.lower())
                added.setdefault(vocab, []).append(value)
    if added:
        for vocab, vals in added.items():
            current[vocab] = sorted(current.get(vocab, []) + vals, key=str.lower)
        doc = {"description": _LEARNED_DESCRIPTION,
               "vocabularies": {vocab: {"values": current.get(vocab, [])} for vocab in VOCABULARIES}}
        tmp = LEARNED_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, LEARNED_PATH)
    global LEARNED
    LEARNED = current
    return added

_CARD_SCHEMA_FILES = {
    "AI_Model": "ai_model_card.schema.json",
    "Data": "data_card.schema.json",
    "Software_Component": "software_component_card.schema.json",
    "Software_User": "software_user_card.schema.json",
}

# Which extracted fields hold vocabulary values, per card type ("section.field" or "field").
_RISK_PROFILE = {
    "intended_use.use_types": "Use_Type", "intended_use.domains": "Domain", "intended_use.user_types": "User_Type",
    "misuse.use_types": "Use_Type", "misuse.domains": "Domain", "misuse.user_types": "User_Type",
    "bias.bias_types": "Bias_Type", "bias.mitigation_types": "Mitigation_Type",
    "risk.severity": "Severity", "risk.factors": "Factor", "risk.mitigation_types": "Mitigation_Type",
}
CARD_FIELDS: Dict[str, Dict[str, str]] = {
    "AI_Model": _RISK_PROFILE,
    "Data": _RISK_PROFILE,
    "Software_Component": {"functions": "Function_Type", "access_roles": "Software_User_Role_Type"},
    "Software_User": {"roles": "Software_User_Role_Type"},
}


def reference_values(vocab: str) -> List[str]:
    return [x.strip() for x in VOCABULARIES[vocab]["values"]]


def canonicalize(vocab: str, raw_value: str) -> str:
    """Step 1: the reference value equal (ignoring case) to raw_value or named by a
    synonym; otherwise raw_value trimmed."""
    cleaned = raw_value.strip()
    lowered = cleaned.lower()
    for known in reference_values(vocab):
        if known.lower() == lowered:
            return known
    return VOCABULARIES[vocab].get("synonyms", {}).get(lowered, cleaned)


# ---- similarity -------------------------------------------------------------
# Designed by scoring every real value pair in an earlier live graph. Two traps
# found that way: "medical" vs "non-medical" (0.78 on character ratio, opposite
# meanings) and "Gender Classification" vs "Age Classification" (0.87, different
# categories that share one long word). Later (2026-11-15, review): two single words
# compared by character ratio merged opposites such as Inclusion / Exclusion (0.78),
# Supervised / Unsupervised (0.91), Encryption / Decryption (0.90); single words now
# merge only as case or plural variants.

_NEGATION_PREFIXES = ("non-", "non", "un-", "in-", "dis-", "anti-")
_WORD_STRIP_CHARS = ".,;:!?\"'()[]{}"
# A short term and a sentence elaborating the same term ("Human-in-the-loop controls"
# vs "human-in-the-loop controls requiring doctor confirmation"): below exact, above threshold.
_CONTAINMENT_SCORE = 0.9
# The same single word in singular and plural (Researcher / researchers).
_PLURAL_SCORE = 0.9
MERGE_THRESHOLD = 0.75


def _is_negation_pair(a: str, b: str) -> bool:
    shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
    return any(longer.startswith(p) and longer[len(p):].lstrip("-").strip() == shorter for p in _NEGATION_PREFIXES)


def _tokenize(s: str) -> List[str]:
    return [w.strip(_WORD_STRIP_CHARS) for w in s.split() if w.strip(_WORD_STRIP_CHARS)]


def _plural_pair(a: str, b: str) -> bool:
    """One word is the regular plural of the other: -s, -es, or -y / -ies."""
    shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
    return longer in (shorter + "s", shorter + "es") or (shorter.endswith("y") and longer == shorter[:-1] + "ies")


def similarity(a: str, b: str) -> float:
    """How likely a and b name the same term. Negation-prefixed pairs score 0.
    Multi-word values: full word-set containment (shorter side >= 2 words) scores
    _CONTAINMENT_SCORE, else word Jaccard. Two single words: the same word ignoring case
    and surrounding punctuation, or its plural (Researcher / researchers); any other pair
    scores 0, because similar spelling also joins opposites (Inclusion / Exclusion)."""
    a_norm, b_norm = a.strip().lower(), b.strip().lower()
    if a_norm == b_norm:
        return 1.0
    if _is_negation_pair(a_norm, b_norm):
        return 0.0
    a_words, b_words = _tokenize(a_norm), _tokenize(b_norm)
    if len(a_words) > 1 or len(b_words) > 1:
        a_set, b_set = set(a_words), set(b_words)
        shorter, longer = (a_set, b_set) if len(a_set) <= len(b_set) else (b_set, a_set)
        if len(shorter) >= 2 and shorter <= longer:
            return _CONTAINMENT_SCORE
        union = a_set | b_set
        return len(a_set & b_set) / len(union) if union else 0.0
    if not a_words or not b_words:
        return 0.0
    if a_words[0] == b_words[0]:
        return 1.0
    return _PLURAL_SCORE if _plural_pair(a_words[0], b_words[0]) else 0.0


def best_match(value: str, candidates: List[str]) -> Optional[str]:
    """The candidate most similar to value at or above MERGE_THRESHOLD (exact first;
    ties broken alphabetically, so the choice is deterministic), or None."""
    if value in candidates:
        return value
    scored = sorted(((similarity(value, c), c) for c in candidates), key=lambda p: (-p[0], p[1]))
    return scored[0][1] if scored and scored[0][0] >= MERGE_THRESHOLD else None


def match_reference(vocab: str, raw_value: str) -> Tuple[str, bool]:
    """Steps 1-2. Returns (value, True) when it resolved to a reference or learned value,
    else (trimmed raw value, False)."""
    canonical = canonicalize(vocab, raw_value)
    refs = reference_values(vocab)
    if canonical in refs:
        return canonical, True
    similar = best_match(canonical, refs)
    if similar:
        return similar, True
    learned = learned_values(vocab)
    exact = next((v for v in learned if v.lower() == canonical.lower()), None)
    similar = exact or best_match(canonical, learned)
    return (similar, True) if similar else (canonical, False)


def match_known(vocab: str, raw_value: str, card_values: List[str]) -> str:
    """Steps 1-4: reference, then learned, then the card's own earlier new values, else the value itself."""
    value, is_known = match_reference(vocab, raw_value)
    if is_known:
        return value
    return best_match(value, card_values) or value


# ---- card values ------------------------------------------------------------

def vocab_items(values: Dict[str, Any], node_label: str) -> List[Tuple[str, str, Any]]:
    """(field path, vocabulary, value) for every vocabulary value in an extracted card."""
    out = []
    for path, vocab in CARD_FIELDS[node_label].items():
        section, _, name = path.partition(".")
        raw = values.get(section, {}).get(name) if name else values.get(section)
        for v in raw if isinstance(raw, list) else ([raw] if raw is not None else []):
            out.append((path, vocab, v))
    return out


def map_values(values: Dict[str, Any], node_label: str, fn: Callable[[str, str, str], str]) -> None:
    """Replace every vocabulary value in place with fn(field path, vocabulary, value);
    list order is kept and duplicates produced by the mapping are dropped."""
    for path, vocab in CARD_FIELDS[node_label].items():
        section, _, name = path.partition(".")
        holder, key = (values.get(section), name) if name else (values, section)
        if not isinstance(holder, dict) or holder.get(key) is None:
            continue
        current = holder[key]
        if isinstance(current, list):
            mapped = [fn(path, vocab, v) for v in current]
            holder[key] = list(dict.fromkeys(mapped))
        else:
            holder[key] = fn(path, vocab, current)


# ---- schemas ----------------------------------------------------------------

def _resolve_node(node: Any) -> Any:
    if isinstance(node, dict):
        if "x-vocab" in node:
            return {"type": "string"}
        if "x-vocab-nullable" in node:
            return {"type": ["string", "null"]}
        return {k: _resolve_node(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_resolve_node(v) for v in node]
    return node


def load_card_schema(node_label: str) -> Dict[str, Any]:
    """The card's JSON Schema, vocabulary markers resolved to strings."""
    with open(_DIR / _CARD_SCHEMA_FILES[node_label], "r", encoding="utf-8") as f:
        return _resolve_node(json.load(f))


NODE_LABELS = list(_CARD_SCHEMA_FILES)

reload_learned()

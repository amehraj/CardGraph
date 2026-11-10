"""
C1 (schema conformance) for one extracted card: JSON Schema validation of its shape
(fields and types), plus the new terms: values that are neither reference values, learned
values nor already in the graph. A new term is reported, never deleted; written to the graph it
becomes a node and a learned value, so the next card that uses it is not new. Every
vocabulary is open, so a new term does not make C1 invalid.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

import jsonschema

from .. import vocabulary


@dataclass
class C1Report:
    valid: bool
    errors: List[str] = field(default_factory=list)
    new_terms: List[Tuple[str, str]] = field(default_factory=list)  # (field path, value) not in reference or graph values


def check(values: Dict[str, Any], node_label: str, graph_values: Dict[str, List[str]]) -> C1Report:
    """graph_values: the graph's values per vocabulary *before* this card is written."""
    schema = vocabulary.load_card_schema(node_label)
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(values), key=lambda e: list(e.path))
    new_terms = [
        (path, value) for path, vocab, value in vocabulary.vocab_items(values, node_label)
        if value not in vocabulary.reference_values(vocab) + vocabulary.learned_values(vocab) + graph_values.get(vocab, [])
    ]
    return C1Report(valid=not errors, errors=[f"{'/'.join(str(p) for p in e.path)}: {e.message}" for e in errors],
                    new_terms=new_terms)

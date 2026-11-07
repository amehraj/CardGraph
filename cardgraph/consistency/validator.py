"""
C1 (schema conformance) for one extracted card: JSON Schema validation, where a
closed vocabulary allows its reference values plus the values already in the graph.

A value outside both is reported as a new term; it is never deleted. Written to the
graph it becomes a node, so the next card that uses it is valid (the graph replaces
the old learned-vocabulary file).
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
    schema = vocabulary.load_card_schema(node_label, graph_values)
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(values), key=lambda e: list(e.path))
    new_terms = [
        (path, value) for path, vocab, value in vocabulary.vocab_items(values, node_label)
        if value not in vocabulary.reference_values(vocab) and value not in graph_values.get(vocab, [])
    ]
    return C1Report(valid=not errors, errors=[f"{'/'.join(str(p) for p in e.path)}: {e.message}" for e in errors],
                    new_terms=new_terms)

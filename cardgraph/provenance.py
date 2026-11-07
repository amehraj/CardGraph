"""
C2 (source faithfulness), mechanical half: every extracted value must come with a
quote that really occurs in the card text. A claim whose quote cannot be found is
dropped and reported as unsupported; it never reaches the graph.

A field the card does not address is NOT_DOCUMENTED, distinct from an empty list
produced after reading a section that exists.
"""
from dataclasses import dataclass, field
from typing import List, Optional

NOT_DOCUMENTED = "NOT_DOCUMENTED"
DOCUMENTED = "DOCUMENTED"


@dataclass
class Span:
    source_doc_id: str
    start: int
    end: int
    quote: str


@dataclass
class FieldProvenance:
    field_path: str
    status: str  # DOCUMENTED | NOT_DOCUMENTED
    spans: List[Span] = field(default_factory=list)


def _whitespace_normalize_with_positions(text: str):
    """Collapse every whitespace run (line wraps included) to one space, keeping a
    map from each output character back to its index in the original text."""
    out_chars: List[str] = []
    positions: List[int] = []
    i, n = 0, len(text)
    while i < n:
        if text[i].isspace():
            start_i = i
            while i < n and text[i].isspace():
                i += 1
            out_chars.append(" ")
            positions.append(start_i)
        else:
            out_chars.append(text[i])
            positions.append(i)
            i += 1
    return "".join(out_chars), positions


def resolve_span(source_text: str, quote: str) -> Optional[Span]:
    """Where does `quote` occur in `source_text`? Exact substring first; then a
    whitespace-normalised match, so a hard-wrapped sentence and a one-line quote of
    it count as the same text. The span always indexes the original text, and its
    quote is re-sliced from it."""
    if not quote:
        return None
    idx = source_text.find(quote)
    if idx != -1:
        return Span(source_doc_id="", start=idx, end=idx + len(quote), quote=quote)
    norm_source, positions = _whitespace_normalize_with_positions(source_text)
    norm_quote = _whitespace_normalize_with_positions(quote)[0].strip()
    if not norm_quote:
        return None
    idx2 = norm_source.find(norm_quote)
    if idx2 == -1:
        return None
    start = positions[idx2]
    end = positions[idx2 + len(norm_quote) - 1] + 1
    return Span(source_doc_id="", start=start, end=end, quote=source_text[start:end])

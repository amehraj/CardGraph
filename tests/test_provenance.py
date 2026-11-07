from cardgraph.provenance import resolve_span


def test_exact_substring_resolves():
    doc = "The overall risk severity is assessed as high given the context."
    span = resolve_span(doc, "assessed as high")
    assert span is not None
    assert doc[span.start:span.end] == "assessed as high"


def test_hard_wrapped_source_resolves_a_single_line_quote():
    # Same sentence as it would appear in a hard-wrapped .txt file --
    # the newline mid-sentence must not defeat matching against a quote
    # the model gives back as one continuous line.
    doc = (
        "The overall risk from misclassification in this deployment is\n"
        "assessed as moderate given the evaluated accuracy."
    )
    quote = "The overall risk from misclassification in this deployment is assessed as moderate"
    span = resolve_span(doc, quote)
    assert span is not None
    # the returned quote reflects the *original* text, wrap included
    assert doc[span.start:span.end] == (
        "The overall risk from misclassification in this deployment is\nassessed as moderate"
    )


def test_no_match_returns_none():
    doc = "The dataset is intended for medical diagnosis only."
    assert resolve_span(doc, "used for gender classification") is None


def test_empty_quote_returns_none():
    doc = "Some source text."
    assert resolve_span(doc, "") is None

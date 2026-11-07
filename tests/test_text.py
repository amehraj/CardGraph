from cardgraph.text import card_text, clean_markdown, normalize_text

SAMPLE = """---
license: mit
model-index:
- name: x
---
<!-- Snapshot saved 2026-10-29. -->
# Model X <img src="logo.png"/>

[![Badge](https://img.shields.io/x.svg)](https://example.com) ![Logo](logo.png)

## Intended Use
Use it for [retrieval](https://example.com/docs) only.<br>Not for &quot;surveillance&quot;.

```python
print("code is removed")
```

| Benchmark | Score |
|---|---|
| MMLU | 50 |

## Limitations
Works best on English.
"""


def test_clean_keeps_prose_and_removes_noise():
    text, removed = clean_markdown(SAMPLE)
    assert "license" not in text and "Snapshot" not in text
    assert "print(" not in text and "MMLU" not in text
    assert "img.shields" not in text and "logo.png" not in text and "<" not in text
    assert "Use it for retrieval only." in text
    assert 'Not for "surveillance".' in text
    assert "## Limitations\nWorks best on English." in text
    assert "\n\n\n" not in text
    assert all(removed[k] > 0 for k in ("front_matter", "comments", "code", "tables", "images", "html", "links"))


def test_clean_is_deterministic_and_idempotent():
    once, _ = clean_markdown(SAMPLE)
    assert clean_markdown(SAMPLE)[0] == once
    assert clean_markdown(once)[0] == once


def test_emphasis_markers_removed_so_quotes_match():
    # Regression: the model quoted "Chronos-2 is a ..." while the text held "**Chronos-2** is a ...",
    # so the verbatim C2 check dropped every claim of the card.
    text, removed = clean_markdown(
        "**Chronos-2** is a *zero-shot* model. Use `ds.info.license` and __care__.\n"
        "- 2 * 3 * 4 stays; m4_daily and snake_case_name stay.\n"
    )
    assert text.startswith("Chronos-2 is a zero-shot model. Use ds.info.license and care.")
    assert "2 * 3 * 4 stays; m4_daily and snake_case_name stay." in text
    assert removed["emphasis"] > 0


def test_source_line_only_removed_at_start():
    text, removed = clean_markdown("Source: https://x.org (read 2026-10-16)\n\nBody. Source: https://y.org stays.\n")
    assert text == "Body. Source: https://y.org stays.\n"
    assert removed["source_line"] > 0


def test_card_text_cleans_markdown_only():
    assert card_text("**Bold** text", "card.md") == "Bold text\n"
    assert card_text("**Bold** text", "card.txt") == "**Bold** text"


def test_normalize_is_stable_and_hashes_the_body():
    a = normalize_text("  Line one.   \r\nLine two.  \n\n", "d")
    b = normalize_text("Line one.\nLine two.", "d")
    assert a.text == "Line one.\nLine two." and a.content_hash == b.content_hash
    assert normalize_text("Other text.", "d").content_hash != a.content_hash

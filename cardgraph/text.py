"""
Card text: cleaning raw markdown snapshots into plain prose, and the stable
normalisation every quote offset (C2) and content hash refers to.

A `.md` card (a real model or data card page) is cleaned with fixed rules,
applied in this order (deterministic, standard library only):
  front_matter  a leading YAML block between two `---` lines
  comments      HTML comments (`<!-- ... -->`, e.g. snapshot notes)
  source_line   a first line starting with `Source: http` (a capture note)
  code          fenced code blocks (``` or ~~~)
  tables        markdown table rows (lines starting with `|`)
  images        markdown images and image links (`![..](..)`, `[![..](..)](..)`)
  html          HTML tags (inner text kept; `<br>` becomes a line break) and entities
  links         markdown links `[text](url)` reduced to `text`
  emphasis      `**bold**`, `__bold__`, `*italic*` and `inline code` markers (text kept),
                so a model quoting the rendered sentence matches the stored text
                verbatim (C2). `_italic_` is left alone: underscores also occur
                inside identifiers such as m4_daily.
Blank-line runs are then collapsed and trailing spaces dropped. A `.txt` card is
taken as written.
"""
import hashlib
import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple


@dataclass
class NormalizedDocument:
    doc_id: str
    text: str
    content_hash: str


def normalize_text(raw_text: str, doc_id: str) -> NormalizedDocument:
    """Stable line endings and no trailing whitespace, so quote offsets and the
    content hash are reproducible; the prose itself is not restructured."""
    text = "\n".join(line.rstrip() for line in raw_text.replace("\r\n", "\n").strip().splitlines())
    return NormalizedDocument(doc_id=doc_id, text=text, content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest())


_FRONT_MATTER = re.compile(r"\A﻿?---[ \t]*\n.*?\n---[ \t]*(\n|\Z)", re.S)
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_SOURCE_LINE = re.compile(r"\A\s*Source: https?://[^\n]*\n?")
_FENCE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n.*?^[ \t]*\1[^\n]*(\n|\Z)", re.S | re.M)
_TABLE_ROW = re.compile(r"^[ \t]*\|[^\n]*(\n|\Z)", re.M)
_IMAGE_LINK = re.compile(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_BR = re.compile(r"<br\s*/?>", re.I)
_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_BOLD = re.compile(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1")
_ITALIC = re.compile(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])")
_INLINE_CODE = re.compile(r"`([^`\n]+)`")
_BLANKS = re.compile(r"\n{3,}")


def _remove(pattern: re.Pattern, text: str, repl: str = "") -> Tuple[str, int]:
    new = pattern.sub(repl, text)
    return new, len(text) - len(new)


def clean_markdown(text: str) -> Tuple[str, Dict[str, int]]:
    """Clean one raw markdown card. Returns (clean text, characters removed per rule)."""
    removed: Dict[str, int] = {}
    text = text.replace("\r\n", "\n")
    text, removed["front_matter"] = _remove(_FRONT_MATTER, text)
    text, removed["comments"] = _remove(_COMMENT, text)
    text, removed["source_line"] = _remove(_SOURCE_LINE, text)
    text, removed["code"] = _remove(_FENCE, text)
    text, removed["tables"] = _remove(_TABLE_ROW, text)
    before = len(text)
    text = _IMAGE.sub("", _IMAGE_LINK.sub("", text))
    removed["images"] = before - len(text)
    before = len(text)
    text = html.unescape(_TAG.sub("", _BR.sub("\n", text)))
    removed["html"] = before - len(text)
    text, removed["links"] = _remove(_LINK, text, r"\1")
    before = len(text)
    text = _INLINE_CODE.sub(r"\1", _ITALIC.sub(r"\1", _BOLD.sub(r"\2", text)))
    removed["emphasis"] = before - len(text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return _BLANKS.sub("\n\n", text).strip() + "\n", removed


def card_text(raw_text: str, filename: str) -> str:
    """The text a card is extracted from: cleaned for a `.md` file, as written otherwise."""
    return clean_markdown(raw_text)[0] if Path(filename).suffix.lower() == ".md" else raw_text

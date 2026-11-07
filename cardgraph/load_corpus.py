"""
Bulk-load cards from the corpus folder (the developer's way in; the interface adds
one card at a time through the same cards.add_version).

Layout:  corpus/<type>/<card_id>/<version label>.md|.txt
  type: ai_model, data, software_component, software_user
  e.g. corpus/ai_model/hf_chronos_2/2026-10-06.md, then .../2026-12-01.md
A `.md` file is cleaned (text.clean_markdown); a `.txt` file is used as written.
Other folders in corpus/ (e.g. raw/) are ignored.

Cards are loaded data first, then AI models, components and users, so a link to a
card in the same run (TRAINED_ON, ACCESS_*) finds its target. For every card, its
files are taken oldest first (file modified time):
  - label not in the graph yet  -> added as a new version, valid from now
  - label already in the graph, same text -> skipped
  - label already in the graph, other text -> warning only; a stored version is
    never rewritten (add the change as a new version file)

  python -m cardgraph.load_corpus [--corpus corpus] [--card <card_id>]
"""
import argparse
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from . import config
from .cards import TYPE_DIRS, CardError, add_version, element_id_for
from .graph.store import GraphStore
from .text import card_text, normalize_text

SUFFIXES = (".md", ".txt")
_LOAD_ORDER = {"Data": 0, "AI_Model": 1, "Software_Component": 2, "Software_User": 3}


def scan(corpus_dir: Path) -> Dict[Tuple[str, str], List[Path]]:
    """(node label, card id) -> version files, oldest first."""
    found: Dict[Tuple[str, str], List[Path]] = {}
    for type_dir, label in TYPE_DIRS.items():
        base = corpus_dir / type_dir
        if not base.is_dir():
            continue
        for card_dir in sorted(p for p in base.iterdir() if p.is_dir()):
            files = [p for p in card_dir.iterdir() if p.is_file() and p.suffix.lower() in SUFFIXES]
            if files:
                found[(label, card_dir.name)] = sorted(files, key=lambda p: (p.stat().st_mtime, p.name))
    return found


def load(store, corpus_dir: Path, only_card: Optional[str] = None, k: Optional[int] = None,
         out: Callable[[str], None] = print) -> Dict[str, int]:
    """Load every new version file; returns counts of added, skipped, warned and failed files."""
    counts = {"added": 0, "skipped": 0, "warned": 0, "failed": 0}
    cards = scan(corpus_dir)
    if only_card and not any(card_id == only_card for _, card_id in cards):
        raise SystemExit(f"no card folder named {only_card!r} under {corpus_dir}")
    for (label, card_id), files in sorted(cards.items(), key=lambda kv: (_LOAD_ORDER[kv[0][0]], kv[0][1])):
        if only_card and card_id != only_card:
            continue
        existing = store.card_index().get(card_id)
        stored = {v["label"]: v for v in store.versions(existing["element_id"])} if existing else {}
        for path in files:
            version = path.stem
            text = card_text(path.read_text(encoding="utf-8"), path.name)
            name = f"{card_id}@{version}"
            if version in stored:
                if stored[version]["content_hash"] == normalize_text(text, name).content_hash:
                    counts["skipped"] += 1
                    out(f"{name}: already loaded, unchanged")
                else:
                    counts["warned"] += 1
                    out(f"{name}: WARNING the file differs from the stored version; stored versions are never "
                        "rewritten -- add the change as a new version file")
                continue
            try:
                result = add_version(store, label, card_id, version, text, source=str(path.relative_to(corpus_dir.parent)),
                                     k=k, log=out)
            except CardError as exc:
                counts["failed"] += 1
                out(f"{name}: FAILED {exc}")
                continue
            counts["added"] += 1
            stored[version] = {"label": version}
            m = result.metrics
            out(f"{name}: added as {element_id_for(card_id, label)}@{version} | C1 valid={m['c1_valid']} new terms={len(m['c1_new_terms'])} "
                f"| C2 claims={m['c2_claims']} unsupported={m['c2_unsupported']} | C3 agreement={m['c3_agreement']}")
            for warning in result.warnings:
                out(f"    warning: {warning}")
    out(f"done: {counts['added']} added, {counts['skipped']} unchanged, {counts['warned']} warned, {counts['failed']} failed")
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Load card files from the corpus folder into the graph.")
    parser.add_argument("--corpus", default=str(config.CORPUS_DIR), help="corpus folder (default: corpus/)")
    parser.add_argument("--card", default=None, help="load only this card id")
    args = parser.parse_args()
    store = GraphStore()
    try:
        store.ensure_schema()
        load(store, Path(args.corpus).resolve(), args.card)
    finally:
        store.close()


if __name__ == "__main__":
    main()

"""
Bulk-load cards and system links from the corpus folder (the developer's way in; the
interface does the same one card or link at a time through cards.add_card and systems.py).

Layout:  corpus/<type>/<card_id>.md|.txt   (one file per card; the file name is the card id)
  type: ai_model, data, software_component, software_user
  e.g. corpus/ai_model/hf_chronos_2.md
A `.md` file is cleaned (text.clean_markdown); a `.txt` file is used as written.
corpus/systems/*.json declare systems and their dated links to cards; they are read
after the cards (see systems.py). Other folders in corpus/ (e.g. raw/) are ignored.

Cards are loaded data first, then AI models, components and users, so a link to a
card in the same run (TRAINED_ON, ACCESS_*) finds its target. For every file:
  - card id not in the graph yet           -> added
  - card id in the graph, same text        -> skipped
  - card id in the graph, other text       -> warning only; a stored card is never replaced

  python -m cardgraph.load_corpus [--corpus corpus] [--card <card_id>]
With --card only that card is loaded and the system files are not read.
"""
import argparse
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from . import config
from .cards import TYPE_DIRS, CardError, add_card
from .graph.store import GraphStore
from .systems import load_system_files
from .text import card_text, normalize_text

SUFFIXES = (".md", ".txt")
_LOAD_ORDER = {"Data": 0, "AI_Model": 1, "Software_Component": 2, "Software_User": 3}


def scan(corpus_dir: Path) -> List[Tuple[str, str, Path]]:
    """(node label, card id, file) for every card file, in load order."""
    found = []
    for type_dir, label in TYPE_DIRS.items():
        base = corpus_dir / type_dir
        if base.is_dir():
            found += [(label, p.stem, p) for p in base.iterdir() if p.is_file() and p.suffix.lower() in SUFFIXES]
    return sorted(found, key=lambda f: (_LOAD_ORDER[f[0]], f[1], f[2].name))


def load(store, corpus_dir: Path, only_card: Optional[str] = None, k: Optional[int] = None,
         out: Callable[[str], None] = print) -> Dict[str, int]:
    """Load every new card file; returns counts of added, skipped, warned and failed files."""
    counts = {"added": 0, "skipped": 0, "warned": 0, "failed": 0}
    files = scan(corpus_dir)
    if only_card and not any(card_id == only_card for _, card_id, _ in files):
        raise SystemExit(f"no card file named {only_card!r} under {corpus_dir}")
    for label, card_id, path in files:
        if only_card and card_id != only_card:
            continue
        text = card_text(path.read_text(encoding="utf-8"), path.name)
        name = str(path.relative_to(corpus_dir))
        stored = store.card_index().get(card_id)
        if stored:
            if stored["label"] == label and stored["content_hash"] == normalize_text(text, card_id).content_hash:
                counts["skipped"] += 1
                out(f"{name}: already loaded, unchanged")
            else:
                counts["warned"] += 1
                out(f"{name}: WARNING a card with id {card_id!r} already exists with other content; not replaced")
            continue
        try:
            result = add_card(store, label, card_id, text, source=str(path.relative_to(corpus_dir.parent)), k=k, log=out)
        except CardError as exc:
            counts["failed"] += 1
            out(f"{name}: FAILED {exc}")
            continue
        counts["added"] += 1
        m = result.metrics
        out(f"{name}: added as {result.element_id} | C1 valid={m['c1_valid']} new terms={len(m['c1_new_terms'])} "
            f"| C2 claims={m['c2_claims']} unsupported={m['c2_unsupported']} | C3 agreement={m['c3_agreement']}")
        for warning in result.warnings:
            out(f"    warning: {warning}")
    out(f"done: {counts['added']} added, {counts['skipped']} unchanged, {counts['warned']} warned, {counts['failed']} failed")
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Load card files and system links from the corpus folder into the graph.")
    parser.add_argument("--corpus", default=str(config.CORPUS_DIR), help="corpus folder (default: corpus/)")
    parser.add_argument("--card", default=None, help="load only this card id")
    args = parser.parse_args()
    store = GraphStore()
    try:
        store.ensure_schema()
        corpus = Path(args.corpus).resolve()
        load(store, corpus, args.card)
        if not args.card:
            links = load_system_files(store, corpus / "systems")
            print(f"systems: {links['added']} links added, {links['updated']} updated, "
                  f"{links['unchanged']} unchanged, {links['failed']} failed")
    finally:
        store.close()


if __name__ == "__main__":
    main()

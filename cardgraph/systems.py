"""
Software systems and their links to cards: the only place validity lives.

A link says "system S uses card C from valid_from until valid_to" (valid_to empty = still
in use, until someone sets an end). A link is valid at moment D when valid_from <= D < valid_to.
One system may link the same card several times, but the periods must not overlap.
Every change is recorded in the audit trail (store.audit).

Dates: a day ("2026-03-01") means 00:00 UTC of that day; a full ISO time is used as given.
So a link {valid_from: 2026-02-01, valid_to: 2026-09-01} covers February to August.

System files (corpus/systems/*.json, read by load_corpus.py):
  {"system": "Northwind Forecasting", "organization": "Northwind Retail",
   "links": [{"card": "hf_chronos_2", "valid_from": "2026-01-01", "valid_to": null}, ...]}
A file only adds links and updates a changed end date; it never removes a link
(removal is done in the interface). A file link is the same as a stored one when card and start are equal.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Optional

from .graph.store import GraphStore, StoreError, slug
from .times import now_iso, parse_dt

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class LinkError(ValueError):
    """A system or link request that cannot be carried out; the message says why."""


def to_iso(value: Optional[str]) -> Optional[str]:
    """A day or an ISO time -> ISO time in UTC; None stays None."""
    if value is None or str(value).strip() == "":
        return None
    value = str(value).strip()
    try:
        if _DAY.match(value):
            return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc).isoformat()
        return parse_dt(value).isoformat()
    except ValueError as exc:
        raise LinkError(f"{value!r} is not a date (use YYYY-MM-DD)") from exc


def link_status(valid_from: str, valid_to: Optional[str], now: Optional[str] = None) -> str:
    """'in use', 'in use until <time>', 'ended' or 'starts <time>' at `now`."""
    at = parse_dt(now or now_iso())
    if parse_dt(valid_from) > at:
        return f"starts {valid_from}"
    if valid_to is None:
        return "in use"
    return "ended" if parse_dt(valid_to) <= at else f"in use until {valid_to}"


def _check_period(store: GraphStore, system_id: str, card_id: str, start: str, end: Optional[str],
                  skip_link: Optional[str] = None) -> None:
    """Refuse an empty period, or one that overlaps another link of the same card in this system.
    [a, b) and [c, d) overlap when a < d and c < b; an open end is infinitely late."""
    if end is not None and parse_dt(end) <= parse_dt(start):
        raise LinkError(f"the end must be after the start ({start})")
    a, b = parse_dt(start), end and parse_dt(end)
    for l in store.system_links(system_id):
        if l["card_id"] != card_id or l["link_id"] == skip_link:
            continue
        c, d = parse_dt(l["valid_from"]), l["valid_to"] and parse_dt(l["valid_to"])
        if (d is None or a < d) and (b is None or c < b):
            raise LinkError(f"{card_id} is already linked to this system from {l['valid_from']} "
                            f"until {l['valid_to'] or 'still in use'}; periods must not overlap")


def create_system(store: GraphStore, name: str, organization: str) -> str:
    name, organization = name.strip(), organization.strip()
    if not name or not organization:
        raise LinkError("a system needs a name and an owning organisation")
    if any(slug(s["name"]) == slug(name) for s in store.list_systems()):
        raise LinkError(f"a system named {name!r} already exists")
    return store.create_system(name, organization)


def add_link(store: GraphStore, system_id: str, card_id: str, valid_from: str,
             valid_to: Optional[str] = None, now: Optional[str] = None) -> str:
    """Link a card to a system for a period (valid_to None = still in use). Returns the link id."""
    card = store.card_index().get(card_id)
    if card is None:
        raise LinkError(f"no card {card_id!r}")
    start, end = to_iso(valid_from), to_iso(valid_to)
    if start is None:
        raise LinkError("a link needs a start date")
    _check_period(store, system_id, card_id, start, end)
    try:
        return store.add_link(system_id, card["label"], card_id, start, end, now or now_iso())
    except StoreError as exc:
        raise LinkError(str(exc)) from exc


def set_link_end(store: GraphStore, system_id: str, link_id: str, valid_to: Optional[str], now: Optional[str] = None) -> None:
    """Set (a day or time) or clear (None: still in use) the end of a link."""
    link = next((l for l in store.system_links(system_id) if l["link_id"] == link_id), None)
    if link is None:
        raise LinkError("no such link in this system")
    end = to_iso(valid_to)
    _check_period(store, system_id, link["card_id"], link["valid_from"], end, skip_link=link_id)
    store.set_link_end(link_id, end, now or now_iso())


def remove_link(store: GraphStore, system_id: str, link_id: str, now: Optional[str] = None) -> None:
    if not any(l["link_id"] == link_id for l in store.system_links(system_id)):
        raise LinkError("no such link in this system")
    store.remove_link(link_id, now or now_iso())


def load_system_file(store: GraphStore, path: Path, out: Callable[[str], None] = print) -> Dict[str, int]:
    """Create the system if needed, add new links, update a changed end date. Never removes a link."""
    counts = {"added": 0, "updated": 0, "unchanged": 0, "failed": 0}
    spec = json.loads(path.read_text(encoding="utf-8"))
    name, organization = spec.get("system", ""), spec.get("organization", "")
    system = next((s for s in store.list_systems() if slug(s["name"]) == slug(name)), None)
    system_id = system["system_id"] if system else create_system(store, name, organization)
    if not system:
        out(f"{path.name}: created system {name!r} owned by {organization!r}")
    for link in spec.get("links", []):
        what = f"{name}: {link.get('card')} from {link.get('valid_from')}"
        try:
            start, end = to_iso(link.get("valid_from")), to_iso(link.get("valid_to"))
            stored = next((l for l in store.system_links(system_id)
                           if l["card_id"] == link.get("card") and start and parse_dt(l["valid_from"]) == parse_dt(start)), None)
            if stored is None:
                add_link(store, system_id, link.get("card", ""), link.get("valid_from"), link.get("valid_to"))
                counts["added"] += 1
                out(f"{what}: linked" + (f" until {link.get('valid_to')}" if link.get("valid_to") else " (still in use)"))
            elif (stored["valid_to"] and parse_dt(stored["valid_to"])) != (end and parse_dt(end)):
                set_link_end(store, system_id, stored["link_id"], link.get("valid_to"))
                counts["updated"] += 1
                out(f"{what}: end changed to {link.get('valid_to') or 'still in use'}")
            else:
                counts["unchanged"] += 1
        except LinkError as exc:
            counts["failed"] += 1
            out(f"{what}: FAILED {exc}")
    return counts


def load_system_files(store: GraphStore, systems_dir: Path, out: Callable[[str], None] = print) -> Dict[str, int]:
    total = {"added": 0, "updated": 0, "unchanged": 0, "failed": 0}
    for path in sorted(systems_dir.glob("*.json")) if systems_dir.is_dir() else []:
        try:
            counts = load_system_file(store, path, out)
        except (json.JSONDecodeError, LinkError) as exc:
            out(f"{path.name}: FAILED {exc}")
            total["failed"] += 1
            continue
        for k, v in counts.items():
            total[k] += v
    return total

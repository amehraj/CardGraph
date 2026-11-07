"""Timestamps: ISO strings in UTC, parsed the way Neo4j returns them."""
import re
from datetime import date, datetime, timezone

_FRACTION = re.compile(r"\.(\d+)")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_dt(value: str) -> datetime:
    """Neo4j drops trailing zeros of a fraction (".55125") and writes "Z"; Python 3.9's
    fromisoformat accepts neither, so normalise first. A value without a zone is UTC."""
    text = _FRACTION.sub(lambda m: "." + (m.group(1) + "000000")[:6], value.strip().replace("Z", "+00:00"), count=1)
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def end_of_day(day: date) -> str:
    """A picked day means its last second (UTC): things valid during that day count."""
    return datetime(day.year, day.month, day.day, 23, 59, 59, tzinfo=timezone.utc).isoformat()

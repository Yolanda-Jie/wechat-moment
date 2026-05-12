"""Small datetime parser for CLI ranges."""

from __future__ import annotations

from datetime import datetime, timedelta


FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%Y/%m/%d %H:%M:%S",
    "%Y/%m/%d %H:%M",
    "%Y/%m/%d",
)


def parse_time(value: str | None, *, default: datetime | None = None, end_of_day: bool = False) -> datetime:
    if not value:
        if default is None:
            raise ValueError("time value is required")
        return default
    for fmt in FORMATS:
        try:
            parsed = datetime.strptime(value, fmt)
            if end_of_day and fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                return parsed.replace(hour=23, minute=59, second=59)
            return parsed
        except ValueError:
            continue
    raise ValueError(f"Unsupported time format: {value}")


def default_range(now: datetime | None = None) -> tuple[datetime, datetime]:
    current = now or datetime.now()
    return current - timedelta(days=7), current

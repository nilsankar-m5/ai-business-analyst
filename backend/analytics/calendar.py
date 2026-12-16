"""UTC calendar boundaries shared by filters and time-based analyses."""

import re
from datetime import date, datetime

import numpy as np
import pandas as pd

from services.import_validation import ImportValidationError


FREQUENCIES = {"day": "D", "week": "W-SUN", "month": "M", "quarter": "Q-DEC", "year": "Y-DEC"}
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,9})?)?(?:Z|[+-][0-9]{2}:[0-9]{2})?)?\Z")
MIN_DAY = pd.Timestamp("1678-01-01", tz="UTC")
MAX_DAY = pd.Timestamp("2261-01-01", tz="UTC")


def dates_utc(series):
    def accepted(value):
        if isinstance(value, str):
            return value if ISO.fullmatch(value) else None
        return value if isinstance(value, (date, datetime, np.datetime64)) else None

    dates = pd.to_datetime(series.map(accepted), format="ISO8601", errors="coerce", utc=True)
    return dates.where(dates.ge(MIN_DAY) & dates.lt(MAX_DAY))


def period_bounds(start, end):
    if not all(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) for value in (start, end)):
        raise ImportValidationError("INVALID_ANALYTICAL_PERIOD", "Use YYYY-MM-DD calendar boundaries.")
    try:
        left, right = (pd.Timestamp(date.fromisoformat(value), tz="UTC") for value in (start, end))
    except ValueError:
        raise ImportValidationError("INVALID_ANALYTICAL_PERIOD", "Use valid ISO calendar dates.") from None
    if not MIN_DAY <= left < right <= MAX_DAY:
        raise ImportValidationError("INVALID_ANALYTICAL_PERIOD", "Use increasing dates within 1678–2260.")
    return left, right


def bucket_dates(dates, grain):
    return dates.dt.tz_localize(None).dt.to_period(FREQUENCIES[grain])


def bucket(timestamp, grain):
    return timestamp.tz_localize(None).to_period(FREQUENCIES[grain])


def bucket_bounds(period):
    return period.start_time.tz_localize("UTC"), (period + 1).start_time.tz_localize("UTC")


def in_period(dates, bounds):
    start, end = bounds
    return dates.ge(start) & dates.lt(end)


def boundary_record(bounds):
    return dict(zip(("start", "end"), (value.date().isoformat() for value in bounds), strict=True))

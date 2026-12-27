from datetime import datetime, timezone
from typing import Annotated

from pydantic import AfterValidator


def as_utc(value: datetime) -> datetime:
    """The database stores naive UTC times (datetime.utcnow). Mark them as UTC
    so the JSON carries "+00:00" and browsers convert them to local time,
    instead of reading them as local time and showing them hours off."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


UTCDateTime = Annotated[datetime, AfterValidator(as_utc)]

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable, List


DEFAULT_RECALL_DAYS = (1, 3, 10)


@dataclass(frozen=True)
class RecallEvent:
    stage: int
    due_at: datetime


def spaced_repetition_schedule(
    learned_at: datetime,
    accuracy: float,
    base_days: Iterable[int] = DEFAULT_RECALL_DAYS,
) -> List[RecallEvent]:
    """
    Adjust recall windows based on performance:
    - weak retention (< 70%): pull reminders earlier
    - strong retention (>= 90%): push reminders slightly later
    """
    if learned_at.tzinfo is None:
        learned_at = learned_at.replace(tzinfo=timezone.utc)

    if accuracy < 0.70:
        multiplier = 0.75
    elif accuracy >= 0.90:
        multiplier = 1.20
    else:
        multiplier = 1.00

    events: List[RecallEvent] = []
    for idx, day in enumerate(base_days, start=1):
        adjusted_days = max(1, round(day * multiplier))
        events.append(RecallEvent(stage=idx, due_at=learned_at + timedelta(days=adjusted_days)))
    return events


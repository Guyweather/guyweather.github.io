"""Offline single-host research guard. Use one durable SQLite file across wakes."""
from datetime import UTC, timedelta

SIX = timedelta(hours=6)


def utc(t):
    if t.utcoffset() != timedelta(0):
        raise ValueError("UTC timestamp required")
    return t.astimezone(UTC)


def wake(db, slot, now, issue, received, last_completed):
    """Preflight before running a cycle. Never substitute a replay for a missed slot."""
    slot, now, last = map(utc, (slot, now, last_completed))
    if slot.timestamp() % 21600 or last > now:
        raise ValueError("bad boundary or clock")
    deadline = last + SIX
    result = dict(deadline=deadline.isoformat(), overdue=now > deadline,
                  publication_allowed=False)
    if now < slot:
        return dict(result, state="wait_for_slot")
    if now >= slot + SIX:
        return dict(result, state="missed")
    if issue is None or received is None:
        return dict(result, state="wait_for_data")
    if utc(issue) != slot - SIX or not slot <= utc(received) <= now:
        return dict(result, state="reject_source")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS claims(slot TEXT PRIMARY KEY, started TEXT NOT NULL)")
        inserted = db.execute("INSERT OR IGNORE INTO claims VALUES (?,?)",
                              (slot.isoformat(), now.isoformat())).rowcount
    return dict(result, state="claimed" if inserted else "duplicate")


def completion(slot, start, end, last):
    slot, start, end, last = map(utc, (slot, start, end, last))
    if slot.timestamp() % 21600 or not last <= start <= end or not slot <= start < slot + SIX:
        raise ValueError("invalid clock sequence")
    return dict(overrun_seconds=max(0., (end-last-SIX).total_seconds()),
                crossed_slot=end >= slot+SIX, publication_allowed=False)


def next_wake(slot, now, last_completed, preparation, retry=timedelta(minutes=2)):
    """Plan wake on a persistent host. Preparing early does not advance the issue."""
    slot, now, last = map(utc, (slot, now, last_completed))
    if (slot.timestamp() % 21600 or last > now or not timedelta(0) <= preparation < SIX
            or not timedelta(0) < retry < SIX):
        raise ValueError("invalid wake parameters")
    if now >= slot+SIX:
        raise ValueError("expired slot")
    deadline = last+SIX
    if now < slot:
        wake_at = slot-preparation if now < slot-preparation else slot
    else:
        wake_at = min(now+retry, slot+SIX)
    if now < deadline:
        wake_at = min(wake_at, deadline)
    return wake_at

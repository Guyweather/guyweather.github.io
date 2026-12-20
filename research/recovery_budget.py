"""Read-only diagnostic. A recovered attempt never earns a clean interval."""
from datetime import timedelta
from shared_refresh import TTL, SIX, require, time_of, key

TICK = timedelta(microseconds=1)


def budget(first, previous, ready=None):
    """Bound crash-to-ready time from the original claim, never restart on takeover.

    Use last ready + six hours (inclusive), or end of slot (exclusive),
    whichever comes first. Start and completion gaps remain separate tests.
    """
    slot = time_of(first['slot'])
    key(slot)
    start = time_of(first['start'])
    prior = time_of(previous['ready'])
    require(first['generation'] == 1 and first['state'] == 'leased'
            and first['publication_allowed'] is False and slot <= start < slot+SIX)
    expire = time_of(first['until'])
    require(expire == min(start+TTL,slot+SIX))
    require(slot-SIX <= time_of(previous['start']) <= time_of(previous['completed']) <= prior < slot)
    deadline = min(prior+SIX,slot+SIX-TICK)
    require(ready is None or expire <= time_of(ready))
    return dict(deadline=deadline.isoformat(),
                maximum_elapsed_s=max(0.,(deadline-start).total_seconds()),
                after_expiry_s=(deadline-expire).total_seconds(),
                within_ready_bound=None if ready is None else time_of(ready)<=deadline,
                clean_interval=False,publication_allowed=False)

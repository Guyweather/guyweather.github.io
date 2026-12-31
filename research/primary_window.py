"""Read-only diagnostic. Run python primary_window.py 20261229T12Z with gh access.

The argument is the last expected primary slot, never the last successful one.
Missing evidence aborts the review. No dispatch, fallback credit or approval.
"""
import base64
import json
import sys
from datetime import datetime, UTC, timedelta

from clock_history import extract
from operational_policy import classify, screen
from delivery_comparison import read as decode_source
from provider_evidence import delivery
from receipt_policy import monthly
from shared_refresh import BRANCH, key
from timed_audit import SIX, api, ensure, utc, REPO


# First eligible ENDING slot. Prior completion is a baseline only.
EFFECTIVE = datetime(2026, 12, 31, 18, tzinfo=UTC)
LIMIT = SIX + timedelta(minutes=15)


def load(slot):
    obj = api('contents/' + key(slot) + '?ref=' + BRANCH)
    state = json.loads(base64.b64decode(obj['content']))
    run, job = state['source_run'], state['source_job']
    ensure(type(run) is int and type(job) is int)
    meta = api(f'actions/runs/{run}')
    ensure(meta['id'] == run and meta['workflow_id'] == 458794591
           and meta['head_repository']['full_name'] == REPO
           and meta['head_branch'] == 'main' and meta['event'] == 'schedule'
           and meta['run_attempt'] == 1 and meta['conclusion'] == 'success'
           and meta['head_sha'] == state['source_sha'])
    entry = api(f'actions/jobs/{job}')
    ensure(entry['id'] == job and entry['run_id'] == run
           and entry['name'] == 'audit' and entry['conclusion'] == 'success'
           and utc(entry['started_at']) <= utc(state['start']))
    return state, api(f'actions/jobs/{job}/logs', True)


def checked_source(log, slot, job):
    cycle, source = decode_source(log, slot-SIX)
    delivery(source, slot-SIX, dict(slot=slot.isoformat(), start=cycle['triggered_utc'],
             completed=cycle['completed_utc'], ready=cycle['completed_utc'], job=job,
             replay=dict(issue=cycle['issue'])))
    return source


def review(last, read=load, replay=monthly, as_of=None):
    key(last)
    rows, runs = [], set()
    streak = 0
    timing_streak = 0
    prior = None
    for i in range(4, -1, -1):
        slot = last - i*SIX
        state, log = read(slot)
        run = state['source_run']
        ensure(run not in runs and state['state'] == 'done'
               and state['origin'] == 'scheduled_log_import'
               and state['publication_allowed'] is False)
        runs.add(run)
        cycle, pin, ridge = extract(log, run)
        start, end = utc(state['start']), utc(state['completed'])
        ensure(state['slot'] == cycle['scheduled_utc'] == slot.isoformat()
               and slot <= start <= end < slot + SIX
               and utc(cycle['issue']) == slot - SIX
               and start == utc(cycle['triggered_utc']) and end == utc(cycle['completed_utc'])
               and cycle['status'] == 'withheld' and cycle['site_days'] == 36
               and cycle['publication_allowed'] is False
               and state['cycle_sha256'] == pin and state['ridge_sha256'] == ridge
               and all(state[k] == cycle[k] for k in ('wind_sha256', 'response_sha256')))
        model = replay(log, slot - SIX)
        ensure(model['replayed'] == 882 and not model['rejected'])
        row = dict(slot=state['slot'], run=run, job=state['source_job'],
                   start=state['start'], completed=state['completed'], monthly=model)
        source = checked_source(log, slot, state['source_job'])
        row['weather_at_completion'] = screen(slot-SIX, source, end, prior)
        if rows:
            previous = rows[-1]
            ensure(utc(state['last_completed']) == utc(previous['completed']))
            gaps = [utc(row[k])-utc(previous[k]) for k in ('start','completed')]
            row['start_gap_s'], row['completion_gap_s'] = [g.total_seconds() for g in gaps]
            row['proposed_band'] = classify(*gaps)
            row['within_bound'] = max(gaps) <= SIX
            streak = streak + 1 if row['within_bound'] else 0
            row['timing_pass'] = max(gaps) <= LIMIT if slot >= EFFECTIVE else None
            timing_streak = timing_streak + 1 if row['timing_pass'] else 0
        rows.append(row)
        if i:
            prior = source
    checked_at = as_of or datetime.now(UTC)
    ensure(checked_at >= end)
    current = screen(last-SIX, source, checked_at, prior)
    if rows[-1]['proposed_band'] != 'normal':
        current['reasons'].append('timing_' + rows[-1]['proposed_band'])
        current['review_required'] = True
    current['status'] = ('expired' if 'expired_cycle' in current['reasons'] else
                         'review' if current['review_required'] else 'withheld')
    return dict(primary_only=True, current_screen=current, rows=rows, consecutive_intervals=streak,
                policy_status='timing_only_director_authorized', effective_utc=EFFECTIVE.isoformat(),
                timing_streak_last_four=timing_streak, timing_requirement_met=timing_streak == 4,
                next_timing_start_by=(start+LIMIT).isoformat() if last+SIX >= EFFECTIVE else None,
                next_timing_completion_by=(end+LIMIT).isoformat() if last+SIX >= EFFECTIVE else None,
                next_start_by=(start+SIX).isoformat(), next_completion_by=(end+SIX).isoformat(),
                provider_availability_verified=False, automatic_approval=False,
                publication_allowed=False)


if __name__ == '__main__':
    boundary = datetime.strptime(sys.argv[1], '%Y%m%dT%HZ').replace(tzinfo=UTC)
    print(json.dumps(review(boundary), indent=2))

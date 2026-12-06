"""Strict hourly window continuity for same-location, same-lead sequences."""
import numpy as np


def contiguous_windows(times, length=24):
    """Return a mask for windows with every adjacent timestamp one hour apart."""
    if type(length) is not int or length < 2:
        raise ValueError('length must be an integer >= 2')
    times = np.asarray(times, dtype='datetime64[ns]')
    if times.ndim != 1:
        raise ValueError('timestamps must be one-dimensional')
    if len(times) < length:
        return np.zeros(0, dtype=bool)
    steps = np.diff(times) == np.timedelta64(1, 'h')
    return np.lib.stride_tricks.sliding_window_view(steps, length-1).all(axis=1)


if __name__ == '__main__':
    t = np.datetime64('2026-01-01T00') + np.arange(25)*np.timedelta64(1,'h')
    assert contiguous_windows(t).tolist() == [True, True]
    bad = t.copy(); bad[1] = bad[0]
    assert contiguous_windows(bad).tolist() == [False, False]
    assert contiguous_windows(t[:23]).size == 0
    assert not contiguous_windows(t[::-1]).any()
    bad = t.copy(); bad[12] = np.datetime64('NaT')
    assert not contiguous_windows(bad).any()
    assert contiguous_windows(t, 2).sum() == 24
    print('6 strict sequence checks passed')

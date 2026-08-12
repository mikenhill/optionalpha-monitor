INTRADAY_TIMES = [935, 1000, 1030, 1100, 1130, 1200, 1230,
                  1300, 1330, 1400, 1430, 1500, 1530, 1555]

def _is_early_close_tail(ntime, missing):
    if ntime < 1300:
        return False
    idx = INTRADAY_TIMES.index(ntime)
    return all(t in missing for t in INTRADAY_TIMES[idx:])

assert _is_early_close_tail(1300, [1300, 1330, 1400, 1430, 1500, 1530, 1555]) is True
assert _is_early_close_tail(1330, [1330, 1400, 1430, 1500, 1530, 1555]) is True
assert _is_early_close_tail(1300, [1300, 1330]) is False
assert _is_early_close_tail(1230, [1230, 1300, 1330, 1400, 1430, 1500, 1530, 1555]) is False
assert _is_early_close_tail(1300, [935, 1300, 1330, 1400, 1430, 1500, 1530, 1555]) is True
print("early-close tail detection tests passed")

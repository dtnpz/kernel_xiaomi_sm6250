"""PF11 and PF13. Offline, aggregated lab records only."""
from collections import Counter
import json
from math import isfinite
from statistics import median
import sys

CAUSES = {"lmkd", "smartpower", "crash", "explicit_stop"}
ROLES = ("app", "foreground_service", "play_services")
METRICS = ("direct_reclaim_us", "refault_pages", "compaction_us",
           "swap_in_pages", "swap_out_pages", "psi_memory_some_us",
           "psi_memory_full_us")


def require(test, message):
    if not test:
        raise ValueError(message)


def exits(rows):
    counts = {role: Counter() for role in ROLES}
    for row in rows:
        require(set(row) == {"role", "evidence"}, "exit fields")
        role, evidence = row["role"], row["evidence"]
        require(role in ROLES and isinstance(evidence, list), "exit record")
        reasons = set(evidence)
        require(reasons <= CAUSES, "unrecognized exit source")
        cause = ("unknown" if not reasons else
                 next(iter(reasons)) if len(reasons) == 1 else "conflicting")
        counts[role][cause] += 1
    return {role: {"observed_exits": sum(c.values()), "counts": dict(c)}
            for role, c in counts.items()}


def sample(row):
    require(set(row) == {"elapsed_us", "before", "after"}, "launch fields")
    duration = row["elapsed_us"]
    require(type(duration) is int and duration > 0, "duration")
    before, after = row["before"], row["after"]
    require(set(before) == set(after) == set(METRICS), "missing counters")
    delta = {}
    for key in METRICS:
        low, high = before[key], after[key]
        require(type(low) is int and type(high) is int and 0 <= low <= high,
                "invalid or reset counter")
        delta[key] = high - low
    require(delta["psi_memory_full_us"] <= delta["psi_memory_some_us"] <= duration,
            "invalid memory stall interval")
    return duration, delta


def pressure(rows, threshold_ms):
    require(type(threshold_ms) in (float, int) and isfinite(threshold_ms)
            and threshold_ms > 0, "invalid predeclared threshold")
    require(len(rows) >= 30, "need 30 launches per matched cohort")
    groups = {"typical": [], "slow": []}
    for row in rows:
        duration, delta = sample(row)
        groups["slow" if duration > threshold_ms * 1000 else "typical"].append(
            (duration, delta))
    result = {}
    for name, items in groups.items():
        result[name] = {"n": len(items)}
        if len(items) < 5:
            result[name]["insufficient"] = True
            continue
        result[name]["median_elapsed_us"] = median(t for t, _ in items)
        result[name]["median_delta"] = {
            k: median(d[k] for _, d in items) for k in METRICS}
        result[name]["median_units_per_second"] = {
            k: median(d[k] * 1000000 / t for t, d in items) for k in METRICS}
    return result


if __name__ == "__main__":
    data = json.load(sys.stdin)
    require(set(data) == {"exits", "launches", "threshold_ms"}, "input fields")
    print(json.dumps({"exit_summary": exits(data["exits"]),
                      "pressure": pressure(data["launches"], data["threshold_ms"])},
                     indent=2, allow_nan=False))

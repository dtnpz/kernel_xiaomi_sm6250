"""PF04 / PF07. Analyze sanitized measurements. No device or network access."""
import json
import math
import sys


def number(value, minimum=0):
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum:
        raise ValueError("invalid duration or timestamp")
    return value


def stats(seq):
    values = sorted(seq)
    return {key: values[math.ceil(len(values) * pct / 100) - 1]
            for key, pct in (("p50", 50), ("p95", 95), ("p99", 99), ("max", 100))}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def launches(mode, rows):
    # Timestamps relative to launch request. Absent stages are never filled with zero.
    stages = {"cold": ["fork", "bind", "activity", "frame", "usable"],
              "warm": ["activity", "frame", "usable"],
              "hot": ["resume", "frame", "usable"]}[mode]
    require(isinstance(rows, list) and len(rows) >= 30, "need 30 launches per mode")
    counters = ["main_blocked", "remote_wait", "late_init"]
    result = {key: [] for key in stages + counters + ["ttid", "ttusable"]}
    for row in rows:
        require(isinstance(row, dict) and set(row) == set(stages + counters), "launch fields")
        last = 0
        for stage in stages:
            now = number(row[stage], last)
            result[stage].append(now - last)
            last = now
        require(row["frame"] > 0, "missing first frame")
        result["ttid"].append(row["frame"])
        result["ttusable"].append(last)
        for key in counters:
            require(number(row[key]) <= last, "counter exceeds launch window")
            result[key].append(row[key])
    return {key: stats(values) for key, values in result.items()}


def frames(rows):
    require(isinstance(rows, list) and len(rows) >= 1001, "need 1000 frame intervals")
    intervals, lateness = [], []
    previous = previous_deadline = None
    for row in rows:
        require(isinstance(row, list) and len(row) == 2, "deadline and presentation required")
        deadline, present = map(number, row)
        if previous is not None:
            require(present > previous and deadline > previous_deadline, "frame ordering")
            intervals.append(present - previous)
        previous, previous_deadline = present, deadline
        lateness.append(max(0, present - deadline))
    missed = sum(delay > 0 for delay in lateness)
    return dict(presentations=len(rows), missed=missed, missed_fraction=missed / len(rows),
                interval_ms=stats(intervals), late_ms=stats(lateness))


def compare(a, b):
    fields = {"refresh_hz", "launch", "frames"}
    require(set(a) == set(b) == fields, "workload fields")
    require(number(a["refresh_hz"]) == number(b["refresh_hz"]) > 0, "refresh mismatch")
    modes = {"cold", "warm", "hot"}
    scenes = {"home", "recents", "settings", "shade", "scroll"}
    result = {}
    for tag, data in (("baseline", a), ("candidate", b)):
        require(set(data["launch"]) == modes and set(data["frames"]) == scenes, "incomplete workload")
        result[tag] = dict(launch={k: launches(k, data["launch"][k]) for k in sorted(modes)},
                           frames={k: frames(data["frames"][k]) for k in sorted(scenes)})
    return result


if __name__ == "__main__":
    sample = json.load(sys.stdin)
    print(json.dumps(compare(sample["baseline"], sample["candidate"]), indent=2, allow_nan=False))

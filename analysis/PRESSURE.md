# PF11 and PF13 • Interpreting stalls and app exits

Use one independent sanitized lab cohort per input. Match app version, start mode, workload, thermal state, storage, build and boot phase within the cohort. Predeclare threshold_ms using the same baseline for both builds. The standard input JSON fields are threshold_ms, launches and exits. See [synthetic examples](test_pressure.py). No identifiers or raw system logs.

For exits, match evidence to a single process lifetime and exit event before aggregation. Deduplicate events upstream. Choose one role per record, giving Play Services precedence if it also runs a foreground service. Supply only explicit lmkd, smartpower, crash or explicit_stop evidence. Use an empty list when uncertain. Conflicting causes stay separate. Zero observed records does not establish coverage. Do not use free RAM, low-memory warnings or process disappearance to assign blame.

For launches, take before and after snapshots on a consistent clock and counter scope around the same launch-to-usable window. Direct reclaim and compaction are accumulated trace durations in microseconds. Refault and swap counts are pages. PSI some and full are cumulative memory stall microseconds. Keep system-wide counters distinct from per-process attribution. Discard incomplete samples rather than inserting zeros. Use the same page size and counter definitions for comparisons.

Inspect both the raw deltas and time-normalized rates. A longer launch can accumulate more refaults at an unchanged rate. Groups under five samples are flagged as insufficient. These descriptive comparisons cannot establish cause or justify LMKD, SmartPower, swap or VM changes. Runtime evidence is pending.

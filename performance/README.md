# PF03 • Joyeuse responsiveness on 6 GB

## Baseline and scope

Android 15 has reported slow launches and intermittent stalls. Treat these as symptoms. A [hosted comparison](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49189491914) verified the Gxter run 20 and generic 6.12.97 artifacts. Both configs enable PSI, memory cgroups, swap and multi-generation LRU. Gxter uses built-in zram and zsmalloc. Both are modules on 6.12. Package and validate their dependencies before tuning swap. The presence of writeback support does not mean writeback is active. The historical kernel config does not establish the installed ROM policy.

## Matched workload

Use independent lab reports only. No owner device actions. Compare matched hardware, panel refresh, brightness, thermal starting range, free storage, battery state, workload, app versions, network and content. Keep first boot and post-update dex compilation separate from settled runs. Separate clean and optional module builds. Never collect identifiers, credentials or raw user traces.

1. For each app, compare at least 30 cold (no process), warm (process resident, activity recreated) and hot (existing activity resumes) starts per build. Alternate builds across repeated sessions. Measure launch to first frame and launch to usable content as separate datasets. Keep network-dependent content distinct. Include Settings, Camera, Gallery, keyboard, browser and a heavy feed.
2. Record at least 1000 presented frame intervals per scenario during Home and Recents navigation, notification shade expansion, feed scrolling and typing. Keep each refresh mode separate. Check actual FrameTimeline deadline misses, input latency and longest freezes alongside frame percentiles. Correlate spikes with CPU scheduling, Binder, GPU, I/O, PSI and direct reclaim.
3. Cycle between six apps for at least 30 switches. Count state-losing reloads and record cause where known. Track LMKD and SmartPower separately. Record swap use, compression cost, major faults, Google services, notification delivery and foreground exits. Repeat under sustained load for 30 minutes. Include call and cellular data continuity.
4. Tune one reversible parameter per comparison. Record rollback values and reject changes that trade short-term speed for heat, battery drain or missed calls. Avoid indiscriminate process killing, forced app retention or disabling thermal protection.

## Offline check

Supply anonymized scenario summaries to check.py on a GitHub runner. Each top-level scenario contains a15 and a17 objects. Each object includes cold, warm, hot and frame arrays of positive milliseconds plus integer switches, reloads, anrs and foreground_kills. No individual activity data should be committed. Synthetic tests validate the checker only.

Provisional review flags include p50 or p95 launch time and p99 or worst frame time more than 5% slower, any higher reload or over-100-ms frame rate, any foreground kill, ANR or frame of 700 ms or longer. Review distributions across sessions. Equal performance to a laggy baseline is insufficient. Require repeatable improvement for affected launches and stalls plus an independent thermal, memory and radio review. Missing scenarios or unresolved regressions block PF20 and day-one approval.

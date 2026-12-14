# PF04 and PF07 • Launch and frame measurements

Use the [matched comparison protocol](../performance/README.md) first. Supply a separate JSON pair to latency.py on standard input for each app, boot state, network condition and module variant. Use synthetic or sanitized independent lab data only. Keep raw traces, package identifiers and user content out of the repository.

The two top-level keys are baseline and candidate. Each holds the structure returned by fixture() in [test_latency.py](test_latency.py). Use the actual refresh_hz. Frame rows contain a FrameTimeline deadline and its matched presentation timestamp in milliseconds on one clock. Only use consecutive presented frames in each active interaction. Missing presentations require separate dropped-frame accounting. A gap alone cannot identify the subsystem responsible.

Launch timestamps in milliseconds start at the request. Mark completion of process fork and app binding, the first activity start or hot resume, the first displayed frame and first usable content. Output for each stage measures time since the prior marker. ttid and ttusable measure from the request. A stage interval includes any intervening delay. main_blocked, remote_wait and late_init are observed cumulative milliseconds within the window. They can overlap, so do not add them. Missing attribution is unknown and must not be encoded as zero.

The report gives side-by-side percentiles, longest interval, missed count, fraction and lateness. It cannot verify workload matching or diagnose a cause by itself. No policy change follows automatically. The included example is synthetic and supplies no phone performance evidence.

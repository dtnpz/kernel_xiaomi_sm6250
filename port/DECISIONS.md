# Driver and HAL decisions

Use one record per service and hardware variant. Record consumer, current version, required interface, exact target input hashes, expected device nodes and permissions, firmware identity, candidate license, failing fixture, dependency owner and a rollback boundary.

1. **Unresolved** when hardware identity, original firmware or the contract is missing. Choose no driver by similarity alone. Do not turn an upstream DT compatible string into a claim that probing worked.
2. **Reuse** when board wiring, ioctl semantics, memory ownership, service versions and dependencies match. Require a matching build, successful ABI checks and eventually independent probe evidence.
3. **Adapt** when a small, documented translation is sufficient. Identify each converted method or event and cover errors, lifecycle, timing, cancellation and concurrency. Keep the change in the layer that owns the mismatch.
4. **Port** when a known compatible, appropriately licensed driver or HAL needs new kernel or platform APIs. Keep generic changes separate from board-specific bindings. Test missing providers, suspend, resume and unload behavior.
5. **Rewrite** only when a reproducible mismatch remains, source reuse is inadequate, the hardware contract is sufficiently documented and validation is possible. Require tests for negative cases and failures, a maintenance owner, and a narrow reviewable change. Leave undocumented firmware and secure state untouched.

## Initial decisions

- Keep the generic EROFS driver for the sampled LZ4 superblocks. Require image mount and label checks before declaring the stack usable.
- Start with the upstream SC7180-derived UFS drivers for SM7125. Missing SMMU configuration was a provider gap, not a justification for replacing the controller driver.
- Defer radio adaptation until the actual target HAL versions and framework matrices are paired. A new modem implementation is not justified by a missing manifest.
- Isolate aftermarket panel changes in their own profile. Unknown panel, touch IC or electrical constraints block profile selection.
- Keep encryption unresolved until the precise wrapped-key contract is proven. Never treat a new filesystem as a migration fix.

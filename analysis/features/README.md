# Joyeuse feature checks

These offline Python models use synthetic records. They are separate from Android services and perform no installation, device operations or policy changes.

## A04 • SBC-XQ

Keep the per-device saved choice separate from the currently negotiated stream. Refresh on Settings resume, A2DP service connection, active device change and codec update. Discard stale sessions after disconnect, codec restart or a switch to another device. A changed preference can precede renegotiation, so a checked box alone cannot confirm playback.

[sbc_display.py](sbc_display.py) recognizes only the historical offload profile. The ordinary stereo flag alone cannot distinguish dual channel. Require explicit encoder evidence, 44.1 kHz, bitpool 38 and the 453000 bps target. This target differs from the estimated 452025 bps stream rate. A missing badge leaves other codecs to their native UI. Do not equate a general optional-codec preference with confirmed SBC-XQ support.

Before integration identify the actual donor Settings package, privilege and signing requirements, resource IDs, A2DP callback contract, and selected offload implementation. Keep the original donor fallback path. Test both ABI families. No Android 15 binary replacement is authorized by this check.

## N04 • PN553

[pn553.py](pn553.py) compares sanitized configuration, init text, service contexts, resolved HIDL manifest, executable type, chip ID and native ABI metadata to the historical profile. Supply a merged manifest with explicit versions. Differences require manual review. A new AIDL implementation needs a separate compatibility assessment. The checker does not parse init imports, evaluate policy, prove service startup or exercise the transport.

Default host routing and explicit secure-element routing are separate. Do not change payment, SIM or secure-element settings based on a file comparison. An empty findings list only means the selected source fields match.

The two test files describe synthetic acceptance and rejection cases. No hardware result or build is implied.

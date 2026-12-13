# HyperOS 4 donor results for Joyeuse

The [pinned Xiaomi Firmware Updater snapshot](https://github.com/XiaomiFirmwareUpdater/miui-updates-tracker/blob/f2d9677302aff760e4bba93dbf7d9d19e98edbf8/data/latest.yml) supplied the package names and MD5 values. The hosted [range check](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49173288096) read Xiaomi OTAs, verified each sampled payload operation against its embedded SHA-256 and checked filesystem magic. Both builds report SDK 37. The incremental identifiers in OTA metadata differ from the marketing names.

| Bytes from payload manifest | Redmi Note 17 Pro Global (iolite) | Redmi Note 15 Pro+ EEA (flourite) |
|---|---:|---:|
| Release | OS4.0.7.0.XDQMIXM | OS4.0.9.0.XPREUXM |
| system | 751759360 | 751759360 |
| system_ext | 732712960 | 732700672 |
| product | 3993501696 | 4131504128 |
| mi_ext | 1218416640 | 1072066560 |
| Total before repacking | 6696390656 | 6688030720 |

All four images use EROFS on both candidates. Include mi_ext in the budget until its resources and mount dependencies have been resolved. Exclude donor vendor, ODM, boot chain and firmware from any Joyeuse package. No installed-device identity, SoC compatibility, signatures or hardware interfaces can be inferred from these payload headers.

The [synthetic round trip](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49172284627) checked file contents, executable mode, a symlink, one user xattr and e2fsck. This does not establish preservation of Android SELinux labels, capabilities, ownership or hard links. Measure actual EXT4 allocations and verify those attributes before any image composition. Keep 4.14 unchanged.

The [Gxter audit](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49171668309) found no EROFS support in the reference config. No donor here is cleared for flashing.

The [full iolite download](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49173367943) matched the tracker MD5. The pinned SHA-256 is 9be803b744214025f34dabff7f80472288e5e72b989b9a9c30d45cf16268d40b. This establishes reproducibility, not OEM signature verification.

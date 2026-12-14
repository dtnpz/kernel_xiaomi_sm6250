# F01 • Joyeuse offline evidence format

This format is only for measuring build inputs. No package type allows **any** write to a device. No installer, commands, target paths, physical devices, partition resizing, slot selection, wipe flag, executable scripts or mappings are accepted. A passing check does not imply installation safety.

Use an uncompressed ZIP with one manifest.json and exactly the named files. Each entry maps to itself as a review identifier, never a device path. Require the following sets.

| kind | Names | Policy |
|---|---|---|
| framework | system.img, product.img, system_ext.img, mi_ext.img | Four raw EROFS images only. Inspect magic, block size, declared length, total bytes and SHA-256. |
| kernel | Image.gz, joyeuse.dtb | Generic ARM64 gzip and reference DTB evidence only. No boot or recovery container. |

The UTF-8 manifest contains exactly device (joyeuse), kind, and files. Each file name maps to an object with exactly bytes (positive integer) and sha256 (64 lowercase hex digits). The inspector requires unique keys and names. It rejects all other fields and package members, including aliases and nested paths. Treat GPT, bootloader, modem, radio, firmware, recovery, metadata, userdata, persist, super, boot, DTBO and vbmeta as forbidden. Reject OTA, recovery ZIP and sparse formats. Do not invoke package code or follow links.

Maximum bytes are coarse screening limits. The framework ceiling is the entire archived 8 GiB super size. It does not reserve vendor or imply a valid LP layout. V10 must compute the real aligned budget. Self-declared hashes can detect corruption only. They cannot establish provenance, AVB compatibility, rollback safety, or decryption. Never promote these ZIPs into installers. Use synthetic fixtures and a separate review for any future format change.

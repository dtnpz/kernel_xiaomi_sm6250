# Joyeuse HyperOS 4 and GKI migration

Extend the useful life of the Redmi Note 9 Pro Global (joyeuse, SM7125) while preserving the current Android 15 installation. Run development only on GitHub-hosted runners in project-local .work directories. Keep private phone data out of GitHub. Do not access or change the phone at all. No ADB, Fastboot, device checks, flashing, installations or reboots. Work only on GitHub-hosted runners.

## Phase 1 — HyperOS 4

Keep system, system_ext, product and mi_ext as compressed EROFS. Preserve Android labels, capabilities, file identities and verified-boot metadata when repacking. Keep existing userdata and metadata filesystems intact. EXT4 conversion is no longer the release path. The reference 4.14 kernel cannot mount these images directly, so kernel work proceeds before ROM assembly. Do not modernize or spoof 4.14.

[Verified Redmi Note 17 Pro image sizes and compatibility findings](../joyeuse/donor/RESULTS.md)

### Establish the baseline

- [ ] Confirm installed build, kernel, DTBO, vendor, partition groups, available space and active modules using sanitized evidence. The archived ALLFIX package uses SuperPotato. A later report identifies Gxter. Neither proves what is installed now.
- [ ] Use [Gxter run 20](https://github.com/dtnpz/kernel_xiaomi_sm6250/releases/tag/gxt-4.14.357-ksun34x-susfs220-ramfix-run-20) as a source reference. Its build script applies the 4.14.357 delta. Leave 4.14 unchanged.
- [ ] Review [existing Android 16 port](https://github.com/dtnpz/joyeuse-hyperos3-a16-port/tree/a44c0ffa78ddf19461d2ab198d43df4bc6f704ab). Its creek HyperOS 3 donor and stock Android 12 target are separate references.
- [ ] Verify Redmi Note 17 Pro or another Snapdragon donor by exact build, SHA-256 and image metadata. Xiaomi 15 is a candidate only. Compare Android version, VINTF framework and kernel requirements, ABI, page sizes, partition budgets, SELinux and package signing lineage.
- [ ] Adapt system, system_ext, mi_ext and product to Joyeuse. Keep Joyeuse vendor, ODM, boot chain, radio, firmware and calibration. Record incompatible interfaces for Phase 2. No 4.14 backport project or version spoofing.

### Preserve modifications

- [ ] Inventory original files, hashes, overlays, dependencies and reproducible patches before migration.
- [ ] Test SBC-XQ 452/453 kbps DSP offload and Settings toggle after reconnect.
- [ ] Identify the actual Gboard APK, signature and changes. The removal overlay alone is insufficient. Test dictionaries, languages and settings.
- [ ] Verify PN553 service labels, HCE, routing and tag reads under enforcing SELinux.
- [ ] Test Tianma NT36675 wake and flicker, FPC1020, flashlight, Hyper Island and device identity.
- [ ] Check Mi Camera HEVC, ultrawide, front light, torch, MediaCodec, WebView and Gallery.
- [ ] Test dual SIM, VoLTE, network, charging, suspend, thermal behavior, memory and app stability.
- [ ] Preserve KernelSU, LSPosed and CorePatch configurations. Check each module separately.

### Dirty-flash acceptance

The archived ZIP maps tomioka.img to boot, images/dtbo.img to dtbo and giyu.img to super. Never infer data safety from the installer alone. Leave userdata, metadata and persist intact. No format fallback.

Require a verified backup and restore rehearsal before personal migration. Test encryption, Keymaster, Gatekeeper, user unlock, shared UIDs, settings databases, FUSE, app data, accounts, media and Island work profiles on a separate test installation. Verify rollback after database changes. Physical testing is outside the current scope.

## Phase 2 — Android 17 with Linux 6.12 GKI and native EROFS

The [6.12 integration branch](https://github.com/dtnpz/kernel_xiaomi_sm6250/tree/joyeuse-gki-6.12-a17/gki612) pins the full source commit. The [first hosted check](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49180273571) compiled the Joyeuse DTB and confirmed both board IDs. This is not physical boot validation.

The single target for this port is HyperOS 4 Android 17 (SDK 37) with Linux 6.12. The Android common kernel baseline uses android16-6.12. Its name identifies the kernel interface generation. Android 17 remains the userspace target. Validate compatibility with the 202504 framework matrix, actual vendor target level and kernel configuration. Keep device modules separate. Validate KMI, early module loading, DTB selection, boot image layout and partition support. Use [SM7125 mainline](https://github.com/sm7125-mainline/linux) as a hardware reference.

Map each Android service to HAL, driver, kernel interface and firmware. Reuse compatible code. Write missing drivers or HALs with documented interfaces, licenses and regression tests. Start with clocks, power, USB, UFS, encryption, display and touch. Then validate KGSL or DRM graphics, camera, ADSP audio, modem, sensors and biometrics. Record remaining proprietary dependencies.

Track Android 11 through 18 separately. Mark each pairing unverified until physically tested. Repeat Phase 1 acceptance checks before replacing the daily kernel.

## GitHub preflight

Changes under joyeuse/ on hos4-port run a read-only audit. After independently verifying donor metadata, set donor in joyeuse/inputs.json to an object containing build, sha256 and filesystems keyed by system, system_ext, product and mi_ext. Use lowercase filesystem names. Leave installed_build null pending verification. Passing this job never authorizes a flash.

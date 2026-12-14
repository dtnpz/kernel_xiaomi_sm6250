# Firmware review

The [reference extraction list](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/proprietary-files.txt) defaults to Curtana Global and lists several additional device sources. The [mount reference](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/rootdir/etc/fstab.qcom) places the existing modem partition at /vendor/firmware_mnt. Neither is proof of installed Joyeuse firmware, interface compatibility or permission to redistribute. This inventory contains no firmware.

| Device function | Candidate dependency | Disposition and offline check |
|---|---|---|
| Radio | Original modem and calibration | Preserve the original partition. Verify path ownership without mounting it. Never import donor radio. |
| Mobile data | ipa_fws ELF, MDT and segments | Keep separate from modem firmware. Require board provenance, matching driver and complete segment inventory. |
| GPU | a615_zap, a618_gmu and a630_sqe | Confirm exact names requested by the selected driver and secure loader before reuse. |
| Camera | CAMERA_ICP.elf | Confirm sensor variant, provider and calibration pairing. Do not bundle calibration data. |
| Touch | FocalTech Huaxing and Novatek Tianma binaries | Check panel and controller independently. Reject unconfirmed firmware. |
| Haptics | aw8624 and drv2624 families | Select only from confirmed actuator identity. |
| Audio, GNSS, sensors, Wi-Fi and Bluetooth | Board-specific DSP and connectivity images | Inventory missing. Require target file hashes and HAL dependencies. |
| Encryption and biometrics | Secure services and original trust firmware | Leave firmware and credentials intact. No replacement or redistribution planned. |

No redistribution grant was established for any row in the reviewed input. Keep binaries out of the repository and build artifacts pending per-file evidence. Record exact source, digest, license scope and permitted output before considering inclusion. Offline checks cannot demonstrate radio registration, signal quality, decryption, thermal safety or functional peripherals.

# B04.1 • Joyeuse hardware interface inventory

This inventory separates target evidence from a **community Android 17 reference**. It does not identify the installed ROM. A reference version in the table is a search target for the matching vendor archive. A question mark means the matching endpoint or version is still unknown.

Sources for the reference column are [manifest](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/manifest.xml), [init](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/rootdir/etc/init.qcom.rc), [fstab](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/rootdir/etc/fstab.qcom) and [proprietary list](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/proprietary-files.txt). The actual 6.12 build is tracked in [storage checks](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49214000567) and [board checks](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49181000017).

| Consumer | Reference contract | Kernel endpoint or resource to confirm | Firmware or next evidence |
|---|---|---|---|
| First-stage init and vold | F2FS, inline crypto | UFS 1d84000, PHY 1d87000, ICE 1d90000, SMMU | Compare exact fstab and wrapped-key policy before S02 |
| Lock settings and keystore | Gatekeeper 1.0, Keymaster 4.1 | Secure monitor and secure services, device nodes ? | Keep original secure firmware. S04 |
| Framework telephony | HIDL IRadio 1.5 slot1 and slot2, IRadioConfig 1.1 default, ISap 1.2 | qcrild and qcrild2, IPC nodes ? | Original modem mounted at /vendor/firmware_mnt in reference. R01 and R04 |
| IMS calls | QTI IImsRadio 1.7 imsradio0 and imsradio1 | Transport and voice route ? | Match original carrier, IMS and ADSP stack. R08 |
| Connectivity and mobile data | QTI IDataConnection 1.1 slot1 and slot2 | IPA, rmnet and QMI endpoints ? | ipa_fws.* listed. R07 |
| AudioFlinger | IDevicesFactory and IEffectsFactory 6.0 | ALSA controls, FastRPC endpoints ? | Verify original ADSP and mixer. A01 |
| Bluetooth | IBluetoothHci 1.0, QTI audio providers 2.1 | Controller transport ? | Verify board pairing and SBC-XQ libraries. N03, A05 |
| SurfaceFlinger and apps | Vendor display color 1.3, postproc 1.0. Composer version ? | Compare KGSL with DRM render nodes, buffer fences and heaps | a615_zap.*, a618_gmu.bin and a630_sqe.fw listed. G01 |
| Display and input | Panel DT and touchscreen controller | DSI, SPI, IRQ and backlight. Replacement ID ? | Reference pairs focaltech_ts_fw_huaxing.bin with Huaxing and novatek_ts_tianma_fw.bin with Tianma. D02–D07 |
| Camera service | ICameraProvider 2.4 legacy/0 | CSI, sensor and ISP endpoints ? | CAMERA_ICP.elf listed. Keep calibration separate. C01 |
| Media codec | QTI C2 service 1.0 | Video encoder and decoder devices ? | Match codec dependencies. G04 |
| Biometrics | Fingerprints extension 1.0, base HAL ? | FPC1020 historical target, IRQ and device node ? | Verify secure pairing. C08 |
| NFC service | PN553 historical target, exact vendor version ? | NCI and transport node ? | Match archived routing and service labels. N04 |
| Wi-Fi and GNSS | Versions ? | WLAN interface, GNSS IPC and calibration ? | Verify board-specific files. N01, N02 |
| Power, thermal and sensors | Versions ? | PMIC, gauge, cooling devices, sensor hub ? | Check vendor service declarations. P01–P05, C06 |
| Haptics | Vibrator version ? | Actuator identity ? | Multiple candidates including aw8624 and drv2624. C07 |

For every unknown, retain the dependent hardware card. Never substitute community service declarations or another device's firmware for a verified target. This is a map of evidence gaps, not a hardware compatibility result.

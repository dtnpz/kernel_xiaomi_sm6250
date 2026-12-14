# Android 17 radio contract inventory

[Hosted extraction](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49213894449) checked both digests of the iolite package, reconstructed its system image and verified the payload hash. The two semicolon-separated reports reproduce the declared version and optional fields. Unspecified means the XML attribute or element is absent. It does not establish runtime optionality.

- Level 7 lists the HIDL radio 1.6 service, SAP 1.2 and config variants. It also names split AIDL services.
- Levels 8, 202404, 202504 and 202604 in this sample use split AIDL radio interfaces. The framework vendor level must be resolved from the real assembly. Picking a matrix solely from the kernel version is invalid.
- Preserve slot1 and slot2 independently and keep IRadioConfig on default. Framework entries for slot3 do not imply a third physical SIM.
- These reports cover system matrices only. Device-specific extensions, VINTF fragments and actual service versions still require a merged check. The reports do not establish successful network attachment.

Radio version strings alone do not prove callback compatibility. Exercise binder deaths, serial matching, subscription changes and call state separately. Keep proprietary IMS services distinct from Android framework IMS interfaces.

# C01 • Joyeuse camera connections

The [legacy camera DTS](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/joyeuse-atoll-camera-sensor-idp.dtsi) describes five physical paths. Its indices are not Android camera IDs. The [machine-readable inventory](camera_slots.json) records supply phandles, actuator references and orientation. Each EEPROM node was checked for matching cell index, CCI device and master. No EEPROM contents are included.

| Slot | Function | CCI device/master | CSI PHY | MCLK | Roll/yaw | EEPROM | Actuator |
|---|---|---|---|---|---|---|---|
| 0 | main | 0/0 | 1 | 1 | 90/180 | eeprom_rear | actuator_rear |
| 1 | depth | 1/0 | 2 | 3 | 90/180 | eeprom_rear_depth | No reference |
| 2 | front | 1/0 | 3 | 0 | 270/0 | eeprom_front | No reference |
| 3 | ultrawide | 0/1 | 0 | 4 | 90/180 | eeprom_rear_ultra | No reference |
| 4 | macro | 0/1 | 2 | 2 | 90/180 | eeprom_rear_macro | actuator_rear_macro |

## Module selection

The [vendor file inventory](https://github.com/verNANDo57/android_vendor_xiaomi_redmi_joyeuse/tree/007acbcdbf286f120bb38f0c6271613e9bb33b58/proprietary/vendor/lib64/camera) and [miatoll extraction list](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/proprietary-files.txt) span multiple devices. Names below identify candidates only. Require a matching sensor, module vendor, lens variant, orientation, calibration schema and tuning package. Never select the first filename in a list.

- Main has separate digital supply paths for 48 and 64 MP designs. The DTS mentions IMX582 and IMX686, while vendor packages include S5KGW1 with mirrored and normal variants. A comment alone cannot select a sensor.
- Ultrawide candidates include GC8034 and OV8856. Confirm EEPROM parser and tuning for the selected module.
- Depth candidates include GC02M1 and OV2180. Macro candidates include HI556 and S5K5E9. Depth and macro share CSI PHY 2 with separate clocks. Do not advertise concurrent operation without evidence.
- Front has dedicated EEPROM 2, no actuator phandle on the sensor and distinct orientation. OV16A1Q and OV32A1Q assets exist in the combined list. The overlay has different digital rail options for 16 MP, 20 MP and OV32 designs. Verify the actual lens, focus behavior and shading calibration independently. Do not infer fixed focus from the missing actuator reference.

## Power and calibration gates

All five sensor nodes reference titan_top_gdsc. Front, ultrawide and macro share ultra_ldo_avdd_regulator. Main and front both list wide_ldo_dvdd2_regulator. Depth I/O uses wide_ldo_avdd2_regulator. These are possible dependencies, not instructions to enable all alternatives. Keep the [PMIC review](POWER.md) linked to the final power sequence and shared consumer counts.

Keep factory calibration on its original device. Do not import donor calibration or expose module serials. Require independent evidence of the selected physical module for each logical camera, correct orientation, focus, lens shading, stable stream restart and clean release of shared resources before closing hardware acceptance.

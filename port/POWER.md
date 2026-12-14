# P01.1 • Joyeuse RPMh rail comparison

All 33 numeric min/max pairs in the [6.12 comparison board](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) match the [legacy regulator definitions](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/atoll-regulator.dtsi) **after** applying the [board override](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/cust-atoll-regulator.dtsi). The mirror is a source comparison. Recheck the locked ACK and final flattened tree before accepting any power configuration.

| Rail | Legacy µV | Mirror µV | Legacy supply names | Mirror supply names |
|---|---|---|---|---|
| S1A | 1128000–1128000 | 1128000–1128000 | — | — |
| S4A | 824000–1120000 | 824000–1120000 | — | — |
| S5A | 1744000–2040000 | 1744000–2040000 | vdd_l5, vin | — |
| L1A | 1178000–1256000 | 1178000–1256000 | — | — |
| L2A | 944000–1056000 | 944000–1056000 | — | — |
| L3A | 968000–1064000 | 968000–1064000 | — | — |
| L4A | 824000–928000 | 824000–928000 | vdda-phy, vdd | vdda-phy, vdd |
| L5A | 2496000–3000000 | 2496000–3000000 | — | — |
| L6A | 568000–648000 | 568000–648000 | — | — |
| L9A | 488000–800000 | 488000–800000 | vdd-cx-mx | — |
| L10A | 1800000–1832000 | 1800000–1832000 | vdd, qca,bt-vdd-io, vcc_spi, vdd_io, vdd_ana | — |
| L11A | 1696000–1904000 | 1696000–1904000 | vdda18 | vdda-pll |
| L12A | 1696000–1952000 | 1696000–1952000 | vccq2, vdd-io | vccq2 |
| L13A | 1696000–1904000 | 1696000–1904000 | vin, cam_vio | — |
| L14A | 1728000–1832000 | 1728000–1832000 | — | — |
| L15A | 1696000–1904000 | 1696000–1904000 | — | — |
| L16A | 2496000–3304000 | 2496000–3304000 | — | — |
| L17A | 2920000–3232000 | 2920000–3232000 | vdda33 | vdda-phy-dpdm |
| L18A | 1696000–1904000 | 1696000–1904000 | touch_vddio, vddio | — |
| L19A | 2696000–3304000 | 2696000–3304000 | vcc, vdd | vcc |
| S8C | 1120000–1408000 | 1120000–1408000 | vdd_l1_l2, vin | — |
| L1C | 1616000–1984000 | 1616000–1984000 | 8-xo, qca,bt-vdd-xtal | — |
| L2C | 1168000–1304000 | 1168000–1304000 | 3-rfa, qca,bt-vdd-core | — |
| L3C | 1144000–1304000 | 1144000–1304000 | vdda-pll, qcom,vddp-ref-clk, core | vdda-pll |
| L4C | 1648000–3304000 | 1648000–3304000 | — | — |
| L5C | 1648000–3304000 | 1648000–3304000 | — | — |
| L6C | 1648000–3304000 | 1648000–3304000 | vdd-io | vqmmc |
| L7C | 3000000–3312000 | 3000000–3312000 | avdd | — |
| L8C | 1800000–1904000 | 1800000–1904000 | — | — |
| L9C | 2952000–3304000 | 2952000–3304000 | vdd | vmmc |
| L10C | 3000000–3400000 | 3000000–3400000 | 3-ch0, qca,bt-vdd-pa | — |
| L11C | 3000000–3400000 | 3000000–3400000 | 3-ch1 | — |
| BOB | 3008000–3960000 | 3008000–3960000 | vdd_l3_l4, vdd_l6, vdd_l7, vin | — |

Supply names omit the -supply suffix. A dash means no direct reference found in the listed inputs. The scan matches the physical label and short alias. It does not resolve indirect regulators, level votes, status, deleted nodes or final overlay selection. Legacy consumer files in the [same directory](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/atoll-idp.dtsi) were atoll-idp.dtsi, cust-atoll-usb.dtsi, atoll.dtsi, cust-atoll-idp.dtsi, touchscreen.dtsi, cust-atoll-sde-display.dtsi, cust-atoll-audio-overlay.dtsi, joyeuse-atoll-camera-sensor-idp.dtsi, atoll-usb.dtsi.

## Gates before integration

- L18A changes from 2496000–3304000 to 1696000–1904000 µV with initial 1696000. The mirror label ending in 3p0 is misleading. Confirm touch and panel requests and shared LAB/IBB sequencing separately.
- L7C has an always-on vote in the legacy overlay and AVDD consumers. The mirror common board has neither this vote nor a direct L7C consumer. Identify active consumers and suspend requirements before changing enable policy.
- UFS host VCC and VCCQ2 map to L19A and L12A. PHY analog and PLL map to L4A and L3C. The legacy L3C reference clock supply has no corresponding named property in the mirror board. Verify provider ownership and clock sequencing with the chosen driver. Confirm 600000 µA host load requests separately from voltage limits.
- SD card L9C and L6C map to vmmc and vqmmc. USB HS shares L4A and uses L11A and L17A. Validate concurrent votes and suspend behavior before use.
- Keep camera, Bluetooth, touch, display and audio consumers absent from the mirror table unresolved. Matching limits do not establish board stability or runtime enable order.

## P01.2 • Staged provider check

The [existing DT trace](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49214329156) confirms the four UFS supply mappings above. The [module build](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49214633686) shows qcom_rpmh imports cmd-db. Neither log enumerates the full PMIC chain with effective config and built-ins.

[check_providers.py](check_providers.py) expects the effective .config and the staged lib/modules/<release> directory from the same build. It reads modules.builtin and modules.dep, checks eight provider outputs and combines symbol dependencies with conservative startup constraints. It rejects missing files, cycles and built-in consumers with modular prerequisites pending deferred-probe review. The GPIO and MPP outputs share a config flag. Building both does not establish that both probe on this board.

The checker is unexecuted. Verify the exact Kbuild names on the locked revision, then evaluate the same staged tree as the KMI check. Probe order, electrical readiness and availability during early boot require separate evidence.

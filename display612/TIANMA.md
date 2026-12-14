# D03.2 • Tianma NT36675 supply review

Keep the host and panel disabled. These are source constraints. No screen has been identified electrically.

The [downstream power table](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/atoll-sde-display.dtsi) and [board changes](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/cust-atoll-sde-display.dtsi) must be read together. The [panel selector](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/cust-atoll-idp.dtsi) routes both candidates through the panel supply table. The [touch consumers](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/touchscreen.dtsi) share the supplies.

| Consumer | Provider | Post-on / pre-off delay properties after board edits |
|---|---|---|
| vddio | L18A | 1 / 15 |
| lab | lcdb_ldo_vreg | 3 / 10 |
| ibb | lcdb_ncp_vreg | inherited 20 deleted / 4 |

The [community board](https://github.com/sm7125-mainline/linux/blob/d7ab6144bdf26837785ee51d6148664471afdf1b/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) connects panel VDDIO to vreg_l18a_3p0. Despite its label, the LDO constraint is 1696000–1904000 µV. The downstream request is 1800000–1904000 µV. The overlap alone does not establish a safe set point. The host analog supply is separate. The [community driver](https://github.com/sm7125-mainline/linux/blob/d7ab6144bdf26837785ee51d6148664471afdf1b/drivers/gpu/drm/panel/panel-tianma-nt36675.c) requests only vddio. Require evidence of LAB and IBB ownership, shared enable counts, sequencing, rollback and touch wake retention before enabling anything.

The downstream reset is PM6150L GPIO 3 with flag 0. The candidate uses active-low descriptors and logical 0, 1, 0 with 10–11 ms intervals. Compare physical levels and boot handoff before choosing polarity. Keep TLMM 10 TE separate from touch IRQ. Check WLED scaling against the old 1–4095 range before testing brightness.

D03.3 must check reciprocal DSI endpoints, four lanes, RGB888 and the disabled state against the pinned ACK. Do not replace the simple framebuffer by default. Require independent evidence of panel, flex, controller and revision. Reject mismatches and unknown replacements. Never infer Huaxing compatibility from timing similarity.

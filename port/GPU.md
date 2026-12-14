# G02.1 • Adreno 618 integration review

Follow [Joyeuse](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sm7125-xiaomi-joyeuse.dts) through [common](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi), [SM7125](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sm7125.dtsi) and [SC7180](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sc7180.dtsi). This mirror is separate from the locked ACK. Keep G02 open until its compiled tree and providers are checked.

| Component | Expected source connection |
|---|---|
| GPU 0x05000000 | Adreno 618.0, GIC SPI 300, adreno_smmu stream 0, gmu phandle, gpu_speed_bin and GPU OPP table |
| Memory traffic | gem_noc MASTER_GFX3D to mc_virt SLAVE_EBI1 on gfx-mem |
| Adreno SMMU 0x05040000 | SC7180 SMMU v2 and GPUCC CX_GDSC. Do not substitute the UFS SMMU |
| GMU 0x0506a000 | Adreno GMU 618.0, adreno_smmu stream 5, CX and GX domains, HFI and GMU interrupts 304 and 305 |
| GMU clocks | GPUCC CX_GMU and CXO, GCC DDRSS_GPU_AXI and GPU_MEMNOC_GFX |
| GPUCC 0x05090000 | RPMh CXO and GCC GPU GPLL0 source plus divided source |

The power contract uses domains and operating points. Do not guess a direct PMIC rail. Verify both domain providers, RPMh votes, speed bin and memory bandwidth before accepting clocks.

The common board reserves a no-map 0x2000-byte gpu_mem region at 0x93b15000. No zap-shader binding appears in this mirror include chain. The [community board](https://github.com/sm7125-mainline/linux/blob/d7ab6144bdf26837785ee51d6148664471afdf1b/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) adds a615_zap.mbn with that memory region. Resolve the secure loader format and the [GMU filename discrepancy](ADRENO.md) independently. No firmware imported.

The vendor fragment alone does not establish GPUCC or MSM DRM availability. Require an effective config, actual driver objects, import audit and compiled DT evidence. Keep firmware loading and rendering unverified.

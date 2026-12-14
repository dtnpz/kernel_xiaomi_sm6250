# G04 • AVC and HEVC compatibility

## Android components

The [manifest](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/hidl/c2_manifest_vendor.xml) declares HIDL android.hardware.media.c2 1.0 IComponentStore default and software. The [extraction list](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/proprietary-files.txt) explicitly sources the QTI service, init, policies and libqcodec2 from mojito. Establish Android 17 service compatibility, actual component owner and allocator ABI before selecting a provider. A software fallback cannot demonstrate hardware decoding.

The [non-secure Codec2 declarations](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/media/media_codecs_c2.xml) specify a 96×96 minimum, 4096×2160 maximum, even dimensions and up to 979200 16×16 blocks per second. Both codecs list 4096×2160 at 24, 3840×2160 at 30, 1920×1080 at 120 and 1280×720 at 240 fps. These are reference points. Do not treat the [performance file](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/media/media_codecs_performance_c2.xml) as a measurement on the new build.

| Direction | AVC | HEVC |
|---|---|---|
| Decode | Adaptive, up to 100 Mbps | Adaptive, up to 100 Mbps |
| Encode | VBR and CBR, up to 100 Mbps | VBR, CBR and CQ, up to 120 Mbps |

Secure decoder entries are separate. The XML alone cannot establish profile, bit depth, buffer import or actual throughput.

## 6.12 source review

The [SC7180 node](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sc7180.dtsi) at 0xaa00000 references apps_smmu 0x0c00 mask 0x60, video clocks, Venus, VCODEC0 and CX domains. The [board](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) reserves 0x500000 bytes at 0x8ee00000. The [driver default](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/drivers/media/platform/qcom/venus/core.c) for SC7180 is qcom/venus-5.4/venus.mbn. The [community board](https://github.com/sm7125-mainline/linux/blob/d7ab6144bdf26837785ee51d6148664471afdf1b/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) specifies qcom/sm7125/miatoll/venus.mbn. The [loader](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/drivers/media/platform/qcom/venus/firmware.c) checks the DT property first. Verify the locked ACK, firmware provenance and loader compatibility. No binary selected.

- [Decode](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/drivers/media/platform/qcom/venus/vdec.c) accepts H264 and HEVC compressed input and lists NV12, P010, QC08C and QC10C capture formats. Verify actual pairings with firmware.
- [Encode](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/drivers/media/platform/qcom/venus/venc.c) lists single-buffer NV12 input and H264 or HEVC compressed capture. [Profile controls](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/drivers/media/platform/qcom/venus/venc_ctrls.c) expose AVC Baseline, Constrained Baseline, Main, High, Stereo High and Multiview High, plus HEVC Main, Main Still Picture and Main 10. The Main 10 menu entry does not prove a 10-bit capture pipeline.
- Both queues expose DMA-BUF import. Confirm allocator heap, plane offsets, negotiated sizeimage, pitch, modifiers, CPU access synchronization and release fences. Do not interpret compressed QC surfaces as linear buffers. Demonstrate that the chosen Codec2 provider can use the actual driver interface.

## Regression evidence required

[Offline model](../analysis/media_buffers.py) and [synthetic cases](../analysis/test_media_buffers.py) cover the restricted linear layout, integer frame rates, per-session allocation and fence ordering. The checks assume equal luma and chroma pitch. They do not simulate Android or detect a native heap defect.

On independent lab builds, compare matched media JNI and Stagefright libraries. Repeat create, configure, start, playback, resolution changes, flush, stop and release for AVC and HEVC. Include early cancellation and repeated camera recording with HEVC parameter sets. Require successful finalization and playback, no Scudo abort, no buffer held across teardown and no unexpected software fallback. Retain only sanitized outcome summaries. Never carry Android 15 binary offsets into Android 17.

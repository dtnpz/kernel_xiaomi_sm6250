# G01.1 • Adreno 618 userspace boundary

The [legacy UAPI](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/include/uapi/linux/msm_kgsl.h) and [Android 6.12 mirror UAPI](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/include/uapi/drm/msm_drm.h) describe different kernel contracts. These are functional comparisons only.

| Client need | KGSL ioctl after IOCTL_KGSL_ | MSM ioctl after DRM_IOCTL_MSM_ |
|---|---|---|
| Capabilities | DEVICE_GETPROPERTY | GET_PARAM |
| Context lifetime | DRAWCTXT_CREATE / DESTROY | SUBMITQUEUE_NEW / CLOSE |
| Buffers | GPUMEM_ALLOC_ID, MAP_USER_MEM | GEM_NEW, GEM_INFO and DRM PRIME import |
| CPU access | GPUMEM_SYNC_CACHE | GEM_CPU_PREP / FINI |
| Submission | GPU_COMMAND, SUBMIT_COMMANDS | GEM_SUBMIT |
| Completion | DEVICE_WAITTIMESTAMP_CTXTID | WAIT_FENCE and explicit sync files |

The [community file list](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/proprietary-files.txt) includes libgsl, Adreno EGL, GLES 1/2 and vulkan.adreno in both ABI directories. Quarantine the entire old group from a DRM-only build. A KGSL client cannot send its existing structures to the DRM node. Direct library dependencies and actual calls remain unverified on the target image.

The [mirror catalog](https://github.com/aosp-mirror/kernel_common/blob/105b5745f1d771060aa9fb7f75821f69bb2298fd/drivers/gpu/drm/msm/adreno/a6xx_catalog.c) generic revn 618 entry requests a630_sqe.fw and a630_gmu.bin. The extraction list contains a618_gmu.bin instead, plus a segmented a615_zap set. The [community board](https://github.com/sm7125-mainline/linux/blob/d7ab6144bdf26837785ee51d6148664471afdf1b/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) names a615_zap.mbn. Check the exact ACK machine match, loader format, firmware origin and hashes before any selection. Never rename a file to satisfy a request. The mirror is a comparison source and does not contain the exact locked ACK revision at review time.

## G01.2 decision

For the 6.12 experiment pair MSM DRM with Mesa Freedreno GLES and Turnip Vulkan. For the legacy comparison preserve the original matched KGSL and Qualcomm userspace set separately. No mixed stack is approved. Revisit the choice if hardware requirements cannot be met.

1. G02 must verify the exact GPU ID, power domains, clocks, IOMMU, GMU, SQE and secure shader loader before enabling GPU nodes.
2. G03 must match mapper and allocator buffer handles to the composer. Check DMA-BUF import, plane offsets, pitch, modifiers, protected content and acquire/release fence ownership through display, camera and video. Reject stale frames, unsignaled fences, leaks and unsupported formats.
3. G05 must verify hardware rendering for required ABIs, Vulkan enumeration and presentation, SurfaceFlinger composition and sustained frame times. A software fallback or successful compile cannot pass these gates.

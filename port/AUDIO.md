# A01.1 • Audio dependencies

The [Joyeuse overlay](https://github.com/dtnpz/kernel_xiaomi_sm6250/blob/cefd48480222c42f5259d474328829eae4738414/arch/arm64/boot/dts/qcom/joyeuse-atoll-ab-idp-overlay.dts) selects the WCD937x IDP and custom audio overlays. The [community candidate](https://github.com/sm7125-mainline/linux/blob/d7ab6144bdf26837785ee51d6148664471afdf1b/arch/arm64/boot/dts/qcom/sm7125-xiaomi-common.dtsi) names WCD9375, SoundWire RX and TX, Q6ASM front ends, Q6 routing and a tertiary MI2S playback link. Confirm the actual codec and amplifier variant before binding.

| Boundary | Source contract | Still required |
|---|---|---|
| ADSP | remoteproc_adsp, adsp_mem, qcom/sm7125/miatoll/adsp.mbn | Verify original firmware, reserved memory, transport and service startup |
| CDSP | separate remoteproc_cdsp and cdsp.mbn | Keep compute DSP independent of audio initialization |
| FastRPC | adsprpcd, vendor.qti.adsprpc-service.rc, libadsprpc.so and libadsp_default_listener.so | Check endpoint and client ABI for each process, including access policy |
| Calibration | adsp_avs_config.acdb, IDP and atoll-wcd937x-snd-card ACDB families | Identify selected card and route before choosing tables |

The [reference manifest](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/manifest.xml) declares HIDL audio and effects factories 6.0, sound trigger 2.3, Bluetooth HCI 1.0 and QTI Bluetooth audio providers 2.1, all default. The [extraction list](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/proprietary-files.txt) mixes device sources and defaults to Curtana. These versions and files describe a comparison target only. Verify the matching vendor, Android 17 framework contract, DSP channel and session lifecycle separately. No proposed firmware redistribution.

## A01.2 • Route ownership

The [primary policy](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/audio/audio_policy_configuration.xml) exposes the available endpoints. The [platform map](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/audio/audio_platform_info_intcodec.xml) associates devices with interfaces and calibration. The [WCD937x mixer](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/audio/mixer_paths_wcd937x.xml) defines control sequences. Check which files the selected HAL actually opens.

| Function | Owner and routing evidence | Integration requirement |
|---|---|---|
| Handset capture | Primary HAL handset-mic uses TX_CDC_DMA_TX_3 and SWR_MIC | Confirm TX channel map, mic bias and call uplink independently |
| Media speaker | Platform SND_DEVICE_OUT_SPEAKER specifies TERT_MI2S_RX and ACDB 10011. Mixer speaker starts with WSA_CDC_DMA_RX_0 and WSA RX muxes | Resolve actual board path, amplifier and calibration before use. Do not assume these controls are interchangeable |
| Voice playback | Primary voice session selects voice-handset or voice-speaker, the latter refers to speaker-mono | Check both call directions, mute, switching and teardown with the radio session |
| Wired | headphones selects RX_MACRO and RX_CDC_DMA_RX_0 | Verify jack detection and independent headset microphone selection |
| Bluetooth | Primary policy exposes SCO device ports, with VoIP SCO variants in the mixer. Separate Bluetooth policy is included from vendor | Keep SCO call routing separate from media encoding. Review SBC-XQ against its own codec library and settings before carryover |

No runtime audio result follows from these configuration names. Block reuse of unmatched amplifier controls, calibration, codec libraries and service versions.

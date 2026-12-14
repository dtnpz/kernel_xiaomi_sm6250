# A02.1 • Earpiece and call microphone

The candidate is a [community audio policy](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/audio/audio_policy_configuration.xml), [WCD937x mixer](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/audio/mixer_paths_wcd937x.xml) and [platform map](https://github.com/Saamitk/android_device_xiaomi_miatoll/blob/772f53b9a5ffd54997eec6fa7ea9113baf237188/audio/audio_platform_info_intcodec.xml). Verify the selected HAL opens these exact files before treating this as target coverage.

| Direction | Policy or platform | Mixer evidence |
|---|---|---|
| Earpiece | Earpiece output sink includes primary output and voip_rx. SND_DEVICE_OUT_VOICE_HANDSET uses RX_CDC_DMA_RX_0 | voice-handset includes handset. RX_MACRO RX0 MUX selects AIF1_PB, one channel, EAR_RDAC Switch 1 and RX_EAR Mode ON |
| Built-in microphone | Built-In Mic is an input source. SND_DEVICE_IN_HANDSET_MIC uses TX_CDC_DMA_TX_3 | handset-mic uses two channels, TX DEC0 MUX SWR_MIC, TX SMIC MUX0 ADC0 and TX_AIF1_CAP Mixer DEC0 enabled |
| Telephony | Telephony Rx feeds voice_rx. Telephony Tx accepts voice_tx and incall_music_uplink | No direct call bridge follows from the policy alone. Confirm modem voice use case and routing ownership |
| Other routes | Wired and speaker paths must move both directions | voice-headphones includes headphones, voice-headset-mic includes headset-mic and voice-speaker includes speaker-mono |

The inspected mixer has no exact voice-handset-mic definition. Do not invent that alias. Confirm the HAL selects handset-mic or a specific multi-mic route and that mute applies across transitions. SCO requires its own bidirectional route with a ready transport. Keep media SBC-XQ independent of calls.

Acceptance needs the final policy and mixer identities, resolved controls, mock transitions, call teardown and separate independent two-way audio evidence. No Android service, hardware control or firmware has been changed.

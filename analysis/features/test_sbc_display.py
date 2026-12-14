from dataclasses import replace
import unittest

from sbc_display import Display, Playback, Preference, display


class CodecDisplay(unittest.TestCase):
    stream = Playback(4, "SBC", "DUAL_CHANNEL", 44100, 38, 453000, True)

    def render(self, preference=Preference.ON, **changes):
        state = dict(service_ready=True, capable=True, active_session=4, playback=self.stream)
        return display(preference, **(state | changes))

    def test_confirmed_session(self):
        self.assertEqual(self.render(), Display(True, True, "SBC-XQ"))
        self.assertEqual(self.render(Preference.OFF), Display(False, True, "SBC-XQ"))

    def test_fallback(self):
        for patch in (dict(mode="STEREO"), dict(mode="JOINT_STEREO"),
                      dict(bitpool=35), dict(target_bps=328000),
                      dict(sample_rate_hz=48000), dict(offload_confirmed=False)):
            with self.subTest(patch=patch):
                result = self.render(playback=replace(self.stream, **patch))
                self.assertEqual(result, Display(True, True, "SBC"))

    def test_disconnect_and_switch(self):
        for change in (dict(service_ready=False), dict(active_session=None),
                       dict(active_session=5), dict(playback=None), dict(capable=False),
                       dict(playback=replace(self.stream, codec="AAC"))):
            with self.subTest(change=change):
                self.assertIsNone(self.render(**change).badge)
        self.assertFalse(self.render(service_ready=False).enabled)

    def test_unknown_preference(self):
        self.assertEqual(self.render(Preference.UNKNOWN, playback=None),
                         Display(None, False, None))


if __name__ == "__main__":
    unittest.main()

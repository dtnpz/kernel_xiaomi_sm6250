import unittest
from media_buffers import validate_format, validate_session


class MediaChecks(unittest.TestCase):
    def setUp(self):
        self.frame = dict(direction="encode", codec="avc", width=1920, height=1080,
                          fps=30, bitrate=12000000, raw="NV12", stride_bytes=1920,
                          scanlines=1088, uv_offset=2088960, sizeimage=3133440,
                          capacity=3133440)
        self.events = [("start", None), ("allocate", 0), ("queue", 0),
                       ("fence_done", 0), ("free", 0), ("stop", None)]

    def test_reference(self):
        validate_format(**self.frame)
        validate_format(**(self.frame | dict(direction="decode", codec="hevc",
                                             raw="P010", stride_bytes=3840,
                                             uv_offset=4177920, sizeimage=6266880,
                                             capacity=6266880)))
        validate_session(self.events)

    def test_layout(self):
        for change in (dict(raw="QC08C"), dict(raw="P010"), dict(width=1919),
                       dict(stride_bytes=1000), dict(uv_offset=2088958),
                       dict(capacity=3133439), dict(sizeimage=3125759),
                       dict(fps=121), dict(bitrate=100000001), dict(width=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_format(**(self.frame | change))

    def test_allocation_regressions(self):
        e = self.events
        for bad in (e[:3] + e[4:], e[:4] + e[5:], e[:5] + e[4:],
                    e[:3] + e[2:], e[:-1], e[:3] + [("scudo_abort", 0)] + e[3:]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_session(bad)


if __name__ == "__main__":
    unittest.main()

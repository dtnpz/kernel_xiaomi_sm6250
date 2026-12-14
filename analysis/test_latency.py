import unittest
from latency import compare, frames, launches


def fixture():
    common = dict(frame=100, usable=180, main_blocked=30, remote_wait=40, late_init=10)
    return dict(refresh_hz=60,
                launch=dict(cold=[dict(common, fork=10, bind=40, activity=50)] * 30,
                            warm=[dict(common, activity=30)] * 30,
                            hot=[dict(common, resume=20)] * 30),
                frames={k: [[i*16, i*16 + (7 if i == 5 else 0)] for i in range(1001)]
                        for k in ("home", "recents", "settings", "shade", "scroll")})


class Synthetic(unittest.TestCase):
    def test_metrics(self):
        data = compare(fixture(), fixture())["candidate"]
        self.assertEqual(data["frames"]["shade"]["missed"], 1)
        self.assertEqual(data["frames"]["home"]["interval_ms"]["max"], 23)
        self.assertEqual(data["launch"]["cold"]["bind"]["p95"], 30)
        self.assertEqual(data["launch"]["hot"]["ttusable"]["max"], 180)
        self.assertNotIn("fork", data["launch"]["warm"])

    def test_invalid(self):
        for value in (False, -1, float("nan"), 200):
            rows = fixture()["launch"]["cold"]
            rows[0]["bind"] = value
            with self.assertRaises(ValueError):
                launches("cold", rows)
        with self.assertRaises(ValueError):
            frames([[1, 1]] * 1001)
        with self.assertRaises(ValueError):
            frames(fixture()["frames"]["home"][:-1])
        with self.assertRaises(ValueError):
            compare(fixture(), dict(fixture(), refresh_hz=90))


if __name__ == "__main__":
    unittest.main()

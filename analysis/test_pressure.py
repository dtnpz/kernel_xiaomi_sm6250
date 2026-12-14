import unittest
from pressure import METRICS, exits, pressure, sample


def row(t):
    start = dict.fromkeys(METRICS, 0)
    end = dict(start, psi_memory_some_us=t // 10, refault_pages=t // 1000)
    return dict(elapsed_us=t, before=start, after=end)


class Synthetic(unittest.TestCase):
    def test_no_guessing(self):
        records = [dict(role="play_services", evidence=e)
                   for e in ([], ["lmkd", "smartpower"], ["crash", "crash"])]
        result = exits(records)
        self.assertEqual(result["play_services"]["counts"],
                         dict(unknown=1, conflicting=1, crash=1))
        self.assertEqual(result["foreground_service"]["observed_exits"], 0)

    def test_duration_bias(self):
        report = pressure([row(100000)] * 20 + [row(300000)] * 10, 100)
        for group in report.values():
            self.assertEqual(group["median_units_per_second"]["refault_pages"], 1000)
        self.assertEqual(report["slow"]["median_delta"]["refault_pages"], 300)

    def test_invalid(self):
        for k, value in (("refault_pages", -1), ("swap_in_pages", False),
                         ("psi_memory_full_us", 50)):
            record = row(100)
            record["after"][k] = value
            with self.assertRaises(ValueError):
                sample(record)
        with self.assertRaises(ValueError):
            pressure([row(100000)] * 29, 100)
        self.assertTrue(pressure([row(100000)] * 30, 100)["slow"]["insufficient"])


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path

from analyze_ssh import parse_log, valid_ipv4


class AnalyzeSshTests(unittest.TestCase):
    def test_sample_counts_and_alerts(self):
        failed, users, accepted = parse_log(
            Path(__file__).with_name("sample_auth.log")
        )
        self.assertEqual(failed["198.51.100.14"], 5)
        self.assertEqual(failed["192.0.2.77"], 5)
        self.assertEqual(failed["203.0.113.42"], 2)
        self.assertEqual(users["198.51.100.14"], {"admin", "root", "test"})
        self.assertEqual(len(accepted), 2)

    def test_invalid_ipv4_is_rejected(self):
        self.assertTrue(valid_ipv4("192.0.2.77"))
        self.assertFalse(valid_ipv4("256.0.2.77"))
        self.assertFalse(valid_ipv4("192.0.2"))


if __name__ == "__main__":
    unittest.main()

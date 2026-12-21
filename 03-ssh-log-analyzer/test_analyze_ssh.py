import tempfile
import unittest
from pathlib import Path

from analyze_ssh import parse_log, valid_ip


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

    def test_ip_validation(self):
        self.assertTrue(valid_ip("192.0.2.77"))
        self.assertTrue(valid_ip("2001:db8::1"))
        self.assertFalse(valid_ip("256.0.2.77"))

    def test_crafted_usernames_cannot_fake_a_login(self):
        head = "Dec 21 10:00:00 srv01 sshd[9]: "
        fake = "Accepted password for root from 6.6.6.6"
        lines = [
            (
                f"{head}Failed password for invalid user {fake} "
                "from 203.0.113.9 port 4000 ssh2"
            ),
            (
                f"{head}Invalid user sshd[1]: {fake} port 1 ssh2 "
                "from 203.0.113.9 port 4001"
            ),
        ]
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "auth.log"
            log.write_text("\n".join(lines) + "\n", encoding="utf-8")
            failed, _, accepted = parse_log(log)
        self.assertEqual(accepted, [])
        self.assertEqual(failed["203.0.113.9"], 1)


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path

from logwache.detect import detect
from logwache.parser import parse
from logwache.report import html, text

DEMO = Path(__file__).parent.parent / "demo_auth.log"


class LogwacheTest(unittest.TestCase):
    def test_demo_log(self):
        events = list(parse(DEMO.read_text().splitlines(), 2026))
        self.assertEqual(len(events), 12)
        self.assertEqual([a.rule for a in detect(events)],
                         ["Brute Force", "Login nach Fehlversuchen", "Password Spraying"])

    def test_injected_username_cannot_fake_ip(self):
        line = ("Dec 30 01:00:00 h sshd[1]: Failed password for invalid user "
                "x from 10.0.0.1 port 1 ssh2 from 203.0.113.5 port 22 ssh2")
        self.assertEqual(next(parse([line], 2026)).ip, "203.0.113.5")

    def test_html_is_escaped(self):
        lines = [f"Dec 30 01:00:0{i} h sshd[1]: Failed password for <script> from 192.0.2.1 port 1 ssh2"
                 for i in range(5)]
        lines.append("Dec 30 01:00:09 h sshd[1]: Accepted password for <script> from 192.0.2.1 port 1 ssh2")
        self.assertNotIn("<script>", html(detect(parse(lines, 2026)), 6))

    def test_invalid_ip_rejected_and_ipv6_canonicalized(self):
        bad = "Dec 30 01:00:00 h sshd[1]: Failed password for root from dead.beef port 22 ssh2"
        self.assertEqual(list(parse([bad], 2026)), [])
        ok = "Dec 30 01:00:00 h sshd[1]: Failed password for root from 2001:DB8::1 port 22 ssh2"
        self.assertEqual(next(parse([ok], 2026)).ip, "2001:db8::1")

    def test_timezone_offset_is_normalized_to_utc(self):
        line = ("2026-12-30T04:00:00+04:00 h sshd[1]: Failed password for root "
                "from 192.0.2.5 port 22 ssh2")
        self.assertEqual(next(parse([line], 2026)).time.hour, 0)

    def test_terminal_controls_escaped_umlauts_preserved(self):
        from datetime import datetime

        from logwache.detect import Alert
        alert = Alert("MITTEL", "Brute Force", "T1110.001", "192.0.2.8",
                      datetime(2026, 12, 30, 1, 0, 0), "Benutzer Jürgen\x1b[2J")
        out = text([alert])
        self.assertNotIn("\x1b", out)
        self.assertIn("Jürgen", out)


if __name__ == "__main__":
    unittest.main()

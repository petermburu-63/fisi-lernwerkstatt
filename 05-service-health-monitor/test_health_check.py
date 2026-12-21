import unittest

from health_check import check_http, check_tcp


class HealthCheckTests(unittest.TestCase):
    def test_closed_tcp_port_is_reported_down(self):
        ok, detail = check_tcp("127.0.0.1", 1, timeout=0.2)
        self.assertFalse(ok)
        self.assertTrue(detail)

    def test_http_invalid_scheme_is_reported_down(self):
        ok, detail = check_http("not-a-valid-url", timeout=0.2)
        self.assertFalse(ok)
        self.assertTrue(detail)


if __name__ == "__main__":
    unittest.main()

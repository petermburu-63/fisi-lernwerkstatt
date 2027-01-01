import unittest
from unittest.mock import patch, Mock
import socket
import urllib.error
import urllib.request

from health_check import check_tcp, check_http, TCP_TARGETS, HTTP_TARGETS


class HealthCheckTests(unittest.TestCase):
    def test_closed_tcp_port_is_reported_down(self):
        ok, detail = check_tcp("127.0.0.1", 1, timeout=0.2)
        self.assertFalse(ok)
        self.assertTrue(detail)

    def test_http_invalid_scheme_is_reported_down(self):
        ok, detail = check_http("not-a-valid-url", timeout=0.2)
        self.assertFalse(ok)
        self.assertTrue(detail)

    @patch("health_check.socket.create_connection")
    @patch("health_check.socket.getaddrinfo")
    def test_tcp_success_returns_latency(self, mock_getaddrinfo, mock_create_connection):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("1.2.3.4", 80)),
        ]
        mock_sock = Mock()
        mock_sock.__enter__ = Mock(return_value=mock_sock)
        mock_sock.__exit__ = Mock(return_value=None)
        mock_create_connection.return_value = mock_sock

        ok, detail = check_tcp("example.com", 80, timeout=3.0)
        self.assertTrue(ok)
        self.assertIn("1.2.3.4", detail)
        self.assertIn("ms", detail)
        mock_create_connection.assert_called_once_with(("example.com", 80), timeout=3.0)

    @patch("health_check.socket.create_connection")
    @patch("health_check.socket.getaddrinfo")
    def test_tcp_timeout_reported_down(self, mock_getaddrinfo, mock_create_connection):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("1.2.3.4", 80)),
        ]
        mock_create_connection.side_effect = socket.timeout("timed out")

        ok, detail = check_tcp("example.com", 80, timeout=0.1)
        self.assertFalse(ok)
        self.assertIn("timed out", detail.lower())

    @patch("health_check.socket.create_connection")
    @patch("health_check.socket.getaddrinfo")
    def test_tcp_connection_refused_reported_down(self, mock_getaddrinfo, mock_create_connection):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("1.2.3.4", 80)),
        ]
        mock_create_connection.side_effect = ConnectionRefusedError("refused")

        ok, detail = check_tcp("example.com", 80, timeout=3.0)
        self.assertFalse(ok)
        self.assertIn("refused", detail.lower())

    @patch("health_check.urllib.request.urlopen")
    def test_http_200_ok(self, mock_urlopen):
        mock_resp = Mock()
        mock_resp.status = 200
        mock_resp.__enter__ = Mock(return_value=mock_resp)
        mock_resp.__exit__ = Mock(return_value=None)
        mock_urlopen.return_value = mock_resp

        ok, detail = check_http("https://example.com", timeout=5.0)
        self.assertTrue(ok)
        self.assertIn("HTTP 200", detail)
        self.assertIn("ms", detail)
        mock_urlopen.assert_called_once()
        args, _ = mock_urlopen.call_args
        req = args[0]
        self.assertEqual(req.get_method(), "HEAD")
        self.assertEqual(req.get_header("User-Agent"), "lab-health-check/1.0")

    @patch("health_check.urllib.request.urlopen")
    def test_http_404_reported_down(self, mock_urlopen):
        mock_resp = Mock()
        mock_resp.status = 404
        mock_resp.__enter__ = Mock(return_value=mock_resp)
        mock_resp.__exit__ = Mock(return_value=None)
        mock_urlopen.side_effect = urllib.error.HTTPError(
            "https://example.com", 404, "Not Found", {}, None
        )

        ok, detail = check_http("https://example.com", timeout=5.0)
        self.assertFalse(ok)
        self.assertIn("HTTP 404", detail)

    @patch("health_check.urllib.request.urlopen")
    def test_http_403_fallback_to_get(self, mock_urlopen):
        # Erster Aufruf: 403 -> fallback GET
        # Zweiter Aufruf: 200 OK
        mock_resp_head = Mock()
        mock_resp_head.status = 403
        
        mock_resp_get = Mock()
        mock_resp_get.status = 200
        mock_resp_get.__enter__ = Mock(return_value=mock_resp_get)
        mock_resp_get.__exit__ = Mock(return_value=None)

        mock_urlopen.side_effect = [
            urllib.error.HTTPError("https://example.com", 403, "Forbidden", {}, None),
            mock_resp_get,
        ]

        ok, detail = check_http("https://example.com", timeout=5.0)
        self.assertTrue(ok)
        self.assertIn("HTTP 200", detail)
        self.assertEqual(mock_urlopen.call_count, 2)

    @patch("health_check.urllib.request.urlopen")
    def test_http_405_fallback_to_get(self, mock_urlopen):
        mock_resp_get = Mock()
        mock_resp_get.status = 200
        mock_resp_get.__enter__ = Mock(return_value=mock_resp_get)
        mock_resp_get.__exit__ = Mock(return_value=None)

        mock_urlopen.side_effect = [
            urllib.error.HTTPError("https://example.com", 405, "Method Not Allowed", {}, None),
            mock_resp_get,
        ]

        ok, detail = check_http("https://example.com", timeout=5.0)
        self.assertTrue(ok)
        self.assertIn("HTTP 200", detail)

    @patch("health_check.urllib.request.urlopen")
    def test_http_timeout_reported_down(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.URLError(socket.timeout("timed out"))

        ok, detail = check_http("https://example.com", timeout=0.1)
        self.assertFalse(ok)
        self.assertIn("timed out", detail.lower())

    @patch("health_check.urllib.request.urlopen")
    def test_http_dns_failure_reported_down(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.URLError(socket.gaierror("Name or service not known"))

        ok, detail = check_http("https://invalid-host.example", timeout=5.0)
        self.assertFalse(ok)
        self.assertIn("name or service not known", detail.lower())

    @patch("health_check.urllib.request.urlopen")
    def test_http_recovery_after_failure(self, mock_urlopen):
        # Simuliere: 1. Fehler, 2. Erfolg
        mock_resp = Mock()
        mock_resp.status = 200
        mock_resp.__enter__ = Mock(return_value=mock_resp)
        mock_resp.__exit__ = Mock(return_value=None)

        mock_urlopen.side_effect = [
            urllib.error.URLError(socket.timeout("timed out")),
            mock_resp,
        ]

        # Erster Aufruf
        ok1, detail1 = check_http("https://example.com", timeout=5.0)
        self.assertFalse(ok1)
        
        # Zweiter Aufruf (Recovery)
        ok2, detail2 = check_http("https://example.com", timeout=5.0)
        self.assertTrue(ok2)
        self.assertIn("HTTP 200", detail2)
        self.assertEqual(mock_urlopen.call_count, 2)

    def test_tcp_targets_defined(self):
        self.assertGreater(len(TCP_TARGETS), 0)
        for host, port, label in TCP_TARGETS:
            self.assertIsInstance(host, str)
            self.assertIsInstance(port, int)
            self.assertGreater(port, 0)
            self.assertLessEqual(port, 65535)
            self.assertIsInstance(label, str)
            self.assertTrue(label)

    def test_http_targets_defined(self):
        self.assertGreater(len(HTTP_TARGETS), 0)
        for url, label in HTTP_TARGETS:
            self.assertIsInstance(url, str)
            self.assertTrue(url.startswith("http"))
            self.assertIsInstance(label, str)
            self.assertTrue(label)


if __name__ == "__main__":
    unittest.main()

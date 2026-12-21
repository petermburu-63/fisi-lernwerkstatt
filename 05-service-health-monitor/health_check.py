#!/usr/bin/env python3
"""Leichter DNS-, TCP-Port- und HTTP-/HTTPS-Prüfer (nur Standardbibliothek)."""

import socket
import time
import urllib.error
import urllib.request
import argparse

# Ziele für das eigene Labor oder öffentlich zugelassene Dienste eintragen
TCP_TARGETS = [
    ("localhost", 22, "Lokales SSH"),
    ("1.1.1.1", 53, "Cloudflare-DNS"),
]

HTTP_TARGETS = [
    ("https://example.com", "Beispiel-Webprüfung"),
]


def check_tcp(host: str, port: int, timeout: float = 3.0):
    start = time.perf_counter()
    try:
        addresses = sorted(
            {
                info[4][0]
                for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            }
        )
        ip = addresses[0] if addresses else host
        with socket.create_connection((host, port), timeout=timeout):
            ms = (time.perf_counter() - start) * 1000
            return True, f"{ip} ({ms:.0f} ms)"
    except OSError as exc:
        return False, str(exc)


def check_http(url: str, timeout: float = 5.0):
    start = time.perf_counter()
    try:
        req = urllib.request.Request(
            url, method="HEAD", headers={"User-Agent": "lab-health-check/1.0"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ms = (time.perf_counter() - start) * 1000
            return 200 <= resp.status < 400, f"HTTP {resp.status} ({ms:.0f} ms)"
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 405):
            req = urllib.request.Request(
                url, method="GET", headers={"User-Agent": "lab-health-check/1.0"}
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    ms = (time.perf_counter() - start) * 1000
                    return 200 <= resp.status < 400, f"HTTP {resp.status} ({ms:.0f} ms)"
            except Exception as fallback_exc:
                return False, str(fallback_exc)
        ms = (time.perf_counter() - start) * 1000
        return False, f"HTTP {exc.code} ({ms:.0f} ms)"
    except (urllib.error.URLError, ValueError) as exc:
        return False, str(exc)
    except Exception as exc:
        return False, str(exc)


def main():
    parser = argparse.ArgumentParser(description="DNS-, TCP- und HTTP-Dienste prüfen")
    parser.parse_args()
    print("=== Dienstüberwachung für das Labor ===")
    failed = False
    for host, port, label in TCP_TARGETS:
        ok, detail = check_tcp(host, port)
        status = "ERREICHBAR" if ok else "NICHT ERREICHBAR"
        print(f"[{status}] TCP  {label:<20} {host}:{port:<5} -> {detail}")
        failed = failed or not ok

    for url, label in HTTP_TARGETS:
        ok, detail = check_http(url)
        status = "ERREICHBAR" if ok else "NICHT ERREICHBAR"
        print(f"[{status}] HTTP {label:<20} {url:<26} -> {detail}")
        failed = failed or not ok
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

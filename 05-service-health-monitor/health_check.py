#!/usr/bin/env python3
"""Leichter DNS-, TCP-Port- und HTTP-/HTTPS-Prüfer (nur Standardbibliothek)."""

import socket
import time
import urllib.error
import urllib.request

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
        ip = socket.gethostbyname(host)
        with socket.create_connection((host, port), timeout=timeout):
            ms = (time.perf_counter() - start) * 1000
            return True, f"{ip} ({ms:.0f} ms)"
    except OSError as exc:
        return False, str(exc)


def check_http(url: str, timeout: float = 5.0):
    start = time.perf_counter()
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "lab-health-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ms = (time.perf_counter() - start) * 1000
            return 200 <= resp.status < 400, f"HTTP {resp.status} ({ms:.0f} ms)"
    except urllib.error.HTTPError as exc:
        ms = (time.perf_counter() - start) * 1000
        return False, f"HTTP {exc.code} ({ms:.0f} ms)"
    except Exception as exc:
        return False, str(exc)


def main():
    print("=== Dienstüberwachung für das Labor ===")
    for host, port, label in TCP_TARGETS:
        ok, detail = check_tcp(host, port)
        status = "ERREICHBAR" if ok else "NICHT ERREICHBAR"
        print(f"[{status}] TCP  {label:<20} {host}:{port:<5} -> {detail}")

    for url, label in HTTP_TARGETS:
        ok, detail = check_http(url)
        status = "ERREICHBAR" if ok else "NICHT ERREICHBAR"
        print(f"[{status}] HTTP {label:<20} {url:<26} -> {detail}")


if __name__ == "__main__":
    main()

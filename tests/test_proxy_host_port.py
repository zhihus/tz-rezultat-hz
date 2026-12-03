# -*- coding: utf-8 -*-
"""Тесты _proxy_host_port: реестр (http=host:port), смешанные схемы,
scheme://-префиксы. Никакой сети."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


def check(name, value, want):
    got = preflight._proxy_host_port(value)
    run(name, got == want)


check("plain host:port", "127.0.0.1:8080", ("127.0.0.1", 8080))
check("registry http=host:port", "http=127.0.0.1:8080", ("127.0.0.1", 8080))
check("registry mixed schemes", "http=127.0.0.1:8080;https=127.0.0.1:8443",
      ("127.0.0.1", 8080))
check("env http://host:port", "http://127.0.0.1:7897", ("127.0.0.1", 7897))
check("scheme:// socks", "socks5://127.0.0.1:1080", ("127.0.0.1", 1080))
check("registry no scheme with semicolon", "127.0.0.1:8080;https=127.0.0.1:8443",
      ("127.0.0.1", 8080))
check("http=host without port -> host kept, 443", "http=127.0.0.1", ("127.0.0.1", 443))
check("http=example.com without port -> (example.com, 443)", "http=example.com", ("example.com", 443))
check("scheme://host without port -> (host, 443)", "https://example.com", ("example.com", 443))
check("socks5://host without port -> (host, 443)", "socks5://proxy.example.com", ("proxy.example.com", 443))
check("unrecognizable string -> placeholder", "!!!", ("127.0.0.1", 443))
check("hostname-like token without port -> kept", "not-a-proxy", ("not-a-proxy", 443))
check("empty -> placeholder", "", ("127.0.0.1", 443))
check("https scheme with port", "https://example.com:8443", ("example.com", 8443))

check("ftp://host:port -> host, port", "ftp://example.com:21", ("example.com", 21))
check("socks5s://host:port -> host, port", "socks5s://proxy.example.com:1080", ("proxy.example.com", 1080))
fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)

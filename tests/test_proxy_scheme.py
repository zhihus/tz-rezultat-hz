# -*- coding: utf-8 -*-
"""Тесты сохранения схемы прокси (P3, 10.2).

_check_unica_network: proxy_url сохраняет схему из найденного значения
(env или реестр), urlencode/TLS-проверка — только для http/https;
socks-схемы — TCP-only. _unica_prefetch: прокси передаётся в env subprocess
без переписывания схемы.
"""
import os
import sys
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, ".zcode", "skills",
                                "tz-rezultat-hz", "scripts"))

import preflight

results = []


def run(name, cond):
    results.append((name, bool(cond)))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")


class _FakeSock:
    def close(self):
        pass


def _network_with(env_val):
    env = {k: v for k, v in os.environ.items()
           if k not in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy")}
    env["HTTPS_PROXY"] = env_val
    with mock.patch.dict(os.environ, env, clear=True), \
         mock.patch("urllib.request.urlopen", side_effect=OSError("blocked")), \
         mock.patch("socket.create_connection", return_value=_FakeSock()):
        return preflight._check_unica_network(timeout=1)


# --- socks5: схема сохраняется, localhost не подставляется ----------------
proxy, lines = _network_with("socks5://proxy.example.com:1080")
joined = "\n".join(lines)
run("socks5-proxy-url-kept", proxy == "socks5://proxy.example.com:1080")
run("socks5-report-mentions-scheme", "socks5://proxy.example.com:1080" in joined)

# --- http: регрессия (старая схема не сломана) ------------------------------
proxy, lines = _network_with("http://proxy.example.com:8080")
run("http-proxy-url-kept", proxy == "http://proxy.example.com:8080")

# --- prefetch: прокси в env без переписывания схемы -------------------------
import subprocess  # noqa: E402

captured = {}


def _fake_run(args, **kwargs):
    captured.update(kwargs.get("env") or {})

    class R:
        returncode = 0

    return R()


# bootstrap должен существовать — иначе prefetch вернёт False до subprocess
import tempfile
tmpdir = tempfile.mkdtemp(prefix="pf-prefetch-")
boot = os.path.join(tmpdir, "bootstrap", "bin", "win-x64", "unica-bootstrap.exe")
os.makedirs(os.path.dirname(boot), exist_ok=True)
open(boot, "wb").write(b"x")
with mock.patch.object(preflight.subprocess, "run", _fake_run):
    ok = preflight._unica_prefetch(tmpdir, "win-x64",
                                   "socks5://proxy.example.com:1080",
                                   timeout=1)
run("prefetch-ok", ok is True)
run("prefetch-env-keeps-socks5-scheme",
    captured.get("HTTPS_PROXY") == "socks5://proxy.example.com:1080")
run("prefetch-env-http-scheme-kept",
    captured.get("HTTP_PROXY") == captured.get("HTTPS_PROXY"))

fails = [n for n, ok in results if not ok]
print(f"ИТОГ: {'PASS' if not fails else 'FAIL'} ({len(results) - len(fails)}/{len(results)})")
sys.exit(1 if fails else 0)

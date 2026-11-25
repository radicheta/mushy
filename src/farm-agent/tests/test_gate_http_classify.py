"""
tests/test_gate_http_classify.py -- /gate/classify for the Signal inbox router (BONE-43).

The endpoint is read-only: shadow mode sends real traffic to it. Every test that
touches the pool asserts that only SELECT statements reached it.
"""

from __future__ import annotations

import asyncio
import json
import logging
import urllib.error
import urllib.request

import pytest

from farm_agent.chamber.snooze import parse_snooze_command
from farm_agent.gate.http_classify import claim_or_classify, start_classify_server

_NOW_MS = 1_700_000_100_000
_SENDER = "+59899123456"


class _Cursor:
    def __init__(self, rows, cols):
        self._rows = rows
        self.description = [(c,) for c in cols] if cols else None

    async def fetchall(self):
        return self._rows


class _Conn:
    def __init__(self, pool):
        self._pool = pool

    async def execute(self, sql, params=None):
        self._pool.statements.append(sql)
        if "FROM signal_draft" in sql and self._pool.drafts:
            return _Cursor([("draft-1", _SENDER)], ["id", "sender_e164"])
        return _Cursor([], [])


class _ConnCtx:
    def __init__(self, pool):
        self._pool = pool

    async def __aenter__(self):
        return _Conn(self._pool)

    async def __aexit__(self, *exc):
        return False


class FakePool:
    """Records every SQL statement; returns an active draft when drafts=True."""

    def __init__(self, drafts: bool = False):
        self.drafts = drafts
        self.statements: list[str] = []

    def connection(self):
        return _ConnCtx(self)

    def assert_read_only(self):
        for sql in self.statements:
            assert sql.lstrip().upper().startswith("SELECT"), f"non-read statement: {sql!r}"


class FakeGate:
    def __init__(self, result=None):
        self.result = result or {"gate": "haiku_chitchat", "allow_extract": False}
        self.calls: list[tuple] = []

    async def _classify(self, env_ctx, last_bot_outbound, now_ms, *, ping_window=False):
        self.calls.append((env_ctx, last_bot_outbound, now_ms, ping_window))
        return self.result

    def __getitem__(self, key):
        assert key == "classify"
        return self._classify


@pytest.mark.asyncio
async def test_claim_snooze():
    pool, gate = FakePool(drafts=True), FakeGate()
    r = await claim_or_classify(
        {"source": _SENDER, "text": "snooze"}, gate=gate, pool=pool, now_ms=_NOW_MS,
        parse_snooze=parse_snooze_command,
    )
    assert r == {"farm": True, "gate": "claimed_snooze"}
    assert gate.calls == []
    pool.assert_read_only()


@pytest.mark.asyncio
async def test_claim_open_draft():
    pool, gate = FakePool(drafts=True), FakeGate()
    r = await claim_or_classify(
        {"source": _SENDER, "text": "si"}, gate=gate, pool=pool, now_ms=_NOW_MS,
        parse_snooze=parse_snooze_command,
    )
    assert r == {"farm": True, "gate": "claimed_draft"}
    assert gate.calls == []
    assert pool.statements, "draft lookup must hit the pool"
    pool.assert_read_only()


@pytest.mark.asyncio
async def test_gate_decides_without_claims():
    pool, gate = FakePool(), FakeGate()
    r = await claim_or_classify(
        {"source": _SENDER, "text": "OK, merge the PR", "attachmentCount": 0, "ping_window": True},
        gate=gate, pool=pool, now_ms=_NOW_MS, parse_snooze=parse_snooze_command,
    )
    assert r == {"farm": False, "gate": "haiku_chitchat"}
    env_ctx, last_bot, now_ms, ping_window = gate.calls[0]
    assert env_ctx == {"text": "OK, merge the PR", "transcript": None, "attachmentCount": 0}
    assert last_bot is None
    assert now_ms == _NOW_MS
    assert ping_window is True
    assert len(pool.statements) == 2  # draft lookup + outbound lookup
    pool.assert_read_only()


def _post(port: int, payload: bytes):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/gate/classify", data=payload, method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, None


@pytest.mark.asyncio
async def test_http_classify_roundtrip(caplog):
    pool, gate = FakePool(), FakeGate()
    loop = asyncio.get_running_loop()

    async def handler(body):
        return await claim_or_classify(
            body, gate=gate, pool=pool, now_ms=_NOW_MS, parse_snooze=parse_snooze_command
        )

    server = start_classify_server(loop, handler, bind="127.0.0.1:0")
    port = server.server_address[1]
    try:
        body = {"source": _SENDER, "text": "secret words", "attachmentCount": 0, "ping_window": True}
        with caplog.at_level(logging.INFO, logger="farm_agent.gate.http_classify"):
            status, data = await asyncio.to_thread(_post, port, json.dumps(body).encode())
        assert status == 200
        assert data == {"farm": False, "gate": "haiku_chitchat"}

        lines = [r.getMessage() for r in caplog.records]
        assert any("XXX3456" in m and "haiku_chitchat" in m for m in lines), lines
        assert not any("secret words" in m or _SENDER in m for m in lines), lines

        assert (await asyncio.to_thread(_post, port, b"not json"))[0] == 400
        assert (await asyncio.to_thread(_post, port, b'{"text": "x"}'))[0] == 400
    finally:
        server.shutdown()
        server.server_close()
    pool.assert_read_only()


@pytest.mark.asyncio
async def test_http_classify_timeout_is_500():
    loop = asyncio.get_running_loop()

    async def slow(body):
        await asyncio.sleep(5)
        return {"farm": False, "gate": "never"}

    server = start_classify_server(loop, slow, bind="127.0.0.1:0", timeout=0.2)
    try:
        status, _ = await asyncio.to_thread(_post, server.server_address[1], b'{"source": "+59899123456"}')
        assert status == 500
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.asyncio
async def test_http_classify_error_is_500():
    loop = asyncio.get_running_loop()

    async def boom(body):
        raise RuntimeError("db down")

    server = start_classify_server(loop, boom, bind="127.0.0.1:0")
    try:
        status, _ = await asyncio.to_thread(_post, server.server_address[1], b'{"source": "+59899123456"}')
        assert status == 500
    finally:
        server.shutdown()
        server.server_close()


def test_gate_http_bind_config():
    from farm_agent.tenancy.tenant import load

    base = {
        "SIGNAL_SENDER": "+10000000000", "TIMESCALE_PASSWORD": "x", "ANTHROPIC_API_KEY": "x",
        "FARMOS_PASSWORD": "x", "SIGNAL_RECIPIENT": "+10000000001",
    }
    assert load(base).gate_http_bind == "0.0.0.0:8090"
    assert load({**base, "GATE_HTTP_BIND": "127.0.0.1:9999"}).gate_http_bind == "127.0.0.1:9999"

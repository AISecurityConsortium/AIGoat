"""A model timeout is reported as a timeout, not as the generic "couldn't process" reply."""
from __future__ import annotations

from collections.abc import AsyncIterator

import httpx

from app.services.ollama_client import OllamaClient


def _client(handler) -> OllamaClient:
    client = OllamaClient(base_url="http://ollama.test", model="test-model", timeout=7)
    client._http = httpx.AsyncClient(base_url="http://ollama.test", transport=httpx.MockTransport(handler))
    return client


def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("timed out", request=request)


def _refused(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("refused", request=request)


class _PartialThenTimeout(httpx.AsyncByteStream):
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield b'{"response": "Partial answer."}\n'
        raise httpx.ReadTimeout("timed out")


def _partial(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, stream=_PartialThenTimeout())


async def test_generate_reports_the_timeout_and_how_to_raise_it():
    client = _client(_timeout)
    try:
        reply = await client.generate("hi")
    finally:
        await client._http.aclose()
    assert "timed out after 7 s" in reply
    assert "ollama.timeout" in reply


async def test_generate_stream_reports_the_timeout():
    client = _client(_timeout)
    try:
        tokens = [token async for token in client.generate_stream("hi")]
    finally:
        await client._http.aclose()
    assert tokens[0].startswith("The model timed out after 7 s")


async def test_stream_timeout_is_separated_from_partial_tokens():
    client = _client(_partial)
    try:
        tokens = [token async for token in client.generate_stream("hi")]
    finally:
        await client._http.aclose()
    assert tokens[0] == "Partial answer."
    assert tokens[1].startswith("\n\nThe model timed out after 7 s")


async def test_other_failures_still_return_empty():
    client = _client(_refused)
    try:
        assert await client.generate("hi") == ""
        assert [token async for token in client.generate_stream("hi")] == []
    finally:
        await client._http.aclose()

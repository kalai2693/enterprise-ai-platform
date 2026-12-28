import asyncio

import pytest

from src.rag import generator


def test_empty_question_is_rejected():
    async def run_test():
        with pytest.raises(ValueError, match="Question cannot be empty"):
            await generator.generate_answer("", "Oracle manages databases.")

    asyncio.run(run_test())


def test_empty_context_returns_fallback():
    async def run_test():
        result = await generator.generate_answer(
            "What is Oracle?",
            "",
        )

        assert result == "No relevant information was found in the documents."

    asyncio.run(run_test())


def test_generator_uses_question_and_context(monkeypatch):
    captured_request = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"response": "Oracle manages databases."}

    class FakeAsyncClient:
        def __init__(self, timeout):
            captured_request["timeout"] = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def post(self, url, json):
            captured_request["url"] = url
            captured_request["payload"] = json
            return FakeResponse()

    monkeypatch.setattr(generator.httpx, "AsyncClient", FakeAsyncClient)

    async def run_test():
        result = await generator.generate_answer(
            "What does Oracle manage?",
            "Oracle manages databases.",
        )

        assert result == "Oracle manages databases."

    asyncio.run(run_test())

    prompt = captured_request["payload"]["prompt"]

    assert "What does Oracle manage?" in prompt
    assert "Oracle manages databases." in prompt
    assert captured_request["payload"]["stream"] is False
    assert captured_request["payload"]["model"] == generator.MODEL_NAME


def test_generator_strips_answer_whitespace(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"response": "  Oracle database  "}

    class FakeAsyncClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def post(self, url, json):
            return FakeResponse()

    monkeypatch.setattr(generator.httpx, "AsyncClient", FakeAsyncClient)

    async def run_test():
        result = await generator.generate_answer(
            "What is Oracle?",
            "Oracle is a database.",
        )

        assert result == "Oracle database"

    asyncio.run(run_test())

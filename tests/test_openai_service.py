from decimal import Decimal
from unittest.mock import patch

import pytest
from openai.types.chat import ChatCompletion

from app.config import Config
from app.services.openai_service import OpenAIService


@pytest.mark.parametrize("details,expected", [
    ({}, "0.005250"),
    ({"prompt_tokens_details": {"cached_tokens": 1000}}, "0.004575"),
    ({"prompt_tokens_details": {"cached_tokens": 2000}}, "0.003900"),
])
def test_azure_request_and_cost(monkeypatch, details, expected):
    monkeypatch.setattr(Config, "AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com/")
    monkeypatch.setattr(Config, "AZURE_OPENAI_KEY", "test-key")
    monkeypatch.setattr(Config, "AZURE_OPENAI_DEPLOYMENT", "my-mini")
    monkeypatch.setattr(Config, "INPUT_USD_PER_MILLION", Decimal("1.5"))
    monkeypatch.setattr(Config, "CACHED_INPUT_USD_PER_MILLION", Decimal("0.825"))
    monkeypatch.setattr(Config, "OUTPUT_USD_PER_MILLION", Decimal("4.50"))
    with patch("app.services.openai_service.OpenAI") as client:
        create = client.return_value.chat.completions.create
        create.return_value = ChatCompletion(
            id="test", model="gpt-5.4-mini", created=0, object="chat.completion",
            choices=[{"index": 0, "message": {"role": "assistant", "content": "Answer"},
                      "finish_reason": "stop"}],
            usage={"prompt_tokens": 2000, "completion_tokens": 500, "total_tokens": 2500, **details},
        )
        history = [{"role": "user", "content": "Earlier question"}]
        answer, usage, cost = OpenAIService().generate_answer("Question", "Context", history)
        messages = create.call_args.kwargs["messages"]
        assert messages[1:-1] == history
        assert messages[-1]["content"].endswith("Question: Question")
        assert answer == "Answer"
        assert cost == Decimal(expected)
        assert usage["total_tokens"] == 2500
        assert create.call_args.kwargs["model"] == "my-mini"
        assert create.call_args.kwargs["max_completion_tokens"] == 4096
        assert client.call_args.kwargs["base_url"] == "https://example.openai.azure.com/openai/v1/"

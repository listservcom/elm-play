from types import SimpleNamespace

import pytest

from play import settings
from play.ask import applied_temperature, openai


def test_temperature_is_only_sent_where_the_apis_accept_it():
    assert applied_temperature("gpt-6-luna", "none", 0) == 0
    assert applied_temperature("gpt-6-luna", "low", 0) is None  # reasoning models refuse it
    assert (
        applied_temperature("claude-sonnet-5-5", "none", 0) is None
    )  # newer Claude models reject it
    assert applied_temperature("gpt-6-luna", "none", None) is None


def test_the_default_is_zero_and_it_can_be_left_out():
    assert settings.Extract().temperature == 0
    assert settings.Extract(temperature=None).temperature is None
    with pytest.raises(ValueError):
        settings.Extract(temperature=3)


class FakeOpenAI:
    sent: dict = {}

    def __init__(self, timeout=None, max_retries=None):
        self.responses = SimpleNamespace(create=self.create)

    def create(self, **kwargs):
        FakeOpenAI.sent = kwargs
        return SimpleNamespace(
            status="completed",
            output_text="{}",
            usage=SimpleNamespace(input_tokens=1, output_tokens=1),
            model_dump=lambda mode: {},
        )


@pytest.fixture
def fake_openai(monkeypatch):
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    return FakeOpenAI


def test_openai_gets_temperature_with_reasoning_none_stated_outright(fake_openai):
    openai.send("m", "i", "t", "none", [], True, temperature=0)
    assert fake_openai.sent["temperature"] == 0 and fake_openai.sent["reasoning"] == {
        "effort": "none"
    }


def test_openai_gets_no_temperature_when_reasoning_is_on_or_it_is_left_out(fake_openai):
    openai.send("m", "i", "t", "low", [], True, temperature=0)
    assert "temperature" not in fake_openai.sent and fake_openai.sent["reasoning"] == {
        "effort": "low"
    }
    openai.send("m", "i", "t", "none", [], True, temperature=None)
    assert "temperature" not in fake_openai.sent and "reasoning" not in fake_openai.sent

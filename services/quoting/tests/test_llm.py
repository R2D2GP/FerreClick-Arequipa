
import pytest

from services.quoting.llm.client import LLMClient


@pytest.mark.asyncio
async def test_llm_client_chat_success(mock_llm):
    result = await mock_llm.chat(
        [{"role": "user", "content": "test"}]
    )
    assert "CODO IPS" in result
    assert "TEE IPS" in result


@pytest.mark.asyncio
async def test_llm_client_clear_cache(mock_llm):
    mock_llm.clear_cache()
    result = await mock_llm.chat(
        [{"role": "user", "content": "test"}]
    )
    assert "CODO IPS" in result


def test_cost_tracker():
    client = LLMClient(api_key="test-key")
    tracker = client.cost_tracker
    tracker.track_input(100)
    tracker.track_output(50)
    tracker.track_cache_hit()
    tracker.track_cache_miss()

    assert tracker.input_tokens == 100
    assert tracker.output_tokens == 50
    assert tracker.cache_hits == 1
    assert tracker.cache_misses == 1
    assert tracker.get_total_cost() >= 0
    assert tracker.get_estimated_savings() >= 0


def test_cost_tracker_reset():
    client = LLMClient(api_key="test-key")
    tracker = client.cost_tracker
    tracker.track_input(500)
    tracker.reset()
    assert tracker.input_tokens == 0
    assert tracker.output_tokens == 0


def test_cost_tracker_summary():
    client = LLMClient(api_key="test-key")
    tracker = client.cost_tracker
    tracker.track_input(1000)
    tracker.track_output(200)
    summary = tracker.summary()
    assert summary["input_tokens"] == 1000
    assert summary["output_tokens"] == 200
    assert "total_cost" in summary
    assert "cache_hits" in summary

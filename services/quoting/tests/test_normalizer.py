import pytest


@pytest.mark.asyncio
async def test_normalize_success(test_normalizer):
    result = await test_normalizer.normalize(
        "Necesito 4 bolsones de codo IPS 1/2"
    )
    assert len(result) == 3
    assert result[0]["producto"] == "CODO IPS 1/2 X 90"
    assert result[0]["cantidad"] == 4
    assert result[0]["unidad"] == "BOLSON"
    assert result[1]["producto"] == "TEE IPS 3/4"
    assert result[1]["cantidad"] == 2
    assert result[1]["unidad"] == "BOLSITA"


@pytest.mark.asyncio
async def test_normalize_empty_text(test_normalizer):
    with pytest.raises(ValueError, match="no puede estar vacío"):
        await test_normalizer.normalize("")


@pytest.mark.asyncio
async def test_normalize_whitespace_text(test_normalizer):
    with pytest.raises(ValueError, match="no puede estar vacío"):
        await test_normalizer.normalize("   ")


@pytest.mark.asyncio
async def test_normalizer_load_prompt(test_normalizer):
    prompt = test_normalizer.load_prompt()
    assert len(prompt) > 100
    assert "Objetivo" in prompt or "Normalización" in prompt


def test_normalizer_parse_response(test_normalizer):
    raw = "CODO IPS 1/2 X 90 -> 4 BOLSON\nTEE IPS 3/4 -> 2 BOLSITA"
    result = test_normalizer._parse_response(raw)
    assert len(result) == 2
    assert result[0]["producto"] == "CODO IPS 1/2 X 90"
    assert result[0]["cantidad"] == 4
    assert result[0]["unidad"] == "BOLSON"


def test_normalizer_parse_empty(test_normalizer):
    result = test_normalizer._parse_response("")
    assert result == []


def test_normalizer_parse_unparseable(test_normalizer):
    result = test_normalizer._parse_response("some random text without arrows")
    assert result == []

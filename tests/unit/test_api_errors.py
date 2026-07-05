"""Error normalization: every non-2xx response becomes an ``ApiError``, a 401 is
distinguishable so state can route to re-auth, and transport failures are wrapped too."""

from __future__ import annotations

import httpx
import pytest
import respx

from reflex_mymind import api

BASE = api.API_BASE
TOKEN = "tok-123"


@respx.mock
async def test_non_2xx_raises_apierror_with_server_message():
    respx.get(f"{BASE}/v1/cards/1").mock(return_value=httpx.Response(500, json={"error": "boom"}))
    with pytest.raises(api.ApiError) as ei:
        await api.get_card(TOKEN, "1")
    assert ei.value.status_code == 500
    assert ei.value.message == "boom"
    assert ei.value.unauthorized is False


@respx.mock
async def test_401_is_distinguishable_for_reauth():
    respx.get(f"{BASE}/v1/cards/1").mock(
        return_value=httpx.Response(401, json={"error": "expired"})
    )
    with pytest.raises(api.ApiError) as ei:
        await api.get_card(TOKEN, "1")
    assert ei.value.unauthorized is True


@respx.mock
async def test_error_falls_back_to_body_text_without_error_key():
    respx.get(f"{BASE}/v1/cards/1").mock(return_value=httpx.Response(400, text="plain failure"))
    with pytest.raises(api.ApiError) as ei:
        await api.get_card(TOKEN, "1")
    assert "plain failure" in ei.value.message


@respx.mock
async def test_transport_failure_becomes_apierror_status_zero():
    respx.get(f"{BASE}/v1/graph/").mock(side_effect=httpx.ConnectError("down"))
    with pytest.raises(api.ApiError) as ei:
        await api.get_graph(TOKEN)
    assert ei.value.status_code == 0
    assert ei.value.unauthorized is False

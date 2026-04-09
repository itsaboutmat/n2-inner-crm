"""
Test 4: Settings & Channels API
Category: API endpoints / configuration
Rules tested:
  - PUT /settings stores key-value settings
  - GET /settings returns masked token (rule 11)
  - GET /settings returns other settings unmasked
  - POST /settings/channels adds a channel
  - GET /settings/channels lists channels
  - DELETE /settings/channels/{id} removes channel
  - DELETE /settings/channels/{id} returns 404 for unknown channel
  - Adding same channel twice is idempotent (on_conflict_do_nothing)
"""
import pytest


# ── PUT /settings ─────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_upsert_setting_polling_interval(client):
    resp = await client.put("/settings", json={"key": "polling_interval", "value": "10"})
    assert resp.status_code == 200
    assert resp.json()["ok"] is True


@pytest.mark.asyncio
async def test_upsert_setting_updates_existing(client):
    await client.put("/settings", json={"key": "aging_threshold_warning", "value": "4"})
    await client.put("/settings", json={"key": "aging_threshold_warning", "value": "8"})

    resp = await client.get("/settings")
    assert resp.json()["aging_threshold_warning"] == "8"


# ── GET /settings — token masked ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_settings_masks_slack_token(client):
    await client.put("/settings", json={"key": "slack_token", "value": "xoxp-abc123"})
    resp = await client.get("/settings")
    assert resp.status_code == 200
    assert resp.json()["slack_token"] == "***"


@pytest.mark.asyncio
async def test_get_settings_shows_polling_interval_plaintext(client):
    await client.put("/settings", json={"key": "polling_interval", "value": "15"})
    resp = await client.get("/settings")
    assert resp.json()["polling_interval"] == "15"


# ── POST /settings/channels ───────────────────────────────────────────────
@pytest.mark.asyncio
async def test_add_channel_returns_201(client):
    resp = await client.post("/settings/channels", json={
        "channel_id": "C001TEST", "channel_name": "suporte-n1",
    })
    assert resp.status_code == 201
    assert resp.json()["ok"] is True


@pytest.mark.asyncio
async def test_add_channel_idempotent(client):
    """Adding the same channel twice should not raise an error."""
    payload = {"channel_id": "C002TEST", "channel_name": "incidents"}
    r1 = await client.post("/settings/channels", json=payload)
    r2 = await client.post("/settings/channels", json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 201


# ── GET /settings/channels ───────────────────────────────────────────────
@pytest.mark.asyncio
async def test_list_channels(client):
    await client.post("/settings/channels", json={
        "channel_id": "C003TEST", "channel_name": "bugs",
    })
    resp = await client.get("/settings/channels")
    assert resp.status_code == 200
    ids = [c["channel_id"] for c in resp.json()]
    assert "C003TEST" in ids


# ── DELETE /settings/channels/{id} ───────────────────────────────────────
@pytest.mark.asyncio
async def test_remove_channel(client):
    await client.post("/settings/channels", json={
        "channel_id": "C004TEST", "channel_name": "to-delete",
    })
    resp = await client.delete("/settings/channels/C004TEST")
    assert resp.status_code == 200
    assert resp.json()["ok"] is True

    # Verify it's gone
    channels = await client.get("/settings/channels")
    ids = [c["channel_id"] for c in channels.json()]
    assert "C004TEST" not in ids


@pytest.mark.asyncio
async def test_remove_nonexistent_channel_returns_404(client):
    resp = await client.delete("/settings/channels/NONEXISTENT_CHAN")
    assert resp.status_code == 404

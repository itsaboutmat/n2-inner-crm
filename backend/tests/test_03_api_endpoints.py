"""
Phase 3 — Test 3: API Endpoints
Verifies: route responses, status codes, settings CRUD, channel management,
          file upload extension filter.
"""
import io
import pytest


# ── Tickets ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_tickets_empty(client):
    """Empty database returns empty list, not an error."""
    resp = await client.get("/tickets")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_list_tickets_filter_by_status(client):
    """Status filter returns only matching tickets."""
    await client.post("/tickets/manual", json={"channel_name": "c", "author_name": "A", "message_text": "m1"})
    await client.post("/tickets/manual", json={"channel_name": "c", "author_name": "B", "message_text": "m2"})
    tid2 = (await client.post("/tickets/manual", json={"channel_name": "c", "author_name": "C", "message_text": "m3"})).json()["id"]

    # Move ticket 3 to a different status
    await client.patch(f"/tickets/{tid2}/move", json={"to_status": "aguardando_time_tecnico", "send_slack": False})

    resp = await client.get("/tickets?status=aberto")
    assert resp.status_code == 200
    statuses = [t["status"] for t in resp.json()]
    assert all(s == "aberto" for s in statuses)

    resp2 = await client.get("/tickets?status=aguardando_time_tecnico")
    assert len(resp2.json()) == 1


@pytest.mark.asyncio
async def test_get_ticket_detail(client):
    """Ticket detail endpoint returns full ticket with log entries."""
    resp = await client.post("/tickets/manual", json={"channel_name": "cs", "author_name": "N1", "message_text": "detail test"})
    tid = resp.json()["id"]

    detail = await client.get(f"/tickets/{tid}")
    assert detail.status_code == 200
    data = detail.json()
    assert data["id"] == tid
    assert "logs" in data
    assert isinstance(data["logs"], list)


# ── Settings ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_settings_get_empty(client):
    """Settings endpoint returns dict (may be empty)."""
    resp = await client.get("/settings")
    assert resp.status_code == 200
    assert isinstance(resp.json(), dict)


@pytest.mark.asyncio
async def test_settings_upsert_and_read(client):
    """Setting can be written and read back (non-sensitive key)."""
    await client.put("/settings", json={"key": "polling_interval", "value": "10"})
    resp = await client.get("/settings")
    assert resp.json().get("polling_interval") == "10"


@pytest.mark.asyncio
async def test_settings_slack_token_is_masked(client):
    """Slack token is stored but returned masked in GET /settings."""
    await client.put("/settings", json={"key": "slack_token", "value": "xoxp-supersecret"})
    resp = await client.get("/settings")
    val = resp.json().get("slack_token")
    assert val == "***", f"Expected masked value, got: {val!r}"


@pytest.mark.asyncio
async def test_settings_upsert_is_idempotent(client):
    """Upserting the same key twice keeps the latest value."""
    await client.put("/settings", json={"key": "polling_interval", "value": "5"})
    await client.put("/settings", json={"key": "polling_interval", "value": "15"})
    resp = await client.get("/settings")
    assert resp.json()["polling_interval"] == "15"


# ── Channels ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_add_and_list_channel(client):
    """Adding a channel makes it appear in the list."""
    await client.post("/settings/channels", json={"channel_id": "C001", "channel_name": "suporte"})
    resp = await client.get("/settings/channels")
    assert resp.status_code == 200
    ids = [c["channel_id"] for c in resp.json()]
    assert "C001" in ids


@pytest.mark.asyncio
async def test_add_channel_duplicate_ignored(client):
    """Adding the same channel_id twice does not create duplicates."""
    await client.post("/settings/channels", json={"channel_id": "C001", "channel_name": "suporte"})
    await client.post("/settings/channels", json={"channel_id": "C001", "channel_name": "suporte-alt"})
    resp = await client.get("/settings/channels")
    matching = [c for c in resp.json() if c["channel_id"] == "C001"]
    assert len(matching) == 1


@pytest.mark.asyncio
async def test_remove_channel(client):
    """Removing a channel removes it from the list."""
    await client.post("/settings/channels", json={"channel_id": "C002", "channel_name": "cs"})
    await client.delete("/settings/channels/C002")
    resp = await client.get("/settings/channels")
    ids = [c["channel_id"] for c in resp.json()]
    assert "C002" not in ids


@pytest.mark.asyncio
async def test_remove_nonexistent_channel_404(client):
    """Removing a channel that doesn't exist returns 404."""
    resp = await client.delete("/settings/channels/C_DOESNT_EXIST")
    assert resp.status_code == 404


# ── File upload ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_upload_valid_extension(client):
    """Uploading a .png file is accepted."""
    content = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)
    resp = await client.post(
        "/slack/upload",
        files={"file": ("image.png", content, "image/png")},
    )
    assert resp.status_code == 200
    assert resp.json()["original_name"] == "image.png"


@pytest.mark.asyncio
async def test_upload_invalid_extension_rejected(client):
    """Uploading a .exe file is rejected with 400."""
    content = io.BytesIO(b"MZ" + b"\x00" * 10)
    resp = await client.post(
        "/slack/upload",
        files={"file": ("malware.exe", content, "application/octet-stream")},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_upload_pdf_accepted(client):
    """Uploading a .pdf file is accepted."""
    content = io.BytesIO(b"%PDF-1.4 fake")
    resp = await client.post(
        "/slack/upload",
        files={"file": ("doc.pdf", content, "application/pdf")},
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Root endpoint is alive."""
    resp = await client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

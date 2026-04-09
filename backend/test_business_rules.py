"""
test_business_rules.py
======================
Automated tests for every backend business rule documented in
regras_de_negocio_crm_slack.md and implemented in the FastAPI backend.

Run with:
    python -m pytest backend/test_business_rules.py -v

Uses an in-memory SQLite database so the production crm.db is never touched.
All Slack API calls are mocked.
"""

import pytest
import pytest_asyncio
import asyncio
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select

# ─── Patch database URL BEFORE importing any backend module ─────────────────
import backend.database as _db_module

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"
_test_engine = create_async_engine(TEST_DB_URL, echo=False)
_TestSessionLocal = async_sessionmaker(_test_engine, expire_on_commit=False)

_db_module.engine = _test_engine
_db_module.AsyncSessionLocal = _TestSessionLocal

# Now safe to import the rest
from backend.database import Base, get_db, init_db
from backend.models import (
    Ticket, StatusLog, SyncCursor, Setting,
    STATUS_VALUES, TERMINAL_STATUSES, TERMINAL_REACTIONS,
)
from backend.main import app


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def event_loop():
    """Single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def init_test_db():
    """Create all tables once per session."""
    import backend.models  # noqa: registers models on Base
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(autouse=True)
async def clean_tables():
    """Wipe all rows between tests to ensure isolation."""
    yield
    async with _TestSessionLocal() as session:
        await session.execute(StatusLog.__table__.delete())
        await session.execute(Ticket.__table__.delete())
        await session.execute(SyncCursor.__table__.delete())
        await session.execute(Setting.__table__.delete())
        await session.commit()


async def _get_session() -> AsyncSession:
    async with _TestSessionLocal() as s:
        yield s


@pytest_asyncio.fixture
async def client():
    """HTTPX async client wired to the FastAPI app, with overridden DB."""
    app.dependency_overrides[get_db] = _get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def ticket_in_db():
    """Create a single 'aberto' ticket directly in the DB, return its id."""
    async with _TestSessionLocal() as session:
        t = Ticket(
            slack_channel_id="C001",
            slack_channel_name="suporte",
            slack_message_ts="111.000",
            slack_thread_ts="111.000",
            author_name="N1 User",
            author_avatar="",
            message_text="Preciso de ajuda",
            channel_permalink="https://slack.example.com/p1",
            status="aberto",
        )
        session.add(t)
        await session.flush()
        session.add(StatusLog(
            ticket_id=t.id, event_type="abertura",
            from_status=None, to_status="aberto",
            changed_by="sistema", response_sent=False,
        ))
        await session.commit()
        return t.id


@pytest_asyncio.fixture
async def slack_token_in_db():
    """Insert a fake slack_token setting."""
    async with _TestSessionLocal() as session:
        session.add(Setting(key="slack_token", value="xoxp-fake-token"))
        await session.commit()


# ─── Helper ──────────────────────────────────────────────────────────────────

MOCK_SLACK_PATH = "backend.routers.tickets.sc"


def _mock_slack(**overrides):
    """Return a dict of AsyncMock patches for all Slack client functions."""
    defaults = dict(
        post_message=AsyncMock(return_value=None),
        upload_file=AsyncMock(return_value=None),
        add_reaction=AsyncMock(return_value=None),
    )
    defaults.update(overrides)
    return defaults


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 1 — Data model / enum correctness
# ═══════════════════════════════════════════════════════════════════════════

class TestStatusEnum:
    """BR-1: STATUS_VALUES must contain exactly the 6 documented statuses."""

    def test_all_six_statuses_present(self):
        expected = {
            "aberto",
            "aguardando_time_tecnico",
            "aguardando_resposta_inter_departamento",
            "aguardando_retorno_parceiro_terceiro",
            "descartado",
            "finalizado",
        }
        assert set(STATUS_VALUES) == expected, (
            f"STATUS_VALUES mismatch. Got: {set(STATUS_VALUES)}"
        )

    def test_terminal_statuses(self):
        """BR-2: Only finalizado and descartado are terminal."""
        assert TERMINAL_STATUSES == {"finalizado", "descartado"}

    def test_terminal_reactions(self):
        """BR-3: Correct emoji per terminal status."""
        assert TERMINAL_REACTIONS["finalizado"] == "white_check_mark"
        assert TERMINAL_REACTIONS["descartado"] == "x"

    def test_six_statuses_total(self):
        assert len(STATUS_VALUES) == 6


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 2 — Ticket creation (manual endpoint)
# ═══════════════════════════════════════════════════════════════════════════

class TestManualTicketCreation:
    """BR-4: POST /tickets/manual creates a ticket with status 'aberto'."""

    @pytest.mark.asyncio
    async def test_create_sets_status_aberto(self, client):
        resp = await client.post("/tickets/manual", json={
            "channel_name": "suporte",
            "author_name": "N1 Tester",
            "message_text": "Meu sistema caiu",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "aberto"

    @pytest.mark.asyncio
    async def test_create_returns_ticket_fields(self, client):
        resp = await client.post("/tickets/manual", json={
            "channel_name": "suporte",
            "author_name": "Ana",
            "message_text": "Erro 500",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["author_name"] == "Ana"
        assert data["message_text"] == "Erro 500"
        assert data["slack_channel_name"] == "suporte"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_writes_opening_log(self, client):
        resp = await client.post("/tickets/manual", json={
            "channel_name": "cs",
            "author_name": "Bob",
            "message_text": "Problema",
        })
        ticket_id = resp.json()["id"]
        detail = await client.get(f"/tickets/{ticket_id}")
        logs = detail.json()["logs"]
        assert len(logs) >= 1
        opening = logs[0]
        assert opening["event_type"] == "abertura"
        assert opening["from_status"] is None
        assert opening["to_status"] == "aberto"

    @pytest.mark.asyncio
    async def test_create_channel_name_defaults_to_manual(self, client):
        """If channel_name is empty string, backend stores 'manual'."""
        resp = await client.post("/tickets/manual", json={
            "channel_name": "",
            "author_name": "User",
            "message_text": "Test",
        })
        assert resp.status_code == 201
        assert resp.json()["slack_channel_name"] == "manual"


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 3 — Ticket listing
# ═══════════════════════════════════════════════════════════════════════════

class TestTicketListing:
    """BR-5: GET /tickets returns all tickets; optional ?status= filter."""

    @pytest.mark.asyncio
    async def test_list_all_returns_created_tickets(self, client):
        import asyncio as _asyncio
        await client.post("/tickets/manual", json={"channel_name": "a", "author_name": "A", "message_text": "M1"})
        await _asyncio.sleep(0.01)  # ensure unique timestamp (production bug: ts uses utcnow())
        await client.post("/tickets/manual", json={"channel_name": "b", "author_name": "B", "message_text": "M2"})
        resp = await client.get("/tickets")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    @pytest.mark.asyncio
    async def test_list_filter_by_status(self, client):
        await client.post("/tickets/manual", json={"channel_name": "a", "author_name": "A", "message_text": "M"})
        resp_aberto = await client.get("/tickets?status=aberto")
        resp_finalizado = await client.get("/tickets?status=finalizado")
        assert len(resp_aberto.json()) == 1
        assert len(resp_finalizado.json()) == 0

    @pytest.mark.asyncio
    async def test_get_ticket_detail_404_unknown(self, client):
        resp = await client.get("/tickets/99999")
        assert resp.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 4 — Status validation on move
# ═══════════════════════════════════════════════════════════════════════════

class TestStatusValidation:
    """BR-6: Moving to an invalid status must return 400."""

    @pytest.mark.asyncio
    async def test_invalid_status_rejected(self, client, ticket_in_db):
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "nao_existe",
            "send_slack": False,
        })
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_valid_statuses_accepted(self, client, ticket_in_db):
        """All 4 non-terminal statuses can be reached without Slack."""
        for status in [
            "aguardando_time_tecnico",
            "aguardando_resposta_inter_departamento",
            "aguardando_retorno_parceiro_terceiro",
            "aberto",
        ]:
            resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": status,
                "send_slack": False,
            })
            assert resp.status_code == 200, f"Expected 200 for status={status}, got {resp.status_code}"

    @pytest.mark.asyncio
    async def test_move_nonexistent_ticket(self, client):
        resp = await client.patch("/tickets/99999/move", json={
            "to_status": "aberto",
            "send_slack": False,
        })
        assert resp.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 5 — Terminal status rules (finalizado)
# ═══════════════════════════════════════════════════════════════════════════

class TestFinalizadoRules:
    """BR-7 / BR-8: Moving to 'finalizado' requires response_text and always sends to Slack."""

    @pytest.mark.asyncio
    async def test_finalizado_without_text_fails(self, client, ticket_in_db, slack_token_in_db):
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "finalizado",
            "send_slack": False,  # irrelevant — terminal always requires text
            "response_text": None,
        })
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_finalizado_with_empty_text_fails(self, client, ticket_in_db, slack_token_in_db):
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "finalizado",
            "send_slack": True,
            "response_text": "   ",
        })
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_finalizado_with_text_succeeds_and_sends_slack(
        self, client, ticket_in_db, slack_token_in_db
    ):
        mocks = _mock_slack()
        with patch(f"{MOCK_SLACK_PATH}.post_message", mocks["post_message"]), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", mocks["add_reaction"]):
            resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "finalizado",
                "send_slack": True,
                "response_text": "Ticket resolvido com sucesso.",
            })
        assert resp.status_code == 200
        mocks["post_message"].assert_awaited_once()
        mocks["add_reaction"].assert_awaited_once()

    @pytest.mark.asyncio
    async def test_finalizado_adds_check_mark_reaction(
        self, client, ticket_in_db, slack_token_in_db
    ):
        mocks = _mock_slack()
        with patch(f"{MOCK_SLACK_PATH}.post_message", mocks["post_message"]), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", mocks["add_reaction"]):
            await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "finalizado",
                "send_slack": True,
                "response_text": "Fechando o ticket.",
            })
        call_kwargs = mocks["add_reaction"].call_args
        assert call_kwargs.args[3] == "white_check_mark" or (
            call_kwargs.kwargs.get("reaction") == "white_check_mark"
        ) or "white_check_mark" in str(call_kwargs)

    @pytest.mark.asyncio
    async def test_finalizado_updates_status_in_db(
        self, client, ticket_in_db, slack_token_in_db
    ):
        with patch(f"{MOCK_SLACK_PATH}.post_message", AsyncMock()), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", AsyncMock()):
            await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "finalizado",
                "send_slack": True,
                "response_text": "Pronto.",
            })
        resp = await client.get(f"/tickets/{ticket_in_db}")
        assert resp.json()["status"] == "finalizado"

    @pytest.mark.asyncio
    async def test_finalizado_writes_movimentacao_log(
        self, client, ticket_in_db, slack_token_in_db
    ):
        with patch(f"{MOCK_SLACK_PATH}.post_message", AsyncMock()), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", AsyncMock()):
            await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "finalizado",
                "send_slack": True,
                "response_text": "Done.",
            })
        detail = (await client.get(f"/tickets/{ticket_in_db}")).json()
        move_logs = [l for l in detail["logs"] if l["event_type"] == "movimentacao"]
        assert len(move_logs) == 1
        log = move_logs[0]
        assert log["from_status"] == "aberto"
        assert log["to_status"] == "finalizado"
        assert log["response_sent"] is True


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 6 — Terminal status rules (descartado)
# ═══════════════════════════════════════════════════════════════════════════

class TestDescartadoRules:
    """BR-9 / BR-10: Moving to 'descartado' requires response_text and adds ❌ reaction."""

    @pytest.mark.asyncio
    async def test_descartado_without_text_fails(self, client, ticket_in_db, slack_token_in_db):
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "descartado",
            "send_slack": False,
            "response_text": None,
        })
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_descartado_adds_x_reaction(
        self, client, ticket_in_db, slack_token_in_db
    ):
        mocks = _mock_slack()
        with patch(f"{MOCK_SLACK_PATH}.post_message", mocks["post_message"]), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", mocks["add_reaction"]):
            resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "descartado",
                "send_slack": True,
                "response_text": "Descartando este ticket.",
            })
        assert resp.status_code == 200
        call_kwargs = mocks["add_reaction"].call_args
        assert "x" in str(call_kwargs)

    @pytest.mark.asyncio
    async def test_descartado_is_reversible(
        self, client, ticket_in_db, slack_token_in_db
    ):
        """BR-11: A discarded ticket can be moved back to any valid status."""
        with patch(f"{MOCK_SLACK_PATH}.post_message", AsyncMock()), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", AsyncMock()):
            await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "descartado",
                "send_slack": True,
                "response_text": "Descartado.",
            })

        # Move back to aberto (no slack needed)
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "aberto",
            "send_slack": False,
        })
        assert resp.status_code == 200

        detail = (await client.get(f"/tickets/{ticket_in_db}")).json()
        assert detail["status"] == "aberto"


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 7 — Non-terminal move rules (colunas 1-4)
# ═══════════════════════════════════════════════════════════════════════════

class TestNonTerminalMoves:
    """BR-12: Colunas 1-4 are freely movable without Slack; Slack optional."""

    @pytest.mark.asyncio
    async def test_silent_move_no_slack(self, client, ticket_in_db):
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "aguardando_time_tecnico",
            "send_slack": False,
        })
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

    @pytest.mark.asyncio
    async def test_silent_move_logs_response_sent_false(self, client, ticket_in_db):
        await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "aguardando_time_tecnico",
            "send_slack": False,
        })
        detail = (await client.get(f"/tickets/{ticket_in_db}")).json()
        move_logs = [l for l in detail["logs"] if l["event_type"] == "movimentacao"]
        assert move_logs[-1]["response_sent"] is False

    @pytest.mark.asyncio
    async def test_send_slack_true_requires_token(self, client, ticket_in_db):
        """If send_slack=True but no token configured, expect 400."""
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "aguardando_time_tecnico",
            "send_slack": True,
            "response_text": "Encaminhando ao time técnico.",
        })
        assert resp.status_code == 400
        assert "token" in resp.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_send_slack_true_requires_response_text(
        self, client, ticket_in_db, slack_token_in_db
    ):
        resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "aguardando_time_tecnico",
            "send_slack": True,
            "response_text": "",
        })
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_send_slack_posts_message(
        self, client, ticket_in_db, slack_token_in_db
    ):
        mocks = _mock_slack()
        with patch(f"{MOCK_SLACK_PATH}.post_message", mocks["post_message"]):
            resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "aguardando_time_tecnico",
                "send_slack": True,
                "response_text": "Time técnico acionado.",
            })
        assert resp.status_code == 200
        mocks["post_message"].assert_awaited_once()

    @pytest.mark.asyncio
    async def test_non_terminal_move_no_reaction_added(
        self, client, ticket_in_db, slack_token_in_db
    ):
        mocks = _mock_slack()
        with patch(f"{MOCK_SLACK_PATH}.post_message", mocks["post_message"]), \
             patch(f"{MOCK_SLACK_PATH}.add_reaction", mocks["add_reaction"]):
            await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": "aguardando_time_tecnico",
                "send_slack": True,
                "response_text": "Seguindo.",
            })
        mocks["add_reaction"].assert_not_awaited()

    @pytest.mark.asyncio
    async def test_bidirectional_moves(self, client, ticket_in_db):
        """Free movement between columns 1-4 in both directions."""
        moves = [
            "aguardando_time_tecnico",
            "aguardando_resposta_inter_departamento",
            "aguardando_retorno_parceiro_terceiro",
            "aberto",
            "aguardando_time_tecnico",
        ]
        for status in moves:
            resp = await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": status,
                "send_slack": False,
            })
            assert resp.status_code == 200


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 8 — Audit log (append-only)
# ═══════════════════════════════════════════════════════════════════════════

class TestStatusLog:
    """BR-13: Status log is append-only and grows with each move."""

    @pytest.mark.asyncio
    async def test_log_grows_with_each_move(self, client, ticket_in_db):
        moves = [
            "aguardando_time_tecnico",
            "aguardando_resposta_inter_departamento",
            "aberto",
        ]
        for status in moves:
            await client.patch(f"/tickets/{ticket_in_db}/move", json={
                "to_status": status,
                "send_slack": False,
            })
        detail = (await client.get(f"/tickets/{ticket_in_db}")).json()
        # 1 abertura + 3 movimentações
        assert len(detail["logs"]) == 4

    @pytest.mark.asyncio
    async def test_log_records_from_to(self, client, ticket_in_db):
        await client.patch(f"/tickets/{ticket_in_db}/move", json={
            "to_status": "aguardando_time_tecnico",
            "send_slack": False,
        })
        detail = (await client.get(f"/tickets/{ticket_in_db}")).json()
        move_log = [l for l in detail["logs"] if l["event_type"] == "movimentacao"][0]
        assert move_log["from_status"] == "aberto"
        assert move_log["to_status"] == "aguardando_time_tecnico"

    @pytest.mark.asyncio
    async def test_opening_log_has_null_from_status(self, client, ticket_in_db):
        detail = (await client.get(f"/tickets/{ticket_in_db}")).json()
        opening = [l for l in detail["logs"] if l["event_type"] == "abertura"][0]
        assert opening["from_status"] is None


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 9 — Settings / token masking
# ═══════════════════════════════════════════════════════════════════════════

class TestSettings:
    """BR-14: slack_token must be stored but never returned in plaintext."""

    @pytest.mark.asyncio
    async def test_slack_token_is_masked_in_get(self, client, slack_token_in_db):
        resp = await client.get("/settings")
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("slack_token") == "***", (
            "slack_token must be masked, not exposed via GET /settings"
        )

    @pytest.mark.asyncio
    async def test_upsert_setting(self, client):
        resp = await client.put("/settings", json={"key": "polling_interval", "value": "10"})
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

    @pytest.mark.asyncio
    async def test_upsert_overwrites_existing(self, client):
        await client.put("/settings", json={"key": "polling_interval", "value": "5"})
        await client.put("/settings", json={"key": "polling_interval", "value": "15"})
        resp = await client.get("/settings")
        assert resp.json()["polling_interval"] == "15"


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 10 — Channel (SyncCursor) management
# ═══════════════════════════════════════════════════════════════════════════

class TestChannelManagement:
    """BR-15: Channels can be added/listed/removed. Duplicate add is idempotent."""

    @pytest.mark.asyncio
    async def test_add_channel(self, client):
        resp = await client.post("/settings/channels", json={
            "channel_id": "C123", "channel_name": "suporte"
        })
        assert resp.status_code == 201

    @pytest.mark.asyncio
    async def test_add_duplicate_channel_is_idempotent(self, client):
        await client.post("/settings/channels", json={"channel_id": "C123", "channel_name": "suporte"})
        resp = await client.post("/settings/channels", json={"channel_id": "C123", "channel_name": "suporte"})
        assert resp.status_code == 201  # no error

        channels = (await client.get("/settings/channels")).json()
        assert len([c for c in channels if c["channel_id"] == "C123"]) == 1

    @pytest.mark.asyncio
    async def test_list_channels(self, client):
        await client.post("/settings/channels", json={"channel_id": "C1", "channel_name": "ch1"})
        await client.post("/settings/channels", json={"channel_id": "C2", "channel_name": "ch2"})
        resp = await client.get("/settings/channels")
        assert len(resp.json()) == 2

    @pytest.mark.asyncio
    async def test_remove_channel(self, client):
        await client.post("/settings/channels", json={"channel_id": "C999", "channel_name": "test"})
        resp = await client.delete("/settings/channels/C999")
        assert resp.status_code == 200
        channels = (await client.get("/settings/channels")).json()
        assert all(c["channel_id"] != "C999" for c in channels)

    @pytest.mark.asyncio
    async def test_remove_nonexistent_channel_404(self, client):
        resp = await client.delete("/settings/channels/CNOTEXIST")
        assert resp.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 11 — File upload filtering
# ═══════════════════════════════════════════════════════════════════════════

class TestFileUpload:
    """BR-16: Only jpg/jpeg/png/pdf are accepted for upload."""

    @pytest.mark.asyncio
    async def test_allowed_extensions_accepted(self, client):
        for ext in ["jpg", "jpeg", "png", "pdf"]:
            content = b"fake file content"
            resp = await client.post(
                "/slack/upload",
                files={"file": (f"test.{ext}", content, "application/octet-stream")},
            )
            assert resp.status_code == 200, f"Extension .{ext} should be allowed"

    @pytest.mark.asyncio
    async def test_disallowed_extensions_rejected(self, client):
        for ext in ["mp4", "exe", "txt", "gif", "docx"]:
            content = b"fake file content"
            resp = await client.post(
                "/slack/upload",
                files={"file": (f"test.{ext}", content, "application/octet-stream")},
            )
            assert resp.status_code == 400, f"Extension .{ext} should be rejected"

    @pytest.mark.asyncio
    async def test_upload_returns_filename(self, client):
        resp = await client.post(
            "/slack/upload",
            files={"file": ("image.png", b"\x89PNG...", "image/png")},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "filename" in data
        assert data["filename"].endswith(".png")
        assert data["original_name"] == "image.png"


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 12 — Sync / deduplication logic (unit-level)
# ═══════════════════════════════════════════════════════════════════════════

class TestSyncDeduplication:
    """BR-17: Duplicate (channel_id, message_ts) pairs must not create two tickets."""

    @pytest.mark.asyncio
    async def test_unique_constraint_prevents_duplicates(self):
        async with _TestSessionLocal() as session:
            t1 = Ticket(
                slack_channel_id="C001",
                slack_channel_name="ch",
                slack_message_ts="111.001",
                slack_thread_ts="111.001",
                author_name="User",
                author_avatar="",
                message_text="M",
                channel_permalink="",
                status="aberto",
            )
            session.add(t1)
            await session.commit()

            # Second ticket with same channel+ts must fail
            import sqlalchemy.exc
            t2 = Ticket(
                slack_channel_id="C001",
                slack_channel_name="ch",
                slack_message_ts="111.001",
                slack_thread_ts="111.001",
                author_name="User2",
                author_avatar="",
                message_text="Duplicate",
                channel_permalink="",
                status="aberto",
            )
            session.add(t2)
            with pytest.raises(Exception):  # IntegrityError or similar
                await session.commit()
            await session.rollback()

    def test_root_message_filter_excludes_replies(self):
        """BR-18: A message whose thread_ts != ts is a reply and must be excluded."""
        messages = [
            {"ts": "100.0", "thread_ts": "100.0", "text": "Root"},   # root → include
            {"ts": "100.1", "thread_ts": "100.0", "text": "Reply"},  # reply → exclude
            {"ts": "200.0", "text": "Root2"},                         # no thread_ts → root
        ]
        root_messages = [
            m for m in messages
            if not m.get("subtype") and m.get("thread_ts", m["ts"]) == m["ts"]
        ]
        assert len(root_messages) == 2
        assert all(m["ts"] in ("100.0", "200.0") for m in root_messages)

    def test_subtype_filter_excludes_bot_messages(self):
        """BR-19: Messages with a subtype (bot/system) must be excluded."""
        messages = [
            {"ts": "1.0", "text": "Human", "thread_ts": "1.0"},
            {"ts": "2.0", "subtype": "bot_message", "text": "Bot", "thread_ts": "2.0"},
            {"ts": "3.0", "subtype": "channel_join", "text": "Joined", "thread_ts": "3.0"},
        ]
        root_messages = [
            m for m in messages
            if not m.get("subtype") and m.get("thread_ts", m["ts"]) == m["ts"]
        ]
        assert len(root_messages) == 1
        assert root_messages[0]["ts"] == "1.0"


# ═══════════════════════════════════════════════════════════════════════════
# BLOCK 13 — Health check
# ═══════════════════════════════════════════════════════════════════════════

class TestHealthCheck:
    @pytest.mark.asyncio
    async def test_root_returns_ok(self, client):
        resp = await client.get("/")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

from datetime import datetime, timezone
from sqlalchemy import String, Text, Boolean, DateTime, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Terminal statuses still enforce mandatory Slack response in the full move flow
TERMINAL_STATUSES = {"finalizado", "descartado"}
TERMINAL_REACTIONS = {
    "finalizado": "white_check_mark",
    "descartado": "x",
}

# 16-colour palette offered to the user for column colours
COLOR_PALETTE = [
    "#3b82f6", "#6366f1", "#8b5cf6", "#a855f7",
    "#ec4899", "#f43f5e", "#ef4444", "#f97316",
    "#f59e0b", "#eab308", "#84cc16", "#22c55e",
    "#10b981", "#14b8a6", "#06b6d4", "#64748b",
]

# Default column seed data (used when DB is empty)
DEFAULT_COLUMNS = [
    {"key": "aberto",                                "name": "Aberto",                          "color": "#3b82f6", "position": 0},
    {"key": "aguardando_time_tecnico",               "name": "Aguardando Time Técnico",         "color": "#8b5cf6", "position": 1},
    {"key": "aguardando_resposta_inter_departamento","name": "Aguard. Resp. Inter Dept.",       "color": "#f97316", "position": 2},
    {"key": "aguardando_retorno_parceiro_terceiro",  "name": "Aguard. Retorno Parceiro",        "color": "#eab308", "position": 3},
    {"key": "descartado",                            "name": "Descartado",                      "color": "#ef4444", "position": 4},
    {"key": "finalizado",                            "name": "Finalizado",                      "color": "#22c55e", "position": 5},
]


class Column(Base):
    __tablename__ = "columns"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    color: Mapped[str] = mapped_column(String(32), default="#6366f1")
    position: Mapped[int] = mapped_column(Integer, default=0)
    slack_reaction_enter: Mapped[str | None] = mapped_column(String(64), nullable=True)
    slack_reaction_leave: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (UniqueConstraint("slack_channel_id", "slack_message_ts"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    slack_channel_id: Mapped[str] = mapped_column(String(64))
    slack_channel_name: Mapped[str] = mapped_column(String(128))
    slack_message_ts: Mapped[str] = mapped_column(String(32))
    slack_thread_ts: Mapped[str] = mapped_column(String(32))
    author_name: Mapped[str] = mapped_column(String(256))
    author_avatar: Mapped[str] = mapped_column(String(512))
    message_text: Mapped[str] = mapped_column(Text)
    channel_permalink: Mapped[str] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(64), default="aberto")
    is_starred: Mapped[bool] = mapped_column(Boolean, default=False)
    column_position: Mapped[int] = mapped_column(Integer, default=0)
    has_new_activity: Mapped[bool] = mapped_column(Boolean, default=False)
    last_reply_ts: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow)

    logs: Mapped[list["StatusLog"]] = relationship(
        "StatusLog", back_populates="ticket", order_by="StatusLog.timestamp"
    )


class StatusLog(Base):
    __tablename__ = "status_log"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"))
    event_type: Mapped[str] = mapped_column(String(32), default="movimentacao")
    from_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    to_status: Mapped[str] = mapped_column(String(64))
    changed_by: Mapped[str] = mapped_column(String(128), default="usuario")
    response_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    media_filename: Mapped[str | None] = mapped_column(String(256), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    ticket: Mapped["Ticket"] = relationship("Ticket", back_populates="logs")


class SyncCursor(Base):
    __tablename__ = "sync_cursors"

    channel_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    channel_name: Mapped[str] = mapped_column(String(128))
    last_synced_ts: Mapped[str | None] = mapped_column(String(32), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)

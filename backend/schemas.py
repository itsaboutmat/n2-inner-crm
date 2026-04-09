from datetime import datetime
from pydantic import BaseModel


class StatusLogOut(BaseModel):
    id: int
    event_type: str
    from_status: str | None
    to_status: str
    changed_by: str
    response_sent: bool
    response_text: str | None
    media_filename: str | None
    timestamp: datetime
    model_config = {"from_attributes": True}


class TicketOut(BaseModel):
    id: int
    slack_channel_id: str
    slack_channel_name: str
    slack_message_ts: str
    author_name: str
    author_avatar: str
    message_text: str
    channel_permalink: str
    status: str
    is_starred: bool
    column_position: int
    has_new_activity: bool
    last_reply_ts: str | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class TicketDetail(TicketOut):
    logs: list[StatusLogOut] = []


class MoveRequest(BaseModel):
    to_status: str
    send_slack: bool = False
    response_text: str | None = None
    media_filenames: list[str] = []


class QuickMoveRequest(BaseModel):
    to_status: str
    from_status: str
    column_position: int = 0


class ConfirmMoveRequest(BaseModel):
    from_status: str
    to_status: str
    moved_at: str   # ISO-8601 datetime string


class StarRequest(BaseModel):
    is_starred: bool


class PositionItem(BaseModel):
    id: int
    column_position: int


class SendSlackRequest(BaseModel):
    text: str
    media_filenames: list[str] = []


class SettingIn(BaseModel):
    key: str
    value: str


class ChannelIn(BaseModel):
    channel_id: str
    channel_name: str


class ChannelOut(BaseModel):
    channel_id: str
    channel_name: str
    last_synced_ts: str | None
    last_synced_at: datetime | None
    model_config = {"from_attributes": True}


class SyncStatus(BaseModel):
    last_synced_at: datetime | None
    error: str | None


class CreateTicketRequest(BaseModel):
    channel_name: str
    author_name: str
    message_text: str


class FileAttachment(BaseModel):
    id: str
    name: str
    mimetype: str
    size: int
    proxy_url: str


class ThreadMessageOut(BaseModel):
    ts: str
    author_name: str
    author_avatar: str
    text: str
    is_root: bool
    files: list[FileAttachment] = []


class ColumnOut(BaseModel):
    id: int
    key: str
    name: str
    color: str
    position: int
    slack_reaction_enter: str | None
    slack_reaction_leave: str | None
    model_config = {"from_attributes": True}


class ColumnCreate(BaseModel):
    name: str
    color: str = "#6366f1"
    slack_reaction_enter: str | None = None
    slack_reaction_leave: str | None = None


class ColumnUpdate(BaseModel):
    name: str | None = None
    color: str | None = None
    position: int | None = None
    slack_reaction_enter: str | None = None
    slack_reaction_leave: str | None = None

from datetime import datetime

from pydantic import BaseModel, Field, constr, validator


class SessionCreate(BaseModel):
    title: constr(strip_whitespace=True, max_length=255) | None = None

    @validator("title")
    def title_validation(cls, v):
        """Validate title doesn't contain suspicious patterns."""
        if v and len(v.strip()) == 0:
            raise ValueError("Title cannot be empty or whitespace only")
        if v and any(char in v for char in ["\x00", "\r", "\n"]):
            raise ValueError("Title contains invalid characters")
        if v and v.startswith((" ", "\t")):
            raise ValueError("Title cannot start with whitespace")
        return v


class SessionResponse(BaseModel):
    id: str
    title: str | None = None
    status: str
    summary: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class MessageHistoryItem(BaseModel):
    id: str
    sender: str
    role: str
    content: str
    content_type: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class MessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)

    @validator("content")
    def content_validation(cls, v):
        """Validate message content for security."""
        if not v or len(v.strip()) == 0:
            raise ValueError("Message content cannot be empty")
        if any(char in v for char in ["\x00", "\x01", "\x02", "\x03"]):
            raise ValueError("Message contains invalid control characters")
        if len(v) > 10000:
            raise ValueError("Message content exceeds maximum length of 10000 characters")
        return v


class ActiveSessionInfo(BaseModel):
    user_id: str | None = None
    session_id: str | None = None
    status: str | None = None
    created_at: str | None = None
    last_seen_at: str | None = None
    last_outbound_id: str | None = None

    model_config = {"extra": "allow"}


class SessionRecoveryResponse(BaseModel):
    session: SessionResponse
    active_session: ActiveSessionInfo | None
    pending_inbound: int
    recent_messages: list[MessageHistoryItem]


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[MessageHistoryItem]


class DeleteResponse(BaseModel):
    deleted: bool
    session_id: str

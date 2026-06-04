from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=8, max_length=256)
    full_name: str | None = Field(None, max_length=255)

    @validator("username")
    def username_validation(cls, v):
        """Validate username format."""
        if not v or len(v.strip()) == 0:
            raise ValueError("Username cannot be empty")
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        if not all(c.isalnum() or c in '-_' for c in v):
            raise ValueError("Username can only contain letters, numbers, hyphens, underscores")
        return v.lower()

    @validator("password")
    def password_requirements(cls, v):
        """Validate password meets security requirements."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v

    @validator("full_name")
    def full_name_validation(cls, v):
        """Validate full name doesn't contain suspicious patterns."""
        if v and len(v.strip()) == 0:
            raise ValueError("Full name cannot be empty or whitespace only")
        if v and any(char in v for char in ["\x00", "\r", "\n"]):
            raise ValueError("Full name contains invalid characters")
        return v


class TokenRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    session_id: str
    expires_in: int | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    username: str
    full_name: str | None = None
    is_active: bool
    is_verified: bool = False
    created_at: datetime | None = None

    class Config:
        orm_mode = True

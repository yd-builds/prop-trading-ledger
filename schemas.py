from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def no_whitespace(cls, value: str) -> str:
        for ch in value:
            if ch.isspace():
                raise ValueError("Username must not contain whitespace")
        return value


class LoginRequest(BaseModel):
    username: str = Field(max_length=50)
    password: str = Field(max_length=128)


class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SessionCreate(BaseModel):
    duration_minutes: int = Field(gt=0, le=1440)
    risk_pct: Decimal = Field(gt=0, le=100)
    pair: str = Field(min_length=3, max_length=20)
    trade_date: date
    net_pnl: Decimal


class SessionResponse(BaseModel):
    id: int
    user_id: int
    trade_date: date
    pair: str
    duration_minutes: int
    risk_pct: Decimal
    net_pnl: Decimal
    created_at: datetime


class SummaryResponse(BaseModel):
    total_net_pnl: Decimal
    session_count: int
    win_rate_pct: Decimal
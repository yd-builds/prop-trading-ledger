from contextlib import asynccontextmanager
from decimal import Decimal

import psycopg

from fastapi import Depends, FastAPI, HTTPException, status

import auth
import db
from schemas import (
    LoginRequest,
    RegisterRequest,
    SessionCreate,
    SessionResponse,
    TokenResponse,
    UserResponse,
    SummaryResponse,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Prop Trading & Session Ledger API", lifespan=lifespan)

@app.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest):
    hashed = auth.hash_password(body.password)
    try:
        row = db.create_user(body.username, hashed)
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already taken",
        )
    return UserResponse(id=row[0], username=row[1], created_at=row[2])


@app.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest):
    row = db.get_user_by_username(body.username)
    if row is None or not auth.verify_password(body.password, row[2]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = auth.create_access_token(row[0])
    return TokenResponse(access_token=token)

@app.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(body: SessionCreate, user_id: int = Depends(auth.get_current_user_id)):
    row = db.create_session(
        user_id,
        body.trade_date,
        body.pair,
        body.duration_minutes,
        body.risk_pct,
        body.net_pnl,
    )
    return SessionResponse(
        id=row[0],
        user_id=row[1],
        trade_date=row[2],
        pair=row[3],
        duration_minutes=row[4],
        risk_pct=row[5],
        net_pnl=row[6],
        created_at=row[7],
    )

@app.get("/sessions", response_model=list[SessionResponse])
def list_sessions(user_id: int = Depends(auth.get_current_user_id)):
    rows = db.list_sessions(user_id)
    return [
        SessionResponse(
            id=r[0],
            user_id=r[1],
            trade_date=r[2],
            pair=r[3],
            duration_minutes=r[4],
            risk_pct=r[5],
            net_pnl=r[6],
            created_at=r[7],
        )
        for r in rows
    ]

@app.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session(session_id: int, user_id: int = Depends(auth.get_current_user_id)):
    row = db.get_session(user_id, session_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )
    return SessionResponse(
        id=row[0],
        user_id=row[1],
        trade_date=row[2],
        pair=row[3],
        duration_minutes=row[4],
        risk_pct=row[5],
        net_pnl=row[6],
        created_at=row[7],
    )

@app.get("/summary/net-pnl", response_model=SummaryResponse)
def net_pnl_summary(user_id: int = Depends(auth.get_current_user_id)):
    total, count, wins = db.get_summary(user_id)
    if count == 0:
        win_rate = Decimal("0")
    else:
        win_rate = (Decimal(wins) / Decimal(count) * 100).quantize(Decimal("0.01"))
    return SummaryResponse(
        total_net_pnl=total,
        session_count=count,
        win_rate_pct=win_rate,
    )

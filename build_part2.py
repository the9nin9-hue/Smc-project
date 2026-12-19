#!/usr/bin/env python3
"""
Part 2 Project Builder:
Writes the complete FastAPI backend files (zero placeholders):
1. backend/requirements.txt, backend/.env.example, backend/Dockerfile
2. backend/app/core/config.py, backend/app/core/security.py
3. backend/app/db/session.py, backend/app/db/models.py, backend/app/db/redis_client.py
4. backend/app/services/data_feed.py, backend/app/services/vision_analyzer.py
5. backend/app/engine/backtester.py, backend/app/api/routes.py, backend/app/main.py
"""

import os


INIT_FILES = [
    "backend/init.py",
    "backend/app/init.py",
    "backend/app/core/init.py",
    "backend/app/db/init.py",
    "backend/app/engine/init.py",
    "backend/app/services/init.py",
    "backend/app/api/init.py",
    "backend/tests/init.py",
]


REQUIREMENTS_TXT = r'''fastapi==0.115.6
uvicorn[standard]==0.34.0
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
pydantic==2.10.4
pydantic-settings==2.7.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
bcrypt==4.2.1
python-multipart==0.0.20
redis==5.2.1
httpx==0.28.1
websockets==14.1
opencv-python-headless==4.10.0.84
numpy==2.2.1
pillow==11.1.0
pytest==8.3.4
pytest-asyncio==0.25.0
'''


ENV_EXAMPLE = r'''# Application
APP_NAME=XAUUSD Institutional SMC Engine
ENVIRONMENT=production
DEBUG=false
CORS_ORIGINS=["http://localhost:3000","http://localhost:5173","http://localhost"]

Database (PostgreSQL / TimescaleDB)
DATABASE_URL=postgresql+asyncpg://smc_user:smc_password@postgres:5432/smc_xauusd

Redis
REDIS_URL=redis://redis:6379/0

Security / JWT
JWT_SECRET_KEY=CHANGE_THIS_TO_A_64_CHAR_RANDOM_HEX_SECRET_IN_PRODUCTION
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

SMC Engine Settings
GOLD_PIP_SIZE=0.10
MIN_EXPECTED_PIPS=100
MIN_RISK_REWARD=3.0
MIN_CONFIDENCE=80
NEWS_BLACKOUT_MINUTES=30

Market Data Providers
ENABLE_LIVE_WS=true
TWELVEDATA_API_KEY=your_twelvedata_api_key
TWELVEDATA_REST_URL=https://api.twelvedata.com
TWELVEDATA_WS_URL=wss://ws.twelvedata.com/v1/quotes/price
FINNHUB_API_KEY=your_finnhub_api_key
FOREX_FACTORY_CALENDAR_URL=https://nfs.faireconomy.media/ff_calendar_thisweek.json

Vision LLM (Optional - OpenCV deterministic analyzer always active)
OPENAI_API_KEY=
OPENAI_VISION_MODEL=gpt-4o
'''


DOCKERFILE = r'''FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/requirements.txt

COPY . /app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
'''


CONFIG_PY = r'''"""
Centralized Pydantic Settings configuration.
"""

from future import annotations

from decimal import Decimal
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "XAUUSD Institutional SMC Engine"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost",
        ]
    )

PostgreSQL / TimescaleDB
    DATABASE_URL: str = "postgresql+asyncpg://smc_user:smc_password@localhost:5432/smc_xauusd"

Redis
    REDIS_URL: str = "redis://localhost:6379/0"

JWT Security
    JWT_SECRET_KEY: str = "dev-insecure-secret-change-in-production-0123456789abcdef"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

SMC Engine Parameters
    GOLD_PIP_SIZE: Decimal = Decimal("0.10")
    MIN_EXPECTED_PIPS: Decimal = Decimal("100")
    MIN_RISK_REWARD: Decimal = Decimal("3.0")
    MIN_CONFIDENCE: int = 80
    NEWS_BLACKOUT_MINUTES: int = 30

Market Data & News Providers
    ENABLE_LIVE_WS: bool = False
    TWELVEDATA_API_KEY: str = ""
    TWELVEDATA_REST_URL: str = "https://api.twelvedata.com"
    TWELVEDATA_WS_URL: str = "wss://ws.twelvedata.com/v1/quotes/price"
    FINNHUB_API_KEY: str = ""
    FOREX_FACTORY_CALENDAR_URL: str = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"

Vision LLM
    OPENAI_API_KEY: str = ""
    OPENAI_VISION_MODEL: str = "gpt-4o"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"

    @field_validator("GOLD_PIP_SIZE")
    @classmethod
    def validate_pip_size(cls, v: Decimal) -> Decimal:
        if v not in (Decimal("0.10"), Decimal("0.01")):
            raise ValueError("GOLD_PIP_SIZE must be 0.10 or 0.01")
        return v


@lru_cache()
def get_settings() -> Settings:
    return Settings()
'''


SECURITY_PY = r'''"""
JWT Authentication, Password Hashing, and Role-Based Access Control (RBAC).
Roles: ADMIN, PRO_TRADER, FREE_USER.
"""

from future import annotations

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Iterable, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import User
from app.db.session import get_db


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    PRO_TRADER = "PRO_TRADER"
    FREE_USER = "FREE_USER"


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    subject: str,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {
        "sub": subject,
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


def require_roles(allowed_roles: Iterable[UserRole]) -> Callable:
    allowed = {r.value for r in allowed_roles}

    async def role_dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {sorted(allowed)}",
            )
        return current_user

    return role_dependency
'''


SESSION_PY = r'''"""
Async SQLAlchemy 2.0 Engine & Session Factory for PostgreSQL / TimescaleDB.
"""

from future import annotations

from typing import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings


settings = get_settings()

engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def check_db_health() -> bool:
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
'''


MODELS_PY = r'''"""
SQLAlchemy 2.0 ORM Models matching the PostgreSQL/TimescaleDB schema.
"""

from future import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    tablename = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="FREE_USER")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    api_key_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CandleXAUUSD(Base):
    tablename = "candles_xauusd"

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    timeframe: Mapped[str] = mapped_column(String(8), primary_key=True)
    open: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    volume: Mapped[Decimal] = mapped_column(Numeric(20, 6), nullable=False, default=Decimal("0"))
    is_closed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="LIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SMCStructure(Base):
    tablename = "smc_structures"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    structure_type: Mapped[str] = mapped_column(String(32), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    price_high: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    price_low: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    price_level: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    formed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    mitigated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mitigated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    invalidated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TradeSignalRecord(Base):
    tablename = "trade_signals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signal_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    htf_4h_bias: Mapped[str] = mapped_column(String(16), nullable=False)
    htf_1h_bias: Mapped[str] = mapped_column(String(16), nullable=False)
    entry_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    stop_loss: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    take_profit: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    pip_size: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False, default=Decimal("0.10"))
    risk_pips: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    expected_pips: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0"))
    risk_reward: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0"))
    confidence: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    dxy_trend: Mapped[str] = mapped_column(String(16), nullable=False, default="NEUTRAL")
    news_clear: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    structures_used: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    rejection_reasons: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="GENERATED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MacroEventRecord(Base):
    tablename = "macro_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    impact: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    forecast: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    previous: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    actual: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    blackout_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BacktestRun(Base):
    tablename = "backtest_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pip_size: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False, default=Decimal("0.10"))
    initial_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("100000.00"))
    final_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("100000.00"))
    total_trades: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    winning_trades: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    losing_trades: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    no_trade_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    win_rate: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0"))
    profit_factor: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0"))
    max_drawdown_pct: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0"))
    sharpe_ratio: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False, default=Decimal("0"))
    config: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    metrics: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
'''


REDIS_CLIENT_PY = r'''"""
Async Redis Client for Low-Latency Price Ticks, Macro Cache, and Signal Pub/Sub.
"""

from future import annotations

import json
from typing import Any, Dict, Optional

import redis.asyncio as aioredis

from app.core.config import get_settings


class RedisManager:
    def init(self) -> None:
        self._client: Optional[aioredis.Redis] = None

    async def connect(self) -> aioredis.Redis:
        if self._client is None:
            settings = get_settings()
            self._client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def ping(self) -> bool:
        try:
            client = await self.connect()
            return bool(await client.ping())
        except Exception:
            return False

    async def set_json(self, key: str, value: Dict[str, Any], ttl_seconds: int = 3600) -> None:
        client = await self.connect()
        await client.set(key, json.dumps(value), ex=ttl_seconds)

    async def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        client = await self.connect()
        raw = await client.get(key)
        if not raw:
            return None
        return json.loads(raw)

    async def publish_event(self, channel: str, payload: Dict[str, Any]) -> None:
        client = await self.connect()
        await client.publish(channel, json.dumps(payload))


redis_manager = RedisManager()
'''


DATA_FEED_PY = r'''"""
Real-Time Market Data, Historical REST Loader, Macro Correlation (DXY/US10Y),
and High-Impact USD Economic News Blackout Service.
"""

from future import annotations

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Awaitable, Callable, Dict, List, Optional, Tuple

import httpx
import websockets
from sqlalchemy import and_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import CandleXAUUSD, MacroEventRecord
from app.db.redis_client import redis_manager
from app.engine.smc_engine import Candle, DXYTrend, MacroContext, MacroEvent

logger = logging.getLogger(name)


TF_MINUTES: Dict[str, int] = {
    "1M": 1,
    "3M": 3,
    "15M": 15,
    "1H": 60,
    "4H": 240,
}

TWELVEDATA_INTERVALS: Dict[str, str] = {
    "1M": "1min",
    "3M": "3min" if False else "1min",  # 3M resampled from 1M if provider lacks native 3min
    "15M": "15min",
    "1H": "1h",
    "4H": "4h",
}


def _floor_timestamp(ts: datetime, minutes: int) -> datetime:
    ts_utc = ts.astimezone(timezone.utc) if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    epoch_minutes = int(ts_utc.timestamp()) // 60
    floored_minutes = (epoch_minutes // minutes) * minutes
    return datetime.fromtimestamp(floored_minutes * 60, tz=timezone.utc)


def resample_candles(candles_1m: List[Candle], target_tf: str, minutes: int) -> List[Candle]:
    """Deterministically resample closed 1M candles into higher timeframes (e.g., 3M)."""
    buckets: Dict[datetime, List[Candle]] = {}
    for c in candles_1m:
        if not c.is_closed:
            continue
        bucket_ts = _floor_timestamp(c.timestamp, minutes)
        buckets.setdefault(bucket_ts, []).append(c)

    out: List[Candle] = []
    for bucket_ts in sorted(buckets.keys()):
        group = sorted(buckets[bucket_ts], key=lambda x: x.timestamp)
        is_complete = len(group) == minutes
        if not is_complete:
            continue
        out.append(
            Candle(
                timestamp=bucket_ts,
                open=group[0].open,
                high=max(g.high for g in group),
                low=min(g.low for g in group),
                close=group[-1].close,
                volume=sum((g.volume for g in group), Decimal("0")),
                is_closed=True,
                timeframe=target_tf,
            )
        )
    return out


class DataFeedService:
    """
    Handles:
1. Live XAUUSD WebSocket streaming & multi-timeframe closed candle aggregation.
2. Historical REST synchronization into TimescaleDB (candles_xauusd).
3. DXY & US10Y macro correlation polling.
4. USD high-impact economic news calendar filtering.
    """

    def init(self) -> None:
        self.settings = get_settings()
        self._ws_running = False
        self._active_bars: Dict[str, Dict] = {}

    async def upsert_candles(
        self,
        db: AsyncSession,
        candles: List[Candle],
        source: str = "TWELVEDATA",
    ) -> int:
        if not candles:
            return 0
        rows = [
            {
                "timestamp": c.timestamp,
                "timeframe": c.timeframe,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
                "is_closed": c.is_closed,
                "source": source,
            }
            for c in candles
        ]
        stmt = pg_insert(CandleXAUUSD).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["timestamp", "timeframe"],
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "volume": stmt.excluded.volume,
                "is_closed": stmt.excluded.is_closed,
                "source": stmt.excluded.source,
            },
        )
        await db.execute(stmt)
        await db.commit()
        return len(rows)

    async def load_closed_candles(
        self,
        db: AsyncSession,
        timeframe: str,
        limit: int = 300,
    ) -> List[Candle]:
        stmt = (
            select(CandleXAUUSD)
            .where(
                and_(
                    CandleXAUUSD.timeframe == timeframe,
                    CandleXAUUSD.is_closed.is_(True),
                )
            )
            .order_by(CandleXAUUSD.timestamp.desc())
            .limit(limit)
        )
        res = await db.execute(stmt)
        rows = list(res.scalars().all())
        rows.reverse()
        return [
            Candle(
                timestamp=r.timestamp,
                open=Decimal(str(r.open)),
                high=Decimal(str(r.high)),
                low=Decimal(str(r.low)),
                close=Decimal(str(r.close)),
                volume=Decimal(str(r.volume)),
                is_closed=r.is_closed,
                timeframe=r.timeframe,
            )
            for r in rows
        ]

    async def fetch_historical_rest(
        self,
        symbol: str,
        interval: str,
        outputsize: int = 300,
        timeframe_label: str = "1M",
    ) -> List[Candle]:
        """Fetch historical OHLCV from TwelveData REST API with strict Decimal conversion."""
        if not self.settings.TWELVEDATA_API_KEY:
            return []

        url = f"{self.settings.TWELVEDATA_REST_URL}/time_series"
        params = {
            "symbol": symbol,
            "interval": interval,
            "outputsize": outputsize,
            "timezone": "UTC",
            "apikey": self.settings.TWELVEDATA_API_KEY,
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        values = data.get("values") or []
        candles: List[Candle] = []
        now_utc = datetime.now(timezone.utc)
        tf_mins = TF_MINUTES.get(timeframe_label, 1)

TwelveData returns newest first; skip the currently forming latest bar
        for idx, item in enumerate(reversed(values)):
            dt = datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            is_closed = (now_utc - dt) >= timedelta(minutes=tf_mins)
            if idx == len(values) - 1 and not is_closed:
                continue
            candles.append(
                Candle(
                    timestamp=dt,
                    open=Decimal(str(item["open"])),
                    high=Decimal(str(item["high"])),
                    low=Decimal(str(item["low"])),
                    close=Decimal(str(item["close"])),
                    volume=Decimal(str(item.get("volume") or "0")),
                    is_closed=True,
                    timeframe=timeframe_label,
                )
            )
        return candles

    async def sync_all_timeframes(self, db: AsyncSession, outputsize: int = 300) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        c1m = await self.fetch_historical_rest("XAU/USD", "1min", max(outputsize, 500), "1M")
        counts["1M"] = await self.upsert_candles(db, c1m)

        c3m = resample_candles(c1m, "3M", 3)
        counts["3M"] = await self.upsert_candles(db, c3m, source="RESAMPLED_1M")

        for tf, td_interval in (("15M", "15min"), ("1H", "1h"), ("4H", "4h")):
            fetched = await self.fetch_historical_rest("XAU/USD", td_interval, outputsize, tf)
            counts[tf] = await self.upsert_candles(db, fetched)

        return counts

    async def fetch_macro_correlation(self) -> Dict[str, str]:
        """
        Poll DXY and US10Y yield direction from TwelveData REST and cache in Redis.
        Falls back to cached values if API key is unset or temporarily unavailable.
        """
        cached = await redis_manager.get_json("macro:correlation")
        if not self.settings.TWELVEDATA_API_KEY:
            return cached or {
                "dxy_trend": DXYTrend.NEUTRAL.value,
                "dxy_price": "0",
                "us10y_yield": "0",
                "us10y_trend": "NEUTRAL",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }

        async def _get_direction(symbol: str) -> Tuple[str, str]:
            url = f"{self.settings.TWELVEDATA_REST_URL}/time_series"
            params = {
                "symbol": symbol,
                "interval": "1h",
                "outputsize": 12,
                "timezone": "UTC",
                "apikey": self.settings.TWELVEDATA_API_KEY,
            }
            async with httpx.AsyncClient(timeout=15.0) as client:
                r = await client.get(url, params=params)
                r.raise_for_status()
                vals = r.json().get("values") or []
            if len(vals) < 6:
                return "NEUTRAL", "0"
            latest = Decimal(str(vals[0]["close"]))
            prev = Decimal(str(vals[5]["close"]))
            pct = ((latest - prev) / prev) * Decimal("100") if prev > 0 else Decimal("0")
            if pct >= Decimal("0.10"):
                return "BULLISH", str(latest)
            if pct <= Decimal("-0.10"):
                return "BEARISH", str(latest)
            return "NEUTRAL", str(latest)

        try:
            dxy_trend, dxy_price = await _get_direction("DXY")
            us10y_trend, us10y_yield = await _get_direction("US10Y")
            payload = {
                "dxy_trend": dxy_trend,
                "dxy_price": dxy_price,
                "us10y_yield": us10y_yield,
                "us10y_trend": us10y_trend,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            await redis_manager.set_json("macro:correlation", payload, ttl_seconds=300)
            return payload
        except Exception as exc:
            logger.warning("Failed to poll DXY/US10Y: %s", exc)
            return cached or {

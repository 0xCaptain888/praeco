"""
Praeco Database Models
SQLAlchemy ORM models + async engine setup
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, DateTime, Text, Boolean, ForeignKey
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship

from app.config import settings


# ─────────────────────────────────────────────────────────────
# Engine & Session
# ─────────────────────────────────────────────────────────────

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=(settings.ENVIRONMENT == "development"),
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    """Dependency for FastAPI routes."""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """Create all tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ─────────────────────────────────────────────────────────────
# Base Model
# ─────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


# ─────────────────────────────────────────────────────────────
# Tables
# ─────────────────────────────────────────────────────────────

class Source(Base):
    """Registered content sources with x402 pricing."""
    __tablename__ = "sources"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    url = Column(String, unique=True, nullable=False, index=True)
    domain = Column(String, nullable=False, index=True)
    title = Column(String)
    description = Column(Text)
    creator_wallet = Column(String, nullable=False)
    price_usd = Column(Float, default=0.001)
    feed_type = Column(String)   # rsshub | ghost | custom | webpage
    is_active = Column(Boolean, default=True)
    citation_count = Column(Integer, default=0)
    total_earned_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    payments = relationship("Payment", back_populates="source_ref")


class Query(Base):
    """User query records."""
    __tablename__ = "queries"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    query_text = Column(Text, nullable=False)
    user_id = Column(String)       # optional, for analytics
    budget_usd = Column(Float, default=0.01)
    total_paid_usd = Column(Float, default=0.0)
    sources_evaluated = Column(Integer, default=0)
    sources_paid = Column(Integer, default=0)
    answer_text = Column(Text)
    status = Column(String, default="pending")  # pending | processing | done | failed
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)

    payments = relationship("Payment", back_populates="query")
    decisions = relationship("AgentDecision", back_populates="query")


class Payment(Base):
    """Individual citation payments — the core traction metric."""
    __tablename__ = "payments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    query_id = Column(String, ForeignKey("queries.id"), nullable=False)
    source_url = Column(String, nullable=False)
    source_id = Column(String, ForeignKey("sources.id"))
    creator_wallet = Column(String, nullable=False, index=True)
    amount_usd = Column(Float, nullable=False)
    tx_hash = Column(String, unique=True)   # Arc blockchain tx hash
    arc_block = Column(Integer)             # Arc block number
    arc_explorer_url = Column(String)       # Link to block explorer
    relevance_score = Column(Float)
    status = Column(String, default="pending")  # pending | confirmed | failed
    created_at = Column(DateTime, default=datetime.utcnow)
    confirmed_at = Column(DateTime)

    query = relationship("Query", back_populates="payments")
    source_ref = relationship("Source", back_populates="payments")


class AgentDecision(Base):
    """Log of every autonomous decision the agent made — for showing Agency."""
    __tablename__ = "agent_decisions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    query_id = Column(String, ForeignKey("queries.id"), nullable=False)
    source_url = Column(String, nullable=False)
    decision = Column(String, nullable=False)   # pay | skip | cache | error
    reasoning = Column(Text, nullable=False)    # Human-readable explanation
    relevance_score = Column(Float)
    price_usd = Column(Float)
    budget_remaining = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    query = relationship("Query", back_populates="decisions")


class Creator(Base):
    """Creator wallet registry."""
    __tablename__ = "creators"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    wallet_address = Column(String, unique=True, nullable=False, index=True)
    display_name = Column(String)
    website = Column(String)
    bio = Column(Text)
    total_earned_usd = Column(Float, default=0.0)
    citation_count = Column(Integer, default=0)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

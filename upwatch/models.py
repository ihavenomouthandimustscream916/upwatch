"""Сутності предметної області: вузол і результат перевірки (див. docs/diagrams/class.puml)."""
from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


DEFAULT_INTERVAL_SEC = 60   # інтервал перевірки вузла за замовчуванням
DEFAULT_FAIL_THRESHOLD = 3  # N невдач поспіль (FR-004)


class Base(DeclarativeBase):
    pass


class CheckType(str, enum.Enum):
    ICMP = "icmp"
    TCP = "tcp"
    HTTP = "http"


class NodeStatus(str, enum.Enum):
    PENDING = "pending"   # ще не перевірявся
    UP = "up"
    DOWN = "down"
    PAUSED = "paused"


def utcnow() -> datetime:
    """Поточний час UTC без tzinfo. SQLite не зберігає часовий пояс, тому всі моменти
    часу в базі – «наївні» UTC; так значення з бази й нові значення можна порівнювати."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Node(Base):
    """Контрольований вузол: сервер, сайт або мережевий пристрій."""

    __tablename__ = "nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    address: Mapped[str] = mapped_column(String(255))
    check_type: Mapped[CheckType] = mapped_column(Enum(CheckType))
    port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    interval_sec: Mapped[int] = mapped_column(Integer, default=DEFAULT_INTERVAL_SEC)
    fail_threshold: Mapped[int] = mapped_column(Integer, default=DEFAULT_FAIL_THRESHOLD)
    fail_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[NodeStatus] = mapped_column(Enum(NodeStatus), default=NodeStatus.PENDING)

    results: Mapped[List["CheckResult"]] = relationship(
        back_populates="node", cascade="all, delete-orphan", order_by="CheckResult.checked_at"
    )

    def __repr__(self) -> str:
        return f"<Node {self.id} {self.name} {self.check_type.value}://{self.address}:{self.port}>"


class CheckResult(Base):
    """Результат однієї перевірки вузла (FR-003: час, статус, час відповіді, текст помилки)."""

    __tablename__ = "check_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"))
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)  # UTC
    success: Mapped[bool] = mapped_column(Boolean)
    response_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    node: Mapped[Node] = relationship(back_populates="results")

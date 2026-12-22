"""Cash drawer shifts and signed entries, stored as integer cents."""
from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Index, Integer, String, func

from backend.app.db import Base


class CashShift(Base):
    __tablename__ = "cash_shifts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    opened_at = Column(DateTime, server_default=func.now(), nullable=False)
    closed_at = Column(DateTime)
    automatic = Column(Boolean, nullable=False)
    phase = Column(String(16), nullable=False, default="open", server_default="open")
    details = Column(JSON)
    opening = Column(Integer, nullable=False)
    counted = Column(Integer)
    expected = Column(Integer)
    version = Column(Integer, nullable=False, default=0)
    __table_args__ = (
        Index("uq_open_shift", user_id, unique=True, sqlite_where=closed_at.is_(None)),
    )


class CashEntry(Base):
    __tablename__ = "cash_entries"

    id = Column(Integer, primary_key=True)
    shift_id = Column(Integer, ForeignKey("cash_shifts.id"), nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    kind = Column(String(24), nullable=False)
    method = Column(String(16), nullable=False)
    cents = Column(Integer, nullable=False)
    reference_id = Column(Integer)
    reason = Column(String(250))
    details = Column(JSON)


class CashRequest(Base):
    __tablename__ = "cash_requests"

    id = Column(Integer, primary_key=True)
    shift_id = Column(Integer, ForeignKey("cash_shifts.id"), nullable=False, index=True)
    kind = Column(String(20), nullable=False)
    details = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    decided_at = Column(DateTime)
    decided_by = Column(Integer, ForeignKey("users.id"))
    approved = Column(Boolean)
    comment = Column(String(250))

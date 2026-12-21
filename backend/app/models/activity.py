from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    ForeignKey,
    Integer,
    Text,
    JSON,
    DateTime,
    Boolean,
)
from app.models.user import Base, generate_uuid


class Owned:
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class ProductNote(Owned, Base):
    __tablename__ = "product_notes"
    id = None
    user_id = Column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    product_id = Column(String(50), primary_key=True)
    saved = Column(Boolean, nullable=False, default=False)
    rating = Column(Integer)
    review = Column(Text, default="")


class Activity(Owned, Base):
    __tablename__ = "audit_events"
    action = Column(String(64), nullable=False)
    duration_ms = Column(Integer)


class WeeklyMenu(Owned, Base):
    __tablename__ = "weekly_menus"
    days = Column(JSON, nullable=False)


class Routine(Owned, Base):
    __tablename__ = "routines"
    morning = Column(JSON, nullable=False)
    evening = Column(JSON, nullable=False)
    notes = Column(Text, nullable=False)

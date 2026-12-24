from datetime import datetime, timezone

from sqlalchemy import DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )

    agent_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )

    input_characters: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    output_characters: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        Index(
            "ix_usage_user_created",
            "user_id",
            "created_at",
            "id"
        ),
        Index(
            "ix_usage_user_agent",
            "user_id",
            "agent_id"
        ),
    )

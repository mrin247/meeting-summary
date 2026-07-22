from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_identifier: Mapped[str] = mapped_column(unique=True, index=True)
    title: Mapped[str | None] = mapped_column(default=None)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    dialogs: Mapped[list["Dialog"]] = relationship(
        back_populates="meeting",
        order_by="Dialog.turn_number",
        cascade="all, delete-orphan",
    )


class Dialog(Base):
    __tablename__ = "dialogs"
    __table_args__ = (UniqueConstraint("meeting_id", "turn_number", name="uq_dialog_meeting_turn"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    dialog_identifier: Mapped[str] = mapped_column(unique=True, index=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id", ondelete="CASCADE"), index=True)
    speaker: Mapped[str] = mapped_column()
    text: Mapped[str] = mapped_column(Text)
    turn_number: Mapped[int] = mapped_column()
    start_time: Mapped[float | None] = mapped_column(default=None)
    end_time: Mapped[float | None] = mapped_column(default=None)

    meeting: Mapped["Meeting"] = relationship(back_populates="dialogs")

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, Index, String, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Participant(Base):
    __tablename__ = 'participants'
    __table_args__ = (CheckConstraint('length(btrim(name)) > 0'), CheckConstraint('length(btrim(email)) > 0'))
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Workout(Base):
    __tablename__ = 'workouts'
    __table_args__ = (CheckConstraint('length(btrim(title)) > 0'), CheckConstraint('length(btrim(trainer_name)) > 0'), CheckConstraint('duration_minutes > 0'), CheckConstraint('capacity > 0'))
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    trainer_name: Mapped[str] = mapped_column(String(100))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int]
    capacity: Mapped[int]


class Registration(Base):
    __tablename__ = 'registrations'
    __table_args__ = (UniqueConstraint('participant_id', 'workout_id'), Index('registrations_workout_id_idx', 'workout_id'))
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    participant_id: Mapped[int] = mapped_column(ForeignKey('participants.id', ondelete='RESTRICT'))
    workout_id: Mapped[int] = mapped_column(ForeignKey('workouts.id', ondelete='RESTRICT'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

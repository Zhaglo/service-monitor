from datetime import datetime

from sqlalchemy import String, CheckConstraint, true, ForeignKey, DateTime, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Monitor(Base):
    __tablename__ = 'monitor'
    __table_args__ = (
        CheckConstraint(
            "interval_seconds > 0",
            name="ck_monitors_interval_positive",
        ),
        CheckConstraint(
            "timeout_seconds > 0",
            name="ck_monitors_timeout_positive",
        ),
        CheckConstraint(
            "expected_status_code BETWEEN 100 and 599",
            name="ck_monitor_expected_status_code_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    url: Mapped[str] = mapped_column(String(2048))
    interval_seconds: Mapped[int] = mapped_column(server_default="60")
    timeout_seconds: Mapped[int] = mapped_column(server_default="5")
    expected_status_code: Mapped[int] = mapped_column(server_default="200")
    is_enabled: Mapped[bool] = mapped_column(server_default=true())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CheckResult(Base):
    __tablename__ = 'check_result'
    __table_args__ = (
        CheckConstraint(
            'http_status BETWEEN 100 and 599',
            name='ck_check_result_http_status_range',
        ),
        CheckConstraint(
            'elapsed_ms >= 0',
            name='ck_check_result_elapsed_ms_nonnegative',
        ),
        CheckConstraint(
            'expected_status_code BETWEEN 100 and 599',
            name='ck_check_result_expected_status_code_range',
        ),
        Index(
            'ix_check_result_monitor_id_finished_at',
            'monitor_id',
            'finished_at',
        )
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    monitor_id: Mapped[int] = mapped_column(ForeignKey('monitor.id'))
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_success: Mapped[bool] = mapped_column()
    http_status: Mapped[int | None] = mapped_column()
    elapsed_ms: Mapped[float] = mapped_column()
    error_type: Mapped[str | None] = mapped_column(String(50))
    checked_url: Mapped[str] = mapped_column(String(2048))
    expected_status_code: Mapped[int] = mapped_column()
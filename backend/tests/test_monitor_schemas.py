import pytest

from pydantic import ValidationError

from app.schemas.monitor import MonitorCreate


def test_monitor_name_is_trimmed():
    monitor = MonitorCreate(
        name='     Example        ',
        url='https://example.com',
    )

    assert monitor.name == 'Example'


def test_monitor_rejects_blank_name():
    with pytest.raises(ValidationError):
        MonitorCreate(
            name='       ',
            url='https://example.com',
        )


def test_monitor_rejects_invalid_url():
    with pytest.raises(ValidationError):
        MonitorCreate(
            name='name',
            url='wrong-url',
        )


def test_monitor_rejects_zero_interval():
    with pytest.raises(ValidationError):
        MonitorCreate(
            name='name',
            url='https://example.com',
            interval_seconds=0,
        )


def test_monitor_rejects_negative_timeout():
    with pytest.raises(ValidationError):
        MonitorCreate(
            name='name',
            url='https://example.com',
            timeout_seconds=-1,
        )


def test_monitor_rejects_status_code_above_599():
    with pytest.raises(ValidationError):
        MonitorCreate(
            name='name',
            url='https://example.com',
            expected_status_code=600,
        )

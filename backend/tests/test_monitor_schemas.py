import pytest

from pydantic import ValidationError

from app.schemas.monitor import MonitorCreate


def test_monitor_name_is_trimmed():
    monitor = MonitorCreate(
        name='     Example        ',
        url='https://example.com',
    )

    assert monitor.name == 'Example'


@pytest.mark.parametrize(
    "overrides, expected_field",
    [
        pytest.param(
            {"name": "   "},
            "name",
            id="blank-name",
        ),
        pytest.param(
            {"url": "wrong-url"},
            "url",
            id="invalid-url",
        ),
        pytest.param(
            {'interval_seconds': 0},
            'interval_seconds',
            id='zero-interval',
        ),
        pytest.param(
            {'timeout_seconds': -1},
            'timeout_seconds',
            id='negative-timeout'
        ),
        pytest.param(
            {'expected_status_code': 600},
            'expected_status_code',
            id='status_code_above_599',
        ),
    ],
)
def test_monitor_rejects_invalid_data(overrides, expected_field):
    data = {
        "name": "Example",
        "url": "https://example.com",
    }
    data.update(overrides)

    with pytest.raises(ValidationError) as exc_info:
        MonitorCreate(**data)

    errors = exc_info.value.errors()
    assert any(error["loc"] == (expected_field,) for error in errors)

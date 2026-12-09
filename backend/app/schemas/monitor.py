from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class MonitorCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=255)
    url: HttpUrl = Field(max_length=2048)
    interval_seconds: int = Field(default=60, gt=0)
    timeout_seconds: int = Field(default=5, gt=0)
    expected_status_code: int = Field(default=200, ge=100, le=599)
    is_enabled: bool = Field(default=True)


class MonitorRead(MonitorCreate):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        from_attributes=True,
    )

    id: int

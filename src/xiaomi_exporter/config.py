import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Self, cast

DeviceType = Literal["miot", "legacy"]
VALID_DEVICE_TYPES = frozenset({"miot", "legacy"})
VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


def _require_non_empty(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ValueError(f"Environment variable {name} is required and cannot be empty")
    return value


def _parse_int(
    env: Mapping[str, str], name: str, default: int, *, min_value: int, max_value: int | None = None
) -> int:
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer, got {raw!r}") from exc
    if value < min_value or (max_value is not None and value > max_value):
        upper = f" and <= {max_value}" if max_value is not None else ""
        raise ValueError(f"Environment variable {name} must be >= {min_value}{upper}, got {value}")
    return value


@dataclass(frozen=True, slots=True)
class Config:
    device_ip: str
    device_token: str
    device_type: DeviceType = "miot"
    poll_interval: int = 30
    port: int = 8000
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Self:
        source = os.environ if env is None else env
        device_ip = _require_non_empty(source, "MI_IP")
        device_token = _require_non_empty(source, "MI_TOKEN")

        raw_type = source.get("MI_TYPE", "miot").strip().lower()
        if raw_type not in VALID_DEVICE_TYPES:
            raise ValueError(
                f"Environment variable MI_TYPE must be 'miot' or 'legacy', got {raw_type!r}"
            )

        poll_interval = _parse_int(source, "POLL_INTERVAL", 30, min_value=1)
        port = _parse_int(source, "PORT", 8000, min_value=1, max_value=65535)

        log_level = source.get("LOG_LEVEL", "INFO").strip().upper()
        if log_level not in VALID_LOG_LEVELS:
            allowed = ", ".join(sorted(VALID_LOG_LEVELS))
            raise ValueError(
                f"Environment variable LOG_LEVEL must be one of {allowed}, got {log_level!r}"
            )

        return cls(
            device_ip=device_ip,
            device_token=device_token,
            device_type=cast(DeviceType, raw_type),
            poll_interval=poll_interval,
            port=port,
            log_level=log_level,
        )

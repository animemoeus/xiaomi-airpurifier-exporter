from types import SimpleNamespace

import pytest
from prometheus_client import CollectorRegistry

from xiaomi_exporter import exporter
from xiaomi_exporter.config import Config
from xiaomi_exporter.exporter import AirPurifierMetrics, collect_once, create_device


class FakeDevice:
    def __init__(self, status=None, error: Exception | None = None) -> None:
        self._status = status
        self._error = error

    def status(self):
        if self._error is not None:
            raise self._error
        return self._status


def test_config_from_env_defaults() -> None:
    cfg = Config.from_env({"MI_IP": "192.168.1.10", "MI_TOKEN": "abc123"})
    assert cfg == Config(
        device_ip="192.168.1.10",
        device_token="abc123",
        device_type="miot",
        poll_interval=30,
        port=8000,
        log_level="INFO",
    )


def test_config_from_env_custom_values() -> None:
    cfg = Config.from_env(
        {
            "MI_IP": " 192.168.1.20 ",
            "MI_TOKEN": " deadbeef ",
            "MI_TYPE": " LEGACY ",
            "POLL_INTERVAL": "15",
            "PORT": "9100",
            "LOG_LEVEL": "debug",
        }
    )
    assert cfg == Config(
        device_ip="192.168.1.20",
        device_token="deadbeef",
        device_type="legacy",
        poll_interval=15,
        port=9100,
        log_level="DEBUG",
    )


@pytest.mark.parametrize(
    "env",
    [
        {"MI_TOKEN": "abc"},
        {"MI_IP": "192.168.1.10"},
        {"MI_IP": "   ", "MI_TOKEN": "abc"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "  "},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "MI_TYPE": "unknown"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "POLL_INTERVAL": "0"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "POLL_INTERVAL": "-1"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "POLL_INTERVAL": "abc"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "PORT": "0"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "PORT": "70000"},
        {"MI_IP": "192.168.1.10", "MI_TOKEN": "abc", "LOG_LEVEL": "TRACE"},
    ],
)
def test_config_from_env_invalid(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        Config.from_env(env)


def test_collect_once_full_status_updates_all_gauges() -> None:
    registry = CollectorRegistry()
    metrics = AirPurifierMetrics(registry=registry)
    status = SimpleNamespace(
        aqi=18,
        temperature=25.4,
        humidity=55,
        motor_speed=420,
        filter_life_remaining=87,
        filter_hours_used=312,
        is_on=True,
    )

    assert collect_once(FakeDevice(status=status), metrics) is True
    assert registry.get_sample_value("xiaomi_airpurifier_up") == 1.0
    assert registry.get_sample_value("xiaomi_airpurifier_pm25") == 18.0
    assert registry.get_sample_value("xiaomi_airpurifier_temperature_celsius") == 25.4
    assert registry.get_sample_value("xiaomi_airpurifier_humidity_percent") == 55.0
    assert registry.get_sample_value("xiaomi_airpurifier_motor_rpm") == 420.0
    assert registry.get_sample_value("xiaomi_airpurifier_filter_life_percent") == 87.0
    assert registry.get_sample_value("xiaomi_airpurifier_filter_hours_used") == 312.0
    assert registry.get_sample_value("xiaomi_airpurifier_power") == 1.0

    status.is_on = False
    assert collect_once(FakeDevice(status=status), metrics) is True
    assert registry.get_sample_value("xiaomi_airpurifier_power") == 0.0


def test_collect_once_partial_status_skips_none() -> None:
    registry = CollectorRegistry()
    metrics = AirPurifierMetrics(registry=registry)
    status = SimpleNamespace(
        aqi=12,
        temperature=None,
        humidity=None,
        motor_speed=None,
        filter_life_remaining=None,
        filter_hours_used=None,
        is_on=None,
    )

    assert collect_once(FakeDevice(status=status), metrics) is True
    assert registry.get_sample_value("xiaomi_airpurifier_up") == 1.0
    assert registry.get_sample_value("xiaomi_airpurifier_pm25") == 12.0
    assert registry.get_sample_value("xiaomi_airpurifier_temperature_celsius") == 0.0
    assert registry.get_sample_value("xiaomi_airpurifier_power") == 0.0


def test_collect_once_error_marks_down() -> None:
    registry = CollectorRegistry()
    metrics = AirPurifierMetrics(registry=registry)

    assert collect_once(FakeDevice(error=RuntimeError("timeout")), metrics) is False
    assert registry.get_sample_value("xiaomi_airpurifier_up") == 0.0


def test_create_device_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, str, str]] = []

    class DummyMiot:
        def __init__(self, ip: str, token: str) -> None:
            calls.append(("miot", ip, token))

    class DummyLegacy:
        def __init__(self, ip: str, token: str) -> None:
            calls.append(("legacy", ip, token))

    monkeypatch.setattr(exporter, "AirPurifierMiot", DummyMiot)
    monkeypatch.setattr(exporter, "AirPurifier", DummyLegacy)

    create_device(Config(device_ip="192.168.1.1", device_token="t1", device_type="miot"))
    create_device(Config(device_ip="192.168.1.2", device_token="t2", device_type="legacy"))

    assert calls == [
        ("miot", "192.168.1.1", "t1"),
        ("legacy", "192.168.1.2", "t2"),
    ]

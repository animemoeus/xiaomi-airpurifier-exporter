import logging
import signal
import threading
from types import FrameType
from typing import Any, Protocol

from miio import AirPurifier, AirPurifierMiot
from prometheus_client import REGISTRY, CollectorRegistry, Gauge, start_http_server

from xiaomi_exporter.config import Config

logger = logging.getLogger(__name__)


class AirPurifierDevice(Protocol):
    def status(self) -> Any: ...


class AirPurifierMetrics:
    def __init__(self, registry: CollectorRegistry = REGISTRY) -> None:
        self.up = Gauge(
            "xiaomi_airpurifier_up",
            "Connection status to the air purifier (1=ok, 0=error)",
            registry=registry,
        )
        self.pm25 = Gauge(
            "xiaomi_airpurifier_pm25",
            "Air quality PM2.5 (ug/m3)",
            registry=registry,
        )
        self.temperature = Gauge(
            "xiaomi_airpurifier_temperature_celsius",
            "Room temperature (C)",
            registry=registry,
        )
        self.humidity = Gauge(
            "xiaomi_airpurifier_humidity_percent",
            "Room humidity (%)",
            registry=registry,
        )
        self.motor_speed = Gauge(
            "xiaomi_airpurifier_motor_rpm",
            "Fan motor speed (RPM)",
            registry=registry,
        )
        self.filter_life = Gauge(
            "xiaomi_airpurifier_filter_life_percent",
            "Remaining filter life (%)",
            registry=registry,
        )
        self.filter_hours = Gauge(
            "xiaomi_airpurifier_filter_hours_used",
            "Filter usage duration (hours)",
            registry=registry,
        )
        self.power = Gauge(
            "xiaomi_airpurifier_power",
            "Power state (1=on, 0=off)",
            registry=registry,
        )
        self._numeric_fields: tuple[tuple[str, Gauge], ...] = (
            ("aqi", self.pm25),
            ("temperature", self.temperature),
            ("humidity", self.humidity),
            ("motor_speed", self.motor_speed),
            ("filter_life_remaining", self.filter_life),
            ("filter_hours_used", self.filter_hours),
        )

    def update(self, status: object) -> None:
        for attr, gauge in self._numeric_fields:
            value = getattr(status, attr, None)
            if value is not None:
                gauge.set(float(value))

        is_on = getattr(status, "is_on", None)
        if is_on is not None:
            self.power.set(1.0 if is_on else 0.0)

        self.up.set(1)

    def mark_down(self) -> None:
        self.up.set(0)


def create_device(config: Config) -> AirPurifierDevice:
    if config.device_type == "legacy":
        return AirPurifier(ip=config.device_ip, token=config.device_token)
    return AirPurifierMiot(ip=config.device_ip, token=config.device_token)


def collect_once(device: AirPurifierDevice, metrics: AirPurifierMetrics) -> bool:
    try:
        status = device.status()
    except Exception as exc:
        logger.warning("Failed to collect device status: %s", exc)
        metrics.mark_down()
        return False

    metrics.update(status)
    return True


def run(
    config: Config,
    *,
    stop_event: threading.Event | None = None,
    device: AirPurifierDevice | None = None,
    registry: CollectorRegistry = REGISTRY,
) -> None:
    stop = stop_event if stop_event is not None else threading.Event()
    dev = device if device is not None else create_device(config)
    metrics = AirPurifierMetrics(registry=registry)

    server, _thread = start_http_server(config.port, registry=registry)
    logger.info(
        "Exporter listening on port %d (type=%s, ip=%s, poll=%ds)",
        config.port,
        config.device_type,
        config.device_ip,
        config.poll_interval,
    )
    try:
        while not stop.is_set():
            collect_once(dev, metrics)
            stop.wait(config.poll_interval)
    finally:
        server.shutdown()
        server.server_close()
        logger.info("Exporter stopped")


def main() -> None:
    try:
        config = Config.from_env()
    except ValueError as exc:
        logging.basicConfig(
            level=logging.ERROR, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
        )
        logger.error("Invalid configuration: %s", exc)
        raise SystemExit(1) from exc

    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    stop_event = threading.Event()

    def _handle_signal(signum: int, _frame: FrameType | None) -> None:
        logger.info("Received %s, shutting down exporter...", signal.Signals(signum).name)
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    run(config, stop_event=stop_event)


if __name__ == "__main__":
    main()

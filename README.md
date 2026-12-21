# Xiaomi Air Purifier Exporter

Because apparently owning a fan with a HEPA filter feels incomplete until its RPM sits on a Prometheus dashboard next to your actual production servers. This tiny exporter polls a Xiaomi Air Purifier over the local network and serves the numbers at `/metrics`, so you can stare at PM2.5 graphs instead of opening a window.

## Requirements

- Docker and Docker Compose, assuming you already enjoy wrapping 160 lines of Python in a container
- Python 3.12 or newer plus `uv` if you prefer running it directly on your machine like some kind of minimalist

## Running with Docker Compose

Copy the example config and paste in your purifier's IP along with the 32-character Xiaomi token you spent way too long extracting from some sketchy script:

```bash
cp .env.example .env
```

Build and start the container:

```bash
docker compose up -d --build
```

Check `http://localhost:8002/metrics` (or whatever you stuffed into `EXPORTER_PORT` inside `.env`) and admire your glorious bedroom telemetry.

## Running locally with uv

Install the dependencies:

```bash
uv sync
```

Start it straight from the shell with your real values:

```bash
MI_IP=192.168.1.100 MI_TOKEN=00000000000000000000000000000000 uv run xiaomi-exporter
```

Run the checks before pretending everything works:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Environment variables

| Variable | Required | Default | What it does |
| --- | --- | --- | --- |
| `MI_IP` | Yes | - | Local IP address of the air purifier that probably switched IPs after your router rebooted |
| `MI_TOKEN` | Yes | - | 32-character hex device token from Xiaomi's delightfully user-friendly ecosystem |
| `MI_TYPE` | No | `miot` | `miot` for newer models, `legacy` for older ones (2, 2S, Pro) |
| `POLL_INTERVAL` | No | `30` | Seconds between polls (minimum `1`, unless you enjoy DDoSing a household appliance) |
| `PORT` | No | `8000` | HTTP port inside the app or container |
| `EXPORTER_PORT` | No | `8002` | Host port exposed by `docker-compose.yml` |
| `LOG_LEVEL` | No | `INFO` | Standard log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) |

## Exposed Prometheus metrics

| Metric | Description |
| --- | --- |
| `xiaomi_airpurifier_up` | `1` when the purifier actually answers, `0` when it ghosts you |
| `xiaomi_airpurifier_pm25` | PM2.5 reading in ug/m3 |
| `xiaomi_airpurifier_temperature_celsius` | Room temperature in Celsius |
| `xiaomi_airpurifier_humidity_percent` | Room humidity in percent |
| `xiaomi_airpurifier_motor_rpm` | Fan motor speed in RPM |
| `xiaomi_airpurifier_filter_life_percent` | Remaining filter life so you can ignore the replacement warning in high definition |
| `xiaomi_airpurifier_filter_hours_used` | Hours the filter has been suffering |
| `xiaomi_airpurifier_power` | `1` if it is on, `0` if you are breathing unfiltered air |

## Prometheus scrape config

Drop this into `prometheus.yml` and pretend your living room now has enterprise observability. Tag targets with `labels` so you can filter by room, device, or whatever else helps you justify running Prometheus for a fan:

```yaml
scrape_configs:
  - job_name: xiaomi_airpurifier
    scrape_interval: 30s
    static_configs:
      - targets: ["localhost:8002"]
        labels:
          room: "bedroom"
          device: "purifier-4"
      # Add more purifiers if your air quality anxiety scales horizontally:
      # - targets: ["localhost:8003"]
      #   labels:
      #     room: "living-room"
      #     device: "purifier-4-pro"
```

## Grafana dashboard

An import-ready dashboard lives at `grafana/dashboard.json` in case raw numbers feel too austere. In Grafana, open `Dashboards -> Import -> Upload dashboard JSON file`, pick `grafana/dashboard.json`, select your Prometheus data source, and enjoy five rows of charts dedicated to a box that blows air through paper.

Once it loads, the top bar lets you filter by `Job`, `Instance`, and `Room` (all multi-select). For any other Prometheus label you invented, like `device` or `floor`, click `Label Filters` (Grafana ad-hoc filter) and narrow down the graphs without touching a single query. Leaving `Room` on `All` still matches every series even if you never bothered adding a `room` label in Prometheus.

# Xiaomi Air Purifier Exporter

Exporter Prometheus sederhana untuk membaca status Xiaomi Air Purifier lewat jaringan lokal dan menampilkannya di endpoint `/metrics`.

## Kebutuhan

- Docker dan Docker Compose untuk menjalankan lewat container
- Python 3.12 atau lebih baru beserta `uv` jika dijalankan langsung di host

## Menjalankan dengan Docker Compose

Salin template konfigurasi lalu sesuaikan IP dan token perangkat:

```bash
cp .env.example .env
```

Jalankan container:

```bash
docker compose up -d --build
```

Periksa metrik di `http://localhost:8002/metrics`. Port host mengikuti nilai `EXPORTER_PORT` di `.env`.

## Menjalankan secara lokal dengan uv

Pasang dependensi:

```bash
uv sync
```

Jalankan exporter dengan variabel environment dari `.env` atau langsung dari shell:

```bash
MI_IP=192.168.1.100 MI_TOKEN=00000000000000000000000000000000 uv run xiaomi-exporter
```

Perintah pengecekan lokal:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Variabel environment

| Variabel | Wajib | Default | Keterangan |
| --- | --- | --- | --- |
| `MI_IP` | Ya | - | Alamat IP lokal Xiaomi Air Purifier |
| `MI_TOKEN` | Ya | - | Token perangkat Xiaomi (32 karakter hex) |
| `MI_TYPE` | Tidak | `miot` | Gunakan `miot` untuk seri baru atau `legacy` untuk seri lama (2, 2S, Pro) |
| `POLL_INTERVAL` | Tidak | `30` | Jeda polling perangkat dalam detik (minimal `1`) |
| `PORT` | Tidak | `8000` | Port HTTP server di dalam aplikasi atau container |
| `EXPORTER_PORT` | Tidak | `8002` | Port yang dibuka di host oleh `docker-compose.yml` |
| `LOG_LEVEL` | Tidak | `INFO` | Level log (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`) |

## Metrik Prometheus

| Metrik | Keterangan |
| --- | --- |
| `xiaomi_airpurifier_up` | Status koneksi ke perangkat (`1` berhasil, `0` gagal) |
| `xiaomi_airpurifier_pm25` | Kadar PM2.5 dalam ug/m3 |
| `xiaomi_airpurifier_temperature_celsius` | Suhu ruangan dalam derajat Celsius |
| `xiaomi_airpurifier_humidity_percent` | Kelembapan ruangan dalam persen |
| `xiaomi_airpurifier_motor_rpm` | Kecepatan kipas dalam RPM |
| `xiaomi_airpurifier_filter_life_percent` | Sisa umur filter dalam persen |
| `xiaomi_airpurifier_filter_hours_used` | Durasi pemakaian filter dalam jam |
| `xiaomi_airpurifier_power` | Status daya perangkat (`1` menyala, `0` mati) |

## Contoh konfigurasi Prometheus

```yaml
scrape_configs:
  - job_name: xiaomi_airpurifier
    scrape_interval: 30s
    static_configs:
      - targets: ["localhost:8002"]
```

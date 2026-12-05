"""Fetch current weather + air quality from Open-Meteo and append one row to data.csv."""
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

# --- Config: yahan city badlo ---
CITY = "Ahmedabad"
LAT, LON = 23.0225, 72.5714
TZ = "Asia/Kolkata"
# --------------------------------

DATA_FILE = Path("data.csv")
TIMEOUT = 30

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AQI_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

WEATHER_VARS = [
    "temperature_2m", "relative_humidity_2m", "apparent_temperature",
    "precipitation", "wind_speed_10m", "surface_pressure", "weather_code",
]
AQI_VARS = [
    "pm10", "pm2_5", "carbon_monoxide", "nitrogen_dioxide",
    "sulphur_dioxide", "ozone", "us_aqi",
]

COLUMNS = ["fetched_at", "city", "api_time"] + WEATHER_VARS + AQI_VARS


def get_current(url: str, variables: list[str]) -> dict:
    r = requests.get(
        url,
        params={
            "latitude": LAT,
            "longitude": LON,
            "current": ",".join(variables),
            "timezone": TZ,
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return r.json()["current"]


def main() -> None:
    weather = get_current(WEATHER_URL, WEATHER_VARS)
    aqi = get_current(AQI_URL, AQI_VARS)

    row = {
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "city": CITY,
        "api_time": weather.get("time"),  # local time (IST) as reported by API
    }
    for v in WEATHER_VARS:
        row[v] = weather.get(v)
    for v in AQI_VARS:
        row[v] = aqi.get(v)

    write_header = not DATA_FILE.exists() or DATA_FILE.stat().st_size == 0
    with DATA_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)

    print(f"Saved: {row}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Collector failed: {e}", file=sys.stderr)
        sys.exit(1)

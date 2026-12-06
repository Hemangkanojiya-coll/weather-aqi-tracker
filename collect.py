"""Fetch current weather + air quality for all Gujarat districts (Open-Meteo)
and append one row per district to data.csv."""
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

TZ = "Asia/Kolkata"

# (district, district HQ latitude, longitude)
DISTRICTS = [
    ("Ahmedabad", 23.0225, 72.5714),
    ("Amreli", 21.6032, 71.2221),
    ("Anand", 22.5645, 72.9289),
    ("Aravalli", 23.4630, 73.2990),
    ("Banaskantha", 24.1722, 72.4381),
    ("Bharuch", 21.7051, 72.9959),
    ("Bhavnagar", 21.7645, 72.1519),
    ("Botad", 22.1704, 71.6664),
    ("Chhota Udepur", 22.3054, 74.0139),
    ("Dahod", 22.8340, 74.2551),
    ("Dang", 20.7580, 73.6866),
    ("Devbhumi Dwarka", 22.2050, 69.6570),
    ("Gandhinagar", 23.2156, 72.6369),
    ("Gir Somnath", 20.9077, 70.3679),
    ("Jamnagar", 22.4707, 70.0577),
    ("Junagadh", 21.5222, 70.4579),
    ("Kheda", 22.6916, 72.8634),
    ("Kutch", 23.2420, 69.6669),
    ("Mahisagar", 23.1286, 73.6107),
    ("Mehsana", 23.5880, 72.3693),
    ("Morbi", 22.8173, 70.8378),
    ("Narmada", 21.8700, 73.5000),
    ("Navsari", 20.9467, 72.9520),
    ("Panchmahal", 22.7757, 73.6143),
    ("Patan", 23.8493, 72.1266),
    ("Porbandar", 21.6417, 69.6293),
    ("Rajkot", 22.3039, 70.8022),
    ("Sabarkantha", 23.5970, 72.9690),
    ("Surat", 21.1702, 72.8311),
    ("Surendranagar", 22.7277, 71.6486),
    ("Tapi", 21.1100, 73.3900),
    ("Vadodara", 22.3072, 73.1812),
    ("Valsad", 20.5992, 72.9342),
    ("Vav-Tharad", 24.3960, 71.6330),
]

DATA_FILE = Path("data.csv")
TIMEOUT = 60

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


def get_current(url: str, variables: list[str]) -> list[dict]:
    """One request for all districts. Returns list of 'current' dicts in order."""
    r = requests.get(
        url,
        params={
            "latitude": ",".join(str(d[1]) for d in DISTRICTS),
            "longitude": ",".join(str(d[2]) for d in DISTRICTS),
            "current": ",".join(variables),
            "timezone": TZ,
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict):  # single location -> dict
        data = [data]
    if len(data) != len(DISTRICTS):
        raise ValueError(f"Expected {len(DISTRICTS)} results, got {len(data)}")
    return [item["current"] for item in data]


def main() -> None:
    weather = get_current(WEATHER_URL, WEATHER_VARS)
    aqi = get_current(AQI_URL, AQI_VARS)
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    rows = []
    for (name, _, _), w, a in zip(DISTRICTS, weather, aqi):
        row = {"fetched_at": fetched_at, "city": name, "api_time": w.get("time")}
        for v in WEATHER_VARS:
            row[v] = w.get(v)
        for v in AQI_VARS:
            row[v] = a.get(v)
        rows.append(row)

    write_header = (
        not DATA_FILE.exists()
        or not DATA_FILE.read_text(encoding="utf-8-sig").strip()
    )
    with DATA_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} districts at {fetched_at}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Collector failed: {e}", file=sys.stderr)
        sys.exit(1)

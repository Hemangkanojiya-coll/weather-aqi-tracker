"""Clean data.csv -> clean.csv (hourly, IST, with category/hour/weekday columns)."""
import io

import pandas as pd

WEATHER_CODES = {
    0: "Clear", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Drizzle", 53: "Drizzle", 55: "Drizzle",
    61: "Rain", 63: "Rain", 65: "Heavy rain", 80: "Showers", 81: "Showers",
    82: "Heavy showers", 95: "Thunderstorm", 96: "Thunderstorm", 99: "Thunderstorm",
}


def aqi_category(v):
    # US AQI bands (Open-Meteo's us_aqi)
    if pd.isna(v):
        return None
    if v <= 50:
        return "Good"
    if v <= 100:
        return "Moderate"
    if v <= 150:
        return "Unhealthy for Sensitive"
    if v <= 200:
        return "Unhealthy"
    if v <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def main() -> None:
    # Header line dhundo (shuru ki kharab / khali lines chhod do)
    with open("data.csv", encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip().startswith("fetched_at")), None)
    if start is None:
        raise SystemExit(
            "ERROR: data.csv mein header line (fetched_at,...) nahi mili.\n"
            f"Pehli lines: {lines[:3]}\n"
            "Fix: data.csv delete karke workflow dobara chalao."
        )
    df = pd.read_csv(io.StringIO("\n".join(lines[start:])), on_bad_lines="skip")
    df.columns = df.columns.str.strip()
    print(f"Header line {start + 1} par mili, {len(df)} rows padhi")

    # UTC -> IST, round to the hour
    ts = pd.to_datetime(df["fetched_at"], utc=True).dt.tz_convert("Asia/Kolkata")
    df["datetime_ist"] = ts.dt.floor("h").dt.tz_localize(None)

    # one row per city per hour (keep the latest fetch)
    df = (
        df.sort_values("fetched_at")
        .drop_duplicates(subset=["city", "datetime_ist"], keep="last")
        .copy()
    )

    df["date"] = df["datetime_ist"].dt.date
    df["hour"] = df["datetime_ist"].dt.hour
    df["weekday"] = df["datetime_ist"].dt.day_name()
    df["weekday_num"] = df["datetime_ist"].dt.dayofweek
    df["month"] = df["datetime_ist"].dt.month_name()
    df["aqi_category"] = df["us_aqi"].apply(aqi_category)
    df["weather"] = df["weather_code"].map(WEATHER_CODES).fillna("Other")

    cols = [
        "datetime_ist", "date", "hour", "weekday", "weekday_num", "month", "city",
        "temperature_2m", "apparent_temperature", "relative_humidity_2m",
        "precipitation", "wind_speed_10m", "surface_pressure", "weather",
        "pm2_5", "pm10", "nitrogen_dioxide", "sulphur_dioxide", "ozone",
        "carbon_monoxide", "us_aqi", "aqi_category",
    ]
    df[cols].sort_values("datetime_ist").to_csv("clean.csv", index=False)
    print(f"clean.csv: {len(df)} rows")


if __name__ == "__main__":
    main()

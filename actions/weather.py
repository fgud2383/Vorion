"""
Sessiz arka plan hava durumu ve çok günlük tahmin (tarayıcı açmadan).
Anlık durum + Bugün + Yarın + Öbür Gün tahminlerini wttr.in / Open-Meteo üzerinden getirir.
"""

from __future__ import annotations

import os

import requests

try:
    from app_config import get_app_config_value
except Exception:
    def get_app_config_value(key, default=None):
        return default


def _wttr_forecast(target: str) -> str | None:
    response = requests.get(
        f"https://wttr.in/{target}",
        params={"format": "j1"},
        timeout=10,
        headers={"User-Agent": "VORION-Windows/1.0"},
    )
    response.raise_for_status()
    payload = response.json()
    current = (payload.get("current_condition") or [{}])[0]
    temp_c = current.get("temp_C")
    feels_like = current.get("FeelsLikeC")
    weather_desc = ((current.get("weatherDesc") or [{}])[0]).get("value", "")
    humidity = current.get("humidity")

    parts = []
    if temp_c:
        parts.append(f"{temp_c} derece")
    if weather_desc:
        parts.append(weather_desc.lower())
    if feels_like and feels_like != temp_c:
        parts.append(f"hissedilen {feels_like} derece")
    if humidity:
        parts.append(f"nem yüzde {humidity}")

    if not parts:
        return None

    summary = f"{target} için hava durumu: " + ", ".join(parts) + "."

    # Çok günlük tahmin (Bugün, Yarın, Öbür gün) — tarayıcı açmadan arka planda
    days = payload.get("weather") or []
    day_labels = ("Bugün", "Yarın", "Öbür gün")
    forecast_bits = []
    for idx, label in enumerate(day_labels):
        if idx >= len(days):
            break
        d = days[idx]
        hi = d.get("maxtempC")
        lo = d.get("mintempC")
        hourly = d.get("hourly") or []
        mid = hourly[len(hourly) // 2] if hourly else {}
        desc = ((mid.get("weatherDesc") or [{}])[0]).get("value", "")
        rain = mid.get("chanceofrain")
        bit = f"{label}: {lo}–{hi}°C"
        if desc:
            bit += f" ({desc.lower()})"
        if rain and str(rain).isdigit() and int(rain) > 0:
            bit += f", yağış %{rain}"
        forecast_bits.append(bit)

    if forecast_bits:
        summary += " Tahmin — " + " | ".join(forecast_bits) + "."
    return summary


def _open_meteo_forecast(target: str) -> str | None:
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": target, "count": 1, "language": "tr", "format": "json"},
        timeout=8,
    )
    geo.raise_for_status()
    results = geo.json().get("results") or []
    if not results:
        return None
    lat, lon = results[0]["latitude"], results[0]["longitude"]
    city_name = results[0].get("name") or target

    fc = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": 3,
        },
        timeout=8,
    )
    fc.raise_for_status()
    data = fc.json()
    cur = data.get("current") or {}
    daily = data.get("daily") or {}

    t_now = cur.get("temperature_2m")
    feels = cur.get("apparent_temperature")
    hum = cur.get("relative_humidity_2m")
    summary = f"{city_name} için hava durumu: {t_now} derece, hissedilen {feels} derece, nem yüzde {hum}."

    maxs = daily.get("temperature_2m_max") or []
    mins = daily.get("temperature_2m_min") or []
    rains = daily.get("precipitation_probability_max") or []
    bits = []
    for idx, label in enumerate(("Bugün", "Yarın", "Öbür gün")):
        if idx < len(maxs) and idx < len(mins):
            bit = f"{label}: {mins[idx]}–{maxs[idx]}°C"
            if idx < len(rains) and rains[idx] is not None:
                bit += f", yağış %{rains[idx]}"
            bits.append(bit)
    if bits:
        summary += " Tahmin — " + " | ".join(bits) + "."
    return summary


def get_weather_summary(location: str | None = None) -> str:
    configured = str(get_app_config_value("weather_location", "") or "").strip()
    target = (
        (location or "").strip()
        or os.environ.get("JARVIS_WEATHER_LOCATION", "").strip()
        or configured
        or "Izmir"
    )
    for fn in (_wttr_forecast, _open_meteo_forecast):
        try:
            res = fn(target)
            if res:
                return res
        except Exception:
            continue
    return "Hava durumu bilgisi şu anda alınamadı."

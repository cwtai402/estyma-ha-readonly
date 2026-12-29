"""Pure telemetry normalization (unknown/malformed data is not zero)."""
from dataclasses import dataclass
import math
import re
from typing import Any

from .const import MAX_AGE_SECONDS


@dataclass(frozen=True)
class Field:
    key: str
    name: str
    unit: str | None = None
    low: float | None = None
    high: float | None = None


FIELDS = {
    "boiler_temperature": Field("kociol_temp_sub1", "Temperatura kotła", "°C", 0, 130),
    "return_temperature": Field("temp_powrotu_sub1", "Temperatura powrotu", "°C", 0, 130),
    "exhaust_temperature": Field("kociol_temp_spalin_sub1", "Temperatura spalin", "°C", -30, 600),
    "target_temperature": Field("kociol_temp_zad_sub1", "Temperatura zadana kotła", "°C", 0, 130),
    "burner_power": Field("moc_palnika_sub1", "Moc palnika", "%", 0, 100),
    "burner_status": Field("palnik_status_sub1", "Stan palnika"),
    "pump_status": Field("kociol_stan_pompy_sub1", "Stan pompy kotłowej"),
    "outside_temperature": Field("temp_zewnetrzna_sub1", "Temperatura zewnętrzna", "°C", -70, 70),
    "fuel_total": Field("licznik_paliwa_sub1", "Licznik pelletu", "kg", 0, 100000000),
    "fuel_today": Field("__fuel_today", "Pellet dzisiaj", "kg", 0, 100000),
    "buffer_top": Field("bufor_temp_gor_sub1", "Bufor góra (Estyma)", "°C", 0, 130),
    "buffer_bottom": Field("bufor_temp_dol_sub1", "Bufor dół (Estyma)", "°C", 0, 130),
    "fuel_fill": Field("ilosc_paliwa_zbiornik_sub1", "Poziom pelletu (wskazanie sterownika)"),
    "alarm_count": Field("ilosc_alarmow", "Liczba alarmów", "count", 0, 100000),
}


def number(value: Any, unit: str | None, low: float | None = None, high: float | None = None) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        result = float(value)
    elif isinstance(value, str):
        # Some Estyma values are unit-labelled strings, others numbers (including trailing spaces).
        raw = value.strip().replace("\u00a0", " ")
        suffix = {"°C": r"(?:\s*°?\s*C)?", "kg": r"(?:\s*kg)?", "%": r"(?:\s*%)?", "count": ""}.get(unit, "")
        match = re.fullmatch(r"([+-]?\d+(?:[.,]\d+)?)" + suffix, raw, flags=re.IGNORECASE)
        if not match:
            return None
        result = float(match.group(1).replace(",", "."))
    else:
        return None
    if not math.isfinite(result) or (low is not None and result < low) or (high is not None and result > high):
        return None
    return result


def sample_age(raw: Any) -> int | None:
    if not isinstance(raw, dict):
        return None
    # The portal's public upstream examples contain e.g. "0d 0h:0m:10s".
    val = raw.get("diff")
    if not isinstance(val, str):
        return None
    parts = re.fullmatch(r"\s*(\d+)d\s+(\d+)h:(\d+)m:(\d+)s\s*", val, flags=re.I)
    if not parts:
        return None
    d, h, m, s = map(int, parts.groups())
    return d * 86400 + h * 3600 + m * 60 + s


def normalize(raw: dict[str, Any]) -> dict[str, Any]:
    online = raw.get("online")
    age = sample_age(online)
    flag = online.get("is_online") if isinstance(online, dict) else None
    is_online = flag is True or (isinstance(flag, (str, int)) and str(flag).lower() in ("true", "1", "yes", "tak", "online"))
    result = {"age": age, "fresh": is_online and age is not None and age < MAX_AGE_SECONDS, "values": {}}
    out = result["values"]
    for key, field in FIELDS.items():
        value = raw.get(field.key)
        if field.unit:
            out[key] = number(value, field.unit, field.low, field.high)
        else:
            out[key] = str(value).strip()[:100] if isinstance(value, (str, int, float, bool)) and str(value).strip() not in ("", "---", "-") else None
    # For this verified installation the portal counters are in tenths of a kg.
    raw_total = out.get("fuel_total")
    total = round(raw_total / 10, 3) if raw_total is not None else None
    out["fuel_total"] = total
    day = raw.get("daystats_data")
    start = number(day.get("pierwszy_pomiar_paliwa"), "kg", 0, 100000000) if isinstance(day, dict) else None
    start = round(start / 10, 3) if start is not None else None
    if total is not None and start is not None and 0 <= total - start <= 100000:
        out["fuel_today"] = round(total - start, 3)
    else:
        out["fuel_today"] = None
    return result

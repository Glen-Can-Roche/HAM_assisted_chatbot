import math
from datetime import datetime


def recommend_bands(goal="dx", solar_flux=120, kp_index=2, utc_hour=None):
    goal = (goal or "").strip().lower()
    if goal not in {"dx", "local"}:
        goal = "general"

    if utc_hour is None:
        utc_hour = datetime.utcnow().hour

    day = 6 <= int(utc_hour) < 18
    flux = float(solar_flux)
    kp = float(kp_index)

    if goal == "local":
        picks = ["2m", "70cm"]
        reason = "VHF/UHF is often most reliable for local/regional coverage."
    elif day:
        picks = ["20m", "17m" if flux > 130 else "15m"]
        reason = "Daytime ionization often supports higher HF bands."
    else:
        picks = ["40m", "80m"]
        reason = "Nighttime often favors lower HF bands for longer paths."

    if kp >= 5:
        reason += " Geomagnetic activity is high; conditions may be unstable."
    elif flux >= 170:
        reason += " High solar flux may improve upper-HF opportunities."

    return {
        "goal": goal,
        "utc_hour": int(utc_hour),
        "bands": picks,
        "summary": reason,
    }


def estimate_grayline_utc(latitude, day_of_year=None):
    if day_of_year is None:
        day_of_year = datetime.utcnow().timetuple().tm_yday

    lat = math.radians(max(min(float(latitude), 89.0), -89.0))
    decl = math.radians(23.44) * math.sin(math.radians((360 / 365.0) * (day_of_year - 81)))

    cos_omega = -math.tan(lat) * math.tan(decl)

    if cos_omega >= 1:
        return {"sunrise_utc": None, "sunset_utc": None, "note": "Polar night at this latitude/day."}
    if cos_omega <= -1:
        return {"sunrise_utc": None, "sunset_utc": None, "note": "Midnight sun at this latitude/day."}

    omega = math.degrees(math.acos(cos_omega))
    daylight_hours = (2 * omega) / 15.0
    sunrise = 12.0 - daylight_hours / 2.0
    sunset = 12.0 + daylight_hours / 2.0

    return {
        "sunrise_utc": _format_hour(sunrise),
        "sunset_utc": _format_hour(sunset),
        "note": "Approximation for planning grayline operation.",
    }


def _format_hour(decimal_hour):
    hour = int(decimal_hour) % 24
    minute = int(round((decimal_hour - int(decimal_hour)) * 60)) % 60
    return f"{hour:02d}:{minute:02d}"

from __future__ import annotations

from datetime import date


def today_dmy() -> str:
    return date.today().strftime("%d-%m-%Y")


def today_ymd() -> str:
    return date.today().isoformat()


def dmy_to_ymd(dmy: str) -> str:
    cleaned = dmy.strip()
    if not cleaned:
        return ""
    try:
        parts = cleaned.split("-")
        if len(parts) == 3:
            return f"{parts[2]}-{parts[1]}-{parts[0]}"
        return cleaned
    except Exception:
        return cleaned


def ymd_to_dmy(ymd: str) -> str:
    cleaned = ymd.strip()
    if not cleaned:
        return ""
    try:
        parts = cleaned.split("-")
        if len(parts) == 3:
            return f"{parts[2]}-{parts[1]}-{parts[0]}"
        if "T" in cleaned:
            parts = cleaned.split("T")[0].split("-")
            if len(parts) == 3:
                return f"{parts[2]}-{parts[1]}-{parts[0]}"
        return cleaned[:10] if cleaned else ""
    except Exception:
        return cleaned


def parse_dmy(dmy: str) -> date | None:
    try:
        parts = dmy.strip().split("-")
        if len(parts) == 3:
            return date(int(parts[2]), int(parts[1]), int(parts[0]))
        return None
    except (ValueError, IndexError):
        return None


def validate_dmy(dmy: str) -> bool:
    return parse_dmy(dmy) is not None

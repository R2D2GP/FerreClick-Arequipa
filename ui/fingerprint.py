from __future__ import annotations

import hashlib
import json
import subprocess


def _wmic(query: str) -> str:
    try:
        r = subprocess.run(
            ["wmic"] + query.strip().split(),
            capture_output=True,
            text=True,
            timeout=5,
        )
        lines = [line.strip() for line in r.stdout.strip().splitlines() if line.strip()]
        return lines[-1] if lines else ""
    except Exception:
        return ""


def get_machine_fingerprint() -> str:
    mac = _wmic("path Win32_NetworkAdapterConfiguration where IPEnabled=true get MACAddress")
    if not mac:
        mac = _wmic("nic where NetEnabled=true get MACAddress")
    disk = _wmic("diskdrive get SerialNumber")
    board = _wmic("baseboard get SerialNumber")
    raw = json.dumps({"mac": mac, "disk": disk, "board": board}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def get_fingerprint_components() -> dict[str, str]:
    mac = _wmic("path Win32_NetworkAdapterConfiguration where IPEnabled=true get MACAddress")
    if not mac:
        mac = _wmic("nic where NetEnabled=true get MACAddress")
    disk = _wmic("diskdrive get SerialNumber")
    board = _wmic("baseboard get SerialNumber")
    return {"mac": mac, "disk": disk, "board": board}

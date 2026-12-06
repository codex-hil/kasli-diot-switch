#!/usr/bin/env python3
"""Enforce XC7A200T switch limits on a measured Vivado utilization report."""
import argparse
import json
import re
from pathlib import Path

LIMITS = {
    "Slice LUTs": 67300, "Slice Registers": 134600,
    "Block RAM Tile": 182.5, "DSPs": 370,
    "GTPE2_CHANNEL": 16, "BUFGCTRL": 32,
    "PLLE2_ADV": 10, "MMCME2_ADV": 10,
}


FULL_DEVICE_LIMITS = dict(LIMITS, **{"Slice LUTs":134600,"Slice Registers":269200,"Block RAM Tile":365,"DSPs":740})

def check(report, diagnostic_full_device=False):
    limits = FULL_DEVICE_LIMITS if diagnostic_full_device else LIMITS
    source = report.read_text()
    measured = {}
    violations = []
    device = re.search(r"Device\s*:\s*(\S+)", source)
    if device is None or device[1].lower() != "xc7a200tffg1156-3":
        violations.append("Report device does not match xc7a200tffg1156-3")
    for name, limit in limits.items():
        match = re.search(r'^\|\s*' + re.escape(name) + r'\*?\s*\|\s*([\d.]+)\s*\|', source, re.M)
        if match is None:
            violations.append(f"Missing measured field: {name}")
            continue
        used = float(match[1])
        measured[name] = {"used": used, "limit": limit}
        if used > limit:
            violations.append(f"{name}: {used:g} exceeds {limit:g}")
    return {"report": str(report), "part": "xc7a200tffg1156-3",
            "reported_device": device[1] if device else None,
            "resource_policy": "owner_authorized_full_device_diagnostic" if diagnostic_full_device else "original_project_limits",
            "measured": measured, "violations": violations,
            "resource_limits_met": not violations,
            "product_signoff": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostic-full-device",action="store_true",help="Owner-authorized diagnostic build may use physical device capacity")
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    results = [check(report,args.diagnostic_full_device) for report in args.reports]
    print(json.dumps(results, indent=2))
    raise SystemExit(0 if all(r["resource_limits_met"] for r in results) else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Read-only Linux inventory for selecting a raw Ethernet traffic generator.

Does not change interfaces, drivers, offloads, addresses or kernel parameters.
"""
import argparse
import json
import platform
import re
import shutil
import subprocess
from pathlib import Path


def command(args):
    if not shutil.which(args[0]):
        return {"available": False, "command": args}
    try:
        result = subprocess.run(args, text=True, capture_output=True, timeout=15)
        return {"command": args, "returncode": result.returncode,
                "stdout": result.stdout, "stderr": result.stderr}
    except subprocess.TimeoutExpired:
        return {"command": args, "timeout": True}


def read(path):
    try:
        return path.read_text().strip()
    except (OSError, ValueError):
        return None


PCI_ADDRESS = re.compile(r'^[0-9a-fA-F]{4}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]$')
PCI_FIELDS = ('vendor', 'device', 'class', 'numa_node', 'current_link_speed',
              'current_link_width', 'max_link_speed', 'max_link_width')


def pci_path(device):
    """Read endpoint then actual upstream PCI bridges from sysfs ancestry.

    A bridge shared by several NICs must be assessed once for aggregate traffic.
    No bandwidth or CPU qualification is inferred from these attributes alone.
    """
    device = Path(device).resolve()
    # A USB NIC's PCIe ancestor is its USB host controller, not a NIC endpoint.
    if not PCI_ADDRESS.fullmatch(device.name):
        return []
    return [dict(address=node.name, device_path=str(node),
                 **{field: read(node / field) for field in PCI_FIELDS})
            for node in [device, *device.parents] if PCI_ADDRESS.fullmatch(node.name)]


def shared_upstream(interfaces):
    sharing = {}
    for name, info in interfaces.items():
        for bridge in info['pci_path_endpoint_to_root'][1:]:
            sharing.setdefault(bridge['address'], []).append(name)
    return {address: names for address, names in sorted(sharing.items()) if len(names) > 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interfaces", nargs="*", help="Test NICs only; default lists available names without querying them")
    parser.add_argument("--output", type=Path, default=Path("ekf-inventory.json"))
    args = parser.parse_args()
    net = Path("/sys/class/net")
    report = {"platform": platform.platform(), "machine": platform.machine(),
              "available_interfaces": sorted(p.name for p in net.iterdir()),
              "cpu": command(["lscpu"]), "pci": command(["lspci", "-nn"]),
              "pci_tree": command(["lspci", "-tv"]), "interfaces": {},
              "status": "READ_ONLY_INVENTORY_NOT_A_THROUGHPUT_MEASUREMENT",
              "limitations": ["Shared chipset/DMI/SoC fabric may not appear as a common PCI bridge",
                              "No shared visible bridge does not prove independent bandwidth",
                              "USB/virtual interfaces have no direct NIC PCI endpoint in this report"]}
    for name in args.interfaces:
        if Path(name).name != name or not (net / name).is_dir():
            parser.error(f"Unknown interface: {name}")
        device = (net / name / "device").resolve()
        info = {"device_path": str(device), "net": {}, "pci": {}}
        for field in ("speed", "duplex", "mtu", "operstate", "carrier"):
            info["net"][field] = read(net / name / field)
        info["pci_path_endpoint_to_root"] = pci_path(device)
        for field in PCI_FIELDS:
            info["pci"][field] = read(device / field)
        info["ethtool"] = [command(["ethtool", flag, name]) for flag in ("-i", "-k", "-g", "-l", "-S")]
        report["interfaces"][name] = info
    report["shared_upstream_pci_devices"] = shared_upstream(report["interfaces"])
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()

"""Offline NFC source checks. Input strings come from sanitized build metadata."""
import re
from xml.etree import ElementTree


def review(config, init, service_contexts, manifest, *, executable_type,
           chip_id, native_abis):
    issues = []
    defaults = ("DEFAULT_AID_ROUTE", "DEFAULT_ISODEP_ROUTE", "DEFAULT_OFFHOST_ROUTE",
                "DEFAULT_NFCF_ROUTE", "DEFAULT_SYS_CODE_ROUTE")
    values = {k: [] for k in defaults}
    for line in config.splitlines():
        key, sep, value = line.partition("#")[0].partition("=")
        if sep and key.strip() in values:
            values[key.strip()].append(value.strip())
    for key, entries in values.items():
        if len(entries) != 1 or not re.fullmatch(r"(?:0[xX])?0+", entries[0]):
            issues.append(key)
    services = []
    current = None
    binary = "/vendor/bin/hw/vendor.nxp.hardware.nfc@1.2-service"
    for line in init.splitlines():
        words = line.partition("#")[0].split()
        if not words:
            continue
        if words[0] in ("on", "service", "import"):
            current = None
            if words[:3] == ["service", "vendor.nfc_hal_service", binary]:
                current = []
                services.append(current)
        elif words[0] == "interface" and current is not None:
            current.append(words[1:])
    if len(services) != 1:
        issues.append("HAL service")
    tree = ElementTree.fromstring(manifest)
    for package, version, interface in (("android.hardware.nfc", "1.2", "INfc"),
                                         ("vendor.nxp.hardware.nfc", "1.1", "INqNfc")):
        name = f"@{version}::{interface}"
        if len(services) != 1 or services[0].count([package + name, "default"]) != 1:
            issues.append("init " + interface)
        matched = False
        for hal in tree.findall("hal"):
            if (hal.get("format", "hidl") != "hidl" or hal.findtext("name") != package
                    or hal.findtext("transport") != "hwbinder"):
                continue
            if name + "/default" in [e.text for e in hal.findall("fqname")]:
                matched = True
            if version in [e.text for e in hal.findall("version")]:
                matched |= any(node.findtext("name") == interface and
                               "default" in [e.text for e in node.findall("instance")]
                               for node in hal.findall("interface"))
        if not matched:
            issues.append("manifest " + interface)
    contexts = [line.partition("#")[0].split() for line in service_contexts.splitlines()]
    if [row for row in contexts if row and row[0] == "mi_nfc"] != [
            ["mi_nfc", "u:object_r:nfc_service:s0"]]:
        issues.append("service context")
    if executable_type != "hal_nfc_default_exec":
        issues.append("HAL executable type")
    if chip_id != 0x51:
        issues.append("chip selector")
    for library in ("libnfc-nci-pn553.so", "libnqnfc_nci_jni.so"):
        if native_abis.get(library) != "AArch64":
            issues.append(library)
    return issues

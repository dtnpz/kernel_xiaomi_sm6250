"""K07 read-only comparison of independent kernel outputs on a hosted runner."""
from pathlib import Path
import argparse
import re
import subprocess


def config(path):
    values = {}
    for line in path.read_text().splitlines():
        m = re.fullmatch(r"(CONFIG_\w+)=(.+)|# (CONFIG_\w+) is not set", line)
        if m:
            key = m[1] or m[3]
            if key in values:
                raise ValueError("duplicate config " + key)
            values[key] = m[2] or "n"
    if values.get("CONFIG_MODVERSIONS") != "y" or len(values) < 100:
        raise ValueError("missing config or symbol version support")
    return values


def exports(path):
    result = {}
    for line in path.read_text().splitlines():
        crc, name, owner, kind, *namespace = line.split()
        if name in result or not re.fullmatch(r"0x[0-9a-fA-F]{8}", crc):
            raise ValueError("invalid or duplicate export " + name)
        result[name] = (int(crc, 16), owner, kind, tuple(namespace))
    if "module_layout" not in result:
        raise ValueError("missing kernel exports")
    return result


def compare(left, right, label):
    for key in sorted(left.keys() | right.keys()):
        if left.get(key) != right.get(key):
            print(label, key, left.get(key), right.get(key))


def run(*args):
    return subprocess.check_output(args, text=True).splitlines()


def main():
    parser = argparse.ArgumentParser()
    for name in ("generic", "vendor", "allowlist", "modules"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.generic.samefile(args.vendor):
        raise ValueError("independent builds required")
    for rel in ("include/config/kernel.release", ".config", "Module.symvers"):
        if (args.generic / rel).samefile(args.vendor / rel):
            raise ValueError("shared input " + rel)
    a, b = [config(p / ".config") for p in (args.generic, args.vendor)]
    g, v = [exports(p / "Module.symvers") for p in (args.generic, args.vendor)]
    compare(a, b, "CONFIG_DELTA")
    compare(g, v, "EXPORT_DELTA")
    allow = set(args.allowlist.read_text().splitlines())
    if not allow or any(not re.fullmatch(r"[A-Za-z_]\w*", n) for n in allow):
        raise ValueError("expected one approved KMI symbol per line")
    manifest = args.modules.read_text().splitlines()
    if not manifest or len(manifest) != len(set(manifest)):
        raise ValueError("empty or duplicate vendor module manifest")
    root = args.vendor.resolve()
    owners = set()
    modules = []
    for rel in manifest:
        path = (root / rel).resolve(strict=True)
        if not path.is_relative_to(root) or path.suffix != ".ko":
            raise ValueError("expected uncompressed in-tree module")
        owner = path.relative_to(root).with_suffix("").as_posix()
        if owner in owners:
            raise ValueError("repeated module")
        owners.add(owner)
        modules.append(path)
    issues = 0
    release = (args.generic / "include/config/kernel.release").read_text().strip()
    if not release:
        raise ValueError("empty release")
    for module in modules:
        if run("modinfo", "-F", "vermagic", module)[0].split()[0] != release:
            print("RELEASE_REVIEW", module.name)
            issues += 1
        versions = {}
        for line in run("modprobe", "--show-modversions", module):
            crc, key = line.split()
            versions[key] = int(crc, 16)
        if "module_layout" not in versions:
            raise ValueError("missing version table " + module.name)
        undef = {line.split()[-1] for line in run("llvm-nm", "--undefined-only", module) if line.strip()}
        for key in sorted(undef | versions.keys()):
            source, target = v.get(key), g.get(key)
            if source is None or source[0] != versions.get(key):
                reason = "MISSING_OR_UNVERSIONED"
            elif source[1] in owners and source[1] != module.relative_to(root).with_suffix("").as_posix():
                reason = "VENDOR_PEER" if target is None else "DUPLICATE_PROVIDER_REVIEW"
            elif target is None:
                reason = "NO_GENERIC_EXPORT"
            elif source != target:
                reason = "CRC_OR_PROVIDER_DRIFT"
            elif key not in allow:
                reason = "OUTSIDE_KMI"
            else:
                reason = "KMI_MATCH"
            print(reason, module.name, key)
            issues += int(reason not in ("KMI_MATCH", "VENDOR_PEER"))
    print("modules", len(modules), "findings", issues)
    return int(issues > 0)


if __name__ == "__main__":
    raise SystemExit(main())

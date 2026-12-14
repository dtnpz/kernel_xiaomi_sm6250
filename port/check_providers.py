"""P01.2 offline provider audit. Reads build outputs only."""
from graphlib import TopologicalSorter
from pathlib import Path
import sys

# Name after module-name normalization. Edges are conservative prerequisites,
# not inferred driver probe events.
PROVIDERS = {
    "cmd_db": ("QCOM_COMMAND_DB", ()),
    "qcom_rpmh": ("QCOM_RPMH", ("cmd_db",)),
    "clk_rpmh": ("QCOM_CLK_RPMH", ("qcom_rpmh",)),
    "qcom_rpmh_regulator": ("REGULATOR_QCOM_RPMH", ("cmd_db", "qcom_rpmh")),
    "spmi_pmic_arb": ("SPMI_MSM_PMIC_ARB", ()),
    "qcom_spmi_pmic": ("MFD_SPMI_PMIC", ("spmi_pmic_arb",)),
    "pinctrl_spmi_gpio": ("PINCTRL_QCOM_SPMI_PMIC", ("qcom_spmi_pmic",)),
    "pinctrl_spmi_mpp": ("PINCTRL_QCOM_SPMI_PMIC", ("qcom_spmi_pmic",)),
}


def name(path):
    filename = Path(path).name
    for suffix in (".ko", ".ko.zst", ".ko.xz", ".ko.gz"):
        if filename.endswith(suffix):
            return filename[:-len(suffix)].replace("-", "_")
    raise ValueError("unexpected module path " + path)


def verify(config, root):
    flags = dict(line.split("=", 1) for line in config.read_text().splitlines()
                 if line.startswith("CONFIG_") and "=" in line)
    builtins = {name(x) for x in (root / "modules.builtin").read_text().splitlines() if x}
    graph = {}
    for line in (root / "modules.dep").read_text().splitlines():
        path, deps = line.split(":", 1)
        key = name(path)
        target = (root / path).resolve(strict=True)
        if not target.is_relative_to(root) or not target.is_file() or not target.stat().st_size:
            raise ValueError("bad staged file " + path)
        if key in graph or key in builtins:
            raise ValueError("ambiguous provider " + key)
        graph[key] = set(map(name, deps.split()))
    for key, (flag, _) in PROVIDERS.items():
        mode = flags.get("CONFIG_" + flag)
        if not ((mode == "y" and key in builtins) or (mode == "m" and key in graph)):
            raise ValueError(f"{key} missing or inconsistent with {flag}={mode}")
    for key, (_, required) in PROVIDERS.items():
        for parent in required:
            if parent in graph:
                if key in builtins:
                    raise ValueError(f"review deferred probe for built-in {key} and modular {parent}")
                graph[key].add(parent)
    missing = {dep for deps in graph.values() for dep in deps if dep not in graph}
    if missing:
        raise ValueError("missing modules " + str(sorted(missing)))
    order = list(TopologicalSorter(graph).static_order())
    for key in PROVIDERS:
        print(key, "built-in" if key in builtins else f"module position {order.index(key)}")
    print("Candidate order only. No module inserted. Runtime readiness unknown.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]).resolve(strict=True))

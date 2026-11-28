#!/usr/bin/env python3
"""Expand product ARM64 configurations for Synaptics coverage only."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
PROFILES = ("dolphin", "platypus", "sl261x", "myna2")


def read_config(path):
    values = {}
    for line in path.read_text().splitlines():
        match = re.fullmatch(r"CONFIG_(\w+)=(.*)", line)
        disabled = re.fullmatch(r"# CONFIG_(\w+) is not set", line)
        if match:
            values[match[1]] = match[2]
        elif disabled:
            values[disabled[1]] = "n"
    return values


def write_config(path, values):
    path.write_text("".join(
        f"# CONFIG_{name} is not set\n" if value == "n"
        else f"CONFIG_{name}={value}\n"
        for name, value in sorted(values.items())))


def symbols(kernel):
    """Inventory declarations, not a replacement for Kconfig evaluation."""
    inventory = {}
    for path in sorted((kernel / "drivers/synaptics").rglob("Kconfig*")):
        text = path.read_text(errors="replace")
        for match in re.finditer(
                r"^(?:menu)?config\s+(\w+)\s*\n(.*?)(?=^(?:menu)?config\s|\Z)",
                text, re.M | re.S):
            kind = re.search(r"^\s*(bool|tristate)\b", match[2], re.M)
            if kind:
                inventory.setdefault(match[1], []).append(
                    str(path.relative_to(kernel)))
    return inventory


def revision(path):
    return subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def synaptics_requests(kernel):
    """Request driver symbols; the kernel resolves dependencies and choices."""
    requests = {}
    for path in sorted((kernel / "drivers/synaptics").rglob("Kconfig*")):
        text = path.read_text(errors="replace")
        for match in re.finditer(
                r"^(?:menu)?config\s+(\w+)\s*\n(.*?)(?=^(?:menu)?config\s|\Z)",
                text, re.M | re.S):
            kind = re.search(r"^\s*(bool|tristate)\b", match[2], re.M)
            if kind:
                requests[match[1]] = "m" if kind[1] == "tristate" else "y"
        # Requesting every member of a choice arbitrarily picks an alternative.
        # Leave choices to product/default values and explicit profile overrides.
        for choice in re.findall(r"^choice\b.*?^endchoice\b", text, re.M | re.S):
            for name in re.findall(r"^(?:menu)?config\s+(\w+)", choice, re.M):
                requests.pop(name, None)
    return requests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path,
                        default=HERE.parents[2] / "linux_6_12/main")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--profile", choices=(*PROFILES, "all"), default="all")
    parser.add_argument("--cross-compile", default="aarch64-linux-gnu-")
    parser.add_argument("--fragment", type=Path, action="append", default=[],
                        help="internal variant override; repeatable, applied last")
    parser.add_argument("--export-defconfigs", type=Path,
                        help="export compact external defconfigs to this directory "
                             "(normally build/tools/klocwork/defconfigs/mainline)")
    args = parser.parse_args()
    kernel, output = args.kernel.resolve(), args.out.resolve()
    if not (kernel / "drivers/synaptics/Kconfig").is_file():
        parser.error("--kernel must contain drivers/synaptics/Kconfig")
    if output == kernel or kernel in output.parents:
        parser.error("--out must be outside the kernel source tree")
    export = args.export_defconfigs.resolve() if args.export_defconfigs else None
    if export and (export == kernel or kernel in export.parents):
        parser.error("--export-defconfigs must be outside the kernel source tree")
    profiles = PROFILES if args.profile == "all" else (args.profile,)
    fragments = [path.resolve() for path in args.fragment]
    for path in fragments:
        if not path.is_file():
            parser.error(f"fragment not found: {path}")
    for profile in profiles:
        if (output / profile).exists():
            parser.error(f"use a fresh output directory: {output / profile}")
    inventory = symbols(kernel)
    exclusions = json.loads((HERE / "configs/build-exclusions.json").read_text())
    union = set()
    env = os.environ.copy()
    # Avoid inherited configuration paths and module packaging side effects.
    for name in ("KCONFIG_CONFIG", "KCONFIG_ALLCONFIG", "KCONFIG_DEFCONFIG_LIST"):
        env.pop(name, None)
    for profile in profiles:
        profile_exclusions = {key: value for key, value in exclusions.items()
                              if profile in value.get("profiles", PROFILES)}
        directory = output / profile
        directory.mkdir(parents=True)
        build = directory / "build"
        command = ["make", "-C", str(kernel), f"O={build}", "ARCH=arm64",
                   f"CROSS_COMPILE={args.cross_compile}"]
        with (directory / "configure.log").open("w") as log:
            subprocess.run(command + [profile + "_defconfig"], env=env,
                           stdout=log, stderr=subprocess.STDOUT, check=True)
            baseline = read_config(build / ".config")
            write_config(directory / "baseline.config", baseline)
            # Preserve the resolved product settings, including disabled
            # unrelated drivers. Expand only the Synaptics symbol inventory.
            seed = dict(baseline)
            requests = synaptics_requests(kernel)
            for key, value in requests.items():
                seed[key] = baseline.get(key) if baseline.get(key) in ("y", "m") else value
            dependencies = read_config(HERE / "configs/dependencies.config")
            for key, value in dependencies.items():
                seed[key] = baseline.get(key) if baseline.get(key) in ("y", "m") else value
            # Freeze platform choices and wireless implementations to the
            # product selections; their sources/defines are incompatible.
            constraints = {key: baseline.get(key, "n") for key in inventory
                           if key.startswith(("AVIO_", "ISP_")) or key in (
                               "GPU_PLATYPUS", "GPU_DOLPHIN", "GPU_MYNA2")}
            # GPU IP/features must match the product, not every boolean knob.
            for key, paths in inventory.items():
                if (key.startswith(("MALI_", "GPU_VIVANTE"))
                        or key in ("MALI400", "MALI450", "MALI470", "POWERVR_ROGUE", "POWERVR_ROGUE_WS")
                        or "drivers/synaptics/clk/berlin/Kconfig" in paths
                        or any(path.startswith("drivers/synaptics/net/wireless/") for path in paths)):
                    constraints[key] = baseline.get(key, "n")
            constraints.update({key: "n" for key in profile_exclusions})
            for key in ("BCMDHD", "BCMDHD103", "BCMDHD361", "BCMDHD591",
                        "BCMDHD_SDIO", "BCMDHD_PCIE", "BCMDHD_USB"):
                constraints[key] = baseline.get(key, "n")
            constraints.update(read_config(HERE / "configs/common.config"))
            constraints.update(read_config(HERE / f"configs/{profile}.config"))
            for fragment in fragments:
                constraints.update(read_config(fragment))
            seed.update(constraints)
            seed_path = directory / "seed.config"
            write_config(seed_path, seed)
            # Newly visible upstream options can have default y/m when a
            # required framework is enabled. Do not pull those drivers in.
            env["KCONFIG_ALLCONFIG"] = str(seed_path)
            subprocess.run(command + ["allnoconfig"], env=env,
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        final = read_config(build / ".config")
        enabled = {key for key in inventory if final.get(key) in ("y", "m")}
        union.update(enabled)
        with (directory / "symbols.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["symbol", "baseline", "resolved", "declarations"])
            for key, paths in sorted(inventory.items()):
                writer.writerow([key, baseline.get(key, "absent"),
                                 final.get(key, "absent"), "|".join(paths)])
        mismatches = {key: {"requested": value, "resolved": final.get(key, "absent")}
                      for key, value in seed.items()
                      if final.get(key, "n") != value
                      and not (key in ("SYSTEM_TRUSTED_KEYS", "SYSTEM_REVOCATION_KEYS")
                               and key not in final and value == '""')}
        manifest = {
            "profile": profile, "kernel": str(kernel), "build": str(build),
            "kernel_revision": revision(kernel),
            "drivers_revision": revision(kernel / "drivers/synaptics"),
            "cross_compile": args.cross_compile, "method": "product plus Synaptics requests",
            "external_additions": {key: final[key] for key in sorted(final)
                                   if key not in inventory and final[key] in ("y", "m")
                                   and baseline.get(key) not in ("y", "m")},
            "variant_fragments": {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                                  for path in fragments},
            "config_sha256": hashlib.sha256((build / ".config").read_bytes()).hexdigest(),
            "synaptics_symbols_enabled": len(enabled),
            "synaptics_symbols_inventoried": len(inventory),
            "build_exclusions": {key: value for key, value in profile_exclusions.items()
                                 if final.get(key, "n") == "n"},
            "seed_mismatches": mismatches,
            "constraint_mismatches": {key: item for key, item in mismatches.items()
                                      if key in constraints},
            "dependency_warnings": [line.strip() for line in
                                    (directory / "configure.log").read_text().splitlines()
                                    if "WARNING:" in line],
        }
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"{profile}: {len(enabled)}/{len(inventory)} Synaptics bool/tristate "
              f"symbols enabled; {len(mismatches)} seed mismatches; "
              f"{len(manifest['dependency_warnings'])} dependency warnings", flush=True)
        if manifest["constraint_mismatches"]:
            raise SystemExit(f"{profile}: coverage constraints did not survive; inspect manifest.json")
        if export:
            export.mkdir(parents=True, exist_ok=True)
            with (directory / "configure.log").open("a") as log:
                subprocess.run(command + ["savedefconfig"], env=env,
                               stdout=log, stderr=subprocess.STDOUT, check=True)
            (export / f"{profile}_klocwork_defconfig").write_bytes(
                (build / "defconfig").read_bytes())
    (output / "disabled-in-all.txt").write_text("".join(
        f"CONFIG_{key}\t{'|'.join(inventory[key])}\n"
        for key in sorted(inventory.keys() - union)))


if __name__ == "__main__":
    main()

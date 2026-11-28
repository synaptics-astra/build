#!/usr/bin/env python3
"""Compare Klocwork compiler records with a Synaptics translation-unit inventory."""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import unquote


def compile_records(spec):
    records = []
    for number, line in enumerate(spec.read_text(errors="replace").splitlines(), 1):
        fields = [unquote(field) for field in line.split(";")]
        if not fields or fields[0] != "compile":
            continue
        if len(fields) < 6:
            raise ValueError(f"Malformed compile record in {spec}:{number}; "
                             "wait for capture completion before auditing")
        # Format: compile;cwd;compiler;object;source;options...
        source = Path(fields[4])
        directory = Path(fields[1])
        records.append(((directory / source).resolve(),
                        (directory / fields[3]).resolve()))
    return records


def captured_sources(spec):
    return {source for source, _ in compile_records(spec)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path, action="append")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    kernel = args.kernel.resolve()
    root = kernel / "drivers/synaptics"
    if not (root / "Kconfig").is_file():
        parser.error("invalid kernel source directory")
    sources = {path.resolve() for path in root.rglob("*")
               if path.suffix in (".c", ".cc", ".cpp", ".cxx")}
    records = {str(spec.resolve()): compile_records(spec) for spec in args.spec}
    specs = {name: {source for source, _ in items} for name, items in records.items()}
    captured = set().union(*specs.values()) & sources
    objects_present = {source for items in records.values() for source, output in items
                       if output.is_file()} & sources
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "sources.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["source", "capture_status", "native_object_present", "specifications"])
        for source in sorted(sources):
            writer.writerow([str(source.relative_to(kernel)),
                             "captured" if source in captured else "not_captured",
                             "yes" if source in objects_present else "no",
                             "|".join(name for name, items in specs.items() if source in items)])
    (args.out / "not-captured.txt").write_text("".join(
        str(path.relative_to(kernel)) + "\n" for path in sorted(sources - captured)))
    summary = {"inventory": len(sources), "captured": len(captured),
               "native_object_present": len(objects_present),
               "not_captured": len(sources - captured), "specifications": list(specs),
               "meaning": "Compiler records and current native object presence; not analysis or branch coverage. "
               "Object presence indicates successful compilation only with a verified fresh build. "
               "Uncaptured inventory includes included C files, tests, and unsupported code; review before exclusion."}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Captured {len(captured)}/{len(sources)} inventoried Synaptics source files")


if __name__ == "__main__":
    main()

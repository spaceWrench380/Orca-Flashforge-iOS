#!/usr/bin/env python3
"""Flatten Flashforge AD5X system presets into one config JSON.

libslic3r's ConfigBase::load_from_json() does NOT resolve the preset
"inherits" chain (PresetBundle does, and the step-1 core CLI harness has
no PresetBundle). This host-side script resolves inherits within each
preset kind (machine/process/filament) from an injected
resources/profiles/Flashforge tree and merges machine -> process ->
filament into a single flat JSON the extended orca-core-cli can load.
Unknown/legacy keys are left in on purpose: the CLI reports them via
ConfigSubstitutionContext, which is the schema-drift proof we want.

Usage:
  flatten-ad5x-presets.py <profiles/Flashforge dir> <out.json>
      [--machine NAME] [--process NAME] [--filament NAME]
"""
import argparse
import glob
import json
import os
import sys

META = {"inherits", "from", "setting_id", "filament_id", "instantiation",
        "renamed_from", "description", "url", "is_custom", "version"}


def load_kind(profiles_dir, kind):
    by_name = {}
    for path in glob.glob(os.path.join(profiles_dir, kind, "*.json")):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        name = data.get("name")
        if name:
            by_name[name] = data
    return by_name


def resolve(by_name, name, kind, seen=None):
    seen = seen or []
    if name in seen:
        sys.exit(f"inherits cycle in {kind}: {' -> '.join(seen + [name])}")
    if name not in by_name:
        sys.exit(f"{kind} preset not found: {name!r} "
                 f"(have e.g. {sorted(by_name)[:3]}...)")
    data = by_name[name]
    merged = {}
    parent = data.get("inherits")
    if parent:
        merged.update(resolve(by_name, parent, kind, seen + [name]))
    merged.update(data)
    return merged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profiles_dir")
    ap.add_argument("out")
    ap.add_argument("--machine", default="Flashforge AD5X 0.4 nozzle")
    ap.add_argument("--process", default="0.20mm Standard @FF AD5X")
    ap.add_argument("--filament", default="Flashforge PLA Basic @FF AD5X")
    args = ap.parse_args()

    flat = {}
    for kind, name in (("machine", args.machine),
                       ("process", args.process),
                       ("filament", args.filament)):
        by_name = load_kind(args.profiles_dir, kind)
        resolved = resolve(by_name, name, kind)
        print(f"{kind}: {name} -> {len(resolved)} keys (inherits resolved)")
        flat.update(resolved)

    for key in META:
        flat.pop(key, None)
    flat["name"] = "ad5x-flat-slice-proof"
    flat["type"] = "print"
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(flat, fh, indent=1, sort_keys=True)
    print(f"wrote {args.out}: {len(flat)} keys")
    for probe in ("printer_model", "nozzle_diameter", "printable_area",
                  "printable_height", "layer_height", "filament_type",
                  "nozzle_temperature", "hot_plate_temp"):
        print(f"  {probe} = {flat.get(probe)!r}")


if __name__ == "__main__":
    main()

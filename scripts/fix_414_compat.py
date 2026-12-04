#!/usr/bin/env python3
"""
Fix 4.14 OpenELA / LineageOS compile compatibility when Droidspaces options
(such as CONFIG_CGROUP_NET_PRIO) are enabled.

In LineageOS msm-4.14 (lineage-24.0), struct cgroup no longer has `.id`,
while netprio_cgroup still references `css->cgroup->id` instead of `css->id`.
"""

from pathlib import Path
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <kernel_src_dir>", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    targets = [
        root / "include/net/netprio_cgroup.h",
        root / "net/core/netprio_cgroup.c",
    ]
    for path in targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if "css->cgroup->id" in text:
            count = text.count("css->cgroup->id")
            path.write_text(text.replace("css->cgroup->id", "css->id"), encoding="utf-8")
            print(f"[+] Replaced {count} occurrence(s) of css->cgroup->id -> css->id in {path}")
        else:
            print(f"[=] Already clean: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

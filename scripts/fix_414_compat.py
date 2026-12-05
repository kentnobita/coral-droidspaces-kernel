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

    # KernelSU-Next legacy redefines __poll_t for < 4.16, but 4.14.357-openela already defines it.
    event_queue_h = root / "drivers/kernelsu/infra/event_queue.h"
    types_uapi = root / "include/uapi/linux/types.h"
    types_kern = root / "include/linux/types.h"
    has_poll_t = any(
        p.is_file() and "__poll_t" in p.read_text(encoding="utf-8", errors="ignore")
        for p in (types_uapi, types_kern)
    )
    if event_queue_h.is_file() and has_poll_t:
        eq_text = event_queue_h.read_text(encoding="utf-8")
        old_block = (
            "#if LINUX_VERSION_CODE < KERNEL_VERSION(4, 16, 0)\n"
            "typedef unsigned int __poll_t;\n"
            "#endif"
        )
        if old_block in eq_text:
            event_queue_h.write_text(
                eq_text.replace(old_block, "/* __poll_t already defined by 4.14.357-openela */", 1),
                encoding="utf-8",
            )
            print(f"[+] Removed duplicate __poll_t typedef in {event_queue_h}")
        else:
            print(f"[=] Already clean: {event_queue_h}")

    # qcacld-3.0 (wlan.ko) gets broken symbol CRCs when CONFIG_MODVERSIONS meets
    # Clang LTO on 4.14: "wlan: disagrees about version of symbol cfg80211_*".
    # Kernel and every module are built in the same run, so symbol versioning
    # buys nothing here; disabling it makes wlan.ko loadable.
    defconfig = root / "arch/arm64/configs/floral_defconfig"
    if defconfig.is_file():
        text = defconfig.read_text(encoding="utf-8")
        new = text.replace("CONFIG_MODVERSIONS=y", "# CONFIG_MODVERSIONS is not set")
        if new != text:
            defconfig.write_text(new, encoding="utf-8")
            print(f"[+] Disabled CONFIG_MODVERSIONS in {defconfig}")
        else:
            print(f"[=] CONFIG_MODVERSIONS already disabled in {defconfig}")
    else:
        print(f"[!] Missing {defconfig}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

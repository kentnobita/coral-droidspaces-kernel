#!/usr/bin/env bash
set -euo pipefail

CONFIG_FILE="${1:-out/.config}"
if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "[ERROR] Config file not found: $CONFIG_FILE"
  exit 1
fi

REQUIRED_Y=(
  CONFIG_SYSCTL
  CONFIG_SYSVIPC
  CONFIG_POSIX_MQUEUE
  CONFIG_NAMESPACES
  CONFIG_PID_NS
  CONFIG_UTS_NS
  CONFIG_IPC_NS
  CONFIG_NET_NS
  CONFIG_USER_NS
  CONFIG_SECCOMP
  CONFIG_SECCOMP_FILTER
  CONFIG_CGROUPS
  CONFIG_CGROUP_DEVICE
  CONFIG_CGROUP_SCHED
  CONFIG_FAIR_GROUP_SCHED
  CONFIG_CGROUP_FREEZER
  CONFIG_CGROUP_NET_PRIO
  CONFIG_CGROUP_PIDS
  CONFIG_CGROUP_CPUACCT
  CONFIG_MEMCG
  CONFIG_MEMCG_SWAP
  CONFIG_CFS_BANDWIDTH
  CONFIG_DEVTMPFS
  CONFIG_OVERLAY_FS
  CONFIG_TMPFS_POSIX_ACL
  CONFIG_TMPFS_XATTR
  CONFIG_VETH
  CONFIG_BRIDGE
  CONFIG_NETFILTER
  CONFIG_NF_NAT
  CONFIG_IP_NF_IPTABLES
)

MISSING=0
echo "=== Verifying Droidspaces kernel config: $CONFIG_FILE ==="
for opt in "${REQUIRED_Y[@]}"; do
  if grep -q "^${opt}=y$" "$CONFIG_FILE"; then
    echo "  [OK]  ${opt}=y"
  else
    echo "  [ERR] ${opt} is NOT enabled (=y)!"
    MISSING=1
  fi
done

if grep -q "^CONFIG_ANDROID_PARANOID_NETWORK=y$" "$CONFIG_FILE"; then
  echo "  [ERR] CONFIG_ANDROID_PARANOID_NETWORK=y (must be disabled for container internet)"
  MISSING=1
else
  echo "  [OK]  CONFIG_ANDROID_PARANOID_NETWORK is disabled"
fi

if [[ "${ENABLE_KSUN:-true}" == "true" ]]; then
  for opt in CONFIG_KSU CONFIG_KSU_MANUAL_HOOK; do
    if grep -q "^${opt}=y$" "$CONFIG_FILE"; then
      echo "  [OK]  ${opt}=y"
    else
      echo "  [ERR] ${opt} is NOT enabled (=y)!"
      MISSING=1
    fi
  done
fi

if [[ "$MISSING" -ne 0 ]]; then
  echo "[FATAL] One or more required kernel options are missing!"
  exit 1
fi

echo "=== All required Droidspaces options verified! ==="

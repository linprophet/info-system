#!/usr/bin/env bash
# Optional helper to install / uninstall / inspect the daily ingest LaunchAgent.
# Usage:
#   ./scripts/launchd_ctl.sh install
#   ./scripts/launchd_ctl.sh uninstall
#   ./scripts/launchd_ctl.sh status
#   ./scripts/launchd_ctl.sh run-now

set -euo pipefail

LABEL="com.infosystem.daily-ingest"
REPO_DIR="/Users/bytedance/Documents/code-other/info_system"
SRC_PLIST="${REPO_DIR}/scripts/${LABEL}.plist"
DST_DIR="${HOME}/Library/LaunchAgents"
DST_PLIST="${DST_DIR}/${LABEL}.plist"
UID_NUM="$(id -u)"

case "${1:-}" in
  install)
    mkdir -p "${DST_DIR}" "${REPO_DIR}/logs"
    chmod +x "${REPO_DIR}/scripts/daily_ingest.sh"
    cp "${SRC_PLIST}" "${DST_PLIST}"
    launchctl bootout "gui/${UID_NUM}" "${DST_PLIST}" 2>/dev/null || true
    launchctl bootstrap "gui/${UID_NUM}" "${DST_PLIST}"
    echo "Installed and loaded ${LABEL} -> ${DST_PLIST}"
    echo "Schedule: daily at 08:30 local time (logs in ${REPO_DIR}/logs/)"
    ;;
  uninstall)
    launchctl bootout "gui/${UID_NUM}" "${DST_PLIST}" 2>/dev/null || true
    rm -f "${DST_PLIST}"
    echo "Uninstalled ${LABEL}"
    ;;
  status)
    if launchctl print "gui/${UID_NUM}/${LABEL}" >/dev/null 2>&1; then
      echo "${LABEL}: LOADED"
      launchctl print "gui/${UID_NUM}/${LABEL}" | grep -E "state =|last exit code|runs =" || true
    else
      echo "${LABEL}: NOT LOADED"
    fi
    ;;
  run-now)
    launchctl kickstart -k "gui/${UID_NUM}/${LABEL}"
    echo "Triggered ${LABEL} immediately; check ${REPO_DIR}/logs/daily_ingest.log"
    ;;
  *)
    echo "Usage: $0 {install|uninstall|status|run-now}" >&2
    exit 2
    ;;
esac

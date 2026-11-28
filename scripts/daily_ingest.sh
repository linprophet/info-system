#!/usr/bin/env bash
# Daily zero-LLM ingest for both weekly_report and weekly_paper.
# Intended to be invoked by launchd (scripts/com.infosystem.daily-ingest.plist)
# or manually: ./scripts/daily_ingest.sh

set -u

REPO_DIR="/Users/bytedance/Documents/code-other/info_system"
PYTHON="${REPO_DIR}/.venv/bin/python"
LOG_DIR="${REPO_DIR}/logs"
mkdir -p "${LOG_DIR}"

cd "${REPO_DIR}" || exit 1

ts() { date "+%Y-%m-%d %H:%M:%S %Z"; }

echo "============================================================"
echo "[$(ts)] daily_ingest start"

echo "[$(ts)] -> weekly_report.run ingest"
"${PYTHON}" -m weekly_report.run ingest
rc1=$?

echo "[$(ts)] -> weekly_paper.run ingest"
"${PYTHON}" -m weekly_paper.run ingest
rc2=$?

echo "[$(ts)] daily_ingest done (weekly_report rc=${rc1}, weekly_paper rc=${rc2})"
exit $(( rc1 != 0 || rc2 != 0 ? 1 : 0 ))

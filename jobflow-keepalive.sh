#!/usr/bin/env bash
# Keep the jobflow MCP server alive on :8030/mcp. Cron every 2 min; no-op if up.
set -uo pipefail
OUT=$(/home/sudosudo/jobflow-tracker/jobflow-up.sh 2>&1)
rc=$?
if [ $rc -ne 0 ]; then
  echo "[keepalive $(date -u +%FT%TZ)] $OUT" >> /home/sudosudo/jobflow-tracker/jobflow_keepalive.log
fi
exit 0

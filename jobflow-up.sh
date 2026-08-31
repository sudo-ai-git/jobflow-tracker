#!/usr/bin/env bash
# Start the deterministic freelance job-flow MCP server (FastMCP streamable-http
# on 127.0.0.1:8030/mcp) if not already running. Idempotent.
set -euo pipefail
URL="http://127.0.0.1:8030/mcp"
_alive() {
  local code
  code=$(curl -s -o /dev/null -w "%{http_code}" "$URL" 2>/dev/null || echo 000)
  [ "$code" = "406" ] || [ "$code" = "200" ] || [ "$code" = "204" ]
}
if _alive; then
  echo "jobflow MCP already up at $URL"
  exit 0
fi
cd /home/sudosudo/jobflow-tracker
nohup python3 jobflow_mcp.py >> /home/sudosudo/jobflow-tracker/jobflow.log 2>&1 &
for i in $(seq 1 20); do
  sleep 0.5
  if _alive; then
    echo "jobflow MCP up at $URL (pid $!)"
    exit 0
  fi
done
echo "WARNING: jobflow MCP did not respond within 10s; check jobflow.log" >&2
exit 1

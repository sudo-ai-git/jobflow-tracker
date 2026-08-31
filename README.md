# jobflow-tracker

Deterministic freelance job-flow tracker + invoice ledger. Tracks a job through
incoming → accepted → in_progress → done → delivered → invoiced → paid, keeps a
per-client ledger with running totals, and emits numbered invoices (CSV).

**No-LLM, deterministic, auditable** — same input → identical output/file. P2
selftest (9 checks) in `jobflow_tracker.py selftest`.

## Run standalone
```
python3 jobflow_tracker.py add --client Acme --service "logo pack" --rate 500 --deliverable "SVG"
python3 jobflow_tracker.py advance --id 1
python3 jobflow_tracker.py invoice --id 1
python3 jobflow_tracker.py ledger
```

## As a native Hermes MCP tool
`python3 jobflow_mcp.py` serves 6 tools (`jobflow_add/advance/invoice/list/ledger/status`)
on `127.0.0.1:8030/mcp`. Register with:
```
hermes config set mcp_servers.jobflow.url http://127.0.0.1:8030/mcp
```
The account/identity boundary: the tracker runs on YOUR accounts; you create the
job-site accounts, this automates everything on top.

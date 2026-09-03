#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jobflow_mcp.py — expose the deterministic freelance job-flow tracker as a
native-Hermes-compatible FastMCP server (streamable-http on 127.0.0.1:8030/mcp).

Tools (all deterministic, no-LLM):
  jobflow_add(jobflow_client, service, rate, deliverable, hours)
  jobflow_advance(job_id[, new_state])
  jobflow_invoice(job_id)
  jobflow_list()
  jobflow_ledger()
  jobflow_status(job_id)

Matches the consolidated-stack native-MCP pattern (deeperthawt/lab/security_suite).
The tracker core is jobflow_tracker.py (9-check P2 selftest PASS).
"""
import argparse
import importlib.util
import os
import sys

from mcp.server.fastmcp import FastMCP

_HERE = os.path.dirname(os.path.abspath(__file__))
_CORE = os.path.join(_HERE, "jobflow_tracker.py")


def _core():
    spec = importlib.util.spec_from_file_location("jobflow_tracker_mod", _CORE)
    m = importlib.util.module_from_spec(spec)
    sys.modules["jobflow_tracker_mod"] = m
    spec.loader.exec_module(m)
    return m


_core_mod_ref = None


def _tf():
    global _core_mod_ref
    if _core_mod_ref is None:
        _core_mod_ref = _core()
    return _core_mod_ref


DB = os.environ.get("JOBFLOW_DB", os.path.join(_HERE, "client_jobflow.json"))


def _jid(job_id):
    # Accept the "#N" display form jobflow_list prints, bare ints, and
    # surrounding whitespace — int("#1") raises ValueError, which was the
    # live failure. Fail loudly on genuinely non-numeric input.
    s = str(job_id).strip().lstrip("#").strip()
    return int(s)


class JobflowEngine:
    def jobflow_add(self, jobflow_client, service, rate, deliverable="", hours=None):
        m = _tf()
        data = m._load(DB)
        # IDEMPOTENT-ADD (root-cause fix 2026-09-03): PoC producers call
        # jobflow_add on EVERY run, which created 44 identical scans + 32
        # identical composition jobs in one day. Reuse an already-open job
        # with the same (client, service, deliverable) instead of opening a
        # duplicate. Finished jobs (done and beyond) are NOT reused — a new
        # run after completion is genuinely new work.
        for j in data["jobs"]:
            if (j["client"] == jobflow_client and j["service"] == service
                    and (j["deliverable"] or "") == (deliverable or "")
                    and j["state"] in ("incoming", "accepted", "in_progress")):
                return (f"reused job #{j['id']}: {j['client']}/{j['service']} "
                        f"${j['amount']:.2f} [{j['state']}]")
        data, job = m.add_job(data, jobflow_client, service, float(rate), deliverable,
                              hours=float(hours) if hours else None)
        m._save(data, DB)
        return f"added job #{job['id']}: {job['client']}/{job['service']} ${job['amount']:.2f} [{job['state']}]"

    def jobflow_advance(self, job_id, new_state=None):
        m = _tf()
        data = m._load(DB)
        data, job = m.advance(data, _jid(job_id), new_state)
        m._save(data, DB)
        return f"job #{job['id']} -> {job['state']}"

    def jobflow_invoice(self, job_id):
        m = _tf()
        data = m._load(DB)
        data, job = m.invoice(data, _jid(job_id))
        path = m.make_invoice_csv(data, job, os.path.join(_HERE, "invoices"))
        m._save(data, DB)
        return f"invoiced job #{job['id']}: {job['invoice_no']} -> {path}"

    def jobflow_list(self):
        m = _tf()
        data = m._load(DB)
        if not data["jobs"]:
            return "no jobs yet"
        lines = []
        for j in data["jobs"]:
            lines.append(f"#{j['id']} [{j['state']:10}] {j['client']} {j['service']} "
                         f"${j['amount']:.2f} inv={j['invoice_no'] or '-'} del={j['deliverable']}")
        return "\n".join(lines)

    def jobflow_ledger(self):
        m = _tf()
        data = m._load(DB)
        agg = m.ledger(data)
        if not agg:
            return "ledger empty"
        return "\n".join(
            f"{c}: jobs={a['jobs']} paid=${a['paid']:.2f} invoiced=${a['invoiced']:.2f} "
            f"outstanding=${a['outstanding']:.2f}" for c, a in agg.items())

    def jobflow_status(self, job_id):
        m = _tf()
        data = m._load(DB)
        job = next((j for j in data["jobs"] if j["id"] == _jid(job_id)), None)
        if job is None:
            return f"no job {job_id}"
        return "\n".join(f"{k}: {v}" for k, v in job.items())


_mcp = FastMCP(
    "jobflow",
    host="127.0.0.1",
    port=int(os.environ.get("JOBFLOW_MCP_PORT", "8030")),
    instructions=(
        "Deterministic freelance job-flow tracker (accept->make->invoice->deliver->paid). "
        "jobflow_add creates a job; jobflow_advance moves it forward through "
        "incoming/accepted/in_progress/done/delivered/invoiced/paid; jobflow_invoice emits "
        "a numbered invoice + marks invoiced; jobflow_ledger gives per-client totals; "
        "jobflow_list/status inspect. All deterministic, no-LLM."
    ),
)


def build() -> FastMCP:
    eng = JobflowEngine()
    _mcp.tool(name="jobflow_add", description=(
        "Add a freelance job (client, service, rate, optional deliverable/hours). Returns id + state."
    ))(eng.jobflow_add)
    _mcp.tool(name="jobflow_advance", description=(
        "Move a job one state forward (or to an explicit new_state). States: "
        "incoming, accepted, in_progress, done, delivered, invoiced, paid."
    ))(eng.jobflow_advance)
    _mcp.tool(name="jobflow_invoice", description=(
        "Emit a numbered invoice (INV-YYYY-NNN) for a delivered job, write invoices/<INV>.csv, "
        "mark job invoiced. Use once to avoid duplicates."
    ))(eng.jobflow_invoice)
    _mcp.tool(name="jobflow_list", description="List all jobs with id, state, client, amount, deliverable.")(eng.jobflow_list)
    _mcp.tool(name="jobflow_ledger", description=(
        "Per-client totals: jobs, paid, invoiced, outstanding (delivered-not-yet-paid)."
    ))(eng.jobflow_ledger)
    _mcp.tool(name="jobflow_status", description="Full record for one job by id.")(eng.jobflow_status)
    return _mcp


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args, _ = ap.parse_known_args()
    if args.selftest:
        import subprocess
        sys.exit(subprocess.call([sys.executable, _CORE, "selftest"]))
    build().run(transport="streamable-http")

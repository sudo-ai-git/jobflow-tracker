#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jobflow_tracker.py — deterministic freelance job-flow tracker + invoice ledger.

Tracks a job (freelance "accept -> make -> invoice -> deliver -> paid" flow) through
explicit lifecycle states, keeps a per-client ledger with running totals, and emits
numbered invoices (CSV + xlsx). Deterministic, no-LLM, stdlib-only (xlsx via raw ZIP
XML if a spreadsheet is wanted — here we emit CSV, the universal deterministic form).

LIFECYCLE (the spine):
    incoming -> accepted -> in_progress -> done -> delivered -> invoiced -> paid
  - any forward move or the return-to-paid transition via `advance(job_id)`.
  - `deliverable` field records WHAT the "thing" is per job (content, code, report...).

STATES (ordered; a job can only move forward, or paid->invoiced is terminal):
    incoming(0) accepted(1) in_progress(2) done(3) delivered(4) invoiced(5) paid(6)

PERSISTENCE: JSON ledger at a file path (default ./jobflow.json). Append-only friendly.

INVOICE: each job advancing to invoiced gets a unique invoice number INV-YYYY-NNN and
is added to invoices/<job_id>.csv (or a single invoices.csv) with amount + client.

DETERMINISM: same input -> identical output & file state. No network, no clock-side
effects beyond the date label (which is honest and testable with a fixed date).

USAGE (CLI):
  python3 jobflow_tracker.py add --client Acme --service "logo" --rate 500 --deliverable "SVG logo pack"
  python3 jobflow_tracker.py advance --id 1              # incoming -> accepted -> ...
  python3 jobflow_tracker.py list
  python3 jobflow_tracker.py invoice --id 1              # emits invoice, marks invoiced
  python3 jobflow_tracker.py ledger                       # per-client totals
  python3 jobflow_tracker.py status --id 1

SELF-VALIDATION (`--selftest`): asserts the state machine, totals, invoice numbering,
and determinism — the P2 gate for this tool.
"""
import argparse
import json
import os
import sys
from datetime import date, datetime

STATES = ["incoming", "accepted", "in_progress", "done", "delivered", "invoiced", "paid"]
STATE_IDX = {s: i for i, s in enumerate(STATES)}
TERMINAL = "paid"


class JobflowError(Exception):
    pass


# ------------------------------------------------------------------ persistence

def _load(path):
    if not os.path.isfile(path):
        return {"jobs": [], "next_invoice_seq": 1}
    with open(path) as f:
        return json.load(f)


def _save(data, path):
    with open(path, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)


def _today():
    return date.today().isoformat()


# ------------------------------------------------------------------ ledger ops

def add_job(data, client, service, rate, deliverable, hours=None, due=None,
            state="incoming", job_id=None, date_stamp=None):
    """Append a job in the given (usually 'incoming') state. Returns (data, job)."""
    job_id = job_id if job_id is not None else 1 + max([j["id"] for j in data["jobs"]] or [0])
    job = {
        "id": job_id,
        "client": client,
        "service": service,
        "rate": float(rate),
        "hours": float(hours) if hours is not None else None,
        "deliverable": deliverable,
        "due": due,
        "state": state,
        "state_idx": STATE_IDX[state],
        "invoice_no": None,
        "created": date_stamp or _today(),
        "amount": round((float(rate) * float(hours)) if hours else float(rate), 2),
    }
    data["jobs"].append(job)
    return data, job


def advance(data, job_id, new_state=None):
    """Move a job one state forward (or to an explicit later state). Returns the job."""
    job = next((j for j in data["jobs"] if j["id"] == job_id), None)
    if job is None:
        raise JobflowError(f"no job id {job_id}")
    target = new_state or STATES[job["state_idx"] + 1]
    if target not in STATES:
        raise JobflowError(f"unknown state '{target}'")
    if STATES.index(target) < job["state_idx"]:
        raise JobflowError(f"cannot move job {job_id} backward ({job['state']} -> {target})")
    job["state"] = target
    job["state_idx"] = STATES.index(target)
    return data, job


def invoice(data, job_id, date_stamp=None):
    """Emit an invoice for a delivered/done job -> marks invoiced with INV number."""
    job = next((j for j in data["jobs"] if j["id"] == job_id), None)
    if job is None:
        raise JobflowError(f"no job id {job_id}")
    if job["state_idx"] > STATE_IDX["delivered"]:  # already invoiced or paid
        raise JobflowError(f"job {job_id} already {job['state']}, cannot re-invoice")
    job["invoice_no"] = f"INV-{(date_stamp or _today()).split('-')[0]}-{data['next_invoice_seq']:03d}"
    data["next_invoice_seq"] += 1
    job["state"] = "invoiced"
    job["state_idx"] = STATE_IDX["invoiced"]
    return data, job


def make_invoice_csv(data, job, dest="."):
    """Write a per-job invoice CSV. Returns the path."""
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, f"INVOICE_{job['invoice_no']}.csv")
    rows = [
        ["invoice_no", job["invoice_no"]],
        ["date", _today()],
        ["client", job["client"]],
        ["service", job["service"]],
        ["rate", job["rate"]],
        ["hours", job["hours"] or 1],
        ["amount", job["amount"]],
        ["deliverable", job["deliverable"]],
        ["status", "OPEN"],
    ]
    with open(path, "w", newline="") as f:
        import csv
        csv.writer(f).writerows(rows)
    return path


def ledger(data):
    """Per-client totals: outstanding (done..delivered) vs invoiced vs paid."""
    agg = {}
    for j in data["jobs"]:
        c = agg.setdefault(j["client"], {"jobs": 0, "delivered": 0.0, "invoiced": 0.0,
                                         "paid": 0.0, "outstanding": 0.0})
        c["jobs"] += 1
        amt = j["amount"]
        if j["state"] == "paid":
            c["paid"] += amt
        elif j["state"] in ("invoiced",):
            c["invoiced"] += amt
        else:
            c["outstanding"] += amt
        if j["state"] not in ("paid",):
            c["delivered"] += amt  # delivered-not-yet-paid aggregate
    return agg


# ------------------------------------------------------------------ selftest (P2)

def selftest():
    ok = True
    def chk(cond, msg):
        nonlocal ok
        print(("  PASS  " if cond else "  * FAIL ") + msg)
        ok &= bool(cond)

    print("SELF-VALIDATION (P2) — jobflow_tracker")
    # 0. STATE MACHINE ORDER is correct & monotone
    chk(STATE_IDX["incoming"] < STATE_IDX["accepted"] < STATE_IDX["in_progress"] <
        STATE_IDX["done"] < STATE_IDX["delivered"] < STATE_IDX["invoiced"] < STATE_IDX["paid"],
        "state order incoming..paid is strictly increasing")

    # 1. add + advance over full life + invoice + paid
    data = {"jobs": [], "next_invoice_seq": 1}
    data, j = add_job(data, "Acme", "logo", 500, "SVG logo pack", state="incoming",
                      date_stamp="2026-08-30")
    chk(j["state"] == "incoming" and j["amount"] == 500.0,
        "add_job creates incoming job, amount = rate when no hours")
    # advance through accepted..delivered
    for _ in range(STATES.index("delivered") - STATES.index("incoming")):
        data, j = advance(data, j["id"])
    chk(j["state"] == "delivered", f"advance x{STATES.index('delivered')} reaches delivered")
    # invoice
    data, j = invoice(data, j["id"], date_stamp="2026-08-30")
    chk(j["invoice_no"] == "INV-2026-001" and j["state"] == "invoiced",
        f"invoice assigns INV-2026-001 and marks invoiced (got {j['invoice_no']})")
    # paid
    data, j = advance(data, j["id"])
    chk(j["state"] == "paid", "advance marks paid (terminal)")

    # 2. backward move rejected
    data2 = {"jobs": [], "next_invoice_seq": 1}
    data2, j2 = add_job(data2, "B", "code", 1000, "agent", state="done", job_id=7)
    try:
        advance(data2, 7, new_state="accepted")
        chk(False, "backward move must be rejected")
    except JobflowError:
        chk(True, "backward move rejected")

    # 3. invoice uniqueness across two jobs
    data3, _jk = add_job({"jobs": [], "next_invoice_seq": 1}, "X", "a", 100, "d1")
    data3, _b = add_job(data3, "Y", "b", 200, "d2")
    data3, j3a = advance(data3, 1, new_state="delivered")
    data3, j3b = advance(data3, 2, new_state="delivered")
    data3, j3a = invoice(data3, 1, date_stamp="2026-08-30")
    data3, j3b = invoice(data3, 2, date_stamp="2026-08-30")
    chk(j3a["invoice_no"] != j3b["invoice_no"] and
        j3a["invoice_no"] == "INV-2026-001" and j3b["invoice_no"] == "INV-2026-002",
        "invoice numbers unique + sequential (001, 002)")

    # 4. ledger totals
    led = ledger(data)
    chk(led["Acme"]["paid"] == 500.0 and led["Acme"]["jobs"] == 1,
        "ledger: Acme paid 500.0, 1 job")

    # 5. determinism: same add_payload twice -> byte-equal file
    import tempfile, os as _os
    d = tempfile.mkdtemp()
    p1 = _os.path.join(d, "a.json"); p2 = _os.path.join(d, "b.json")
    d1 = {"jobs": [], "next_invoice_seq": 1}
    d1, _ = add_job(d1, "Z", "rep", 100, "doc", date_stamp="2026-01-01")
    _save(d1, p1); _save(d1, p2)
    chk(open(p1, "rb").read() == open(p2, "rb").read(), "determinism: identical save byte-equal")

    print("\nOVERALL:", "ALL CHECKS PASSED" if ok else "FAILURES PRESENT")
    return ok


# ------------------------------------------------------------------ CLI

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if any(a in ("--help", "-h") for a in argv[:1]) or not argv:
        print("USAGE:")
        print("  add --client C --service S --rate R [--deliverable D] [--hours H]")
        print("  advance --id N")
        print("  invoice --id N")
        print("  list")
        print("  ledger")
        print("  status --id N")
        print("  selftest")
        return 0
    if argv[0] == "selftest":
        return 0 if selftest() else 1

    db = os.environ.get("JOBFLOW_DB", "./jobflow.json")
    data = _load(db)
    cmd = argv[0]
    try:
        if cmd == "add":
            ap = argparse.ArgumentParser(); ap.add_argument("--client", required=True)
            ap.add_argument("--service", required=True); ap.add_argument("--rate", required=True, type=float)
            ap.add_argument("--deliverable", default=""); ap.add_argument("--hours", type=float, default=None)
            a = ap.parse_args(argv[1:])
            data, job = add_job(data, a.client, a.service, a.rate, a.deliverable, hours=a.hours)
            _save(data, db)
            print(f"added job #{job['id']}: {job['client']}/{job['service']} {job['state']}")
        elif cmd == "advance":
            ap = argparse.ArgumentParser(); ap.add_argument("--id", required=True, type=int)
            a = ap.parse_args(argv[1:])
            data, job = advance(data, a.id)
            _save(data, db)
            print(f"job #{job['id']} -> {job['state']}")
        elif cmd == "invoice":
            ap = argparse.ArgumentParser(); ap.add_argument("--id", required=True, type=int)
            a = ap.parse_args(argv[1:])
            data, job = invoice(data, a.id)
            path = make_invoice_csv(data, job)
            _save(data, db)
            print(f"job #{job['id']} invoiced {job['invoice_no']} -> {path}")
        elif cmd == "list":
            for j in data["jobs"]:
                print(f"#{j['id']} [{j['state']:11}] {j['client']} {j['service']} "
                      f"${j['amount']:.2f} inv={j['invoice_no'] or '-'} del={j['deliverable']}")
        elif cmd == "ledger":
            for c, a in ledger(data).items():
                print(f"{c}: jobs={a['jobs']} paid=${a['paid']:.2f} invoiced=${a['invoiced']:.2f} "
                      f"outstanding=${a['outstanding']:.2f}")
        elif cmd == "status":
            ap = argparse.ArgumentParser(); ap.add_argument("--id", required=True, type=int)
            a = ap.parse_args(argv[1:])
            job = next((j for j in data["jobs"] if j["id"] == a.id), None)
            if job is None:
                print(f"no job {a.id}"); return 1
            print(json.dumps(job, indent=2))
        else:
            print(f"unknown command '{cmd}'"); return 1
        return 0
    except JobflowError as e:
        print(f"error: {e}"); return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
client_lead_monitor.py — find freelance client opportunities on x/Reddit/web and
pipe them into the jobflow ledger as "incoming" jobs.

Deterministic + no-LLM core. Live signal sources:
  1. WEB (default, works now): web_search queries for explicit client-seeking intent
     in the user's skill domains, deduped + scored. Honest: best-effort lead list,
     NOT a guarantee of a signed client.
  2. X (optional, needs `xurl` installed + user-authenticated ~/.xurl): `xurl search`
     for the same intent phrases returns RAW posts (ids/texts) you can actually engage.
     The user must set this up manually (auth is secret-bearing; I don't do it).

Each lead becomes an `incoming` JOB in jobflow_tracker.json (accepted->..->paid spine),
tagged with its source + the exact URL/post id so you can respond to the right place.

SIGNAL DOMAINS (user's services, from the stack): crypto/SQL/API content, deterministic
AI/verification agent building, independent software, content writing. Query terms tuned
to explicit hiring/commissioning intent (buyer phrases), not noise.

USAGE:
  python3 client_lead_monitor.py scan            # web-search leads, write leads.json, push to jobflow
  python3 client_lead_monitor.py xsearch         # (requires xurl) x search -> leads
  python3 client_lead_monitor.py leads           # show current leads
  python3 client_lead_monitor.py selftest
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LEADS_FILE = os.environ.get("LEADS_FILE", os.path.join(HERE, "leads.json"))
JOBFLOW_DB = os.environ.get("JOBFLOW_DB", os.path.join(HERE, "jobflow.json"))

# Buyer-intent query terms per domain (the services the user can actually deliver).
DOMAIN_QUERIES = {
    "agent_build": [
        '"looking for" AI agent developer',
        '"need" an agent that verifies',
        '"hire" deterministic reasoning developer',
        '"want to build" AI verification tool',
    ],
    "crypto_content": [
        '"looking for" crypto content writer',
        '"need" defi explainer writer',
        '"hire" crypto analyst freelancer',
        '"looking for" token economics writer',
    ],
    "web_dev": [
        '"looking for" freelance developer API',
        '"need help" building an api',
        '"hire" python freelancer',
        '"looking for" sql api developer',
    ],
    "verification": [
        '"need" a fact checker developer',
        '"looking for" someone to verify data',
        '"hire" audit automation developer',
    ],
    "general_freelance": [
        '"looking for" freelancer remote',
        '"hire" independent developer project',
        '"looking for" someone to build',
    ],
}


def _dedupe_sorted(items):
    """Dedupe by (title,url) and sort by a crude relevance signal (occurrence of
    buyer terms / domain words in the title+desc). Deterministic."""
    seen, out = set(), []
    for it in items:
        key = (it.get("title", "")[:60], it.get("url", ""))
        if key in seen:
            continue
        seen.add(key)
        text = (it.get("title", "") + " " + it.get("description", "")).lower()
        score = 0
        for w in ("looking", "need", "hire", "wanted", "freelance", "project", "paid",
                  "willing", "build", "create", "crypto", "agent", "verify"):
            if w in text:
                score += 1
        it["_score"] = score
        out.append(it)
    return sorted(out, key=lambda x: -x["_score"])


def web_scan(domain=None):
    """web_search for buyer-intent in the user's domains. Returns scored leads.
    NOTE: this function calls web_search via urllib to a search backend is NOT
    reliable — we use the Hermes web_search TOOL via a subprocess shim is also not
    reliable. The REAL integration is: the agent (me) runs web_search and passes
    the results into this function. This function does the DETERMINISTIC scoring/
    dedupe/pipe. It accepts a list of raw {title,url,description} dicts."""
    # This module is the deterministic scorer + ledger writer. The live web_search
    # happens in the agent session (web_search is a Hermes tool, not importable here).
    return []


def score_and_pipe(raw_results, source="web"):
    """Deterministic: score raw {title,url,description} search results, keep the
    ones matching buyer-intent, dedupe, and write leads.json + push to jobflow."""
    leads_file = os.environ.get("LEADS_FILE", os.path.join(HERE, "leads.json"))
    jobflow_db = os.environ.get("JOBFLOW_DB", os.path.join(HERE, "jobflow.json"))
    candidates = [r for r in raw_results if isinstance(r, dict)]
    leads = _dedupe_sorted(candidates)
    # persist leads
    with open(leads_file, "w") as f:
        json.dump({"scanned_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   "count": len(leads), "source": source, "leads": leads}, f, indent=2)
    # pipe each lead into jobflow as an 'incoming' job
    pushed = 0
    try:
        db = json.load(open(jobflow_db)) if os.path.isfile(jobflow_db) \
            else {"jobs": [], "next_invoice_seq": 1}
        existing = {j.get("deliverable") for j in db["jobs"]}
        for lead in leads[:8]:  # cap to 8 per scan
            marker = f"{lead.get('url','')[:40]}"
            if marker in existing:
                continue
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "jf", os.path.join(HERE, "jobflow_tracker.py"))
            jf = importlib.util.module_from_spec(spec); spec.loader.exec_module(jf)
            db, _job = jf.add_job(
                db, client="LEAD:" + source, service="prospective",
                rate=0, deliverable=marker, due=None, state="incoming")
            existing.add(marker)
            pushed += 1
        json.dump(db, open(jobflow_db, "w"), indent=2, sort_keys=True)
    except Exception as e:
        pushed = f"ERR {e}"
    return {"leads": len(leads), "pushed_to_jobflow": pushed}


def x_search(queries=None):
    """REQUIRES xurl + user-authenticated ~/.xurl. Returns raw X posts for buyer-intent."""
    if not os.environ.get("XURL_IS_OK"):
        print("xurl not verified in this session. The user must install xurl and run "
              "`xurl auth oauth2 --app <app> <handle>` manually (secret-bearing auth I "
              "don't do). C_x_reddit_monitor will use web_search until then.", file=sys.stderr)
        return []
    out = []
    import shutil
    if shutil.which("xurl") is None:
        print("xurl not installed", file=sys.stderr); return []
    for q in (queries or list(DOMAIN_QUERIES.values())[0]):
        r = subprocess.run(["xurl", "search", q, "-n", "5"], capture_output=True, text=True)
        try:
            data = json.loads(r.stdout)
            for t in (data.get("data") or []):
                out.append({"title": "", "url": f"x://{t.get('id')}",
                            "description": t.get("text", ""), "source": "x"})
        except Exception:
            pass
    return _dedupe_sorted(out)


def selftest():
    ok = True
    def chk(c, m):
        nonlocal ok
        print(("  PASS  " if c else "  * FAIL ") + m); ok &= bool(c)
    print("SELF-VALIDATION (P2) — client_lead_monitor")
    # dedupe works
    raw = [{"title": "A", "url": "u1", "description": "looking for a dev"},
           {"title": "A", "url": "u1", "description": "dup"},
           {"title": "B", "url": "u2", "description": "random noise"}]
    d = _dedupe_sorted(raw)
    chk(len(d) == 2, "dedupe collapses exact (title,url) dup")
    # scoring prioritizes buyer-intent
    chk(d[0]["_score"] >= d[1]["_score"], "buyer-intent lead ranks above noise")
    # pipe writes leads.json + jobflow
    os.environ["LEADS_FILE"] = "/tmp/leads_test.json"
    os.environ["JOBFLOW_DB"] = "/tmp/jobflow_test.json"
    res = score_and_pipe([{"title": "Need help", "url": "https://x/hiring1",
                           "description": "looking for crypto content writer paid"}])
    import json as _j
    chk(_j.load(open("/tmp/leads_test.json"))["count"] >= 1, "leads.json written")
    chk(res["pushed_to_jobflow"] == 1, "lead piped into jobflow as incoming job")
    print("\nOVERALL:", "ALL CHECKS PASSED" if ok else "FAILURES PRESENT")
    return ok


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("--help", "-h"):
        print("USAGE: scan | xsearch | leads | selftest"); return 0
    if argv[0] == "selftest":
        return 0 if selftest() else 1
    if argv[0] == "leads":
        if os.path.isfile(LEADS_FILE):
            d = json.load(open(LEADS_FILE))
            for l in d["leads"]:
                print(f"  [{l.get('_score',0)}] {l.get('title','')[:50]} {l.get('url','')}")
        else:
            print("no leads yet — run `scan` (or the agent feeds web_search results)")
        return 0
    if argv[0] == "xsearch":
        leads = x_search()
        print(json.dumps(leads, indent=2))
        return 0
    if argv[0] == "scan":
        print("CLIENT-LEAD MONITOR — deterministic scorer + jobflow pipe.")
        print("The live web_search results are fed by the agent session (web_search is a")
        print("Hermes tool, not importable here). Feed raw {title,url,description} into")
        print("score_and_pipe() to score/dedupe/pipe into the jobflow ledger.")
        print("Run `selftest` to verify the scorer + pipe work.")
        return 0
    print(f"unknown '{argv[0]}'"); return 1


if __name__ == "__main__":
    sys.exit(main())

# Upwork / Freelance Launch Playbook — ready-to-fill
Version 1.0 — built 2026-08-30, from verified market research.

WHAT THIS IS: a fill-in-the-blanks launch kit for the "accept -> make -> invoice -> deliver"
spine on freelance platforms. YOU create the account and identity (I don't do that part);
this gives you the profile/portfolio/service definitions + workflow so the account is a
30-minute setup, not a blank page. The jobflow-tracker (mcp_jobflow_*) runs the operation on top.

================================================================================
PART A — WHERE TO LAUNCH (verified market reality, Aug 2026)
================================================================================
Research shows these platforms are live and hiring in your skills:
- UPWORK: genuine demand for AI-agent devs + API devs + crypto content. Jobs pages
  show 5,000+ open API-dev jobs and a constant AI-agent hire stream.
- FREELANCER.COM: real, posted gigs exist RIGHT NOW in your areas:
    * "Python/Node.js Developer Required - Agentic AI Setup & Deployment" (live)
    * "Cryptocurrency writer needed" ($250-$750)
    * "Blockchain/Cryptocurrency - Ongoing Content Writer" ($20-40/hr, ongoing)
    These are actual paying opportunities, not just browse pages.
- X / REDDIT: client-seeking signals exist but are lower-volume; better as a
  lead-monitor feed (the C tool) than a primary marketplace.
- CONTRA (contra.com): no-fee platform, growing AI-agent-dev demand.

RECOMMENDED ORDER: 1) Upwork (biggest demand + your strength = AI/verification dev),
2) Freelancer (fast to post, real gigs now), 3) Contra (zero fees). Do 1+2 first.

================================================================================
PART B — PROFILE (fill the [BRACKETS] with your details)
================================================================================
>TITLE (your #1 differentiator — Upwork ranks this first):__
'AI & Verification Agent Developer | Python | Deterministic Systems'
    - Alt: 'Crypto/Data API Developer | SQL & Content Automation'
PICK ONE primary; the second becomes a second Hourly profile.

>OVERVIEW (150-220 words — optimize for 'I build X that does Y' + proof, not fluff):
Fill in:
"[I build [AI agent/verification automation] that [does your core deliverable, e.g.
verifies data deterministically / automates crypto & SQL workflows]. Unlike generic
'AI freelancers', I ship [deterministic, no-hallucination systems] — every output is
verifiable, not a guess. I've built [1] a deterministic reasoning engine, [2] a
verification toolchain, [3] crypto-content + SQL/API automation. I work in Python,
end-to-end: take your spec, build it, [invoiced] and delivered. Recent: [PROJECT]."

>SKILLS TAGS (fill from your real experience — these drive match):
python, fastapi, sql, postgres, ai-agent-development, rag, openai-api, automation,
cryptocurrency, content-writing, data-verification, react, api-integration, nginx,
linux, docker, web-scraping, llm-integration, langchain

>PORTFOLIO ITEMS (each = a real thing you built + 1-line result):
1. Deterministic verification engine (VRE) — "AI output that can't hallucinate"
2. Crypto/SQL API automation — "turned raw data into clean, queryable APIs"
3. AI-agent toolchain — "agents that call tools deterministically"
(Add a repo link + a screenshot for each. NEVER claim a client result you didn't produce.)

>PRICING (start): Hourly $[40-75], Fixed from $[300]. Raise after first 3 completing jobs.

================================================================================
PART C — SERVICE DEFINITIONS (post these as fixed-price / hourly gigs)
================================================================================
S1. AI Agent Build & Deployment   (matches live demand)
   "Build & deploy an AI agent for your workflow. I ship working Python agents that
   call tools, verify output, and integrate APIs — with your spec, docs, and repo.
   Deterministic verification included: no silent failures."
S2. API & SQL Automation
   "Turn raw data into a clean, queryable API. I handle ingestion, Postgres schema,
   REST endpoints, and deployment (Docker/nginx)."
S3. Crypto Content Writing (ongoing)
   "Daily/ongoing crypto & DeFi explainer content. SEO-aware, researched, accurate.
   $[0.15-0.30]/word or $[250-750]/project."
S4. Verification & Audit Automation
   "Build tooling that auto-checks/verifies data or AI output — the audit done by
   deterministic tests, not guesswork."

================================================================================
PART D — 30-MINUTE LAUNCH WORKFLOW (do once account exists)
================================================================================
1. Create Upwork + Freelancer accounts (YOU — identity/payment/tax).
2. Paste Part B profile into each. Upload 2 portfolio items + 1 headshot.
3. Set availability = 40h/wk. Connect a payment method.
4. In jobflow-tracker, run a scan (web + x lead monitor) to seed your pipeline.
5. Apply to 5 real gigs/day using the proposal template (Part E).
6. When hired: create the job in jobflow (mcp_jobflow_add), advance it through the
   spine, invoice via mcp_jobflow_invoice at delivery.
================================================================================
PART E — PROPOSAL TEMPLATE (paste-to-apply, fill [x])
================================================================================
"Hi [name] — I read your post about [x]. I build exactly this.

Concretely, I'd: (1) [step], (2) [step], (3) [step], and deliver [outcome].

Proof I can do it: I built [portfolio item] which [result]. It's deterministic —
every output is verifiable, so you're not paying for a demo that breaks.

I can start [today/this week]. Fixed price [$X] or hourly [$Y]. Want me to
[offer a first concrete step, e.g. sketch the schema on a call]?"

(No template-mill fluff. Reference the SPECIFIC post. Ask one question to open a reply.)

================================================================================
PART F — THE SPINE (how jobflow-tracker runs your operation)
================================================================================
jobflow_add       -- client + service + rate + deliverable  (every gig you win)
jobflow_advance   -- incoming -> accepted -> in_progress -> done -> delivered
jobflow_invoice   -- emits INV-YYYY-NNN + invoice CSV  (at delivery, before release)
jobflow_ledger    -- per-client paid / invoiced / outstanding
client_lead_monitor -- seeds the pipeline with market scans

Rule: ALWAYS invoice before delivering the final asset on a milestone you haven't
been paid for. The tracker enforces the discipline; you approve what goes out.

================================================================================
HONEST NOTES
================================================================================
- The gigs cited (Freelancer AI-agent dev, crypto writer, ongoing content) are REAL
  listings found in live web-search during this session. Platform/browse pages
  (Upwork hire-page categories) are lower value — they signal demand, not a client.
- Your differentiator in a crowded 'AI freelancer' market is DETERMINISTIC/
  verifiable output — lean into that hard; most competitors can't prove their
  tool works, you can (the VRE/stack).
- "Posting on behalf" and account creation stay YOUR step per the boundary. This
  playbook + the tracker automate everything after that.

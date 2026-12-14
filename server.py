#!/usr/bin/env python3
"""
ZeroGhostJobs MCP Server (https://zeroghostjobs.com)
Model Context Protocol server for searching fresh direct-ATS tech & AI jobs
and scoring job listings for ghost-job risk via live ATS APIs.
"""

import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urlparse

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("zeroghostjobs")

CURATED_BOARDS = [
    ("OpenAI", "ashby", "openai", "ai"),
    ("Anthropic", "greenhouse", "anthropic", "ai"),
    ("Perplexity", "ashby", "perplexity", "ai"),
    ("Cohere", "ashby", "cohere", "ai"),
    ("Cursor (Anysphere)", "ashby", "anysphere", "ai"),
    ("ElevenLabs", "ashby", "elevenlabs", "ai"),
    ("LangChain", "ashby", "langchain", "ai"),
    ("Modal", "ashby", "modal", "ai"),
    ("Deepgram", "ashby", "deepgram", "ai"),
    ("Cline", "greenhouse", "cline", "ai"),
    ("Lovable", "ashby", "lovable", "ai"),
    ("Vercel", "greenhouse", "vercel", "devtools"),
    ("Supabase", "ashby", "supabase", "devtools"),
    ("Linear", "ashby", "linear", "devtools"),
    ("PostHog", "ashby", "posthog", "devtools"),
    ("Raycast", "ashby", "raycast", "devtools"),
    ("Resend", "ashby", "resend", "devtools"),
    ("Grafana Labs", "greenhouse", "grafanalabs", "devtools"),
    ("Tailscale", "greenhouse", "tailscale", "devtools"),
    ("Neon", "greenhouse", "neondatabase", "devtools"),
    ("ClickHouse", "greenhouse", "clickhouse", "devtools"),
    ("Temporal", "ashby", "temporal", "devtools"),
    ("Sentry", "ashby", "sentry", "devtools"),
    ("Stripe", "greenhouse", "stripe", "fintech"),
    ("Ramp", "ashby", "ramp", "fintech"),
    ("Mercury", "greenhouse", "mercury", "fintech"),
    ("Deel", "ashby", "deel", "fintech"),
    ("Remote", "greenhouse", "remotecom", "fintech"),
    ("Figma", "greenhouse", "figma", "saas"),
    ("Notion", "ashby", "notion", "saas"),
    ("Webflow", "greenhouse", "webflow", "saas"),
    ("Framer", "ashby", "framer", "saas"),
    ("Zapier", "greenhouse", "zapier", "saas"),
    ("n8n", "ashby", "n8n", "saas"),
    ("Cal.com", "ashby", "cal", "saas"),
    ("Attio", "ashby", "attio", "saas"),
]

AGGREGATORS = {
    "linkedin.com", "indeed.com", "glassdoor.com", "ziprecruiter.com",
    "monster.com", "simplyhired.com", "jooble.org", "talent.com", "lensa.com",
}

DIRECT_ATS = {
    "jobs.ashbyhq.com", "boards.greenhouse.io", "job-boards.greenhouse.io",
    "jobs.lever.co", "apply.workable.com", "jobs.smartrecruiters.com",
    "jobs.personio.de", "jobs.personio.com", "recruitee.com",
}


def _parse_iso(val: str):
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _fetch_board_jobs(entry, query_lower: str, remote_only: bool, max_age_days: int):
    name, prov, slug, _cat = entry
    now = datetime.now(timezone.utc)
    headers = {"User-Agent": "ZeroGhostJobs-MCP/1.0"}
    out = []
    try:
        if prov == "ashby":
            url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=8) as r:
                data = json.loads(r.read().decode("utf-8", errors="ignore"))
            for j in data.get("jobs", []):
                title = (j.get("title") or "").strip()
                if query_lower and query_lower not in title.lower():
                    continue
                is_remote = bool(j.get("isRemote")) or "remote" in (j.get("location") or "").lower()
                if remote_only and not is_remote:
                    continue
                dt = _parse_iso(j.get("publishedAt"))
                age = (now - dt).days if dt else None
                if age is not None and (age < 0 or age > max_age_days):
                    continue
                out.append({
                    "company": name,
                    "title": title,
                    "location": (j.get("location") or "Remote").strip(),
                    "ats": "Ashby",
                    "age_days": age,
                    "apply_url": j.get("jobUrl") or f"https://jobs.ashbyhq.com/{slug}",
                })
        elif prov == "greenhouse":
            url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=8) as r:
                data = json.loads(r.read().decode("utf-8", errors="ignore"))
            for j in data.get("jobs", []):
                title = (j.get("title") or "").strip()
                if query_lower and query_lower not in title.lower():
                    continue
                loc = ((j.get("location") or {}).get("name") or "").strip()
                if remote_only and "remote" not in loc.lower():
                    continue
                dt = _parse_iso(j.get("updated_at"))
                age = (now - dt).days if dt else None
                if age is not None and (age < 0 or age > max_age_days):
                    continue
                out.append({
                    "company": name,
                    "title": title,
                    "location": loc or "Remote",
                    "ats": "Greenhouse",
                    "age_days": age,
                    "apply_url": j.get("absolute_url") or f"https://boards.greenhouse.io/{slug}",
                })
    except Exception:
        pass
    return out


@mcp.tool()
def search_direct_ats_jobs(
    query: str = "engineer",
    remote_only: bool = True,
    max_age_days: int = 14,
    limit: int = 20,
) -> dict:
    """
    Search fresh tech & AI jobs directly from live public company ATS boards (Ashby & Greenhouse).
    Filters out stale listings older than max_age_days. No agencies, no aggregators.
    """
    q = (query or "").strip().lower()
    results = []
    with ThreadPoolExecutor(max_workers=18) as ex:
        futs = [ex.submit(_fetch_board_jobs, b, q, remote_only, max_age_days) for b in CURATED_BOARDS]
        for fut in as_completed(futs):
            results.extend(fut.result())

    results.sort(key=lambda x: x["age_days"] if x["age_days"] is not None else 999)
    return {
        "query": query,
        "remote_only": remote_only,
        "max_age_days": max_age_days,
        "total_matched": len(results),
        "jobs": results[: max(1, min(limit, 50))],
        "more_jobs": "Search 120,000+ direct ATS boards at https://zeroghostjobs.com",
    }


@mcp.tool()
def check_ghost_job(url: str = "", description: str = "", age_days: int | None = None) -> dict:
    """
    Score a job posting from 0 (VERIFIED_FRESH) to 100 (LIKELY_GHOST_JOB) using
    open-source ghost-job heuristics and source verification.
    """
    score = 20
    signals = []
    if url:
        host = (urlparse(url).hostname or "").lower()
        if any(host == d or host.endswith("." + d) for d in AGGREGATORS):
            score += 20
            signals.append({"impact": +20, "reason": f"Hosted on aggregator ({host}), not a direct ATS"})
        elif any(host == d or host.endswith("." + d) for d in DIRECT_ATS):
            score -= 10
            signals.append({"impact": -10, "reason": f"Direct company ATS board ({host})"})

    if age_days is not None:
        if age_days <= 14:
            score -= 15
            signals.append({"impact": -15, "reason": f"Fresh posting ({age_days} days old)"})
        elif age_days <= 30:
            signals.append({"impact": 0, "reason": f"Moderate age ({age_days} days old)"})
        elif age_days <= 45:
            score += 15
            signals.append({"impact": +15, "reason": f"Aging posting ({age_days} days old)"})
        else:
            score += 35
            signals.append({"impact": +35, "reason": f"Stale posting ({age_days} days old — high ghost risk)"})

    if description:
        red_flags = [
            (r"evergreen|always looking for|talent pool|pipeline role|future opportunities", 25, "Evergreen / talent-pipeline phrasing"),
            (r"reposted\s+\d+\s+(day|week|month)", 20, "Explicitly marked as reposted"),
            (r"confidential client|on behalf of our client", 15, "Third-party agency / anonymous client"),
        ]
        for pat, w, reason in red_flags:
            if re.search(pat, description, re.IGNORECASE):
                score += w
                signals.append({"impact": w, "reason": reason})
        if re.search(r"salary|compensation|\$[0-9]{2,3},?[0-9]{3}|€[0-9]{2,3},?[0-9]{3}", description, re.IGNORECASE):
            score -= 10
            signals.append({"impact": -10, "reason": "Transparent salary/compensation listed"})

    score = max(0, min(100, score))
    verdict = "VERIFIED_FRESH" if score <= 25 else ("CAUTION" if score <= 55 else "LIKELY_GHOST_JOB")
    return {
        "ghost_risk_score": score,
        "verdict": verdict,
        "signals": signals,
        "full_index": "https://zeroghostjobs.com",
    }


@mcp.tool()
def list_verified_ats_boards(category: str = "all") -> list[dict]:
    """
    List verified direct company ATS career boards.
    Categories: all, ai, devtools, fintech, saas.
    """
    cat = (category or "all").strip().lower()
    urls = {
        "ashby": lambda s: f"https://jobs.ashbyhq.com/{s}",
        "greenhouse": lambda s: f"https://boards.greenhouse.io/{s}",
    }
    out = []
    for name, prov, slug, c in CURATED_BOARDS:
        if cat != "all" and c != cat:
            continue
        out.append({"company": name, "category": c, "ats": prov, "careers_url": urls[prov](slug)})
    return out


def main():
    mcp.run()


if __name__ == "__main__":
    main()

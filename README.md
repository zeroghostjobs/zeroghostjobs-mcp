# 🔌 ZeroGhostJobs MCP Server

> **Search fresh, direct-ATS tech & AI jobs and detect ghost jobs directly from Claude, Cursor, Antigravity, or any MCP-compatible AI agent.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg?style=flat-square)]()
[![MCP Compatible](https://img.shields.io/badge/MCP-Compatible-2ea44f?style=flat-square)]()

Built by **[ZeroGhostJobs.com](https://zeroghostjobs.com)** — an AI-powered job search engine indexing **120,000+ direct company ATS boards** with automated ghost-job filtering.

---

## Available MCP Tools

| Tool | Description |
| :--- | :--- |
| `search_direct_ats_jobs` | Search live public Ashby & Greenhouse boards by role keyword, `remote_only`, and `max_age_days` (default ≤14d). Returns direct apply links. |
| `check_ghost_job` | Score any job URL / description from **0 (Verified Fresh)** to **100 (Likely Ghost Job)** with a signal breakdown. |
| `list_verified_ats_boards` | List verified direct ATS career boards by category (`ai`, `devtools`, `fintech`, `saas`). |

## Example Prompts in Claude / Cursor

- *"Find fresh remote Senior Python or AI Engineer roles posted in the last 7 days on direct ATS boards."*
- *"Check if this LinkedIn job posting looks like a ghost job (reposted 3 weeks ago, says building a talent pool)."*
- *"List verified direct ATS career boards for AI startups."*

## Installation

```bash
git clone https://github.com/zeroghostjobs/zeroghostjobs-mcp.git
cd zeroghostjobs-mcp
pip install -e .
```

### Claude Desktop / Cursor Config (`mcpServers`)

```json
{
  "mcpServers": {
    "zeroghostjobs": {
      "command": "python3",
      "args": ["/absolute/path/to/zeroghostjobs-mcp/server.py"]
    }
  }
}
```

## Related Projects by ZeroGhostJobs

- 🏢 [awesome-direct-ats-companies](https://github.com/zeroghostjobs/awesome-direct-ats-companies) — Live-verified directory of tech & AI companies hiring directly on ATS.
- 🕵️ [ghost-job-detector](https://github.com/zeroghostjobs/ghost-job-detector) — Zero-dependency Python CLI to score ghost-job risk.
- 🌍 [daily-remote-tech-jobs](https://github.com/zeroghostjobs/daily-remote-tech-jobs) — Auto-updated daily feed of fresh direct-ATS remote tech & AI roles.
- 🔍 **[ZeroGhostJobs.com](https://zeroghostjobs.com)** — Full search engine across 120,000+ direct ATS boards.

## License

MIT — see [LICENSE](LICENSE).

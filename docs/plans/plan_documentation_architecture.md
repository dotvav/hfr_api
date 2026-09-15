# Architecture Plan: Comprehensive Documentation Suite for `hfr-api`

## 1. Architectural Trade-off Analysis

| Metric | Option A: Monolithic `README.md` | Option B: External Doc Site (MkDocs / Sphinx) | Option C: Multi-Tier Markdown Suite (`docs/` + `examples/`) |
| :--- | :--- | :--- | :--- |
| **Structure** | Single massive file (>1500 lines) | Separate HTML build pipeline & theme files | Structured hierarchy: `README.md`, `docs/`, `examples/` |
| **Maintenance** | Low upfront, high drift over time | High maintenance (doc build dependencies, CI actions) | Zero build friction, clean git diffs, highly modular |
| **Developer Experience** | Hard to navigate, mixed concerns | Search UI, but disconnected from repo browsing | Native GitHub/Gitea rendering, clickable file/symbol links |
| **Code Examples** | Inline markdown snippets only | Snippets often get out of sync | Runnable standalone Python scripts tested in CI |
| **Decision** | ❌ Rejected (Unwieldy) | ❌ Rejected (Unnecessary complexity & build bloat) | ✅ **Selected (Pragmatic, exhaustive, maintainable)** |

### Explicit Trade-off Justification
Option C provides the optimal developer experience for a Python library. It keeps the repository lean and dependency-free, allows developers to browse documentation directly inside GitHub/Gitea/IDE with standard markdown rendering, and ensures that code examples are actual runnable scripts that can be tested directly with `uv run`.

---

## 2. Documentation Architecture Hierarchy

```
HFR/
├── README.md                          # Landing page, quickstart, overview & documentation index
├── docs/
│   ├── ARCHITECTURE.md                # System design, MesDiscussions mechanics, session & socket resilience
│   ├── API_REFERENCE.md               # Exhaustive type signatures, contracts, parameters, return schemas
│   ├── COOKBOOK.md                    # 8 production recipes (auth, polling, quote trees, PMs, agent tools)
│   └── CLI.md                         # Command-line interface guide, JSON schemas, pipe usage
└── examples/
    ├── 01_browse_topics.py            # Public category & topic browsing
    ├── 02_authenticated_actions.py    # Login, session cookies, safe posting, dry runs
    ├── 03_quote_chain_analysis.py     # Unrolling nested debate quotes & user resolution
    ├── 04_private_messaging.py        # PM inbox listing, thread parsing, and replying
    └── 05_wiki_smilies.py             # Searching custom community smilies & tags
```

---

## 3. Implementation Tasks

- [x] Align API signatures, type hints, and exports (`bb.ParsedQuote`, `UserResolver`, `Topic.from_dict`).
- [x] Verify static analysis (`ruff check`, `ruff format`, `mypy`) and unit test suite (`pytest`).
- [x] Create `docs/ARCHITECTURE.md` with protocol diagrams and architectural details.
- [x] Create `docs/API_REFERENCE.md` with complete signature contracts and docstrings.
- [x] Create `docs/COOKBOOK.md` with 8 production-grade recipes.
- [x] Create `docs/CLI.md` with CLI commands, schemas, and CLI workflows.
- [x] Create standalone runnable scripts in `examples/`.
- [x] Rewrite `README.md` as the unified high-level landing page.
- [x] Run full verification suite to validate everything passes.

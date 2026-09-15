# HFR API (`hfr-api`)

[![PyPI version](https://img.shields.io/pypi/v/hfr-api.svg)](https://pypi.org/project/hfr-api/)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)


A resilient, typed Python library and CLI to interface with [forum.hardware.fr](https://forum.hardware.fr) (MesDiscussions forum engine).

---

## Key Features

- 🌐 **Browser Impersonation**: Uses [`curl_cffi`](https://github.com/lexiforest/curl_cffi) (`chrome124` profile) with authentic TLS/JA3 fingerprints, HTTP/2 multiplexing, and automatic socket recovery for long-lived processes.
- 🔐 **Session Persistence**: Automated two-step meta-refresh authentication (`login_validation.php` & `login_redirection.php`) with JSON cookie cache on disk and stale credential purging.
- 💬 **Complete Forum Capabilities**:
  - Browse categories, discover subcategories, and load multi-page public topics.
  - Traverse nested quote chains recursively up to $N$ ancestor levels (`get_quote_chain()`).
  - Read, filter, and reply to Private Messages (MPs).
  - Search community Wiki Smilies and extract sentiment/keyword tags.
- 🛡️ **Safe Posting Engine**:
  - Transparent Unicode emoji to Twemoji CDN BBCode conversion (`[img]...[/img]`).
  - Detection and handling of intermediate confirmation screens (*"messages ont été postés pendant..."*).
  - Built-in flood protection recovery and `dry_run=True` simulation.
- ⚡ **Developer & Agent Ready**:
  - High-performance CLI powered by Typer and Rich with progress bars and JSON stdout streaming for `jq`.
  - Clean abstractions for building AI automation agents and Model Context Protocol (MCP) servers.

---

## Documentation Index

| Guide | Description |
| :--- | :--- |
| 📖 [**Architecture & Internals**](docs/ARCHITECTURE.md) | Deep dive into system design, network resilience, and MesDiscussions protocol mechanics. |
| 📑 [**API Reference**](docs/API_REFERENCE.md) | Exhaustive, typed contracts and method signatures for all classes, functions, and models. |
| 🍳 [**Production Cookbook**](docs/COOKBOOK.md) | 8 battle-tested recipes (persistent auth, stream polling, quote trees, PMs, agent tools). |
| 💻 [**CLI Guide**](docs/CLI.md) | Full CLI reference, command options, and JSON stdout piping workflows. |
| 💡 [**Runnable Examples**](examples/) | Standalone Python scripts demonstrating core workflows. |

---

## Installation

Install via `pip` or `uv`:

```bash
# Using uv (Recommended)
uv add hfr-api

# Using pip
pip install hfr-api
```

To install the command-line tool globally:

```bash
uv tool install hfr-api
# or
pipx install hfr-api
```

---

## 30-Second Quickstart

### 1. Browse Public Topics (Unauthenticated)

```python
from hfr import Category, Topic

# Browse Category 13 ("Discussions")
category = Category(13)
category.load_page(1)
print(f"Discovered {len(category.topics)} topics on page 1.")

# Read a specific thread (cat=13, subcat=432, post=73768)
topic = Topic(cat=13, subcat=432, post=73768)
topic.load_page(1)
print(f"Title: {topic.title} (Pages: {topic.max_page})")

for date_str, msgs in topic.messages.items():
    for msg_id, msg in msgs.items():
        print(f"[{msg.posted_at}] @{msg.author}: {msg.text[:80]}...")
```

### 2. Authenticated Actions & Safe Posting

```python
from hfr import HFRClient

# Initialize client with persistent session cookies
client = HFRClient(
    username="my_bot",
    password="secret_password",
    cookies_path="~/.cache/hfr/cookies.json",
)

# Ensure authentication (logs in only if cookies are expired or missing)
client.ensure_authenticated()

# Post a reply (with automatic Twemoji CDN conversion)
client.post_reply(
    cat=13,
    subcat=432,
    post=73768,
    content="Hello from hfr-api ! 🚀 [:jap:]",
    dry_run=True,  # Set to False to post live
)
```

### 3. Private Messaging

```python
# List unread private messages
unread_mps = client.list_mps(unread_only=True)
for pm in unread_mps:
    print(f"New PM from @{pm.sender}: {pm.subject}")
    
    # Read the full message thread
    thread = client.get_mp_page(mp_id=int(pm.id))
    
    # Reply to the PM
    client.post_mp_reply(
        mp_id=int(pm.id),
        recipient=pm.sender,
        content="Merci, bien reçu !",
    )
```

### 4. Traverse Quote Trees

```python
# Unroll conversation history across 5 levels of citations
chain = client.get_quote_chain(cat=13, subcat=432, post=73768, msg_id=75205063, max_depth=5)
for msg in chain:
    print(f"Level ancestor: @{msg.author} (#{msg.id}) -> {msg.text[:60]}")
```

### 5. Search Community Wiki Smilies

```python
# Search custom smilies and extract registered tags
results = client.search_wiki_smilies("koala")
for smi in results:
    print(f"Code: {smi.code} -> URL: {smi.url}")

tags = client.get_smiley_keywords("[:itm]")
print(f"Tags for [:itm]: {', '.join(tags)}")
```

---

## CLI Overview

Interact with the forum directly from your terminal:

```bash
# Browse categories & topics
hfr categories
hfr category 13 --page 1

# Inspect and dump topic content
hfr info 13 432 73768
hfr dump 13 432 73768 - --page 1 | jq '.messages[] | {author: .author, text: .text}'

# Unroll parent citation trees
hfr quote-chain 13 432 73768 75205063 --max-depth 5

# Session authentication & posting
hfr auth login --username my_bot
hfr reply 13 432 73768 "Super découverte ! 🚀 [:jap:]" --dry-run

# Private messaging & wiki smilies
hfr mp list --unread-only
hfr smiley search koala --detailed
```

See the [**CLI Guide**](docs/CLI.md) for full options and piping examples.


---

## Development & Testing

Run the full static analysis, formatting, and unit test suite:

```bash
# Run unit tests
uv run pytest

# Check code formatting & linting
uv run ruff check .
uv run ruff format --check .

# Type checking
uv run mypy src tests
```

---

## License

[MIT](LICENSE)

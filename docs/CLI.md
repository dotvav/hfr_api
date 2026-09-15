# Command-Line Interface (CLI) Guide

`hfr-api` includes a full-featured CLI built with [Typer](https://typer.tiangolo.com/) and [Rich](https://rich.readthedocs.io/), providing 100% feature parity with the Python library.

---

## 1. Installation

Install the CLI globally in an isolated environment using `uv` or `pipx`:

```bash
# Using uv (Recommended)
uv tool install hfr-api

# Using pipx
pipx install hfr-api
```

Once installed, the `hfr` binary is available in your `$PATH`.

---

## 2. Command Reference

### 2.1 Category & Topic Browsing

#### `hfr categories`
List all supported forum category names and numeric IDs.
```bash
hfr categories
```

#### `hfr category <cat_id> [--page <p>] [--json]`
Browse topic listings within a forum category.
```bash
# View table of topics in Category 13 (Discussions)
hfr category 13 --page 1

# Output as JSON
hfr category 13 --page 1 --json
```

#### `hfr info <cat> <subcat> <post>`
Retrieve structured JSON metadata about a topic.
```bash
hfr info 13 432 73768
```

#### `hfr dump <cat> <subcat> <post> <output_file> [--page <p>]`
Download topic messages to a JSON file or stream to `stdout` (`-`).
```bash
# Dump page 1 to JSON file
hfr dump 13 432 73768 page1.json --page 1

# Stream to stdout and filter with jq
hfr dump 13 432 73768 - --page 1 | jq '.messages[] | {author: .author, text: .text}'
```

#### `hfr quote-chain <cat> <subcat> <post> <msg_id> [--max-depth <d>] [--json]`
Unroll and display the parent citation chain for a post across multiple discussion levels.
```bash
hfr quote-chain 13 432 73768 75205063 --max-depth 5
```

---

### 2.2 Authentication & Session Management (`hfr auth`)

Credentials and session cookies default to `~/.cache/hfr/cookies.json` or `$HFR_COOKIES_PATH`.

#### `hfr auth login [--username <u>] [--password <p>] [--cookies-path <path>]`
Authenticate against forum.hardware.fr and save session cookies to disk (prompts securely if flags are omitted).
```bash
hfr auth login --username my_bot
```

#### `hfr auth status [--cookies-path <path>]`
Verify whether current session cookies are valid and output authenticated `user_id`.
```bash
hfr auth status
```

---

### 2.3 Replying to Public Threads (`hfr reply`)

#### `hfr reply <cat> <subcat> <post> "<content>" [--dry-run]`
Submit a reply to a thread (with automatic Twemoji conversion and confirmation screen recovery).
```bash
# Dry run simulation (safe test)
hfr reply 13 432 73768 "Super découverte ! 🚀 [:jap:]" --dry-run

# Live post
hfr reply 13 432 73768 "Super découverte ! 🚀 [:jap:]"
```

---

### 2.4 Private Messaging (`hfr mp`)

#### `hfr mp list [--page <p>] [--unread-only] [--json]`
List private messages from your inbox.
```bash
# List all unread PMs
hfr mp list --unread-only

# Output as JSON
hfr mp list --json
```

#### `hfr mp read <mp_id> [--page <p>] [--json]`
Read an entire private message conversation thread.
```bash
hfr mp read 3202453
```

#### `hfr mp reply <mp_id> <recipient> "<content>" [--dry-run]`
Reply to a private message thread.
```bash
hfr mp reply 3202453 Alice "Merci pour votre message !" --dry-run
```

---

### 2.5 Wiki Smiley Lookup (`hfr smiley`)

#### `hfr smiley search <query> [--limit <n>] [--detailed] [--json]`
Search community custom smilies by keyword or smiley code.
```bash
# Search for koala smilies
hfr smiley search koala --limit 5

# Deep search with registered keyword tags
hfr smiley search aloy --detailed
```

#### `hfr smiley tags <code> [--json]`
Fetch all community tags and sentiment keywords registered for a specific smiley code.
```bash
hfr smiley tags "[:itm]"
```

# Command-Line Interface (CLI) Guide

`hfr-api` includes a fast CLI built with [Typer](https://typer.tiangolo.com/) and [Rich](https://rich.readthedocs.io/).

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

## 2. Commands

### 2.1 `hfr info`

Retrieve structured JSON metadata about a topic (title, page count, latest post date, sticky status).

```bash
hfr info <cat> <subcat> <post>
```

#### Arguments
- `cat` *(int, required)*: Category ID (e.g. `13` for Discussions, `1` for Hardware).
- `subcat` *(int, required)*: Subcategory ID (e.g. `432` for Vie pratique, `0` if none).
- `post` *(int, required)*: Topic / Thread ID.

#### Example
```bash
hfr info 13 432 73768
```

#### Output
```json
{
  "topic_id": "13#432#73768",
  "title": "Topic des objets inutiles mais indispensables",
  "max_page": 214,
  "max_date": "2026-09-14"
}
```

---

### 2.2 `hfr dump`

Download and dump the content of a topic (all messages or a specific page) to a JSON file or stream to `stdout`.

```bash
hfr dump <cat> <subcat> <post> <output_file> [OPTIONS]
```

#### Arguments
- `cat` *(int, required)*: Category ID.
- `subcat` *(int, required)*: Subcategory ID.
- `post` *(int, required)*: Topic ID.
- `output_file` *(str, required)*: File path to write JSON output to, or `-` to stream JSON directly to `stdout`.

#### Options
- `--page <int>` *(optional)*: Specific page number to dump. If omitted, iterates through all pages with a live Rich progress bar.

---

## 3. Usage Examples & Workflows

### Dump a Specific Page to a File
```bash
hfr dump 13 432 73768 page_1.json --page 1
```

### Dump Entire Multi-Page Topic to a File
```bash
hfr dump 13 432 73768 full_topic.json
```

### Stream Topic JSON to `stdout` & Pipe to `jq`
When using `-` as the output target, progress indicators and status messages are directed to `stderr`, leaving `stdout` clean for JSON pipes.

```bash
# Extract the 5 most recent message authors
hfr dump 13 432 73768 - --page 1 | jq '.messages[-5:] | .[] | {author: .author, date: .posted_at}'
```

#### Output Schema
```json
{
  "topic_id": "13#432#73768",
  "title": "Topic des objets inutiles mais indispensables",
  "max_page": 214,
  "max_date": "2026-09-14",
  "messages": [
    {
      "id": "75205063",
      "author": "Alice",
      "posted_at": "2026-09-14 10:15:32",
      "text": "[quotemsg=75204890,1,12345]Quelqu'un a testé ce gadget ?[/quotemsg]\nOui, reçu hier, super pratique !",
      "user_id": 987654,
      "ref": 8560,
      "signature": "Membre actif",
      "author_title": "Grand Maître"
    }
  ]
}
```

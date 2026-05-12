<div align="center">

# WeChat Moment

**Export your local WeChat Moments from macOS WeChat 4.x.**

[![Python](https://img.shields.io/badge/Python-%E2%89%A53.10-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-macOS-lightgrey?logo=apple)](https://github.com/Yolanda-Jie/wechat-moment)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-orange)](https://github.com/Yolanda-Jie/wechat-moment)

Moments export · JSONL · JSON · Markdown · Local only · Read-only

</div>

---

## ✨ Highlights

- **🔒 Fully local** — reads your local WeChat data and never uploads it anywhere
- **🛡️ Read-only by design** — decrypts a temporary cached copy and never writes to the WeChat database directory
- **📦 Agent-friendly output** — JSONL by default, with JSON and Markdown export options
- **🗓️ Time range filters** — export the recent 7 days by default, or choose any date range
- **👤 User filters** — filter by nickname, remark, or WeChat ID; repeat the option for multiple users
- **🔗 Optional link metadata** — fetch linked page title, description, and excerpt when needed
- **🤝 Reuses `wechat-cli` setup** — reads `~/.wechat-cli/config.json` and `~/.wechat-cli/all_keys.json`

---

## 📚 Contents

- [Requirements](#-requirements)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Command Reference](#-command-reference)
- [Output Formats](#-output-formats)
- [Output Fields](#-output-fields)
- [How It Works](#-how-it-works)
- [Limitations](#-limitations)
- [License](#-license)

---

## 💻 Requirements

| Requirement | Notes |
| --- | --- |
| **macOS** | Targets local WeChat for Mac data |
| **WeChat 4.x** | Reads `db_storage/sns/sns.db` |
| **Python >= 3.10** | Package runtime |
| **wechat-cli init** | Provides config and database keys |

Before using `wechat-moment`, initialize [`wechat-cli`](https://github.com/huohuoer/wechat-cli):

```bash
wechat-cli init
```

`wechat-moment` expects these files to exist:

```text
~/.wechat-cli/config.json
~/.wechat-cli/all_keys.json
```

If the files are missing, or if `sns/sns.db` has no key entry, run `wechat-cli init` again.

---

## 📥 Installation

### From Source

```bash
git clone https://github.com/Yolanda-Jie/wechat-moment.git
cd wechat-moment

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

### From This Workspace

If you are working from the monorepo-style checkout that contains the `moment` folder:

```bash
cd moment
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Verify the CLI is available:

```bash
wechat-moment --version
```

---

## 🚀 Quick Start

Export recent Moments as JSONL:

```bash
wechat-moment export
```

Export Markdown for reading:

```bash
wechat-moment export --format markdown --output exports/moments.md
```

Export one user's Moments in a date range:

```bash
wechat-moment export \
  --user "某备注名" \
  --start-time "2026-05-01" \
  --end-time "2026-05-12" \
  --format json \
  --output exports/moments.json
```

Default behavior:

| Setting | Default |
| --- | --- |
| Time range | Most recent 7 days |
| Format | `jsonl` |
| Output | stdout |
| Ads | Excluded |
| Link fetching | Disabled |

---

## 📖 Command Reference

### `export` — Export Moments

```bash
wechat-moment export [OPTIONS]
```

#### Common Examples

```bash
# Recent 7 days, JSONL to stdout
wechat-moment export

# Markdown export
wechat-moment export --format markdown --output exports/moments.md

# JSON export
wechat-moment export --format json --output exports/moments.json

# Filter by user
wechat-moment export --user "Alice"

# Filter by multiple users
wechat-moment export --user "Alice" --user "Bob"

# Filter by time range
wechat-moment export --start-time "2026-05-01" --end-time "2026-05-12"

# Limit result count
wechat-moment export --limit 20

# Fetch linked page metadata
wechat-moment export --fetch-links --limit 20

# Include ad-like Moments rows
wechat-moment export --include-ads

# Use a custom wechat-cli config path
wechat-moment --config /path/to/config.json export
```

#### Options

| Option | Description |
| --- | --- |
| `--start-time TEXT` | Start time, for example `2026-05-01` or `2026-05-01 12:30` |
| `--end-time TEXT` | End time, for example `2026-05-12` or `2026-05-12 23:59` |
| `--user TEXT` | Filter by nickname, remark, or wxid; repeatable |
| `--format jsonl\|json\|markdown` | Output format |
| `--output PATH` | Write to a file instead of stdout |
| `--limit INTEGER` | Maximum number of posts to export |
| `--fetch-links` | Fetch linked page title, description, and excerpt |
| `--include-ads` | Include ad-like Moments rows |
| `--config PATH` | Path to `wechat-cli` config; also supports `WECHAT_CLI_CONFIG` |

---

## 🧾 Output Formats

### JSONL

Best for agents, scripts, and streaming processors:

```json
{"post_id":"...","display_name":"Alice","time":"2026-05-12 09:30:00","text":"..."}
```

### JSON

Best for batch processing:

```json
[
  {
    "post_id": "...",
    "display_name": "Alice",
    "time": "2026-05-12 09:30:00",
    "text": "..."
  }
]
```

### Markdown

Best for reading, archiving, and sharing with AI assistants:

```markdown
## Alice · 2026-05-12 09:30:00

Moment text...
```

---

## 🧩 Output Fields

Each exported post may include:

| Field | Meaning |
| --- | --- |
| `post_id` | Moment identifier |
| `username` | WeChat username or wxid |
| `display_name` | Resolved display name |
| `timestamp` | Raw timestamp |
| `time` | Human-readable local time |
| `text` | Moment text content |
| `post_type` | Parsed post type |
| `link` | Link metadata, when present |
| `media` | Media metadata |
| `engagement` | Likes, comments, or related interaction metadata |

---

## 🔧 How It Works

`wechat-moment` reads the local WeChat Moments database:

```text
db_storage/sns/sns.db
```

The export flow is:

1. **Load config** — reads the WeChat data directory from `~/.wechat-cli/config.json`
2. **Load keys** — reads SQLCipher keys from `~/.wechat-cli/all_keys.json`
3. **Decrypt safely** — creates a temporary decrypted cache under the system temp directory
4. **Parse Moments** — reads `SnsTimeLine` rows and normalizes post fields
5. **Write output** — emits JSONL, JSON, or Markdown

All database access is local and read-only.

---

## ⚠️ Limitations

- **Media export is metadata only.** This version does not decode local `Sns/Img` image containers.
- **Images are not downloaded.** Remote media fetching is intentionally not included.
- **macOS WeChat 4.x is the target.** Other WeChat versions may need parser or database changes.
- **Link fetching uses the network.** Only enable `--fetch-links` when you want linked page metadata.

---

## 🙏 Acknowledgements

Database decryption constants, the page-level SQLCipher layout, WAL patching strategy, and the convention of reading `~/.wechat-cli/config.json` / `all_keys.json` are based on the Apache-2.0 [`wechat-cli`](https://github.com/huohuoer/wechat-cli) project.

---

## 📄 License

[Apache License 2.0](LICENSE)

---

## ⚖️ Disclaimer

This project is a local data export tool for personal use only.

- **Read-only** — it does not send, modify, or delete Moments
- **Local first** — exported data stays on your machine unless you move it elsewhere
- **User responsibility** — use it only for data you are allowed to access and process


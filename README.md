# wechat-moment

`wechat-moment` exports local WeChat Moments from macOS WeChat 4.x `db_storage/sns/sns.db`.

It is a separate project from `wechat-cli`, but the first version intentionally reuses the existing `~/.wechat-cli/config.json` and `~/.wechat-cli/all_keys.json` produced by `wechat-cli init`. If those files or the `sns/sns.db` key are missing, run:

```bash
wechat-cli init
```

## Install

```bash
cd moment
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

## Usage

```bash
wechat-moment export
wechat-moment export --format markdown
wechat-moment export --user "某备注名"
wechat-moment export --start-time "2026-05-01" --end-time "2026-05-12"
wechat-moment export --fetch-links --limit 20
wechat-moment export --format json --output exports/moments.json
```

Default output is JSONL for the most recent 7 days. The command is read-only: it decrypts a cached copy under the system temp directory and never writes to the WeChat database directory.

## Output Fields

Each exported post includes:

- `post_id`
- `username`
- `display_name`
- `timestamp`
- `time`
- `text`
- `post_type`
- `link`
- `media`
- `engagement`

Media export is metadata only. This version does not decode local `Sns/Img` image containers and does not download images.

## Attribution

Database decryption constants, the page-level SQLCipher layout, WAL patching strategy, and the convention of reading `~/.wechat-cli/config.json` / `all_keys.json` are based on the Apache-2.0 `wechat-cli` project:

https://github.com/huohuoer/wechat-cli

This project keeps the same Apache-2.0 license.

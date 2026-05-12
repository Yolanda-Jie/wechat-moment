"""Export Moments from the decrypted SnsTimeLine database."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .contacts import display_name, load_contacts, matches_user
from .db import DatabaseCache, connect
from .links import fetch_link_metadata
from .parser import TimelineRow, looks_like_ad, parse_post


def export_posts(
    cache: DatabaseCache,
    *,
    start_time: datetime,
    end_time: datetime,
    users: tuple[str, ...] = (),
    limit: int | None = None,
    include_ads: bool = False,
    fetch_links: bool = False,
) -> list[dict]:
    contacts = load_contacts(cache)
    sns_path = cache.get("sns/sns.db")
    conn = connect(sns_path)
    posts: list[dict] = []
    try:
        rows = conn.execute(
            "SELECT tid, user_name, content FROM SnsTimeLine ORDER BY tid DESC"
        )
        for db_row in rows:
            row = TimelineRow(
                tid=int(db_row["tid"]),
                user_name=_decode(db_row["user_name"]),
                content=_decode(db_row["content"]),
            )
            if not include_ads and looks_like_ad(row):
                continue
            if not matches_user(row.user_name, users, contacts):
                continue
            post = parse_post(row, display_name(row.user_name, contacts))
            if not post:
                continue
            timestamp = post.get("timestamp") or 0
            if not timestamp:
                continue
            created_at = datetime.fromtimestamp(timestamp)
            if created_at < start_time or created_at > end_time:
                continue
            if fetch_links and post.get("link", {}).get("url"):
                post["link"]["fetched"] = fetch_link_metadata(post["link"]["url"])
            posts.append(post)
            if limit and len(posts) >= limit:
                break
    finally:
        conn.close()
    return posts


def write_posts(posts: list[dict], output_format: str, output: Path | None = None) -> None:
    text = format_posts(posts, output_format)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


def format_posts(posts: list[dict], output_format: str) -> str:
    if output_format == "jsonl":
        return "\n".join(json.dumps(post, ensure_ascii=False) for post in posts) + ("\n" if posts else "")
    if output_format == "json":
        return json.dumps(posts, ensure_ascii=False, indent=2) + "\n"
    if output_format == "markdown":
        return _format_markdown(posts)
    raise ValueError(f"Unsupported format: {output_format}")


def _format_markdown(posts: Iterable[dict]) -> str:
    lines = ["# WeChat Moments Export", ""]
    for post in posts:
        title = f"## {post.get('time', '')} · {post.get('display_name') or post.get('username')}"
        lines.extend([title, ""])
        if post.get("text"):
            lines.extend([post["text"], ""])
        lines.append(f"- Type: {post.get('post_type', 'unknown')}")
        lines.append(f"- Username: `{post.get('username', '')}`")
        link = post.get("link") or {}
        if link.get("url"):
            label = link.get("title") or link["url"]
            lines.append(f"- Link: [{_escape_md(label)}]({link['url']})")
            if link.get("description"):
                lines.append(f"- Link description: {link['description']}")
        media = post.get("media") or []
        if media:
            lines.append(f"- Media count: {len(media)}")
            for index, item in enumerate(media, 1):
                bits = [f"media {index}"]
                if item.get("type"):
                    bits.append(f"type={item['type']}")
                if item.get("url"):
                    bits.append(f"url={item['url']}")
                if item.get("thumb_url"):
                    bits.append(f"thumb={item['thumb_url']}")
                lines.append(f"  - {'; '.join(bits)}")
        engagement = post.get("engagement") or {}
        lines.append(f"- Likes: {engagement.get('like_count', 0)}")
        lines.append(f"- Comments: {engagement.get('comment_count', 0)}")
        for comment in engagement.get("comments", []):
            name = comment.get("nickname") or comment.get("username") or "unknown"
            content = comment.get("content", "")
            if content:
                lines.append(f"  - {name}: {content}")
        lines.append("")
    return "\n".join(lines)


def _escape_md(value: str) -> str:
    return value.replace("[", "\\[").replace("]", "\\]")


def _decode(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)

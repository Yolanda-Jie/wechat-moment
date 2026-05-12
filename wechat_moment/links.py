"""Optional lightweight link metadata fetcher."""

from __future__ import annotations

import html
import re
import urllib.request
from typing import Any


TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
META_RE = re.compile(
    r"<meta[^>]+(?:name|property)=[\"'](?:description|og:description)[\"'][^>]+content=[\"'](.*?)[\"'][^>]*>",
    re.I | re.S,
)
TAG_RE = re.compile(r"<[^>]+>")


def fetch_link_metadata(url: str, timeout: float = 5.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "wechat-moment/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            content_type = response.headers.get("content-type", "")
            raw = response.read(200_000)
    except Exception as exc:
        return {"fetch_error": str(exc)}
    if "html" not in content_type.lower():
        return {"content_type": content_type}
    text = raw.decode("utf-8", "replace")
    title = _first(TITLE_RE, text)
    description = _first(META_RE, text)
    excerpt = TAG_RE.sub(" ", text)
    excerpt = " ".join(html.unescape(excerpt).split())[:500]
    return {
        "content_type": content_type,
        "title": title,
        "description": description,
        "excerpt": excerpt,
    }


def _first(regex: re.Pattern[str], text: str) -> str:
    match = regex.search(text)
    return html.unescape(" ".join(match.group(1).split())) if match else ""

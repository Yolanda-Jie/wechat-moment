"""Parse SnsTimeLine XML into stable export records."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from typing import Any


TYPE_NAMES = {
    "1": "image",
    "2": "text",
    "3": "video",
    "4": "music",
    "5": "link",
    "15": "video",
    "28": "finder",
    "47": "music",
    "54": "live_photo",
}


@dataclass(frozen=True)
class TimelineRow:
    tid: int
    user_name: str
    content: str


def parse_post(row: TimelineRow, display_name: str) -> dict[str, Any] | None:
    root = _parse_xml(row.content)
    if root is None:
        return None
    timeline = _first(root, ".//TimelineObject") or root
    content_object = _first(timeline, ".//ContentObject")
    username = _text(timeline, "username") or row.user_name
    create_time = _int(_text(timeline, "createTime"))
    type_code = _text(content_object, "type") if content_object is not None else ""
    media = _parse_media(content_object)
    link = _parse_link(content_object, media)
    engagement = _parse_engagement(root)
    text = _clean_text(_text(timeline, "contentDesc"))
    return {
        "post_id": _text(timeline, "id") or str(row.tid),
        "tid": row.tid,
        "username": username,
        "display_name": display_name,
        "timestamp": create_time,
        "time": datetime.fromtimestamp(create_time).isoformat(sep=" ") if create_time else "",
        "text": text,
        "post_type": TYPE_NAMES.get(type_code, f"unknown:{type_code}" if type_code else "unknown"),
        "type_code": type_code,
        "link": link,
        "media": media,
        "engagement": engagement,
    }


def looks_like_ad(row: TimelineRow) -> bool:
    if not row.user_name:
        return True
    lower = row.content.lower()
    return "<adxml" in lower or "<adinfo" in lower or "snsad" in lower


def _parse_xml(content: str) -> ET.Element | None:
    if not content.strip():
        return None
    try:
        return ET.fromstring(content)
    except ET.ParseError:
        # Some rows contain leading bytes or multiple top-level fragments.
        match = re.search(r"(<SnsDataItem[\s\S]*</SnsDataItem>)", content)
        if not match:
            return None
        try:
            return ET.fromstring(match.group(1))
        except ET.ParseError:
            return None


def _parse_media(content_object: ET.Element | None) -> list[dict[str, Any]]:
    if content_object is None:
        return []
    media_items = []
    for media in content_object.findall(".//media"):
        item = {
            "id": _text(media, "id"),
            "type": _text(media, "type") or _text(media, "mediaType"),
            "sub_type": _text(media, "sub_type"),
            "title": _text(media, "title"),
            "description": _text(media, "description"),
            "thumb_url": _nested_url(media, "thumb") or _text(media, "thumbUrl") or _text(media, "coverUrl"),
            "url": _nested_url(media, "url") or _text(media, "url"),
            "low_band_url": _text(media, "lowBandUrl"),
            "duration": _text(media, "videoDuration") or _text(media, "videoPlayDuration"),
        }
        media_items.append({key: value for key, value in item.items() if value})
    return media_items


def _parse_link(content_object: ET.Element | None, media: list[dict[str, Any]]) -> dict[str, Any] | None:
    if content_object is None:
        return None
    url = _text(content_object, "contentUrl")
    title = _text(content_object, "title")
    description = _text(content_object, "description")
    if not url and media:
        for item in media:
            if item.get("url", "").startswith(("http://", "https://")):
                url = item["url"]
                title = title or item.get("title", "")
                description = description or item.get("description", "")
                break
    if not url:
        return None
    return {
        key: value
        for key, value in {
            "url": url,
            "title": title,
            "description": description,
        }.items()
        if value
    }


def _parse_engagement(root: ET.Element) -> dict[str, Any]:
    likes = []
    comments = []
    for item in root.findall(".//like_user_list/user_like"):
        likes.append(_compact_user(item))
    for item in root.findall(".//comment_user_list/user_comment"):
        comment = _compact_user(item)
        content = _clean_text(_text(item, "content"))
        if content:
            comment["content"] = content
        create_time = _int(_text(item, "create_time"))
        if create_time:
            comment["timestamp"] = create_time
            comment["time"] = datetime.fromtimestamp(create_time).isoformat(sep=" ")
        comments.append(comment)
    return {"like_count": len(likes), "comment_count": len(comments), "likes": likes, "comments": comments}


def _compact_user(node: ET.Element) -> dict[str, Any]:
    return {
        key: value
        for key, value in {
            "username": _text(node, "username"),
            "nickname": _text(node, "nickname"),
        }.items()
        if value
    }


def _first(node: ET.Element, path: str) -> ET.Element | None:
    return node.find(path) if node is not None else None


def _text(node: ET.Element | None, path: str) -> str:
    if node is None:
        return ""
    found = node.find(path)
    if found is None or found.text is None:
        return ""
    return found.text.strip()


def _nested_url(node: ET.Element, path: str) -> str:
    found = node.find(path)
    if found is None:
        return ""
    return _text(found, "url") or _text(found, "key") or (found.text or "").strip()


def _int(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _clean_text(value: str) -> str:
    return " ".join(value.replace("\r", "\n").split())

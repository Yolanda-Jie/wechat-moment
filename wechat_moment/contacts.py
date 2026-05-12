"""Contact display-name lookup and user filtering."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from .db import DatabaseCache, connect


@dataclass(frozen=True)
class Contact:
    username: str
    nick_name: str
    remark: str

    @property
    def display_name(self) -> str:
        return self.remark or self.nick_name or self.username


def _decode(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def load_contacts(cache: DatabaseCache) -> dict[str, Contact]:
    try:
        path = cache.get("contact/contact.db")
    except Exception:
        return {}
    contacts: dict[str, Contact] = {}
    conn = connect(path)
    try:
        for row in conn.execute("SELECT username, nick_name, remark FROM contact"):
            contact = Contact(
                username=_decode(row["username"]),
                nick_name=_decode(row["nick_name"]),
                remark=_decode(row["remark"]),
            )
            contacts[contact.username] = contact
    except sqlite3.Error:
        return {}
    finally:
        conn.close()
    return contacts


def display_name(username: str, contacts: dict[str, Contact]) -> str:
    contact = contacts.get(username)
    return contact.display_name if contact else username


def matches_user(username: str, filters: tuple[str, ...], contacts: dict[str, Contact]) -> bool:
    if not filters:
        return True
    contact = contacts.get(username)
    haystack = [username]
    if contact:
        haystack.extend([contact.nick_name, contact.remark, contact.display_name])
    lowered = [item.lower() for item in haystack if item]
    for item in filters:
        needle = item.lower()
        if any(needle == value or needle in value for value in lowered):
            return True
    return False

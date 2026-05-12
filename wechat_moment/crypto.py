"""SQLCipher-style page decryption used by macOS WeChat 4.x databases.

The constants and page layout follow the Apache-2.0 wechat-cli project:
https://github.com/huohuoer/wechat-cli
"""

from __future__ import annotations

import os
import struct
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


PAGE_SIZE = 4096
SALT_SIZE = 16
RESERVE_SIZE = 80
SQLITE_HEADER = b"SQLite format 3\x00"
WAL_HEADER_SIZE = 32
WAL_FRAME_HEADER_SIZE = 24


def _aes_cbc_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return decryptor.update(data) + decryptor.finalize()


def decrypt_page(enc_key: bytes, page_data: bytes, page_number: int) -> bytes:
    iv = page_data[PAGE_SIZE - RESERVE_SIZE : PAGE_SIZE - RESERVE_SIZE + 16]
    if page_number == 1:
        encrypted = page_data[SALT_SIZE : PAGE_SIZE - RESERVE_SIZE]
        return SQLITE_HEADER + _aes_cbc_decrypt(enc_key, iv, encrypted) + (b"\x00" * RESERVE_SIZE)
    encrypted = page_data[: PAGE_SIZE - RESERVE_SIZE]
    return _aes_cbc_decrypt(enc_key, iv, encrypted) + (b"\x00" * RESERVE_SIZE)


def decrypt_database(db_path: Path, out_path: Path, enc_key: bytes) -> int:
    total_pages = 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with db_path.open("rb") as fin, out_path.open("wb") as fout:
        page_number = 1
        while True:
            page = fin.read(PAGE_SIZE)
            if not page:
                break
            if len(page) < PAGE_SIZE:
                page += b"\x00" * (PAGE_SIZE - len(page))
            fout.write(decrypt_page(enc_key, page, page_number))
            page_number += 1
            total_pages += 1
    return total_pages


def patch_wal(wal_path: Path, decrypted_db_path: Path, enc_key: bytes) -> int:
    if not wal_path.exists() or wal_path.stat().st_size <= WAL_HEADER_SIZE:
        return 0
    patched = 0
    with wal_path.open("rb") as wal, decrypted_db_path.open("r+b") as db:
        wal_header = wal.read(WAL_HEADER_SIZE)
        wal_salt1 = struct.unpack(">I", wal_header[16:20])[0]
        wal_salt2 = struct.unpack(">I", wal_header[20:24])[0]
        frame_size = WAL_FRAME_HEADER_SIZE + PAGE_SIZE
        wal_size = wal_path.stat().st_size
        while wal.tell() + frame_size <= wal_size:
            frame_header = wal.read(WAL_FRAME_HEADER_SIZE)
            if len(frame_header) < WAL_FRAME_HEADER_SIZE:
                break
            page_number = struct.unpack(">I", frame_header[0:4])[0]
            frame_salt1 = struct.unpack(">I", frame_header[8:12])[0]
            frame_salt2 = struct.unpack(">I", frame_header[12:16])[0]
            encrypted_page = wal.read(PAGE_SIZE)
            if len(encrypted_page) < PAGE_SIZE:
                break
            if page_number == 0 or page_number > 1_000_000:
                continue
            if frame_salt1 != wal_salt1 or frame_salt2 != wal_salt2:
                continue
            db.seek((page_number - 1) * PAGE_SIZE)
            db.write(decrypt_page(enc_key, encrypted_page, page_number))
            patched += 1
    return patched

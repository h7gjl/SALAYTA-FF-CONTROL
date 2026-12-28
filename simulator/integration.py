"""Safe, offline-only utilities adapted for the SALAYTA protocol lab.

This module intentionally has no sockets, HTTP clients, game credentials,
packet senders, account/session mutation, or Garena endpoints.
"""
from __future__ import annotations

import json
import re
import secrets
from typing import Any


def decode_hex(value: str) -> dict[str, Any]:
    """Decode a hex string locally and return a safe text/hex summary."""
    if not isinstance(value, str):
        raise ValueError("hex must be a string")
    compact = re.sub(r"\s+", "", value)
    if compact.lower().startswith("0x"):
        compact = compact[2:]
    if not compact or len(compact) % 2 or not re.fullmatch(r"[0-9a-fA-F]+", compact):
        raise ValueError("أدخل Hex صحيحاً بعدد خانات زوجي")
    raw = bytes.fromhex(compact)
    try:
        decoded = raw.decode("utf-8")
        text_valid = True
    except UnicodeDecodeError:
        decoded = raw.decode("utf-8", errors="replace")
        text_valid = False
    return {"hex": raw.hex(), "byte_length": len(raw), "utf8": decoded,
            "valid_utf8": text_valid}


def parse_json_text(value: str) -> dict[str, Any]:
    """Parse JSON locally; no data is transmitted or persisted."""
    if not isinstance(value, str):
        raise ValueError("json must be a string")
    parsed = json.loads(value)
    return {"valid": True, "type": type(parsed).__name__, "value": parsed}


def random_color() -> dict[str, str]:
    """Generate a cosmetic color value; unrelated to game state."""
    return {"hex": "#" + secrets.token_hex(3)}


def status() -> dict[str, Any]:
    return {
        "mode": "offline-local",
        "connected_to_garena": False,
        "network_access": False,
        "safe_tools": ["decode_hex", "parse_json_text", "random_color"],
        "disabled_categories": [
            "live account authentication or session handling",
            "game packet transmission or replay",
            "anti-detection or identity spoofing",
            "purchases or live player/game-state changes",
        ],
    }

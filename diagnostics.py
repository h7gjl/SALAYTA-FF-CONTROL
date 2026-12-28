"""Safe local diagnostics for SALAYTA FF CONTROL.
No account registration, game login, or remote API calls are performed here.
"""
import base64
import json
import re
from typing import Any


def inspect_json_or_text(value: str) -> dict[str, Any]:
    result: dict[str, Any] = {"length_chars": len(value), "length_bytes": len(value.encode("utf-8"))}
    try:
        parsed = json.loads(value)
        result["format"] = "json"
        result["top_level_keys"] = list(parsed.keys()) if isinstance(parsed, dict) else []
        result["top_level_type"] = type(parsed).__name__
        return result
    except json.JSONDecodeError:
        result["format"] = "text"

    compact = re.sub(r"\s+", "", value)
    if compact and len(compact) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]+", compact):
        result["hex_bytes"] = len(compact) // 2
        result["hex_preview"] = compact[:64]
    result["jwt_candidates"] = len(re.findall(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", value))
    return result


def decode_jwt_unverified(token: str) -> dict[str, Any]:
    """Decode JWT header/payload for inspection only; never verifies the signature."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Expected a three-part JWT")

    def decode(part: str) -> Any:
        padded = part + "=" * (-len(part) % 4)
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        return json.loads(raw.decode("utf-8"))

    return {"verified": False, "header": decode(parts[0]), "payload": decode(parts[1])}


if __name__ == "__main__":
    sample = '{"source":"SALAYTA_LOCAL_TEST_ONLY","game_account_created":false}'
    print(json.dumps(inspect_json_or_text(sample), ensure_ascii=False, indent=2))

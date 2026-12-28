"""Offline Protobuf wire-format inspection for SALAYTA.

This module only parses caller-supplied bytes. It does not open sockets,
authenticate to a game service, construct game actions, or send packets.
"""
from __future__ import annotations

from typing import Any


class ProtobufDecodeError(ValueError):
    pass


def _read_varint(data: bytes, offset: int) -> tuple[int, int]:
    value = 0
    shift = 0
    while offset < len(data) and shift < 70:
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
        shift += 7
    raise ProtobufDecodeError("Invalid or truncated varint")


def decode_wire(data: bytes, *, max_fields: int = 1000) -> list[dict[str, Any]]:
    """Decode protobuf wire fields without a .proto schema.

    Wire types 0, 1, 2 and 5 are represented. Length-delimited values are
    returned as hex and UTF-8 preview; they are not guessed to be nested
    messages because that requires a schema.
    """
    fields: list[dict[str, Any]] = []
    offset = 0
    while offset < len(data):
        if len(fields) >= max_fields:
            raise ProtobufDecodeError("Field limit exceeded")
        tag, offset = _read_varint(data, offset)
        number, wire_type = tag >> 3, tag & 7
        if number == 0:
            raise ProtobufDecodeError("Field number zero is invalid")

        item: dict[str, Any] = {"field": number, "wire_type": wire_type}
        if wire_type == 0:
            value, offset = _read_varint(data, offset)
            item["value"] = value
        elif wire_type == 1:
            if offset + 8 > len(data):
                raise ProtobufDecodeError("Truncated 64-bit field")
            item["hex"] = data[offset:offset + 8].hex()
            offset += 8
        elif wire_type == 2:
            length, offset = _read_varint(data, offset)
            if length > len(data) - offset:
                raise ProtobufDecodeError("Length-delimited field exceeds input")
            raw = data[offset:offset + length]
            offset += length
            item["length"] = length
            item["hex"] = raw.hex()
            try:
                item["utf8_preview"] = raw.decode("utf-8")
            except UnicodeDecodeError:
                item["utf8_preview"] = None
        elif wire_type == 5:
            if offset + 4 > len(data):
                raise ProtobufDecodeError("Truncated 32-bit field")
            item["hex"] = data[offset:offset + 4].hex()
            offset += 4
        else:
            raise ProtobufDecodeError(f"Unsupported wire type {wire_type}")
        fields.append(item)
    return fields


def decode_hex(hex_text: str) -> list[dict[str, Any]]:
    cleaned = "".join(hex_text.split())
    try:
        raw = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise ProtobufDecodeError("Input is not valid hexadecimal") from exc
    return decode_wire(raw)


if __name__ == "__main__":
    # Example: field 1 = 150, field 2 = "hi"
    sample = "08960112026869"
    import json
    print(json.dumps(decode_hex(sample), ensure_ascii=False, indent=2))

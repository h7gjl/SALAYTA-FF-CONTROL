"""Local cryptographic utilities. No network or game-service integration."""
from __future__ import annotations
import base64, json
from typing import Any

def inspect_jwt(token: str) -> dict[str, Any]:
    parts=token.strip().split(".")
    if len(parts)!=3:
        raise ValueError("JWT must have exactly three sections")
    def parse(part: str) -> Any:
        raw=base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))
        try: return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError,json.JSONDecodeError):
            return {"base64":base64.b64encode(raw).decode("ascii")}
    return {"header":parse(parts[0]),"payload":parse(parts[1]),
            "signature_present":bool(parts[2]),
            "verified":False,
            "note":"Header/payload decoded only; signature, issuer, audience and expiry are not verified."}

def aes_gcm_encrypt(plaintext: str, key_hex: str) -> dict[str,str]:
    try:
        from Crypto.Cipher import AES
        from Crypto.Random import get_random_bytes
    except ImportError as exc:
        raise RuntimeError("Install pycryptodome") from exc
    key=bytes.fromhex(key_hex)
    if len(key) not in (16,24,32): raise ValueError("AES key must be 16, 24 or 32 bytes")
    nonce=get_random_bytes(12)
    cipher=AES.new(key,AES.MODE_GCM,nonce=nonce)
    ciphertext,tag=cipher.encrypt_and_digest(plaintext.encode("utf-8"))
    return {"nonce_hex":nonce.hex(),"ciphertext_hex":ciphertext.hex(),"tag_hex":tag.hex()}

def aes_gcm_decrypt(ciphertext_hex: str,key_hex: str,nonce_hex: str,tag_hex: str) -> str:
    try:
        from Crypto.Cipher import AES
    except ImportError as exc:
        raise RuntimeError("Install pycryptodome") from exc
    key=bytes.fromhex(key_hex); nonce=bytes.fromhex(nonce_hex)
    if len(key) not in (16,24,32): raise ValueError("AES key must be 16, 24 or 32 bytes")
    if len(nonce)!=12: raise ValueError("AES-GCM nonce must be 12 bytes")
    cipher=AES.new(key,AES.MODE_GCM,nonce=nonce)
    try: return cipher.decrypt_and_verify(bytes.fromhex(ciphertext_hex),bytes.fromhex(tag_hex)).decode("utf-8")
    except (ValueError,UnicodeDecodeError) as exc: raise ValueError("Authentication failed") from exc

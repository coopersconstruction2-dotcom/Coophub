import hashlib
import hmac
import json


def sign_receipt(owner_key: bytes, receipt: dict) -> tuple[str, str]:
    canonical = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    payload_hash = hashlib.sha256(canonical).hexdigest()
    sig = hmac.new(owner_key, payload_hash.encode(), hashlib.sha256).hexdigest()
    return payload_hash, sig

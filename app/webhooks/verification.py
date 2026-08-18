import hashlib
import hmac
import time
from collections.abc import Mapping
from typing import Tuple


def _get_header(headers: Mapping[str, str], *names: str) -> str:
    for name in names:
        if name in headers:
            return str(headers.get(name, ""))
        lower_name = name.lower()
        if lower_name in headers:
            return str(headers.get(lower_name, ""))
        upper_name = name.upper()
        if upper_name in headers:
            return str(headers.get(upper_name, ""))
    return ""


def _extract_signature(signature_header: str) -> str:
    normalized = (signature_header or "").strip()
    if not normalized:
        return ""
    if normalized.startswith("sha256="):
        normalized = normalized[len("sha256=") :]
    if "," in normalized:
        for part in normalized.split(","):
            candidate = part.strip()
            if candidate.startswith("v1="):
                return candidate[len("v1=") :]
    return normalized


def _build_signed_payload(raw_body: bytes, timestamp: str) -> bytes:
    payload = raw_body.decode("utf-8")
    return f"{timestamp}.{payload}".encode("utf-8")


def verify_webhook_signature(
    raw_body: bytes,
    signature_header: str,
    secret: str,
    timestamp_header: str,
    allowed_skew_seconds: int = 300,
) -> Tuple[bool, str]:
    """Verify a signed webhook request and reject replayed or expired payloads."""
    if not secret:
        return False, "webhook secret is not configured"

    timestamp = (timestamp_header or "").strip()
    if not timestamp:
        return False, "missing timestamp header"

    try:
        timestamp_value = int(timestamp)
    except ValueError:
        return False, "timestamp header must be Unix epoch seconds"

    now = int(time.time())
    if abs(now - timestamp_value) > allowed_skew_seconds:
        return False, "request timestamp is outside the allowed skew window"

    provided_signature = _extract_signature(signature_header)
    if not provided_signature:
        return False, "missing signature header"

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        _build_signed_payload(raw_body, timestamp),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_signature, provided_signature):
        return False, "signature mismatch"

    return True, "signature verified"


def verify_webhook_request(
    raw_body: bytes,
    headers: Mapping[str, str],
    secret: str,
    signature_header_name: str = "X-Northstar-Signature",
    timestamp_header_name: str = "X-Northstar-Timestamp",
    allowed_skew_seconds: int = 300,
) -> Tuple[bool, str]:
    signature_header = _get_header(headers, signature_header_name)
    timestamp_header = _get_header(headers, timestamp_header_name)
    return verify_webhook_signature(
        raw_body=raw_body,
        signature_header=signature_header,
        secret=secret,
        timestamp_header=timestamp_header,
        allowed_skew_seconds=allowed_skew_seconds,
    )

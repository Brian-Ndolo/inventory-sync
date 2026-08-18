import hashlib
import hmac
import time
import unittest

from app.webhooks.verification import verify_webhook_request, verify_webhook_signature


class WebhookVerificationTests(unittest.TestCase):
    def setUp(self):
        self.secret = "northstar-secret"
        self.payload = b'{"event":"inventory.updated","sku":"ABC-123","quantity":7}'
        self.timestamp = str(int(time.time()))
        self.signature = hmac.new(
            self.secret.encode("utf-8"),
            f"{self.timestamp}.{self.payload.decode('utf-8')}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def test_verify_webhook_signature_accepts_valid_payload(self):
        valid, message = verify_webhook_signature(
            raw_body=self.payload,
            signature_header=f"sha256={self.signature}",
            secret=self.secret,
            timestamp_header=self.timestamp,
        )

        self.assertTrue(valid)
        self.assertEqual(message, "signature verified")

    def test_verify_webhook_request_accepts_standard_headers(self):
        valid, message = verify_webhook_request(
            raw_body=self.payload,
            headers={
                "X-Northstar-Signature": f"sha256={self.signature}",
                "X-Northstar-Timestamp": self.timestamp,
            },
            secret=self.secret,
        )

        self.assertTrue(valid)
        self.assertEqual(message, "signature verified")

    def test_verify_webhook_signature_rejects_tampered_payload(self):
        tampered = self.payload[:-1] + b"8"
        valid, message = verify_webhook_signature(
            raw_body=tampered,
            signature_header=f"sha256={self.signature}",
            secret=self.secret,
            timestamp_header=self.timestamp,
        )

        self.assertFalse(valid)
        self.assertEqual(message, "signature mismatch")

    def test_verify_webhook_signature_rejects_expired_timestamp(self):
        expired_timestamp = str(int(time.time()) - 301)
        valid, message = verify_webhook_signature(
            raw_body=self.payload,
            signature_header=f"sha256={self.signature}",
            secret=self.secret,
            timestamp_header=expired_timestamp,
            allowed_skew_seconds=300,
        )

        self.assertFalse(valid)
        self.assertIn("allowed skew", message)


if __name__ == "__main__":
    unittest.main()

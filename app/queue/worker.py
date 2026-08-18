from __future__ import annotations

from typing import Any

from app.queue.inventory_queue import InventoryEventQueue


class InventoryWorker:
    """Consumes inventory events with retry and dead-letter handling."""

    def __init__(self, queue: InventoryEventQueue | None = None, max_retries: int = 3):
        self.queue = queue or InventoryEventQueue()
        self.max_retries = max_retries
        self.dead_letter: list[dict[str, Any]] = []

    def _validate_message(self, message: dict[str, Any]) -> bool:
        if not message:
            return False
        if not message.get("event_type"):
            return False
        if not message.get("sku"):
            return False
        if not message.get("product_id"):
            return False
        if message.get("quantity") is None:
            return False
        return True

    def _record_retry(self, message: dict[str, Any], attempt_count: int):
        message["retry_count"] = attempt_count
        self.queue.messages.append(message)

    def process_next(self) -> dict[str, Any]:
        message = self.queue.consume()
        if message is None:
            return {"processed": False, "status": "empty_queue"}

        retry_count = int(message.get("retry_count", 0))
        if not self._validate_message(message):
            if retry_count < max(1, self.max_retries - 1):
                message["retry_count"] = retry_count + 1
                self.queue.messages.append(message)
                return {"processed": False, "status": "retry", "retry_count": retry_count + 1}

            self.dead_letter.append({"message": message, "reason": "invalid_payload"})
            return {"processed": False, "status": "dead_letter", "reason": "invalid_payload"}

        # In a real system this would call the inventory sync service, database write,
        # or downstream API. Here it simulates a successful processing step.
        return {"processed": True, "status": "processed", **message}

    def process_with_retry(self) -> dict[str, Any]:
        message = self.queue.consume()
        if message is None:
            return {"processed": False, "status": "empty_queue"}

        retry_count = int(message.get("retry_count", 0))
        if not self._validate_message(message):
            if retry_count < max(1, self.max_retries - 1):
                message["retry_count"] = retry_count + 1
                self.queue.messages.append(message)
                return {"processed": False, "status": "retry", "retry_count": retry_count + 1}

            self.dead_letter.append({"message": message, "reason": "invalid_payload"})
            return {"processed": False, "status": "dead_letter", "reason": "invalid_payload"}

        return {"processed": True, "status": "processed", **message}

from __future__ import annotations

from typing import Any


class InventoryEventQueue:
    """In-memory queue to model publish/consume behavior for inventory events."""

    def __init__(self):
        self.messages: list[dict[str, Any]] = []
        self.seen_event_ids: set[str] = set()

    def _normalize_payload(self, message: dict[str, Any]) -> dict[str, Any]:
        payload = message.get("payload") or {}
        event_type = message.get("event") or message.get("type") or message.get("event_type")
        sku = payload.get("sku") or payload.get("item_sku") or payload.get("product_sku")
        product_id = payload.get("product_id") or payload.get("productId") or payload.get("id")
        quantity = payload.get("available")
        if quantity is None:
            quantity = payload.get("quantity")
        if quantity is None:
            quantity = payload.get("stock")

        return {
            "event_type": event_type,
            "sku": sku,
            "product_id": product_id,
            "quantity": quantity,
            "source_event_id": message.get("event_id") or message.get("id"),
            "payload": payload,
        }

    def publish(self, message: dict[str, Any]) -> dict[str, Any]:
        normalized = self._normalize_payload(message)
        event_id = normalized.get("source_event_id")

        if event_id and event_id in self.seen_event_ids:
            return {"accepted": False, "reason": "duplicate_event_id"}

        if event_id:
            self.seen_event_ids.add(str(event_id))

        self.messages.append(normalized)
        return {"accepted": True, **normalized}

    def consume(self):
        if not self.messages:
            return None
        return self.messages.pop(0)

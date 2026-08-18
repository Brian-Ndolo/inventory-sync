import unittest

from app.queue.inventory_queue import InventoryEventQueue


class InventoryQueueTests(unittest.TestCase):
    def test_publish_normalizes_and_records_event(self):
        queue = InventoryEventQueue()
        message = {
            "event": "inventory.updated",
            "payload": {
                "sku": "ABC-123",
                "product_id": "prod-1",
                "available": 12,
                "warehouse": "Seattle",
            },
        }

        published = queue.publish(message)

        self.assertEqual(published["event_type"], "inventory.updated")
        self.assertEqual(published["sku"], "ABC-123")
        self.assertEqual(published["product_id"], "prod-1")
        self.assertEqual(published["quantity"], 12)
        self.assertEqual(len(queue.messages), 1)

    def test_publish_rejects_duplicate_event_id(self):
        queue = InventoryEventQueue()
        message = {
            "event": "inventory.updated",
            "event_id": "evt-123",
            "payload": {"sku": "ABC-123", "product_id": "prod-1", "available": 4},
        }

        first = queue.publish(message)
        second = queue.publish(message)

        self.assertTrue(first["accepted"])
        self.assertFalse(second["accepted"])
        self.assertEqual(second["reason"], "duplicate_event_id")


if __name__ == "__main__":
    unittest.main()

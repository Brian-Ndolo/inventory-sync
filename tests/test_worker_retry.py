import unittest

from app.queue.inventory_queue import InventoryEventQueue
from app.queue.worker import InventoryWorker


class InventoryWorkerTests(unittest.TestCase):
    def test_worker_processes_valid_message(self):
        queue = InventoryEventQueue()
        worker = InventoryWorker(queue=queue)
        queue.publish({"event": "inventory.updated", "payload": {"sku": "ABC-123", "product_id": "prod-1", "available": 8}})

        result = worker.process_next()

        self.assertTrue(result["processed"])
        self.assertEqual(result["sku"], "ABC-123")
        self.assertEqual(len(queue.messages), 0)

    def test_worker_retries_and_moves_failed_message_to_dead_letter(self):
        queue = InventoryEventQueue()
        worker = InventoryWorker(queue=queue, max_retries=2)
        queue.publish({"event": "inventory.updated", "payload": {"sku": "ABC-123"}})

        first = worker.process_next()
        second = worker.process_next()

        self.assertFalse(first["processed"])
        self.assertEqual(first["status"], "retry")
        self.assertFalse(second["processed"])
        self.assertEqual(second["status"], "dead_letter")
        self.assertEqual(len(worker.dead_letter), 1)


if __name__ == "__main__":
    unittest.main()

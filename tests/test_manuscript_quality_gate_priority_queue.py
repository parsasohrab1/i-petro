import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ManuscriptQualityGatePriorityQueueTests(unittest.TestCase):
    def test_priority_queue_has_four_design_manuscripts_and_no_auto_approval(self):
        queue = json.loads((ROOT / "data/manuscript_quality_gate_priority_queue.json").read_text(encoding="utf-8"))
        self.assertEqual(len(queue["entries"]), 4)
        self.assertTrue(all(x["gate_outcome"] == "NOT_ASSESSED" for x in queue["entries"]))
        self.assertTrue(all(x["status"] == "pending_manual_review" for x in queue["entries"]))
        self.assertTrue(all(x["actions"] for x in queue["entries"]))

    def test_priority_entries_resolve_to_inventory_records(self):
        queue = json.loads((ROOT / "data/manuscript_quality_gate_priority_queue.json").read_text(encoding="utf-8"))
        inventory = json.loads((ROOT / "outputs/manuscript_quality_gate_docx_inventory.json").read_text(encoding="utf-8"))
        by_id = {x["manuscript_id"]: x for x in inventory["entries"]}
        for item in queue["entries"]:
            self.assertIn(item["manuscript_id"], by_id)
            self.assertEqual(item["source_file"], by_id[item["manuscript_id"]]["manuscript_file"])
            self.assertTrue(by_id[item["manuscript_id"]]["file_exists"])

    def test_dashboard_loads_and_displays_priority_queue(self):
        html = (ROOT / "platform/index.html").read_text(encoding="utf-8")
        self.assertIn('/data/manuscript_quality_gate_priority_queue.json', html)
        self.assertIn('اولویت بررسی انسانی', html)
        self.assertIn('گزارش موجودی ۲۱ فایل مقاله', html)

if __name__ == "__main__":
    unittest.main()

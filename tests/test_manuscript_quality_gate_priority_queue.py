import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ManuscriptQualityGatePriorityQueueTests(unittest.TestCase):
    def test_queue_covers_every_inventoried_manuscript(self):
        queue = json.loads((ROOT / "data/manuscript_quality_gate_priority_queue.json").read_text(encoding="utf-8"))
        inventory = json.loads((ROOT / "outputs/manuscript_quality_gate_docx_inventory.json").read_text(encoding="utf-8"))
        self.assertEqual(len(queue["entries"]), len(inventory["entries"]))
        self.assertEqual(queue["scope_count"], len(inventory["entries"]))
        self.assertTrue(all(x["gate_outcome"] == "NOT_ASSESSED" for x in queue["entries"]))
        self.assertTrue(all(x["status"] == "pending_manual_review" for x in queue["entries"]))

    def test_queue_entries_resolve_to_inventory_records(self):
        queue = json.loads((ROOT / "data/manuscript_quality_gate_priority_queue.json").read_text(encoding="utf-8"))
        inventory = json.loads((ROOT / "outputs/manuscript_quality_gate_docx_inventory.json").read_text(encoding="utf-8"))
        by_id = {x["manuscript_id"]: x for x in inventory["entries"]}
        for item in queue["entries"]:
            self.assertIn(item["manuscript_id"], by_id)
            self.assertEqual(item["source_file"], by_id[item["manuscript_id"]]["manuscript_file"])
            self.assertEqual(item["detected_flags"], [f["code"] for f in by_id[item["manuscript_id"]].get("review_flags", [])])

    def test_priority_queue_preserves_human_review_safeguards(self):
        queue = json.loads((ROOT / "data/manuscript_quality_gate_priority_queue.json").read_text(encoding="utf-8"))
        self.assertGreater(queue["high_priority_count"], 0)
        self.assertTrue(all(x["actions"] for x in queue["entries"] if x["detected_flags"]))
        self.assertTrue(any("not proof" in x for x in queue["guardrails"]))

    def test_dashboard_loads_and_displays_all_file_review_queue(self):
        html = (ROOT / "platform/index.html").read_text(encoding="utf-8")
        self.assertIn('/data/manuscript_quality_gate_priority_queue.json', html)
        self.assertIn('اولویت بررسی انسانی', html)
        self.assertIn('۲۱ فایل مقاله', html)

if __name__ == "__main__":
    unittest.main()

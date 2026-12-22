import unittest

from scripts.daily_task_monitor import (
    OWNER_LOGIN,
    assignee_login,
    owner_escalation_reason,
)


class TaskRoutingTests(unittest.TestCase):
    def test_unknown_assignee_is_not_silently_mapped_to_owner(self):
        task = {"id": "t-unknown", "assignee": "missing-user"}
        self.assertEqual(assignee_login(task), "UNASSIGNED")
        self.assertEqual(owner_escalation_reason(task), "مسئول یا شناسه دسترسی شناسایی نشد")

    def test_article_correction_without_resolvable_account_escalates_to_owner(self):
        task = {
            "id": "paper-correction",
            "related_record_type": "paper",
            "title": "اصلاح مقاله",
            "assignee": "",
        }
        self.assertEqual(assignee_login(task), "UNASSIGNED")
        self.assertIn("مهرشاد", owner_escalation_reason(task))

    def test_article_registration_without_resolvable_account_escalates_to_owner(self):
        task = {
            "id": "paper-registration",
            "related_record_type": "paper",
            "title": "ثبت و ارسال مقاله",
            "assignee": "",
        }
        self.assertEqual(assignee_login(task), "UNASSIGNED")
        self.assertIn("امیر طاها", owner_escalation_reason(task))


if __name__ == "__main__":
    unittest.main()

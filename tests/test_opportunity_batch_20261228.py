"""Public opportunity seeds, tabs, task boundaries and dashboard import."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def data(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

class OpportunityBatchTests(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "platform/index.html").read_text(encoding="utf-8")
        self.snapshot = json.loads(re.search(r"window.REPO_SNAPSHOT=(.*?);</script>", self.html).group(1))
        self.tasks = [t for t in data("tasks_seed.json")["tasks"] if t.get("opportunity_batch") == "20261228"]

    def test_seed_records_and_editorial_gates(self):
        self.assertEqual(len(self.tasks), len({t["id"] for t in self.tasks}))
        self.assertGreaterEqual(len(self.tasks), 22)
        events = data("data/events.json")["events"]
        comps = {r["id"]: r for r in data("data/ai_competitions_seed.json")["competitions"]}
        calls = data("data/papers.json")["calls"]
        schs = data("data/scholarships.json")["scholarships"]
        index = {"event": events, "competition": comps, "paper": calls, "scholarship": schs}
        for t in self.tasks:
            self.assertIn(t["related_record_id"], index[t["related_record_type"]])
            self.assertEqual(t["status"], "todo")
            self.assertEqual(t["id"], "asg_" + t["asg_key"])
            self.assertEqual(t["assignee"], "")
            self.assertTrue(t["due"])
        self.assertEqual(comps["agenthon-2027"]["deadline"], "")
        self.assertEqual(comps["iran-fira-open-2027"]["event_start"], "")
        self.assertEqual(events["iran-aix-expo"]["start"], "")
        self.assertEqual(events["iranbio-2027-verify"]["start"], "")
        self.assertEqual(events["iranbio-2027-verify"]["date_status"], "to_verify")
        self.assertIn("ثبت نهایی انجام نشده", events["iranbio-2027-verify"]["participation_fa"])
        self.assertEqual(sum(t["id"] == "asg_ev_iranbio-2027-verify" for t in self.tasks), 1)
        self.assertEqual(calls["c_embc-2027"]["product_id"], "none")
        self.assertIn("TRL5", calls["c_embc-2027"]["fit_fa"])
        self.assertEqual(schs["galway-hardiman-2027"]["deadline"], "2027-01-08")
        self.assertIn("فقط تماس مستقیم", schs["galway-hardiman-2027"]["deadline_note"])
        self.assertIn("۲ فوریه", schs["galway-hardiman-2027"]["deadline_note"])
        self.assertIn("۵ فوریه", schs["galway-hardiman-2027"]["deadline_note"])
        self.assertTrue(schs["galway-hardiman-2027"]["eligibility_pending"])
        self.assertEqual(schs["glasgow-mvls-epsrc-2027"]["deadline"], "2027-01-08")
        self.assertIn("Recruitment 2027", schs["glasgow-mvls-epsrc-2027"]["deadline_note"])
        self.assertIn("فایل پروپوزال جدا لازم نیست", schs["glasgow-mvls-epsrc-2027"]["deadline_note"])
        self.assertTrue(schs["glasgow-mvls-epsrc-2027"]["eligibility_pending"])
        self.assertEqual(schs["dalhousie-bader-2027-verify"]["deadline"], "")
        self.assertIn("مسابقات جهانی هوشمندسازی", self.html)

    def test_snapshot_matches_records(self):
        self.assertEqual(self.snapshot["opportunity_tasks"], self.tasks)
        for t in self.tasks:
            if t["related_record_type"] == "paper":
                self.assertIn(t["related_record_id"], self.snapshot["calls"])
            elif t["related_record_type"] == "event":
                self.assertIn(t["related_record_id"], self.snapshot["events"])
            elif t["related_record_type"] == "scholarship":
                self.assertIn(t["related_record_id"], self.snapshot["schol"])
            else:
                self.assertIn(t["related_record_id"], [r["id"] for r in self.snapshot["ai_competitions"]])
        self.assertTrue(all(t["opportunity_batch"] == "20261228" for t in self.snapshot["opportunity_tasks"]))

    @unittest.skipUnless(shutil.which("node"), "node unavailable")
    def test_owner_import_is_idempotent_and_preserves_prior_work(self):
        code = self.html.split("async function importOpportunityTasks(){", 1)[1].split("async function boot(){", 1)[0]
        seeds = self.tasks[:2] + [t for t in self.tasks if t["source_module"] == "scholar"][:1]
        js = "const assert=require('assert'); const window={REPO_SNAPSHOT:{opportunity_tasks:" + json.dumps(seeds) + "}};" + r'''
let docs=new Map(),sets=0;
const db={doc:path=>({get:async()=>({exists:docs.has(path),data:()=>docs.get(path)}),set:async d=>{sets++;docs.set(path,d);}})};
const S={db,me:{id:"owner1",isOwner:false},canWrite:true,userName:"Owner"};
async function importOpportunityTasks(){''' + code + r'''
(async()=>{
  const [a,b,c]=window.REPO_SNAPSHOT.opportunity_tasks;
  await importOpportunityTasks();assert.equal(sets,0,"non-owner must not import");
  S.me.isOwner=true;
  const previous={status:"approved",desc:"existing completed task",assignee:"another"};
  docs.set("tasks/"+a.id,previous);
  await importOpportunityTasks();
  assert.deepEqual(docs.get("tasks/"+a.id),previous);
  assert.equal(docs.get("tasks/"+b.id).assignee,"owner1");
  assert.equal(docs.get("assign/"+b.asg_key).doer,"owner1");
  assert.equal(docs.get("tasks/"+c.id).assignee,"owner1");
  assert(!docs.has("assign/"+c.asg_key),"screening does not claim a scholarship");
  let old=sets;await importOpportunityTasks();assert.equal(sets,old,"import once");
})().catch(e=>{console.error(e);process.exit(1);});
'''
        subprocess.run(["node", "-"], input=js, text=True, check=True)

if __name__ == "__main__":
    unittest.main()

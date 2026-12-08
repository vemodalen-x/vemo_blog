import sqlite3
import tempfile
import unittest
from pathlib import Path
from datetime import date,timedelta
from marketing import loop

class LoopTests(unittest.TestCase):
    def setUp(self):
        self.db=loop.connect(Path(self.enterContext(tempfile.TemporaryDirectory()))/"test.sqlite")
        self.addCleanup(self.db.close)
    def data(self,provider,metric,value,channel="google",campaign="vemo_can_an_ai_agent_pick_the_next_shot",days=7):
        return [loop.row((date(2026,12,7)-timedelta(days=i)).isoformat(),provider,campaign,channel,metric,value) for i in range(days)]
    def test_idempotent_replace(self):
        rows=self.data("gsc","impressions",20)
        loop.ingest(self.db,rows);loop.ingest(self.db,rows)
        self.assertEqual(self.db.execute("SELECT SUM(value) FROM daily").fetchone()[0],140)
        loop.ingest(self.db,self.data("gsc","impressions",30))
        self.assertEqual(self.db.execute("SELECT SUM(value) FROM daily").fetchone()[0],210)
    def test_duplicate_batch_rejected(self):
        r=self.data("gsc","impressions",20)
        with self.assertRaises(ValueError): loop.ingest(self.db,r+r)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM daily").fetchone()[0],0)
    def test_missing_not_zero(self):
        loop.ingest(self.db,self.data("ga4","sessions",10,days=6))
        result=loop.review(self.db,"2026-12-07")
        self.assertIsNone(result["metrics"][0]["current"])
        self.assertIsNone(result["metrics"][0]["change"])
    def test_feedback_creates_campaign(self):
        loop.ingest(self.db,self.data("gsc","impressions",100)+self.data("gsc","clicks",1))
        result=loop.review(self.db,"2026-12-07")
        self.assertIn("title",result["recommendations"][0]["action"])
        out=Path(self.enterContext(tempfile.TemporaryDirectory()))
        loop.render(result,out)
        folder=loop.next_campaign(result,out,loop.load_posts())
        self.assertTrue((folder/"optimization.md").exists())
        self.assertTrue((out/"dashboard.html").exists())
    def test_personal_data_columns_rejected(self):
        r=self.data("gsc","clicks",2)[0];r["email"]="example@example.invalid"
        with self.assertRaises(ValueError): loop.ingest(self.db,[r])
    def test_read_only_gsc_adapter(self):
        def fake(url,token,body):
            self.assertEqual(body["dimensions"],["date","page"])
            return {"rows":[{"keys":["2026-12-07","https://example.invalid/blog/en/posts/can-an-ai-agent-pick-the-next-shot/"],"clicks":3,"impressions":50}]}
        rows=loop.gsc_rows("https://example.invalid/","2026-12-07","2026-12-07","test",loop.load_posts(),fake)
        self.assertEqual(len(rows),2)
        self.assertEqual(sum(r["value"] for r in rows),53)
    def test_read_only_ga4_adapter(self):
        def fake(url,token,body):
            return {"rowCount":1,"rows":[{"dimensionValues":[{"value":"20261207"},{"value":"vemo_can_an_ai_agent_pick_the_next_shot"},{"value":"linkedin"}],"metricValues":[{"value":"10"},{"value":"4"}]}]}
        rows=loop.ga4_rows("123","2026-12-07","2026-12-07","test",loop.load_posts(),fake)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["channel"],"linkedin")
    def test_experiment_no_automatic_winner(self):
        loop.register(self.db,"title-test","Clear title raises clicks","vemo_can_an_ai_agent_pick_the_next_shot","2026-12-01","2026-12-07",20)
        for arm in ("A","B"):
            loop.ingest(self.db,self.data("experiment","eligible",10,arm,"title-test")+self.data("experiment","converted",2,arm,"title-test"))
        e=loop.review(self.db,"2026-12-07")["experiments"][0]
        self.assertTrue(e["sample_gate"])
        self.assertEqual(e["state"],"planned")
        self.assertEqual(e["human_decision"],"")
        loop.finish(self.db,"title-test","Keep A pending power calculation")
        self.assertEqual(loop.review(self.db,"2026-12-07")["experiments"][0]["state"],"reviewed")
    def test_empty_database(self):
        r=loop.review(self.db,"2026-12-07")
        self.assertEqual(r["metrics"],[])
        self.assertIn("Collect",r["recommendations"][0]["action"])

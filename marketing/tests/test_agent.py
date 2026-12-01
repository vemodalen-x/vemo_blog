"""Offline tests for the Vemo marketing operator."""
import json
import tempfile
import unittest
from pathlib import Path
from marketing import agent


class MarketingAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.posts = agent.load_posts()

    def test_article_route_matches_bilingual_site(self):
        self.assertEqual(
            agent.article_url("can-an-ai-agent-pick-the-next-shot", "en"),
            "https://vemostudio.vemodalen.chatgpt.site/blog/en/posts/can-an-ai-agent-pick-the-next-shot/"
        )

    def test_utm_link_preserves_article_route(self):
        url = agent.tracked_url("can-an-ai-agent-pick-the-next-shot", "zh", "xiaohongshu")
        self.assertIn("utm_source=xiaohongshu", url)
        self.assertIn("utm_campaign=vemo_can_an_ai_agent_pick_the_next_shot", url)

    def test_campaign_creates_review_gated_files_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            folder = agent.campaign(self.posts, "latest", out)
            self.assertTrue((folder / "linkedin.md").exists())
            self.assertTrue((folder / "newsletter_zh.md").exists())
            self.assertFalse(json.loads((folder / "manifest.json").read_text())["human_approved"])
            with self.assertRaises(FileExistsError):
                agent.campaign(self.posts, "latest", out)

    def test_buttondown_cannot_be_called_without_approval(self):
        with self.assertRaises(PermissionError):
            agent.buttondown_draft(Path("/no/such/path"), "zh", False)

    def test_plan_uses_explicit_assumptions(self):
        with tempfile.TemporaryDirectory() as directory:
            result = agent.plan(self.posts, Path(directory))
            text = result.read_text(encoding="utf-8")
            self.assertIn("NOT search volume", text)
            self.assertIn("Agent", text)

    def test_invalid_slug_rejected(self):
        with self.assertRaises(ValueError):
            agent.article_url("../etc/passwd")

    def test_metrics_requires_real_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            csv = base / "events.csv"
            csv.write_text("source,event\nlinkedin,post_view\nlinkedin,subscribe\n", encoding="utf-8")
            result = agent.metrics(csv, base / "out")
            self.assertIn("| linkedin | subscribe | 1 |", result.read_text())
            with self.assertRaises(FileNotFoundError):
                agent.metrics(base / "missing.csv", base / "out")


if __name__ == "__main__":
    unittest.main()

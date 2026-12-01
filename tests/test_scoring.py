import unittest

from src.scoring import score_repository


class ScoringTests(unittest.TestCase):
    def test_active_repo_scores_above_archived_repo(self):
        active = {
            "stars": 400,
            "pushed_at": "2026-11-30T00:00:00Z",
            "description": "Workflow automation",
            "license_spdx": "MIT",
            "topics": ["automation"],
            "archived": False,
            "fork": False,
        }
        archived = {**active, "archived": True}
        active_score, _ = score_repository(active, "x" * 600)
        archived_score, _ = score_repository(archived, "x" * 600)
        self.assertGreater(active_score, archived_score)

    def test_empty_readme_does_not_gain_documentation_points(self):
        facts = {"stars": 0, "description": "", "license_spdx": "NOASSERTION", "topics": []}
        score, reasons = score_repository(facts, "")
        self.assertEqual(score, 0)
        self.assertEqual(reasons, [])

    def test_future_timestamp_is_not_scored_as_recent(self):
        facts = {
            "stars": 0,
            "pushed_at": "2099-01-01T00:00:00Z",
            "description": "",
            "license_spdx": "NOASSERTION",
            "topics": [],
        }
        score, reasons = score_repository(facts, "")
        self.assertEqual(score, 0)
        self.assertTrue(any("future" in reason for reason in reasons))


if __name__ == "__main__":
    unittest.main()

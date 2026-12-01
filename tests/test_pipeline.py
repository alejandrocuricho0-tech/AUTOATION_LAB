import json
import os
import tempfile
import unittest
from unittest.mock import patch

import main


class PipelineTests(unittest.TestCase):
    @patch("main.search_repositories")
    @patch("main.fetch_readme")
    def test_pipeline_writes_bilingual_scripts_without_network(self, mock_readme, mock_search):
        mock_search.return_value = [{
            "full_name": "demo/automation",
            "html_url": "https://github.com/demo/automation",
            "description": "Automates a repeated task.",
            "stargazers_count": 300,
            "language": "Python",
            "pushed_at": "2025-01-01T00:00:00Z",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2025-01-01T00:00:00Z",
            "license": {"spdx_id": "MIT"},
            "archived": False,
            "fork": False,
            "default_branch": "main",
            "topics": ["automation"]
        }]
        mock_readme.return_value = "# Demo\n\nA project for automating a repeated task.\n\n## Usage\nInstall and configure it."

        with tempfile.TemporaryDirectory() as tmp:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmp)
                os.makedirs("config", exist_ok=True)
                with open("config/settings.json", "w", encoding="utf-8") as f:
                    json.dump({
                        "github_api_base": "https://api.github.com",
                        "default_language": "both",
                        "default_limit": 5,
                        "minimum_stars": 10,
                        "max_readme_chars": 12000,
                        "output_directory": "output"
                    }, f)
                with open("config/topics.json", "w", encoding="utf-8") as f:
                    json.dump({
                        "queries": ["automation"],
                        "exclude_archived": True,
                        "exclude_forks": True
                    }, f)
                with patch("sys.argv", ["main.py", "--language", "both"]):
                    self.assertEqual(main.main(), 0)
                self.assertTrue(os.path.exists("output/research.json"))
                es_path = "output/scripts/es/demo__automation.md"
                en_path = "output/scripts/en/demo__automation.md"
                self.assertTrue(os.path.exists(es_path))
                self.assertTrue(os.path.exists(en_path))
                with open(es_path, encoding="utf-8") as f:
                    es_text = f.read()
                self.assertIn("Plan visual", es_text)
                self.assertIn("Verificación antes de publicar", es_text)
            finally:
                os.chdir(old_cwd)


    @patch("main.search_repositories")
    @patch("main.fetch_readme", return_value="# Project\\n\\nA documented automation project with useful capabilities.")
    def test_limit_selects_top_repositories_globally_across_queries(self, _mock_readme, mock_search):
        def item(name, stars):
            return {
                "full_name": name, "html_url": f"https://github.com/{name}",
                "description": f"Description for {name}.", "stargazers_count": stars,
                "language": "Python", "pushed_at": "2026-11-30T00:00:00Z",
                "created_at": "2025-01-01T00:00:00Z", "updated_at": "2026-11-30T00:00:00Z",
                "license": {"spdx_id": "MIT"}, "archived": False, "fork": False,
                "default_branch": "main", "topics": ["automation"]
            }

        mock_search.side_effect = [[item("demo/low", 100)], [item("demo/high", 1200)]]
        with tempfile.TemporaryDirectory() as tmp:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmp)
                os.makedirs("config", exist_ok=True)
                with open("config/settings.json", "w", encoding="utf-8") as f:
                    json.dump({
                        "github_api_base": "https://api.github.com", "default_language": "both",
                        "default_limit": 5, "minimum_stars": 10, "max_readme_chars": 12000,
                        "output_directory": "output"
                    }, f)
                with open("config/topics.json", "w", encoding="utf-8") as f:
                    json.dump({"queries": ["first", "second"], "exclude_archived": True,
                               "exclude_forks": True}, f)
                with patch("sys.argv", ["main.py", "--language", "both", "--limit", "1"]):
                    self.assertEqual(main.main(), 0)
                self.assertTrue(os.path.exists("output/scripts/es/demo__high.json"))
                self.assertFalse(os.path.exists("output/scripts/es/demo__low.json"))
                with open("output/research.json", encoding="utf-8") as f:
                    report = json.load(f)
                self.assertEqual(len(report), 2)
                self.assertEqual(report[0]["full_name"], "demo/high")
            finally:
                os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main()

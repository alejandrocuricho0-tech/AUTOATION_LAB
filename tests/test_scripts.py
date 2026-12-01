import unittest

from src.script_generator import generate_bilingual


class ScriptTests(unittest.TestCase):
    def test_generates_spanish_and_english_with_source(self):
        facts = {
            "full_name": "sample/tool",
            "description": "Automates repetitive workflows.",
            "url": "https://github.com/sample/tool",
            "stars": 120,
            "language": "Python",
            "license_spdx": "MIT",
        }
        scripts = generate_bilingual(facts)
        self.assertIn("GitHub", scripts["es"]["hook"])
        self.assertIn("open-source", scripts["en"]["hook"])
        self.assertEqual(scripts["es"]["source_url"], facts["url"])
        self.assertEqual(scripts["en"]["source_url"], facts["url"])


if __name__ == "__main__":
    unittest.main()

import unittest

from src.script_generator import extract_readme_insights, generate_bilingual, render_markdown


class ScriptTests(unittest.TestCase):
    def setUp(self):
        self.facts = {
            "full_name": "sample/tool",
            "description": "Automates repetitive workflows.",
            "url": "https://github.com/sample/tool",
            "stars": 120,
            "language": "Python",
            "license_spdx": "MIT",
            "topics": ["automation", "workflow"],
            "readme_excerpt": "# Sample Tool\n\nA toolkit for reliable workflow automation.\n\n## Install\nRun pip install sample-tool."
        }

    def test_extracts_documented_features_usage_and_setup(self):
        readme = """# Demo

Overview sentence describing this useful project.

## Features
- Automatically schedules recurring workflows for teams.
- Sends status updates to configured destinations.

## Installation
- Install dependencies with pip install demo-tool.
- Set the DEMO_API_KEY environment variable.

## Usage
- Run demo-tool sync to synchronize your workspace.
```python
print("not documentation prose")
```
"""
        insights = extract_readme_insights(readme)
        self.assertIn("Automatically schedules recurring workflows for teams.", insights["features"])
        self.assertIn("Run demo-tool sync to synchronize your workspace.", insights["usage"])
        self.assertIn("Set the DEMO_API_KEY environment variable.", insights["installation"])

    def test_script_uses_documented_readme_features(self):
        facts = dict(self.facts, readme_excerpt=(
            "# Demo Tool\\n\\n## Features\\n"
            "- Automatically schedules recurring workflows for teams.\\n"
            "- Sends status updates to configured destinations.\\n"
            "## Installation\\n- Install dependencies with pip install demo-tool."
        ))
        script = generate_bilingual(facts)["es"]
        self.assertIn("Automatically schedules recurring workflows", script["narration"])
        self.assertIn("Install dependencies", script["narration"])

    def test_generates_spanish_and_english_with_source(self):
        scripts = generate_bilingual(self.facts)
        self.assertIn("sample/tool", scripts["es"]["hook"])
        self.assertIn("sample/tool", scripts["en"]["hook"])
        self.assertEqual(scripts["es"]["source_url"], self.facts["url"])
        self.assertEqual(scripts["en"]["source_url"], self.facts["url"])

    def test_script_has_educational_value_segments_and_visual_plan(self):
        scripts = generate_bilingual(self.facts)
        for language in ("es", "en"):
            self.assertTrue(scripts[language]["educational_value"])
            self.assertEqual(len(scripts[language]["segments"]), 5)
            self.assertGreaterEqual(len(scripts[language]["visual_plan"]), 3)
            self.assertTrue(scripts[language]["fact_check"])

    def test_unknown_license_is_not_presented_as_a_known_license(self):
        facts = dict(self.facts, license_spdx="NOASSERTION")
        script = generate_bilingual(facts)["es"]
        self.assertIn("no muestra una licencia", script["narration"].lower())
        self.assertNotIn("la licencia NOASSERTION", script["narration"])

    def test_markdown_contains_editorial_checklist(self):
        script = generate_bilingual(self.facts)["es"]
        markdown = render_markdown(script)
        self.assertIn("Plan visual", markdown)
        self.assertIn("- [ ]", markdown)
        self.assertIn(self.facts["url"], markdown)

    def test_filters_apache_license_continuation_lines(self):
        facts = dict(
            self.facts,
            readme_excerpt=(
                "Licensed to the Apache Software Foundation (ASF) under one or more contributor license agreements. "
                "See the NOTICE file distributed with this work for additional information regarding copyright ownership. "
                "The ASF licenses this file to you under the Apache License, Version 2.0 (the License); "
                "you may not use this file except in compliance with the License. "
                "Apache Airflow is a platform to programmatically author, schedule, and monitor workflows."
            )
        )
        script = generate_bilingual(facts)["es"]
        self.assertNotIn("distributed with this work", script["context"])
        self.assertNotIn("you may not use this file", script["context"])
        self.assertIn("Apache Airflow is a platform", script["context"])

    def test_missing_description_does_not_invent_project_purpose(self):
        facts = dict(self.facts, description="", readme_excerpt="")
        script = generate_bilingual(facts)["es"]
        self.assertIn("no permite resumir", script["context"])
        self.assertIn("No implica que el código", script["disclaimer"])

    def test_readme_license_boilerplate_is_filtered_and_excerpt_is_not_cut_midword(self):
        facts = dict(
            self.facts,
            readme_excerpt=(
                "# Apache Airflow\n\n"
                "Licensed to the Apache Software Foundation (ASF) under one or more contributor license agreements. "
                "See the NOTICE file distributed with this work for additional information regarding copyright ownership.\n\n"
                "Apache Airflow is a platform to programmatically author, schedule, and monitor workflows."
            )
        )
        script = generate_bilingual(facts)["es"]
        self.assertNotIn("Licensed to the Apache Software Foundation", script["context"])
        self.assertIn("Apache Airflow is a platform", script["context"])
        self.assertFalse(script["context"].endswith("un"))

if __name__ == "__main__":
    unittest.main()

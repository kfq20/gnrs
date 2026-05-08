import unittest

from paper.common import extract_json, load_config, split_goal_rows
from paper.data.extend_goal_library import TARGET_CATEGORIES, TARGET_SCENE_FAMILIES, build_library
from paper.utils.llm_client import LLMClient, load_proxy_settings


class PaperHarnessTests(unittest.TestCase):
    def test_goal_library_builder_hits_v2_targets(self) -> None:
        rows = build_library(seed=17)
        self.assertEqual(len(rows), 120)
        self.assertEqual(
            {cat: sum(1 for row in rows if row["category"] == cat) for cat in TARGET_CATEGORIES},
            TARGET_CATEGORIES,
        )
        self.assertEqual(
            {fam: sum(1 for row in rows if row["scene_family"] == fam) for fam in TARGET_SCENE_FAMILIES},
            TARGET_SCENE_FAMILIES,
        )

    def test_proxy_settings_load_without_executing_script(self) -> None:
        settings = load_proxy_settings(load_config()["llm"]["proxy_path"])
        self.assertEqual(settings.base_url, "https://one-api.bltcy.top/v1")
        self.assertEqual(settings.default_model, "gpt-4o-mini")
        self.assertTrue(settings.api_key)

    def test_v2_split_counts_match_design_gate(self) -> None:
        rows = build_library(seed=17)
        splits = split_goal_rows(rows)
        self.assertEqual(len(splits["dev"]), 16)
        self.assertEqual(len(splits["test"]), 92)
        self.assertEqual(len(splits["ood"]), 12)

    def test_llm_client_dry_json(self) -> None:
        client = LLMClient(dry_run=True)
        data, response = client.complete_json(
            [{"role": "user", "content": "Return JSON"}],
            role="rubric_eval",
            method="test",
            goal_id="test",
        )
        self.assertEqual(data["specificity"], 4)
        self.assertEqual(extract_json(response.content)["faithfulness"], 4)


if __name__ == "__main__":
    unittest.main()

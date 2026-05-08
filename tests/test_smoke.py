import unittest

from tongworld_charter.search import ClauseSearch
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


class SmokeTests(unittest.TestCase):
    def test_mvp_search_runs(self) -> None:
        world = build_default_world_model()
        goal = build_demo_goals()[0]
        result = ClauseSearch(world=world, seed=17).run(goal, steps=5)
        self.assertIsNotNone(result.best_clause)
        self.assertGreaterEqual(result.best_breakdown.total, 0.0)


if __name__ == "__main__":
    unittest.main()


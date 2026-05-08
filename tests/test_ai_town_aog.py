import unittest
from collections import Counter

from tongworld_charter.ai_town_adapter import build_ai_town_native_goals, build_ai_town_world_model, load_ai_town_projection
from tongworld_charter.aog_assembly import AOGAssembler
from tongworld_charter.aog_scoring import AiTownAOGScoreBreakdown, score_aog_with_ai_town
from tongworld_charter.aog_search import AOGSearch
from tongworld_charter.candidate_generators import generate_candidates
from tongworld_charter.charter_aog import NodeKind
from tongworld_charter.world_model import build_default_world_model


class AiTownAOGTests(unittest.TestCase):
    def test_ai_town_goals_load_as_runtime_atomic_goals(self) -> None:
        goals = build_ai_town_native_goals()
        self.assertGreaterEqual(len(goals), 18)
        self.assertEqual(goals[0].goal_id, "AITOWN-G001")
        self.assertIn("parcelRoom", goals[0].scene_tags)
        self.assertIn("room_presence_log", goals[0].required_evidence)
        self.assertIn("toyRoom", goals[1].scene_tags)

    def test_ai_town_generator_is_opt_in(self) -> None:
        projection = load_ai_town_projection()
        world = build_ai_town_world_model(projection)
        goal = build_ai_town_native_goals()[0]

        default_bundle = generate_candidates(goal, build_default_world_model())
        default_sources = {candidate.source for items in default_bundle.candidates.values() for candidate in items}
        self.assertNotIn("ai_town_derived", default_sources)

        ai_bundle = generate_candidates(goal, world, include_ai_town=True, ai_town_projection=projection)
        ai_sources = Counter(candidate.source for items in ai_bundle.candidates.values() for candidate in items)
        self.assertGreater(ai_sources["ai_town_derived"], 0)

    def test_ai_town_aog_contains_real_fields_and_scores(self) -> None:
        projection = load_ai_town_projection()
        world = build_ai_town_world_model(projection)
        goal = build_ai_town_native_goals()[0]
        bundle = generate_candidates(goal, world, include_ai_town=True, ai_town_projection=projection)
        preferred = {
            slot: max(items, key=lambda candidate: candidate.score_hint)
            for slot, items in bundle.candidates.items()
            if items
        }
        assembly = AOGAssembler().assemble(goal, bundle, preferred=preferred)
        terminals = {
            node.label
            for node in assembly.graph.nodes.values()
            if node.kind == NodeKind.TERMINAL
        }

        self.assertIn("parcelRoom", terminals)
        self.assertIn("movement_log", terminals)
        self.assertIn("object_interaction_log", terminals)
        self.assertTrue(any("package backed by resource_family:exchange_delivery_object" in item for item in terminals))

        breakdown = score_aog_with_ai_town(goal, assembly.graph, world, projection)
        self.assertGreaterEqual(breakdown.base.total, 0.95)
        self.assertGreaterEqual(breakdown.real_data_grounding, 0.90)
        self.assertTrue(breakdown.hard_constraints_ok)
        self.assertEqual(breakdown.missing_support, 0)

    def test_ai_town_search_can_use_real_data_score_for_acceptance(self) -> None:
        projection = load_ai_town_projection()
        world = build_ai_town_world_model(projection)
        goal = build_ai_town_native_goals()[0]

        result = AOGSearch(
            world,
            include_ai_town=True,
            ai_town_projection=projection,
            use_ai_town_score=True,
            seed=41,
        ).run(goal, steps=3)

        self.assertIsInstance(result.best_breakdown, AiTownAOGScoreBreakdown)
        self.assertGreaterEqual(result.best_breakdown.real_data_grounding, 0.90)
        self.assertEqual(result.best_breakdown.missing_support, 0)


if __name__ == "__main__":
    unittest.main()

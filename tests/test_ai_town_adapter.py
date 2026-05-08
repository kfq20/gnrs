import json
import tempfile
import unittest
from pathlib import Path

from tongworld_charter.ai_town_adapter import build_ai_town_projection, load_ai_town_snapshot, write_ai_town_projection
from tongworld_charter.world_model import build_default_world_model


class AiTownAdapterTests(unittest.TestCase):
    def test_snapshot_loads_real_ai_town_files(self) -> None:
        snapshot = load_ai_town_snapshot()

        self.assertEqual(len(snapshot.child_actions), 286)
        self.assertEqual(len(snapshot.npc_action_names), 37)
        self.assertEqual(len(snapshot.composite_actions), 16)
        self.assertEqual(len(snapshot.resources), 3285)
        self.assertEqual(len(snapshot.rooms), 38)

        self.assertEqual(snapshot.child_actions[0].name, "ClimbDown")
        self.assertIn("walk_to", snapshot.npc_action_names)
        self.assertEqual(snapshot.composite_actions[0].name, "Greet")

    def test_projection_marks_direct_and_inferred_action_support(self) -> None:
        projection = build_ai_town_projection()
        support = projection["action_projection"]["canonical_action_support"]

        self.assertEqual(support["MoveTo"]["status"], "direct")
        self.assertIn("MoveToLocation", support["MoveTo"]["direct_sources"])

        self.assertEqual(support["Speak"]["status"], "direct")
        self.assertIn("speak", support["Speak"]["direct_sources"])

        self.assertEqual(support["Deliver"]["status"], "inferred")
        self.assertIn("ItemExchange", support["Deliver"]["inferred_sources"])

        self.assertEqual(support["SignContract"]["status"], "missing")
        self.assertEqual(support["PublishTask"]["status"], "missing")

    def test_projection_exposes_rooms_resources_and_evidence_hooks(self) -> None:
        projection = build_ai_town_projection()

        room_families = projection["scene_projection"]["room_families"]
        self.assertGreaterEqual(len(room_families["food_service"]["rooms"]), 2)
        self.assertGreaterEqual(len(room_families["delivery_station"]["rooms"]), 1)
        self.assertTrue(any(room["room_name"] == "toyRoom" for room in room_families["learning_and_public_activity"]["rooms"]))

        resources = projection["resource_projection"]["families"]
        self.assertGreater(resources["consumable_food"]["count"], 50)
        self.assertGreater(resources["play_learning_resource"]["count"], 100)

        evidence = projection["evidence_projection"]
        self.assertEqual(evidence["movement_log"]["status"], "derivable")
        self.assertEqual(evidence["room_presence_log"]["status"], "derivable")
        self.assertEqual(evidence["owner_log"]["status"], "missing")

    def test_existing_world_model_stays_compatible(self) -> None:
        world = build_default_world_model()
        projection = build_ai_town_projection()
        support = projection["action_projection"]["canonical_action_support"]

        for action in world.actions:
            self.assertIn(action, support)

    def test_projection_can_be_written_as_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "projection.json"
            write_ai_town_projection(path)
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["metadata"]["counts"]["rooms"], 38)


if __name__ == "__main__":
    unittest.main()

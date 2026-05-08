import unittest

from tongworld_charter.aog_assembly import assemble_initial_aog
from tongworld_charter.charter_aog import NodeKind, SlotType
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


class AOGAssemblyStructureTests(unittest.TestCase):
    def test_selected_payload_groups_preserve_and_or_semantics(self) -> None:
        world = build_default_world_model()
        goal = build_demo_goals()[0]
        graph = assemble_initial_aog(goal, world).graph

        obligation = self._first_node(graph, SlotType.OBLIGATION)
        evidence_and = self._first_node(graph, SlotType.MULTI_EVIDENCE_AND)

        self.assertEqual(NodeKind.AND, obligation.kind)
        self.assertEqual(NodeKind.AND, evidence_and.kind)

    def test_parameters_attach_to_selected_branch_not_outer_or_slot(self) -> None:
        world = build_default_world_model()
        goal = build_demo_goals()[0]
        graph = assemble_initial_aog(goal, world).graph

        trigger = self._first_node(graph, SlotType.TRIGGER)
        trigger_parameter = self._first_node(graph, SlotType.TRIGGER_PARAMETER)
        parameter_parent_ids = [
            edge.source for edge in graph.edges if edge.target == trigger_parameter.node_id
        ]

        self.assertNotIn(trigger.node_id, parameter_parent_ids)
        self.assertTrue(parameter_parent_ids)
        self.assertIn(graph.get(parameter_parent_ids[0]).slot_type, {
            SlotType.EVENT_TRIGGER,
            SlotType.TIME_TRIGGER,
            SlotType.STATE_TRIGGER,
        })

    def _first_node(self, graph, slot_type: SlotType):
        for node in graph.nodes.values():
            if node.slot_type == slot_type:
                return node
        raise AssertionError(f"missing node for slot {slot_type}")


if __name__ == "__main__":
    unittest.main()

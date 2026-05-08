import json
import unittest
from pathlib import Path


class EnvironmentConstraintTests(unittest.TestCase):
    def test_environment_constraint_file_exists_and_has_formalism(self) -> None:
        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / 'data' / 'environment_constraints_v1.json').read_text(encoding='utf-8'))
        self.assertIn('formalism', data)
        self.assertIn('constraint_families', data)
        self.assertIn('charter_element_requirements', data)
        self.assertIn('Exec(g, W)', data['formalism']['executability_indicator'])
        self.assertIn('Ev(g, W)', data['formalism']['evidentiary_indicator'])

    def test_constraint_families_are_grounded_in_world_vocab(self) -> None:
        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / 'data' / 'environment_constraints_v1.json').read_text(encoding='utf-8'))
        world = json.loads((root / 'data' / 'world_model.json').read_text(encoding='utf-8'))
        roles = set(world['roles'])
        actions = set(world['actions'])
        observables = set(world['observables'])
        evidence = set(world['evidence_channels'])
        scenes = set(world['scenes'])

        for family in data['constraint_families'].values():
            t = family['constraint_tuple']
            self.assertTrue(set(t['roles']).issubset(roles))
            self.assertTrue(set(t['actions']).issubset(actions))
            self.assertTrue(set(t['observables']).issubset(observables))
            self.assertTrue(set(t['evidence_channels']).issubset(evidence))
            self.assertTrue(set(t['scenes']).issubset(scenes))

    def test_mapping_docs_exist(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / 'docs' / 'generated' / 'charter-element-environment-mapping.md').exists())
        self.assertTrue((root / 'docs' / 'design-docs' / 'executability-and-evidentiary-constraints.md').exists())


if __name__ == '__main__':
    unittest.main()

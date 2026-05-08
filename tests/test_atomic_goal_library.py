import json
import unittest
from collections import Counter
from pathlib import Path

from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import build_seed_clause


class AtomicGoalLibraryTests(unittest.TestCase):
    def _root(self) -> Path:
        return Path(__file__).resolve().parents[1]

    def _library(self) -> list[dict]:
        return json.loads((self._root() / 'data' / 'atomic_goal_library_v1.json').read_text(encoding='utf-8'))

    def test_canonical_library_exists_and_has_20_plus_goals(self) -> None:
        path = self._root() / 'data' / 'atomic_goal_library_v1.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(data), 20)

    def test_canonical_library_runtime_compatibility(self) -> None:
        root = self._root()
        library = self._library()
        world = json.loads((root / 'data' / 'world_model.json').read_text(encoding='utf-8'))

        allowed_levels = {'V0', 'V+', 'V++'}
        scenes = set(world['scenes'])
        roles = set(world['roles'])
        actions = set(world['actions'])
        observables = set(world['observables'])
        evidence_channels = set(world['evidence_channels'])

        required_keys = {
            'goal_id', 'name', 'category', 'scene_family', 'cuv_value_level', 'cuv_value_reason',
            'intent', 'organization_type', 'scene_tags', 'roles', 'objects', 'preferred_values',
            'protagonist_anchor', 'situation', 'risk_or_tension', 'charter_target'
        }

        for item in library:
            self.assertTrue(required_keys.issubset(item.keys()), item['goal_id'])
            self.assertIn(item['cuv_value_level'], allowed_levels)
            self.assertTrue(item['cuv_value_reason'])
            for lvl in item.get('cuv_secondary_levels', []):
                self.assertIn(lvl, allowed_levels)
            for scene in item['scene_tags']:
                self.assertIn(scene, scenes, (item['goal_id'], scene))
            for role in item['roles']:
                self.assertIn(role, roles, (item['goal_id'], role))
            for action in item.get('required_actions', []) + item.get('forbidden_actions', []):
                self.assertIn(action, actions, (item['goal_id'], action))
            for observable in item.get('required_observables', []):
                self.assertIn(observable, observables, (item['goal_id'], observable))
            for evidence in item.get('required_evidence', []):
                self.assertIn(evidence, evidence_channels, (item['goal_id'], evidence))

    def test_canonical_library_projects_to_runtime_atomic_goal(self) -> None:
        for item in self._library():
            goal = AtomicGoal(
                goal_id=item['goal_id'],
                name=item['name'],
                category=item['category'],
                intent=item['intent'],
                organization_type=item['organization_type'],
                scene_tags=tuple(item['scene_tags']),
                roles=tuple(item['roles']),
                objects=tuple(item['objects']),
                preferred_values=dict(item['preferred_values']),
                required_actions=tuple(item.get('required_actions', [])),
                forbidden_actions=tuple(item.get('forbidden_actions', [])),
                required_observables=tuple(item.get('required_observables', [])),
                required_evidence=tuple(item.get('required_evidence', [])),
            )
            clause = build_seed_clause(goal)
            self.assertEqual(clause.metadata['origin_goal'], item['goal_id'])
            self.assertEqual(clause.metadata['category'], item['category'])

    def test_classification_list_summary_matches_library(self) -> None:
        library = self._library()
        doc = (self._root() / 'docs' / 'generated' / 'atomic-goal-classification-list.md').read_text(encoding='utf-8')

        scene_counts = Counter(item['scene_family'] for item in library)
        category_counts = Counter(item['category'] for item in library)
        level_counts = Counter(item['cuv_value_level'] for item in library)

        self.assertTrue(
            f'- Total canonical goals: `{len(library)}`' in doc
            or f'- 原子管理目标总数：`{len(library)}`' in doc
        )
        scene_title_map = {
            'delivery_and_fulfillment': '配送与履约类',
            'exchange_and_commitment': '交换与承诺类',
            'organization_and_dispute': '组织与纠纷处理类',
            'ownership_and_boundary': '产权与边界类',
            'production_and_cultivation': '生产与种植类',
            'public_order_and_patrol': '公共秩序与巡逻类',
            'service_coordination': '服务协同类',
        }
        category_title_map = {
            'attendance': '到岗/在岗类',
            'property': '产权/边界类',
            'task_execution': '履约/程序类',
        }
        for name, count in sorted(scene_counts.items()):
            self.assertTrue(
                f'- `{name}`: `{count}`' in doc
                or f'- `{scene_title_map[name]}`：`{count}`' in doc
            )
        for name, count in sorted(category_counts.items()):
            self.assertTrue(
                f'- `{name}`: `{count}`' in doc
                or f'- `{category_title_map[name]}`：`{count}`' in doc
            )
        for name in ['V0', 'V+', 'V++']:
            self.assertTrue(
                f'- `{name}`: `{level_counts[name]}`' in doc
                or f'- `{name}`：`{level_counts[name]}`' in doc
            )


if __name__ == '__main__':
    unittest.main()

import copy
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from save_reader import Reader, quest_prefix
from model import build_model


def fixture(states):
    catalog = {'quests': {}, 'globals': {}}
    save = {'meta': {'race': 'OrcRace', 'plugins': [], 'savedAt': '2026-12-10',
                     'analyzedAt': '2026-12-10'}, 'stats': [], 'globals': {},
            'quests': {}, 'validation': {}}
    for i, (editor, stages, flags) in enumerate(states):
        fid = f'{i+1:08X}'
        catalog['quests'][fid] = {'id': editor, 'formId': fid, 'name': editor, 'objectives': []}
        save['quests'][fid] = {'questFlags': flags, 'completed': bool(flags & 2),
                               'failed': bool(flags & 64), 'reachedStages': stages, 'objectives': []}
    return build_model(save, catalog)


def check(model, key):
    return next(r for r in model['risks'] if r['id'] == key)


class BinaryTests(unittest.TestCase):
    def test_vsval_widths(self):
        for value, width, selector in [(10, 1, 0), (1000, 2, 1), (70000, 3, 2)]:
            self.assertEqual(Reader(((value << 2) | selector).to_bytes(width, 'little')).vsval(), value)

    def test_executed_bit_and_objectives(self):
        payload = struct.pack('<HBHBHB', 0x842, 8, 10, 0, 200, 1)
        payload += bytes([4]) + struct.pack('<II', 12, 1) + b'tail'
        parsed = quest_prefix(payload, 2 | (1 << 31) | (1 << 29))
        self.assertEqual(parsed['reachedStages'], [200])
        self.assertTrue(parsed['failed'])
        self.assertTrue(parsed['completed'])
        self.assertEqual(parsed['objectives'], [{'id': 12, 'state': 1}])
        self.assertEqual(parsed['unparsedRuntimeBytes'], 4)

    def test_truncated_and_negative_offsets_rejected(self):
        with self.assertRaises(ValueError):
            quest_prefix(b'\0', 2)
        with self.assertRaises(ValueError):
            Reader(b'abc', -1).take(1)


class InterpretationTests(unittest.TestCase):
    def test_opposing_faction_is_not_achievement_lockout(self):
        model = fixture([('CW01A', [200], 2), ('CW01B', [999], 66)])
        nodes = next(t['nodes'] for t in model['tracks'] if t['id'] == 'civil')
        self.assertEqual(nodes[1]['status'], 'excluded')
        self.assertEqual(model['summary']['blocked'], 0)

    def test_destroy_branch_closes_brotherhood(self):
        model = fixture([('DBDestroy', [10], 1)])
        self.assertEqual(check(model, 'brotherhood')['status'], 'blocked')
        self.assertIn('lockout', model['summary']['verdict'])

    def test_initialization_is_not_active(self):
        model = fixture([('MQ101', [0], 1)])
        self.assertEqual(model['tracks'][0]['nodes'][0]['status'], 'unseen')

    def test_lost_artifact_changes_summary(self):
        for quest, stage in [('DA03', 155), ('DA07', 150), ('DA07', 200), ('DA11', 250), ('DA11', 500)]:
            with self.subTest(quest=quest, stage=stage):
                model = fixture([(quest, [stage], 2)])
                self.assertIn('Recorded lost reward', check(model, 'oblivion')['reason'])
                self.assertIn('forfeited', model['summary']['verdict'])

    def test_awarded_reward_not_erased_by_later_stage(self):
        for quest, stages in [('DA03', [155, 200]), ('DA07', [100, 200]), ('DA11', [100, 500])]:
            self.assertNotIn('Recorded lost reward', check(fixture([(quest, stages, 2)]), 'oblivion')['reason'])

    def test_waking_nightmare_completion_is_ambiguous(self):
        model = fixture([('DA16', [200], 2)])
        self.assertTrue(any('does not distinguish' in s for s in check(model, 'oblivion')['evidence']))

    def test_internal_season_unending_helper_is_not_council(self):
        model = fixture([('MQ102A', [200], 2)])
        self.assertIn('No Season Unending', check(model, 'warhero')['reason'])

    def test_all_graphs_have_valid_parents_and_no_cycles(self):
        model = fixture([])
        for track in model['tracks']:
            nodes = {n['id']: n for n in track['nodes']}
            self.assertEqual(len(nodes), len(track['nodes']))
            def visit(key, ancestors):
                self.assertNotIn(key, ancestors)
                for parent in nodes[key]['parents']:
                    self.assertIn(parent, nodes)
                    visit(parent, ancestors | {key})
            for key in nodes:
                visit(key, set())

    def test_current_snapshot_consistency(self):
        save = json.loads((ROOT / 'examples/save56/save-evidence.json').read_text())
        catalog = json.loads((ROOT / 'examples/save56/quest-catalog.json').read_text())
        original = copy.deepcopy(save)
        model = build_model(save, catalog)
        self.assertEqual(save, original)
        self.assertTrue(save['validation']['changeformBoundaryMatched'])
        self.assertEqual(len(save['quests']), save['validation']['questRecords'])
        self.assertTrue(all(n['evidence']['formId'] for t in model['tracks'] for n in t['nodes']))
        if save['meta']['sha256'] == '1cff3cecefe1b6d75dfd746c31e1a11977b8f9916880bbf962886b938eafdb00':
            self.assertEqual(model['summary']['completed'], 11)
            self.assertEqual(model['summary']['active'], 3)
            self.assertEqual(model['summary']['blocked'], 0)
            self.assertIn('No restart', model['summary']['verdict'])


if __name__ == '__main__':
    unittest.main()

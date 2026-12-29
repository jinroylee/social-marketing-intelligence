"""Replay historical selections from the repository root without a database."""

import unittest
from unittest.mock import patch

import pilot


class PilotChecks(unittest.TestCase):
    def test_s28_inventory_and_past_misses(self):
        result = pilot.plan('S28', '8cacd7d4', '79efeaa4', [])
        selected = set(result['python'] + result['node'])
        deferred = set(result['deferred_to_same_suite_in_group_record'])
        self.assertFalse(selected & deferred)
        self.assertEqual(selected | deferred, pilot.inventory(result['head']))
        self.assertEqual(len(selected | deferred), 299 + 49)
        for name in ('s20_docs', 's19_regression_docs', 's20_monitoring_limits', 's26_reads',
                     's22_docs', 'decisions_commands', 'h5_static_tools', 'task_reads_http',
                     'h3_registries', 's27_plans', 's28_route'):
            self.assertIn(f'tests/test_{name}.py', selected)
        self.assertIn('tests/client/s28-plan.test.mjs', selected)
        self.assertIn('tests/client/tasks.test.mjs', selected)
        self.assertIn('tests/client/schedule-form.test.mjs', deferred)

    def test_m2_addition_and_new_tests(self):
        extra = 'tests/client/schedule-form.test.mjs'
        result = pilot.plan('M2', '44e2e8ac', '0c7c3b58', [extra])
        self.assertIn(extra, result['node'])
        self.assertIn('tests/test_m2_transport.py', result['python'])
        self.assertIn('tests/client/monitoring-shift.test.mjs', result['node'])

    def test_m2_freshness_removal(self):
        path = 'tools/docs_freshness_allowlist.toml'
        result = pilot.plan('M2', '8bc0d232^', '8bc0d232', [])
        self.assertEqual(result['review_paths'], [path])
        self.assertIn('tests/test_h3_docs_freshness.py', result['python'])
        with self.assertRaisesRegex(ValueError, 'outside the pilot scope'):
            pilot.plan('D1', '8bc0d232^', '8bc0d232', [])

    def test_m2_holds_other_tool_changes(self):
        # An earlier allowance removal and a change to the checker itself.
        for head in ('10f37cb9', 'e1e52d75'):
            with self.subTest(head=head), self.assertRaisesRegex(ValueError, 'outside the pilot scope'):
                pilot.plan('M2', head + '^', head, [])

    def test_l1_and_d1_contracts_on_s28_inventory(self):
        # Use the later contracts with the S28 tree. This is a selection check only.
        original = pilot.git

        def replay(command, *args, **kwargs):
            if command == 'show':
                return original('show', '49a32236:' + args[0].split(':', 1)[1])
            if command == 'diff':
                return 'tests/test_live_discovery.py\0'
            return original(command, *args, **kwargs)

        with patch.object(pilot, 'git', replay):
            l1 = pilot.plan('L1', '8cacd7d4', '79efeaa4', [])
            d1 = pilot.plan('D1', '8cacd7d4', '79efeaa4', [])
        self.assertIn('tests/client/s28-plan.test.mjs', l1['node'])
        self.assertIn('tests/client/discovery.test.mjs', d1['node'])
        self.assertIn('tests/test_runtime_cli.py', d1['python'])
        callers = [p for p, why in l1['reasons'].items() if 'references tests/test_live_discovery.py' in why]
        self.assertEqual(len(callers), 12)
        self.assertIn('references tests/s27_support.py', l1['reasons']['tests/test_s27_reads.py'])

    def test_hold(self):
        with self.assertRaisesRegex(ValueError, 'no ticket changes'):
            pilot.plan('D1', '49a32236', '49a32236', [])
        with self.assertRaisesRegex(ValueError, 'unresolved test'):
            pilot.plan('L1', '44e2e8ac', '49a32236', [])
        with patch.object(pilot, 'inventory', side_effect=[set(), {'tests/test_old.py'}]), \
                self.assertRaisesRegex(ValueError, 'removal'):
            pilot.plan('S28', '8cacd7d4', '79efeaa4', [])


if __name__ == '__main__':
    unittest.main()

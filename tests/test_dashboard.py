"""Tests unitaires pour la logique d'audit de dashboard.py."""

import unittest

from dashboard import build_audit_check
from scenarios import load_scenario_into_engine
from simulation import SimulationEngine


class TestDashboardAudit(unittest.TestCase):
    def test_audit_check_detects_consistent_f01_case(self) -> None:
        engine = SimulationEngine()
        load_scenario_into_engine(engine, "f01_validation")
        initial = engine.initial_stats

        engine.start("test_dashboard")
        engine.attempt_lock("F01")
        engine.attempt_lock("F01")

        check_locked = build_audit_check(
            engine.get_stats(),
            initial,
            engine.logger.count_state_changes(),
        )
        self.assertTrue(check_locked.is_consistent)
        self.assertIn("Bloqués (distincts) : 0 → 1", check_locked.before_after_lines)
        self.assertIn("Tentatives de blocage : 0 → 2", check_locked.before_after_lines)
        self.assertIn("Changements d'état réels : 0 → 1", check_locked.before_after_lines)

        engine.restore_file("F01")
        check_restored = build_audit_check(
            engine.get_stats(),
            initial,
            engine.logger.count_state_changes(),
        )
        self.assertTrue(check_restored.is_consistent)
        self.assertIn("Bloqués (distincts) : 0 → 0", check_restored.before_after_lines)
        self.assertIn("Restaurés : 0 → 1", check_restored.before_after_lines)

    def test_audit_check_flags_mismatch_with_logger(self) -> None:
        engine = SimulationEngine()
        load_scenario_into_engine(engine, "f01_validation")
        engine.start()
        engine.attempt_lock("F01")

        check_bad = build_audit_check(
            engine.get_stats(),
            engine.initial_stats,
            logger_state_changes=99,
        )
        self.assertFalse(check_bad.is_consistent)
        self.assertIn("Incohérence détectée", check_bad.message)


if __name__ == "__main__":
    unittest.main()

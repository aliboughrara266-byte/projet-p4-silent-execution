"""Tests unitaires et de validation pour simulation.py et scenarios.py."""

import unittest

from file_registry import STATE_AVAILABLE, STATE_LOCKED
from scenarios import get_scenario, list_scenarios, load_scenario_into_engine, run_scenario
from simulation import SimulationEngine


class TestSimulationAndScenarios(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = SimulationEngine()

    def test_mandatory_f01_validation_step_by_step(self) -> None:
        """Vérifie exactement le cas obligatoire P4 (pages 24-25)."""
        load_scenario_into_engine(self.engine, "f01_validation")

        # État initial : 1 fichier disponible, 0 bloqué.
        s0 = self.engine.get_stats()
        self.assertEqual(s0.total_files, 1)
        self.assertEqual(s0.available_files, 1)
        self.assertEqual(s0.locked_files, 0)
        self.assertEqual(s0.lock_attempts, 0)
        self.assertEqual(s0.real_state_changes, 0)

        self.engine.start(trigger_source="test_unitaire")

        # Tentative 1 : F01 passe de disponible à bloqué.
        r1 = self.engine.attempt_lock("F01")
        s1 = self.engine.get_stats()
        self.assertTrue(r1.state_changed)
        self.assertEqual(self.engine.registry.get_file("F01").state, STATE_LOCKED)  # type: ignore[union-attr]
        self.assertEqual(s1.locked_files, 1)
        self.assertEqual(s1.available_files, 0)
        self.assertEqual(s1.lock_attempts, 1)
        self.assertEqual(s1.real_lock_changes, 1)
        self.assertEqual(s1.real_state_changes, 1)

        # Tentative 2 : F01 reste bloqué, aucun nouveau changement d'état.
        r2 = self.engine.attempt_lock("F01")
        s2 = self.engine.get_stats()
        self.assertFalse(r2.state_changed)
        self.assertEqual(self.engine.registry.get_file("F01").state, STATE_LOCKED)  # type: ignore[union-attr]
        self.assertEqual(s2.locked_files, 1)
        self.assertEqual(s2.available_files, 0)
        self.assertEqual(s2.lock_attempts, 2)
        self.assertEqual(s2.real_lock_changes, 1)
        self.assertEqual(s2.real_state_changes, 1)

        # Restauration : F01 redevient disponible et le journal le prouve.
        r3 = self.engine.restore_file("F01")
        s3 = self.engine.get_stats()
        self.assertTrue(r3.state_changed)
        self.assertEqual(self.engine.registry.get_file("F01").state, STATE_AVAILABLE)  # type: ignore[union-attr]
        self.assertEqual(s3.locked_files, 0)
        self.assertEqual(s3.available_files, 1)
        self.assertEqual(s3.restored_files, 1)
        self.assertEqual(s3.lock_attempts, 2)
        self.assertEqual(s3.real_state_changes, 2)
        self.assertTrue(s3.all_restored_to_initial)

        # Cohérence stricte entre le journal et les compteurs.
        self.assertEqual(self.engine.logger.count_state_changes(), s3.real_state_changes)
        f01_events = self.engine.logger.filter_by_target("F01")
        self.assertEqual(
            [e.action for e in f01_events],
            ["FICHIER_BLOQUE", "BLOCAGE_IGNORE", "FICHIER_RESTAURE"],
        )
        self.assertEqual(
            [(e.state_before, e.state_after, e.state_changed) for e in f01_events],
            [
                ("disponible", "bloqué", True),
                ("bloqué", "bloqué", False),
                ("bloqué", "disponible", True),
            ],
        )

    def test_scenario_1_complete_profile_lock_and_restore(self) -> None:
        stats_after_lock = run_scenario(
            self.engine,
            "scenario_1",
            auto_restore=False,
            trigger_source="calculatrice",
        )
        self.assertEqual(stats_after_lock.profile_entries_processed, 12)
        self.assertEqual(stats_after_lock.missing_categories, ())
        self.assertEqual(stats_after_lock.total_files, 5)
        self.assertEqual(stats_after_lock.locked_files, 5)
        self.assertEqual(stats_after_lock.available_files, 0)
        self.assertEqual(stats_after_lock.lock_attempts, 5)
        self.assertEqual(stats_after_lock.real_state_changes, 5)

        self.engine.restore_all()
        stats_after_restore = self.engine.get_stats()
        self.assertEqual(stats_after_restore.locked_files, 0)
        self.assertEqual(stats_after_restore.available_files, 5)
        self.assertEqual(stats_after_restore.restored_files, 5)
        self.assertEqual(stats_after_restore.real_state_changes, 10)
        self.assertTrue(stats_after_restore.all_restored_to_initial)
        self.assertEqual(self.engine.logger.count_state_changes(), 10)

    def test_scenario_2_missing_category_duplicates_and_unknown_id(self) -> None:
        stats_after_lock = run_scenario(self.engine, "scenario_2", auto_restore=False)
        self.assertEqual(stats_after_lock.profile_entries_processed, 8)
        self.assertEqual(stats_after_lock.missing_categories, ("cookies",))
        self.assertEqual(stats_after_lock.total_files, 3)
        self.assertEqual(stats_after_lock.available_files, 1)  # F03 non ciblé
        self.assertEqual(stats_after_lock.locked_files, 2)  # F01 et F02 distincts
        self.assertEqual(stats_after_lock.lock_attempts, 5)  # F01, F02, F01, F99, F02
        self.assertEqual(stats_after_lock.real_lock_changes, 2)
        self.assertEqual(stats_after_lock.real_state_changes, 2)

        missing_events = self.engine.logger.filter_by_action("CATEGORIE_ABSENTE")
        self.assertEqual(len(missing_events), 1)
        self.assertEqual(missing_events[0].target_id, "cookies")
        unknown_events = self.engine.logger.filter_by_action("BLOCAGE_INTROUVABLE")
        self.assertEqual(len(unknown_events), 1)
        self.assertEqual(unknown_events[0].target_id, "F99")

        self.engine.restore_all()
        final_stats = self.engine.get_stats()
        self.assertEqual(final_stats.available_files, 3)
        self.assertEqual(final_stats.locked_files, 0)
        self.assertEqual(final_stats.restored_files, 2)
        self.assertEqual(final_stats.real_state_changes, 4)
        self.assertTrue(final_stats.all_restored_to_initial)
        self.assertEqual(self.engine.logger.count_state_changes(), 4)

    def test_stop_blocks_new_locks_but_allows_restore(self) -> None:
        load_scenario_into_engine(self.engine, "scenario_1")
        self.engine.start()
        self.engine.attempt_lock("F01")
        self.engine.stop("Test arrêt")

        ignored = self.engine.attempt_lock("F02")
        self.assertFalse(ignored.state_changed)
        self.assertEqual(self.engine.get_stats().locked_files, 1)

        # La restauration reste possible après arrêt (réponse à incident).
        restored = self.engine.restore_file("F01")
        self.assertTrue(restored.state_changed)
        self.assertEqual(self.engine.get_stats().locked_files, 0)
        self.assertTrue(self.engine.get_stats().all_restored_to_initial)

    def test_scenario_registry_helpers(self) -> None:
        self.assertEqual(len(list_scenarios()), 3)
        self.assertEqual(get_scenario("f01_validation").scenario_id, "f01_validation")
        with self.assertRaises(KeyError):
            get_scenario("inexistant")


if __name__ == "__main__":
    unittest.main()

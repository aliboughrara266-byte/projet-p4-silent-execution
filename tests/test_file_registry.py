"""Tests unitaires pour file_registry.py."""

import unittest

from file_registry import STATE_AVAILABLE, STATE_LOCKED, FileRegistry


class TestFileRegistry(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = FileRegistry()

    def test_add_file_and_reject_invalid_or_duplicate(self) -> None:
        f01 = self.registry.add_file("F01", "notes_cours.txt", category="document", size_kb=18)
        self.assertEqual(f01.state, STATE_AVAILABLE)
        self.assertEqual(f01.initial_state, STATE_AVAILABLE)
        self.assertEqual(self.registry.count_total(), 1)
        self.assertTrue(self.registry.has_file("F01"))

        with self.assertRaises(ValueError):
            self.registry.add_file("F01", "doublon.txt")
        with self.assertRaises(ValueError):
            self.registry.add_file("", "sans_id.txt")
        with self.assertRaises(ValueError):
            self.registry.add_file("F02", "")
        with self.assertRaises(ValueError):
            self.registry.add_file("F02", "taille.txt", size_kb=-5)
        with self.assertRaises(ValueError):
            self.registry.add_file("F02", "etat.txt", state="supprimé")

    def test_returned_copies_protect_internal_state(self) -> None:
        self.registry.add_file("F01", "memo.txt")
        copy = self.registry.get_file("F01")
        assert copy is not None
        copy.state = STATE_LOCKED
        self.assertEqual(self.registry.get_file("F01").state, STATE_AVAILABLE)  # type: ignore[union-attr]

    def test_mandatory_f01_double_lock_then_restore(self) -> None:
        """Cas obligatoire P4 (pages 24-25) : F01 disponible -> blocage x2 -> restauration."""
        self.registry.add_file("F01", "rapport_projet.txt")

        # Tentative 1 : disponible -> bloqué (changement réel).
        r1 = self.registry.lock_file("F01")
        self.assertTrue(r1.found)
        self.assertTrue(r1.state_changed)
        self.assertEqual(r1.state_before, STATE_AVAILABLE)
        self.assertEqual(r1.state_after, STATE_LOCKED)
        self.assertEqual(self.registry.count_locked(), 1)
        self.assertEqual(self.registry.count_available(), 0)
        self.assertEqual(self.registry.count_total_lock_attempts(), 1)
        self.assertEqual(self.registry.count_total_state_changes(), 1)

        # Tentative 2 : bloqué -> bloqué (aucun nouveau changement d'état, 1 seul fichier indisponible).
        r2 = self.registry.lock_file("F01")
        self.assertTrue(r2.found)
        self.assertFalse(r2.state_changed)
        self.assertEqual(r2.state_before, STATE_LOCKED)
        self.assertEqual(r2.state_after, STATE_LOCKED)
        self.assertEqual(self.registry.count_locked(), 1)
        self.assertEqual(self.registry.count_available(), 0)
        self.assertEqual(self.registry.count_total_lock_attempts(), 2)
        self.assertEqual(self.registry.count_total_state_changes(), 1)
        self.assertFalse(self.registry.is_all_initial_state())

        # Restauration : bloqué -> disponible (retour à l'état initial).
        r3 = self.registry.restore_file("F01")
        self.assertTrue(r3.found)
        self.assertTrue(r3.state_changed)
        self.assertEqual(r3.state_before, STATE_LOCKED)
        self.assertEqual(r3.state_after, STATE_AVAILABLE)
        self.assertEqual(self.registry.count_locked(), 0)
        self.assertEqual(self.registry.count_available(), 1)
        self.assertEqual(self.registry.count_total_state_changes(), 2)
        self.assertTrue(self.registry.is_all_initial_state())

    def test_unknown_file_and_redundant_restore(self) -> None:
        self.registry.add_file("F01", "notes.txt")
        missing_lock = self.registry.lock_file("F99")
        missing_restore = self.registry.restore_file("F99")
        self.assertFalse(missing_lock.found)
        self.assertFalse(missing_lock.state_changed)
        self.assertFalse(missing_restore.found)
        self.assertFalse(missing_restore.state_changed)

        noop_restore = self.registry.restore_file("F01")
        self.assertTrue(noop_restore.found)
        self.assertFalse(noop_restore.state_changed)

    def test_lock_all_available_and_restore_all(self) -> None:
        self.registry.add_file("F01", "a.txt")
        self.registry.add_file("F02", "b.csv", category="tableur")
        self.registry.add_file("F03", "c.txt", state=STATE_LOCKED)

        locked_results = self.registry.lock_all_available()
        self.assertEqual([r.file_id for r in locked_results], ["F01", "F02"])
        self.assertEqual(self.registry.count_locked(), 3)

        # F03 avait pour état initial 'bloqué' : restore_all ne touche que F01 et F02.
        restored_results = self.registry.restore_all()
        self.assertEqual([r.file_id for r in restored_results], ["F01", "F02"])
        self.assertEqual(self.registry.count_available(), 2)
        self.assertEqual(self.registry.count_locked(), 1)
        self.assertTrue(self.registry.is_all_initial_state())

        self.registry.clear()
        self.assertEqual(self.registry.count_total(), 0)


if __name__ == "__main__":
    unittest.main()

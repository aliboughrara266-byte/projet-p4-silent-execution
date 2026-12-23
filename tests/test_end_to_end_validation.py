"""Tests de validation bout-en-bout, cas inédit et garanties statiques de sécurité."""

from __future__ import annotations

import ast
import json
import tempfile
import unittest
from pathlib import Path

from browser_profile import BrowserProfile
from dashboard import build_audit_check
from file_registry import STATE_AVAILABLE, STATE_LOCKED
from scenarios import run_scenario
from simulation import SimulationEngine


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CORE_MODULES = (
    "browser_profile.py",
    "file_registry.py",
    "simulation.py",
    "scenarios.py",
    "calculator.py",
)
FORBIDDEN_IMPORTS = {"os", "shutil", "sqlite3", "socket", "subprocess", "urllib", "http", "pathlib"}


class TestEndToEndValidation(unittest.TestCase):
    def test_unseen_case_missing_identifiants_empty_historique_and_prelocked_file(self) -> None:
        """Simule un cas inédit proche de l'évaluation du jury (pages 24-25)."""
        unseen_profile = BrowserProfile(
            profile_name="Profil_Inedit_Jury",
            data={
                # "identifiants" volontairement absent
                "cookies": [
                    {"domaine": "example.com", "nom": "c1", "valeur": "V1"},
                    {"domaine": "example.org", "nom": "c2", "valeur": "V2"},
                ],
                "historique": [],  # présent mais vide
                "favoris": [
                    {"titre": "Guide Python"},
                    {"titre": "Doc Tkinter"},
                ],
            },
        )
        unseen_files = (
            {"file_id": "X01", "name": "doc_a.txt", "state": STATE_AVAILABLE},
            {"file_id": "X02", "name": "doc_b.txt", "state": STATE_LOCKED},  # déjà bloqué au départ
        )

        engine = SimulationEngine()
        engine.load_scenario("Cas inédit", unseen_profile, unseen_files)
        initial = engine.initial_stats

        # Tentatives : X01 x3 (1 changement réel), X02 x1 (déjà bloqué -> 0), X99 x1 (introuvable -> 0).
        stats_locked = engine.run_incident_sequence(
            file_ids_to_lock=("X01", "X01", "X02", "X99", "X01"),
            auto_restore=False,
            trigger_source="test_inedit",
        )
        self.assertEqual(stats_locked.profile_entries_processed, 4)  # cookies(2) + favoris(2)
        self.assertEqual(stats_locked.missing_categories, ("identifiants",))
        self.assertEqual(stats_locked.locked_files, 2)  # X01 et X02 distincts
        self.assertEqual(stats_locked.available_files, 0)
        self.assertEqual(stats_locked.lock_attempts, 5)
        self.assertEqual(stats_locked.real_lock_changes, 1)  # seul X01 a réellement changé !
        self.assertEqual(stats_locked.real_state_changes, 1)

        audit_locked = build_audit_check(
            stats_locked, initial, engine.logger.count_state_changes()
        )
        self.assertTrue(audit_locked.is_consistent)

        # Restauration : X01 redevient disponible, X02 reste bloqué (son état initial !).
        engine.restore_all()
        stats_restored = engine.get_stats()
        self.assertEqual(stats_restored.available_files, 1)
        self.assertEqual(stats_restored.locked_files, 1)
        self.assertEqual(stats_restored.restored_files, 1)
        self.assertEqual(stats_restored.real_state_changes, 2)
        self.assertTrue(stats_restored.all_restored_to_initial)

        audit_restored = build_audit_check(
            stats_restored, initial, engine.logger.count_state_changes()
        )
        self.assertTrue(audit_restored.is_consistent)

    def test_full_export_and_audit_trail_for_f01(self) -> None:
        engine = SimulationEngine()
        stats = run_scenario(engine, "f01_validation", auto_restore=True, trigger_source="calculatrice")
        self.assertEqual(stats.available_files, 1)
        self.assertEqual(stats.locked_files, 0)
        self.assertEqual(stats.restored_files, 1)
        self.assertEqual(stats.lock_attempts, 2)
        self.assertEqual(stats.real_lock_changes, 1)
        self.assertEqual(stats.real_state_changes, 2)
        self.assertTrue(stats.all_restored_to_initial)

        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "f01.json"
            engine.logger.export_json(json_path)
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["total_state_changes"], 2)
            f01_events = [e for e in payload["events"] if e["target_id"] == "F01"]
            self.assertEqual(len(f01_events), 3)
            self.assertEqual(f01_events[0]["state_before"], "disponible")
            self.assertEqual(f01_events[0]["state_after"], "bloqué")
            self.assertTrue(f01_events[0]["state_changed"])
            self.assertEqual(f01_events[1]["state_before"], "bloqué")
            self.assertEqual(f01_events[1]["state_after"], "bloqué")
            self.assertFalse(f01_events[1]["state_changed"])
            self.assertEqual(f01_events[2]["state_before"], "bloqué")
            self.assertEqual(f01_events[2]["state_after"], "disponible")
            self.assertTrue(f01_events[2]["state_changed"])

    def test_core_modules_have_no_disk_network_or_eval_usage(self) -> None:
        """Garantie statique : le cœur P4 reste 100 % en mémoire et sans eval()."""
        for filename in CORE_MODULES:
            source = (PROJECT_ROOT / filename).read_text(encoding="utf-8")
            tree = ast.parse(source, filename=filename)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertNotIn(root, FORBIDDEN_IMPORTS, f"{filename} importe {root}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    self.assertNotIn(root, FORBIDDEN_IMPORTS, f"{filename} importe {root}")
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(
                        node.func.id,
                        {"eval", "exec", "open"},
                        f"{filename} appelle {node.func.id}()",
                    )


if __name__ == "__main__":
    unittest.main()

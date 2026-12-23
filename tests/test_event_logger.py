"""Tests unitaires pour event_logger.py."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from event_logger import CSV_COLUMNS, EventLogger


class TestEventLogger(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = EventLogger()

    def test_log_creates_sequential_immutable_entries(self) -> None:
        e1 = self.logger.log(
            action="FICHIER_BLOQUE",
            target_id="F01",
            result="SUCCES",
            state_before="disponible",
            state_after="bloqué",
            state_changed=True,
            details="Première tentative sur F01",
        )
        e2 = self.logger.log(
            action="BLOCAGE_IGNORE",
            target_id="F01",
            result="IGNOREE_DEJA_BLOQUE",
            state_before="bloqué",
            state_after="bloqué",
            state_changed=False,
            details="Deuxième tentative sur F01",
        )

        self.assertEqual(e1.id, 1)
        self.assertEqual(e2.id, 2)
        self.assertEqual(self.logger.count_events(), 2)
        self.assertEqual(self.logger.count_state_changes(), 1)
        self.assertTrue(e1.timestamp)

        # La liste retournée est une copie : modifier la copie n'altère pas le journal.
        snapshot = self.logger.entries
        snapshot.clear()
        self.assertEqual(self.logger.count_events(), 2)

    def test_log_rejects_empty_required_fields(self) -> None:
        with self.assertRaises(ValueError):
            self.logger.log("", "F01", "SUCCES")
        with self.assertRaises(ValueError):
            self.logger.log("ACTION", "   ", "SUCCES")
        with self.assertRaises(ValueError):
            self.logger.log("ACTION", "F01", "")

    def test_filters_and_clear(self) -> None:
        self.logger.log("FICHIER_BLOQUE", "F01", "SUCCES", state_changed=True)
        self.logger.log("FICHIER_BLOQUE", "F02", "SUCCES", state_changed=True)
        self.logger.log("BLOCAGE_IGNORE", "F01", "IGNOREE_DEJA_BLOQUE")

        self.assertEqual(len(self.logger.filter_by_target("F01")), 2)
        self.assertEqual(len(self.logger.filter_by_action("FICHIER_BLOQUE")), 2)

        self.logger.clear()
        self.assertEqual(self.logger.count_events(), 0)
        self.assertEqual(self.logger.count_state_changes(), 0)
        e_new = self.logger.log("INFO", "SYSTEM", "OK")
        self.assertEqual(e_new.id, 1)

    def test_export_json_and_csv(self) -> None:
        self.logger.log(
            action="FICHIER_BLOQUE",
            target_id="F01",
            result="SUCCES",
            state_before="disponible",
            state_after="bloqué",
            state_changed=True,
            details="Accent test : fichier bloqué",
        )
        self.logger.log(
            action="CATEGORIE_ABSENTE",
            target_id="cookies",
            result="ABSENTE",
            details="Catégorie absente du profil fictif",
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "nested" / "journal.json"
            csv_path = Path(tmp_dir) / "nested" / "journal.csv"

            self.logger.export_json(json_path)
            self.logger.export_csv(csv_path)

            data = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(data["total_events"], 2)
            self.assertEqual(data["total_state_changes"], 1)
            self.assertEqual(data["events"][0]["target_id"], "F01")
            self.assertEqual(data["events"][0]["state_after"], "bloqué")
            self.assertIsNone(data["events"][1]["state_before"])

            with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(tuple(reader.fieldnames or ()), CSV_COLUMNS)
                rows = list(reader)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["details"], "Accent test : fichier bloqué")
            self.assertEqual(rows[1]["state_before"], "")

    def test_to_text_empty_and_non_empty(self) -> None:
        self.assertEqual(self.logger.to_text(), "(Journal vide)")
        self.logger.log(
            "FICHIER_RESTAURE",
            "F01",
            "SUCCES",
            state_before="bloqué",
            state_after="disponible",
            state_changed=True,
        )
        text = self.logger.to_text()
        self.assertIn("[#001]", text)
        self.assertIn("bloqué -> disponible", text)


if __name__ == "__main__":
    unittest.main()

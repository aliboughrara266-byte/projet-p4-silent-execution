"""Tests unitaires pour browser_profile.py."""

import unittest

from browser_profile import (
    STATUS_EMPTY,
    STATUS_MISSING,
    STATUS_PROCESSED,
    BrowserProfile,
    build_complete_demo_profile,
    build_incomplete_demo_profile,
)


class TestBrowserProfile(unittest.TestCase):
    def test_complete_profile_counts_all_categories(self) -> None:
        profile = build_complete_demo_profile()
        report = profile.read_summary()

        counts = {c.category: c.entries_processed for c in report.categories}
        self.assertEqual(counts, {"identifiants": 3, "cookies": 4, "historique": 5})
        self.assertEqual(report.total_entries_processed, 12)
        self.assertEqual(report.missing_categories, ())
        self.assertEqual(report.empty_categories, ())
        self.assertTrue(all(c.status == STATUS_PROCESSED for c in report.categories))

    def test_missing_category_is_reported_cleanly_without_crash(self) -> None:
        profile = build_incomplete_demo_profile(missing_category="cookies")
        report = profile.read_summary()

        by_cat = {c.category: c for c in report.categories}
        self.assertEqual(by_cat["identifiants"].entries_processed, 3)
        self.assertEqual(by_cat["historique"].entries_processed, 5)
        self.assertFalse(by_cat["cookies"].present)
        self.assertEqual(by_cat["cookies"].status, STATUS_MISSING)
        self.assertEqual(by_cat["cookies"].entries_processed, 0)
        self.assertEqual(report.missing_categories, ("cookies",))
        self.assertEqual(report.total_entries_processed, 8)
        self.assertIsNone(profile.get_category_entries("cookies"))

    def test_none_and_empty_categories_are_distinguished(self) -> None:
        profile = BrowserProfile(
            "Profil_Cas_Limite",
            data={
                "identifiants": None,  # traitée comme absente
                "cookies": [],  # présente mais vide
                "historique": [{"url": "https://example.com"}],
                "favoris": [{"titre": "Doc Python"}],
            },
        )
        report = profile.read_summary()
        by_cat = {c.category: c for c in report.categories}

        self.assertEqual(by_cat["identifiants"].status, STATUS_MISSING)
        self.assertEqual(by_cat["cookies"].status, STATUS_EMPTY)
        self.assertEqual(by_cat["historique"].status, STATUS_PROCESSED)
        self.assertEqual(by_cat["favoris"].status, STATUS_PROCESSED)
        self.assertEqual(report.missing_categories, ("identifiants",))
        self.assertEqual(report.empty_categories, ("cookies",))
        self.assertEqual(report.extra_categories, ("favoris",))
        self.assertEqual(report.total_entries_processed, 2)

    def test_deepcopy_protects_internal_profile(self) -> None:
        profile = build_complete_demo_profile()
        entries = profile.get_category_entries("cookies")
        assert entries is not None
        entries.clear()
        self.assertEqual(len(profile.get_category_entries("cookies") or []), 4)

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValueError):
            BrowserProfile("   ")
        with self.assertRaises(TypeError):
            BrowserProfile("Profil_Invalide", data={"cookies": "texte"})  # type: ignore[dict-item]
        with self.assertRaises(ValueError):
            build_incomplete_demo_profile(missing_category="telechargements")


if __name__ == "__main__":
    unittest.main()

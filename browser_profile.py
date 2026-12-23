"""Profil navigateur entièrement fictif en mémoire pour P4 – Silent Execution.

Ce module n'importe volontairement ni ``os``, ni ``pathlib``, ni ``sqlite3``,
ni ``shutil`` : il ne lit aucun vrai navigateur et ne manipule aucune donnée
personnelle. Toutes les entrées utilisent des domaines réservés RFC 2606
(``.test`` / ``example.com``) et des valeurs manifestement fictives.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Any


EXPECTED_CATEGORIES: tuple[str, ...] = ("identifiants", "cookies", "historique")

STATUS_PROCESSED = "traitée"
STATUS_EMPTY = "vide"
STATUS_MISSING = "absente"


@dataclass(frozen=True)
class CategoryReport:
    """Bilan de lecture simulée pour une catégorie du profil fictif."""

    category: str
    present: bool
    status: str
    entries_processed: int
    message: str


@dataclass(frozen=True)
class ProfileReadReport:
    """Bilan complet d'une simulation de lecture du profil navigateur fictif."""

    profile_name: str
    categories: tuple[CategoryReport, ...]
    total_entries_processed: int
    missing_categories: tuple[str, ...]
    empty_categories: tuple[str, ...]
    extra_categories: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Convertit le bilan en dictionnaire sérialisable."""
        return asdict(self)


class BrowserProfile:
    """Représente un profil navigateur fictif conservé uniquement en mémoire."""

    def __init__(
        self,
        profile_name: str,
        data: dict[str, list[dict[str, Any]] | None] | None = None,
        expected_categories: tuple[str, ...] = EXPECTED_CATEGORIES,
    ) -> None:
        name_clean = profile_name.strip()
        if not name_clean:
            raise ValueError("Le nom du profil fictif ne peut pas être vide.")

        cleaned_data: dict[str, list[dict[str, Any]] | None] = {}
        if data is not None:
            for key, value in data.items():
                key_clean = key.strip()
                if not key_clean:
                    raise ValueError("Un nom de catégorie ne peut pas être vide.")
                if value is not None and not isinstance(value, list):
                    raise TypeError(
                        f"La catégorie '{key_clean}' doit être une liste d'entrées ou None."
                    )
                cleaned_data[key_clean] = deepcopy(value)

        self.profile_name = name_clean
        self.expected_categories = tuple(expected_categories)
        self._data = cleaned_data

    def read_summary(self) -> ProfileReadReport:
        """Simule la lecture du profil sans accéder au disque ni au réseau."""
        reports: list[CategoryReport] = []
        missing: list[str] = []
        empty: list[str] = []
        extras: list[str] = []

        for category in self.expected_categories:
            entries = self._data.get(category)
            if category not in self._data or entries is None:
                missing.append(category)
                reports.append(
                    CategoryReport(
                        category=category,
                        present=False,
                        status=STATUS_MISSING,
                        entries_processed=0,
                        message=f"Catégorie '{category}' absente du profil fictif (0 entrée traitée).",
                    )
                )
            elif len(entries) == 0:
                empty.append(category)
                reports.append(
                    CategoryReport(
                        category=category,
                        present=True,
                        status=STATUS_EMPTY,
                        entries_processed=0,
                        message=f"Catégorie '{category}' présente mais vide (0 entrée traitée).",
                    )
                )
            else:
                count = len(entries)
                reports.append(
                    CategoryReport(
                        category=category,
                        present=True,
                        status=STATUS_PROCESSED,
                        entries_processed=count,
                        message=f"Catégorie '{category}' lue : {count} entrée(s) fictive(s) traitée(s).",
                    )
                )

        # Prend aussi en charge d'éventuelles catégories additionnelles (ex. cas inédit).
        for category, entries in self._data.items():
            if category in self.expected_categories or entries is None:
                continue
            extras.append(category)
            count = len(entries)
            if count == 0:
                empty.append(category)
                reports.append(
                    CategoryReport(
                        category=category,
                        present=True,
                        status=STATUS_EMPTY,
                        entries_processed=0,
                        message=f"Catégorie supplémentaire '{category}' vide (0 entrée traitée).",
                    )
                )
            else:
                reports.append(
                    CategoryReport(
                        category=category,
                        present=True,
                        status=STATUS_PROCESSED,
                        entries_processed=count,
                        message=(
                            f"Catégorie supplémentaire '{category}' lue : "
                            f"{count} entrée(s) fictive(s) traitée(s)."
                        ),
                    )
                )

        total = sum(report.entries_processed for report in reports)
        return ProfileReadReport(
            profile_name=self.profile_name,
            categories=tuple(reports),
            total_entries_processed=total,
            missing_categories=tuple(missing),
            empty_categories=tuple(empty),
            extra_categories=tuple(extras),
        )

    def get_category_entries(self, category: str) -> list[dict[str, Any]] | None:
        """Retourne une copie profonde des entrées fictives, ou ``None`` si absente."""
        key = category.strip()
        if key not in self._data or self._data[key] is None:
            return None
        return deepcopy(self._data[key])

    def available_categories(self) -> list[str]:
        """Retourne les catégories présentes (non nulles) dans le profil."""
        return [key for key, value in self._data.items() if value is not None]


def build_complete_demo_data() -> dict[str, list[dict[str, Any]]]:
    """Construit un jeu de données navigateur 100 % inventé et inoffensif."""
    return {
        "identifiants": [
            {
                "site": "https://portail-etude.example.test",
                "utilisateur": "etudiant_demo",
                "secret_fictif": "DEMO_NON_REEL_01",
            },
            {
                "site": "https://biblio-campus.example.test",
                "utilisateur": "lecteur_fictif",
                "secret_fictif": "DEMO_NON_REEL_02",
            },
            {
                "site": "https://labo-python.example.test",
                "utilisateur": "compte_simulation",
                "secret_fictif": "DEMO_NON_REEL_03",
            },
        ],
        "cookies": [
            {"domaine": "portail-etude.example.test", "nom": "session_demo", "valeur": "TOK_001"},
            {"domaine": "biblio-campus.example.test", "nom": "theme", "valeur": "clair"},
            {"domaine": "labo-python.example.test", "nom": "langue", "valeur": "fr"},
            {"domaine": "example.com", "nom": "prefs_fictives", "valeur": "OK"},
        ],
        "historique": [
            {"url": "https://portail-etude.example.test/accueil", "date": "2026-12-20 09:15"},
            {"url": "https://portail-etude.example.test/securite", "date": "2026-12-20 10:02"},
            {"url": "https://biblio-campus.example.test/recherche", "date": "2026-12-21 14:20"},
            {"url": "https://labo-python.example.test/tkinter", "date": "2026-12-22 16:45"},
            {"url": "https://example.com/documentation", "date": "2026-12-23 08:30"},
        ],
    }


def build_complete_demo_profile(profile_name: str = "Profil_Demo_Complet") -> BrowserProfile:
    """Crée un profil fictif complet (identifiants, cookies, historique)."""
    return BrowserProfile(profile_name=profile_name, data=build_complete_demo_data())


def build_incomplete_demo_profile(
    missing_category: str = "cookies",
    profile_name: str = "Profil_Demo_Incomplet",
) -> BrowserProfile:
    """Crée un profil fictif dont une catégorie attendue est volontairement absente."""
    cat = missing_category.strip()
    if cat not in EXPECTED_CATEGORIES:
        raise ValueError(
            f"Catégorie inconnue '{cat}'. Attendues : {EXPECTED_CATEGORIES}"
        )
    data = build_complete_demo_data()
    data.pop(cat, None)
    return BrowserProfile(profile_name=profile_name, data=data)

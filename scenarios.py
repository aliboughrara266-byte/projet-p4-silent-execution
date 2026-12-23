"""Scénarios de démonstration et cas de validation obligatoire pour P4."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from browser_profile import (
    BrowserProfile,
    build_complete_demo_profile,
    build_incomplete_demo_profile,
)
from simulation import SimulationEngine, SimulationStats


@dataclass(frozen=True)
class ScenarioDefinition:
    """Décrit un scénario fictif reproductible en mémoire."""

    scenario_id: str
    title: str
    description: str
    profile_factory: Callable[[], BrowserProfile]
    files: tuple[dict[str, Any], ...]
    lock_sequence: tuple[str, ...]


SCENARIOS: dict[str, ScenarioDefinition] = {
    "scenario_1": ScenarioDefinition(
        scenario_id="scenario_1",
        title="Scénario 1 — Profil complet & blocage/restauration",
        description=(
            "Profil navigateur complet (identifiants, cookies, historique), "
            "5 fichiers fictifs disponibles, blocage séquentiel puis restauration complète."
        ),
        profile_factory=lambda: build_complete_demo_profile("Profil_Scenario_1"),
        files=(
            {"file_id": "F01", "name": "cours_securite.pdf", "category": "document", "size_kb": 420},
            {"file_id": "F02", "name": "budget_etudiant.csv", "category": "tableur", "size_kb": 24},
            {"file_id": "F03", "name": "notes_revision.txt", "category": "document", "size_kb": 12},
            {"file_id": "F04", "name": "schema_reseau.png", "category": "image", "size_kb": 180},
            {"file_id": "F05", "name": "tp_python.zip", "category": "archive", "size_kb": 310},
        ),
        lock_sequence=("F01", "F02", "F03", "F04", "F05"),
    ),
    "scenario_2": ScenarioDefinition(
        scenario_id="scenario_2",
        title="Scénario 2 — Catégorie absente & tentatives multiples",
        description=(
            "Catégorie 'cookies' absente du profil fictif, tentatives répétées sur F01 et F02, "
            "vérification d'un identifiant inconnu (F99), puis restauration complète."
        ),
        profile_factory=lambda: build_incomplete_demo_profile(
            missing_category="cookies",
            profile_name="Profil_Scenario_2",
        ),
        files=(
            {"file_id": "F01", "name": "memo_projet.txt", "category": "document", "size_kb": 16},
            {"file_id": "F02", "name": "plan_soutenance.pdf", "category": "document", "size_kb": 240},
            {"file_id": "F03", "name": "liste_taches.csv", "category": "tableur", "size_kb": 8},
        ),
        lock_sequence=("F01", "F02", "F01", "F99", "F02"),
    ),
    "f01_validation": ScenarioDefinition(
        scenario_id="f01_validation",
        title="Cas obligatoire — Double blocage de F01 puis restauration",
        description=(
            "Registre contenant un seul fichier fictif F01 disponible. "
            "Exécute deux tentatives successives de blocage sur F01, puis sa restauration."
        ),
        profile_factory=lambda: build_complete_demo_profile("Profil_Validation_F01"),
        files=(
            {"file_id": "F01", "name": "rapport_validation.txt", "category": "document", "size_kb": 32},
        ),
        lock_sequence=("F01", "F01"),
    ),
}


def list_scenarios() -> list[ScenarioDefinition]:
    """Retourne les scénarios disponibles dans un ordre fixe."""
    return [
        SCENARIOS["scenario_1"],
        SCENARIOS["scenario_2"],
        SCENARIOS["f01_validation"],
    ]


def get_scenario(scenario_id: str) -> ScenarioDefinition:
    """Retourne la définition du scénario demandé ou lève ``KeyError``."""
    key = scenario_id.strip()
    if key not in SCENARIOS:
        raise KeyError(f"Scénario inconnu : {key}")
    return SCENARIOS[key]


def load_scenario_into_engine(engine: SimulationEngine, scenario_id: str) -> ScenarioDefinition:
    """Charge un scénario dans le moteur sans encore déclencher de blocage."""
    scenario = get_scenario(scenario_id)
    engine.load_scenario(
        name=scenario.title,
        profile=scenario.profile_factory(),
        files=scenario.files,
        reset_log=True,
    )
    return scenario


def run_scenario(
    engine: SimulationEngine,
    scenario_id: str,
    auto_restore: bool = True,
    trigger_source: str = "interface",
) -> SimulationStats:
    """Charge et exécute intégralement un scénario fictif."""
    scenario = load_scenario_into_engine(engine, scenario_id)
    return engine.run_incident_sequence(
        file_ids_to_lock=scenario.lock_sequence,
        auto_restore=auto_restore,
        trigger_source=trigger_source,
    )

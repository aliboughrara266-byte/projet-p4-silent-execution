"""Moteur d'orchestration de la simulation P4 – Silent Execution.

Relie le profil navigateur fictif, le registre en mémoire et le journal
horodaté. Ce module est indépendant de Tkinter afin de pouvoir être exécuté
et vérifié directement par des tests automatisés.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable

from browser_profile import (
    STATUS_EMPTY,
    STATUS_MISSING,
    BrowserProfile,
    ProfileReadReport,
)
from event_logger import EventLogger
from file_registry import FileRegistry, STATE_AVAILABLE, TransitionResult


@dataclass(frozen=True)
class SimulationStats:
    """Instantané cohérent des compteurs de la simulation."""

    scenario_name: str
    total_files: int
    available_files: int
    locked_files: int
    restored_files: int
    lock_attempts: int
    real_lock_changes: int
    real_state_changes: int
    running: bool
    stopped: bool
    profile_entries_processed: int
    missing_categories: tuple[str, ...]
    all_restored_to_initial: bool

    def to_dict(self) -> dict[str, Any]:
        """Convertit les statistiques en dictionnaire sérialisable."""
        return asdict(self)


class SimulationEngine:
    """Pilote une session de simulation fictive entièrement en mémoire."""

    def __init__(
        self,
        profile: BrowserProfile | None = None,
        registry: FileRegistry | None = None,
        logger: EventLogger | None = None,
    ) -> None:
        self.profile: BrowserProfile | None = profile
        self.registry: FileRegistry = registry if registry is not None else FileRegistry()
        self.logger: EventLogger = logger if logger is not None else EventLogger()

        self.scenario_name: str = "Session personnalisée"
        self.is_running: bool = False
        self.is_stopped: bool = False
        self.last_profile_report: ProfileReadReport | None = None
        self.initial_stats: SimulationStats | None = None

        self._lock_attempts: int = 0
        self._real_lock_changes: int = 0
        self._restored_count: int = 0

    def load_scenario(
        self,
        name: str,
        profile: BrowserProfile,
        files: Iterable[dict[str, Any]],
        reset_log: bool = True,
    ) -> SimulationStats:
        """Charge un profil fictif et une liste de fichiers fictifs en mémoire."""
        self.registry.clear()
        if reset_log:
            self.logger.clear()

        self.profile = profile
        self.scenario_name = name.strip() or "Scénario fictif"
        self.is_running = False
        self.is_stopped = False
        self.last_profile_report = None
        self._lock_attempts = 0
        self._real_lock_changes = 0
        self._restored_count = 0

        for item in files:
            self.registry.add_file(
                file_id=str(item["file_id"]),
                name=str(item["name"]),
                category=str(item.get("category", "document")),
                size_kb=int(item.get("size_kb", 12)),
                state=str(item.get("state", STATE_AVAILABLE)),
            )

        self.logger.log(
            action="SCENARIO_CHARGE",
            target_id="SYSTEM",
            result="SUCCES",
            details=(
                f"Scénario '{self.scenario_name}' chargé : "
                f"{self.registry.count_total()} fichier(s) fictif(s), "
                f"profil '{profile.profile_name}'."
            ),
        )
        self.initial_stats = self.get_stats()
        return self.initial_stats

    def start(self, trigger_source: str = "interface") -> SimulationStats:
        """Démarre la session de simulation et trace la source du déclenchement."""
        self.is_running = True
        self.is_stopped = False
        self.logger.log(
            action="SIMULATION_DEMARREE",
            target_id="SYSTEM",
            result="SUCCES",
            details=f"Simulation '{self.scenario_name}' déclenchée depuis : {trigger_source}.",
        )
        return self.get_stats()

    def stop(self, reason: str = "Arrêt demandé par l'utilisateur") -> SimulationStats:
        """Arrête la simulation en cours (sans empêcher une restauration ultérieure)."""
        self.is_running = False
        self.is_stopped = True
        self.logger.log(
            action="SIMULATION_ARRETEE",
            target_id="SYSTEM",
            result="INFO",
            details=reason,
        )
        return self.get_stats()

    def read_browser_profile(self) -> ProfileReadReport:
        """Simule la lecture du profil fictif et journalise chaque catégorie."""
        if self.profile is None:
            raise RuntimeError("Aucun profil navigateur fictif n'est chargé.")

        if self.is_stopped:
            self.logger.log(
                action="ACTION_IGNOREE",
                target_id="PROFIL",
                result="ARRETEE",
                details="Lecture du profil ignorée : la simulation est arrêtée.",
            )
            if self.last_profile_report is not None:
                return self.last_profile_report
            return ProfileReadReport(
                profile_name=self.profile.profile_name,
                categories=(),
                total_entries_processed=0,
                missing_categories=(),
                empty_categories=(),
                extra_categories=(),
            )

        report = self.profile.read_summary()
        self.last_profile_report = report

        self.logger.log(
            action="LECTURE_PROFIL",
            target_id=report.profile_name,
            result="SUCCES",
            details=(
                f"Lecture simulée terminée : {report.total_entries_processed} entrée(s) traitée(s), "
                f"{len(report.missing_categories)} catégorie(s) absente(s)."
            ),
        )

        for cat_report in report.categories:
            if cat_report.status == STATUS_MISSING:
                action = "CATEGORIE_ABSENTE"
                result_label = "ABSENTE"
            elif cat_report.status == STATUS_EMPTY:
                action = "CATEGORIE_VIDE"
                result_label = "VIDE"
            else:
                action = "CATEGORIE_LUE"
                result_label = "SUCCES"

            self.logger.log(
                action=action,
                target_id=cat_report.category,
                result=result_label,
                details=cat_report.message,
            )

        return report

    def attempt_lock(self, file_id: str) -> TransitionResult:
        """Tente de bloquer un fichier fictif et journalise systématiquement l'issue."""
        fid = file_id.strip()
        if self.is_stopped:
            self.logger.log(
                action="ACTION_IGNOREE",
                target_id=fid or "INCONNU",
                result="ARRETEE",
                details="Tentative de blocage ignorée : la simulation est arrêtée.",
            )
            return TransitionResult(
                file_id=fid,
                action="lock",
                found=self.registry.has_file(fid),
                state_before=None,
                state_after=None,
                state_changed=False,
                message="Simulation arrêtée : aucune action exécutée.",
            )

        self._lock_attempts += 1
        result = self.registry.lock_file(fid)

        if not result.found:
            self.logger.log(
                action="BLOCAGE_INTROUVABLE",
                target_id=fid or "INCONNU",
                result="INTROUVABLE",
                state_before=None,
                state_after=None,
                state_changed=False,
                details=result.message,
            )
        elif result.state_changed:
            self._real_lock_changes += 1
            self.logger.log(
                action="FICHIER_BLOQUE",
                target_id=result.file_id,
                result="SUCCES",
                state_before=result.state_before,
                state_after=result.state_after,
                state_changed=True,
                details=result.message,
            )
        else:
            self.logger.log(
                action="BLOCAGE_IGNORE",
                target_id=result.file_id,
                result="IGNOREE_DEJA_BLOQUE",
                state_before=result.state_before,
                state_after=result.state_after,
                state_changed=False,
                details=result.message,
            )

        return result

    def lock_all_available(self) -> list[TransitionResult]:
        """Simule le blocage de tous les fichiers actuellement 'disponible'."""
        available_ids = [
            record.file_id
            for record in self.registry.list_files()
            if record.state == STATE_AVAILABLE
        ]
        return [self.attempt_lock(fid) for fid in available_ids]

    def restore_file(self, file_id: str) -> TransitionResult:
        """Restaure un fichier fictif à son état initial (autorisé même après arrêt)."""
        fid = file_id.strip()
        result = self.registry.restore_file(fid)

        if not result.found:
            self.logger.log(
                action="RESTAURATION_INTROUVABLE",
                target_id=fid or "INCONNU",
                result="INTROUVABLE",
                state_before=None,
                state_after=None,
                state_changed=False,
                details=result.message,
            )
        elif result.state_changed:
            self._restored_count += 1
            self.logger.log(
                action="FICHIER_RESTAURE",
                target_id=result.file_id,
                result="SUCCES",
                state_before=result.state_before,
                state_after=result.state_after,
                state_changed=True,
                details=result.message,
            )
        else:
            self.logger.log(
                action="RESTAURATION_IGNOREE",
                target_id=result.file_id,
                result="INCHANGE",
                state_before=result.state_before,
                state_after=result.state_after,
                state_changed=False,
                details=result.message,
            )

        return result

    def restore_all(self) -> list[TransitionResult]:
        """Restaure tous les fichiers fictifs modifiés vers leur état initial."""
        target_ids = [
            record.file_id
            for record in self.registry.list_files()
            if record.state != record.initial_state
        ]
        results = [self.restore_file(fid) for fid in target_ids]
        self.is_running = False

        if self.registry.is_all_initial_state():
            self.logger.log(
                action="RESTAURATION_COMPLETE",
                target_id="SYSTEM",
                result="SUCCES",
                details=(
                    f"Restauration terminée : {len(results)} fichier(s) ramené(s) "
                    "à leur état initial."
                ),
            )
        return results

    def run_incident_sequence(
        self,
        file_ids_to_lock: Iterable[str] | None = None,
        auto_restore: bool = False,
        trigger_source: str = "interface",
    ) -> SimulationStats:
        """Exécute une séquence complète : démarrage, lecture profil, blocages, restauration."""
        self.start(trigger_source=trigger_source)
        if self.profile is not None:
            self.read_browser_profile()

        if file_ids_to_lock is None:
            self.lock_all_available()
        else:
            for fid in file_ids_to_lock:
                if self.is_stopped:
                    break
                self.attempt_lock(fid)

        if auto_restore:
            self.restore_all()

        return self.get_stats()

    def get_stats(self) -> SimulationStats:
        """Calcule les compteurs en temps réel depuis les états réels du registre."""
        profile_entries = (
            self.last_profile_report.total_entries_processed
            if self.last_profile_report is not None
            else 0
        )
        missing_categories = (
            self.last_profile_report.missing_categories
            if self.last_profile_report is not None
            else ()
        )
        return SimulationStats(
            scenario_name=self.scenario_name,
            total_files=self.registry.count_total(),
            available_files=self.registry.count_available(),
            locked_files=self.registry.count_locked(),
            restored_files=self._restored_count,
            lock_attempts=self._lock_attempts,
            real_lock_changes=self._real_lock_changes,
            real_state_changes=self.registry.count_total_state_changes(),
            running=self.is_running,
            stopped=self.is_stopped,
            profile_entries_processed=profile_entries,
            missing_categories=missing_categories,
            all_restored_to_initial=self.registry.is_all_initial_state(),
        )

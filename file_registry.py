"""Registre de fichiers fictifs en mémoire pour P4 – Silent Execution.

Ce module n'importe volontairement aucun module d'accès au disque (ni ``os``,
ni ``pathlib``, ni ``shutil``) : tous les fichiers et états existent uniquement
en mémoire vive. Les compteurs d'indisponibilité comptent toujours les fichiers
distincts dans le registre, jamais le nombre de tentatives.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any


STATE_AVAILABLE = "disponible"
STATE_LOCKED = "bloqué"
VALID_STATES = (STATE_AVAILABLE, STATE_LOCKED)


@dataclass
class VirtualFile:
    """Représente un fichier entièrement fictif stocké en mémoire."""

    file_id: str
    name: str
    category: str = "document"
    size_kb: int = 12
    state: str = STATE_AVAILABLE
    initial_state: str = STATE_AVAILABLE
    lock_attempts: int = 0
    real_state_changes: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convertit le fichier fictif en dictionnaire sérialisable."""
        return asdict(self)


@dataclass(frozen=True)
class TransitionResult:
    """Résultat détaillé d'une opération de blocage ou de restauration."""

    file_id: str
    action: str
    found: bool
    state_before: str | None
    state_after: str | None
    state_changed: bool
    message: str


class FileRegistry:
    """Gère les fichiers fictifs, leurs identifiants uniques et leurs états."""

    def __init__(self) -> None:
        self._files: dict[str, VirtualFile] = {}

    def add_file(
        self,
        file_id: str,
        name: str,
        category: str = "document",
        size_kb: int = 12,
        state: str = STATE_AVAILABLE,
    ) -> VirtualFile:
        """Ajoute un fichier fictif unique dans le registre en mémoire."""
        fid = file_id.strip()
        fname = name.strip()
        fcat = category.strip() or "document"

        if not fid:
            raise ValueError("L'identifiant du fichier fictif ne peut pas être vide.")
        if fid in self._files:
            raise ValueError(f"Identifiant fictif déjà présent dans le registre : {fid}")
        if not fname:
            raise ValueError("Le nom du fichier fictif ne peut pas être vide.")
        if size_kb < 0:
            raise ValueError("La taille fictive ne peut pas être négative.")
        if state not in VALID_STATES:
            raise ValueError(f"État invalide '{state}'. États autorisés : {VALID_STATES}")

        record = VirtualFile(
            file_id=fid,
            name=fname,
            category=fcat,
            size_kb=size_kb,
            state=state,
            initial_state=state,
        )
        self._files[fid] = record
        return replace(record)

    def get_file(self, file_id: str) -> VirtualFile | None:
        """Retourne une copie du fichier fictif correspondant, ou ``None``."""
        record = self._files.get(file_id.strip())
        return replace(record) if record is not None else None

    def list_files(self) -> list[VirtualFile]:
        """Retourne une liste de copies de tous les fichiers du registre."""
        return [replace(record) for record in self._files.values()]

    def has_file(self, file_id: str) -> bool:
        """Indique si un identifiant fictif existe dans le registre."""
        return file_id.strip() in self._files

    def lock_file(self, file_id: str) -> TransitionResult:
        """Tente de bloquer un fichier fictif.

        Une tentative sur un fichier déjà bloqué est comptabilisée dans
        ``lock_attempts``, mais ne provoque aucun nouveau changement d'état.
        """
        fid = file_id.strip()
        record = self._files.get(fid)
        if record is None:
            return TransitionResult(
                file_id=fid,
                action="lock",
                found=False,
                state_before=None,
                state_after=None,
                state_changed=False,
                message=f"Fichier fictif introuvable : {fid}",
            )

        record.lock_attempts += 1
        before = record.state

        if before == STATE_LOCKED:
            return TransitionResult(
                file_id=fid,
                action="lock",
                found=True,
                state_before=before,
                state_after=before,
                state_changed=False,
                message=f"{fid} est déjà bloqué : aucun changement d'état.",
            )

        record.state = STATE_LOCKED
        record.real_state_changes += 1
        return TransitionResult(
            file_id=fid,
            action="lock",
            found=True,
            state_before=before,
            state_after=record.state,
            state_changed=True,
            message=f"{fid} est passé de '{before}' à '{record.state}'.",
        )

    def restore_file(self, file_id: str) -> TransitionResult:
        """Ramène un fichier fictif à son état initial enregistré."""
        fid = file_id.strip()
        record = self._files.get(fid)
        if record is None:
            return TransitionResult(
                file_id=fid,
                action="restore",
                found=False,
                state_before=None,
                state_after=None,
                state_changed=False,
                message=f"Fichier fictif introuvable : {fid}",
            )

        before = record.state
        if before == record.initial_state:
            return TransitionResult(
                file_id=fid,
                action="restore",
                found=True,
                state_before=before,
                state_after=before,
                state_changed=False,
                message=f"{fid} est déjà dans son état initial '{before}'.",
            )

        record.state = record.initial_state
        record.real_state_changes += 1
        return TransitionResult(
            file_id=fid,
            action="restore",
            found=True,
            state_before=before,
            state_after=record.state,
            state_changed=True,
            message=f"{fid} restauré de '{before}' vers '{record.state}'.",
        )

    def lock_all_available(self) -> list[TransitionResult]:
        """Bloque uniquement les fichiers actuellement dans l'état 'disponible'."""
        results: list[TransitionResult] = []
        for fid, record in self._files.items():
            if record.state == STATE_AVAILABLE:
                results.append(self.lock_file(fid))
        return results

    def restore_all(self) -> list[TransitionResult]:
        """Restaure tous les fichiers qui ne sont plus dans leur état initial."""
        results: list[TransitionResult] = []
        for fid, record in self._files.items():
            if record.state != record.initial_state:
                results.append(self.restore_file(fid))
        return results

    def clear(self) -> None:
        """Vide intégralement le registre en mémoire."""
        self._files.clear()

    def count_total(self) -> int:
        """Retourne le nombre total de fichiers fictifs distincts."""
        return len(self._files)

    def count_available(self) -> int:
        """Retourne le nombre de fichiers distincts actuellement 'disponible'."""
        return sum(1 for f in self._files.values() if f.state == STATE_AVAILABLE)

    def count_locked(self) -> int:
        """Retourne le nombre de fichiers distincts actuellement 'bloqué'."""
        return sum(1 for f in self._files.values() if f.state == STATE_LOCKED)

    def count_total_lock_attempts(self) -> int:
        """Retourne le cumul des tentatives de blocage sur l'ensemble du registre."""
        return sum(f.lock_attempts for f in self._files.values())

    def count_total_state_changes(self) -> int:
        """Retourne le cumul des changements d'état réels (blocages + restaurations)."""
        return sum(f.real_state_changes for f in self._files.values())

    def is_all_initial_state(self) -> bool:
        """Vérifie que chaque fichier est revenu à son état initial."""
        return all(f.state == f.initial_state for f in self._files.values())

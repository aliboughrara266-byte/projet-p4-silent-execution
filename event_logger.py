"""Journal horodaté en mémoire pour la simulation P4 – Silent Execution.

Chaque événement enregistre l'heure, l'action réalisée, l'identifiant fictif
ciblé, les états avant/après (pour prouver les transitions réelles) et le
résultat. Le journal reste entièrement en mémoire et n'écrit sur disque que
lors d'un export explicite en JSON ou CSV.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


CSV_COLUMNS = (
    "id",
    "timestamp",
    "action",
    "target_id",
    "result",
    "state_before",
    "state_after",
    "state_changed",
    "details",
)


@dataclass(frozen=True)
class EventEntry:
    """Représente une ligne immuable du journal d'événements."""

    id: int
    timestamp: str
    action: str
    target_id: str
    result: str
    state_before: str | None = None
    state_after: str | None = None
    state_changed: bool = False
    details: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convertit l'entrée en dictionnaire prêt pour l'export JSON/CSV."""
        return asdict(self)


class EventLogger:
    """Gère un journal horodaté, consultable et exportable (JSON / CSV)."""

    def __init__(self) -> None:
        self._entries: list[EventEntry] = []
        self._next_id: int = 1

    def log(
        self,
        action: str,
        target_id: str,
        result: str,
        details: str = "",
        state_before: str | None = None,
        state_after: str | None = None,
        state_changed: bool = False,
    ) -> EventEntry:
        """Enregistre un nouvel événement horodaté dans le journal en mémoire."""
        action_clean = action.strip()
        target_clean = target_id.strip()
        result_clean = result.strip()

        if not action_clean:
            raise ValueError("L'action du journal ne peut pas être vide.")
        if not target_clean:
            raise ValueError("L'identifiant cible ne peut pas être vide.")
        if not result_clean:
            raise ValueError("Le résultat de l'action ne peut pas être vide.")

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        entry = EventEntry(
            id=self._next_id,
            timestamp=timestamp,
            action=action_clean,
            target_id=target_clean,
            result=result_clean,
            state_before=state_before,
            state_after=state_after,
            state_changed=bool(state_changed),
            details=details.strip(),
        )
        self._entries.append(entry)
        self._next_id += 1
        return entry

    @property
    def entries(self) -> list[EventEntry]:
        """Retourne une copie de la liste des événements (lecture seule)."""
        return list(self._entries)

    def clear(self) -> None:
        """Vide le journal et réinitialise le compteur d'identifiants."""
        self._entries.clear()
        self._next_id = 1

    def filter_by_target(self, target_id: str) -> list[EventEntry]:
        """Filtre les événements concernant un identifiant fictif donné."""
        needle = target_id.strip()
        return [entry for entry in self._entries if entry.target_id == needle]

    def filter_by_action(self, action: str) -> list[EventEntry]:
        """Filtre les événements par nom d'action."""
        needle = action.strip()
        return [entry for entry in self._entries if entry.action == needle]

    def count_events(self) -> int:
        """Retourne le nombre total d'événements enregistrés."""
        return len(self._entries)

    def count_state_changes(self) -> int:
        """Retourne le nombre d'événements ayant réellement modifié un état."""
        return sum(1 for entry in self._entries if entry.state_changed)

    def export_json(self, filepath: str | Path) -> Path:
        """Exporte le journal au format JSON UTF-8 et retourne le chemin créé."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "project": "P4 - Silent Execution (Simulation fictive)",
            "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_events": self.count_events(),
            "total_state_changes": self.count_state_changes(),
            "events": [entry.to_dict() for entry in self._entries],
        }
        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        return path

    def export_csv(self, filepath: str | Path) -> Path:
        """Exporte le journal au format CSV (UTF-8 avec BOM pour Excel)."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for entry in self._entries:
                row = entry.to_dict()
                row["state_before"] = "" if row["state_before"] is None else row["state_before"]
                row["state_after"] = "" if row["state_after"] is None else row["state_after"]
                writer.writerow(row)
        return path

    def to_text(self) -> str:
        """Retourne une représentation texte lisible de la chronologie."""
        if not self._entries:
            return "(Journal vide)"
        lines: list[str] = []
        for entry in self._entries:
            transition = ""
            if entry.state_before is not None or entry.state_after is not None:
                transition = f" | {entry.state_before or '-'} -> {entry.state_after or '-'}"
            detail = f" | {entry.details}" if entry.details else ""
            lines.append(
                f"[#{entry.id:03d}] {entry.timestamp} | {entry.action} "
                f"| {entry.target_id} | {entry.result}{transition}{detail}"
            )
        return "\n".join(lines)

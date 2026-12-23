"""Tableau de bord statistique Tkinter pour P4 – Silent Execution.

Affiche les compteurs obligatoires (disponibles, bloqués distincts, restaurés,
tentatives de blocage, changements d'état réels), la comparaison avant/après
l'incident, un graphique en barres natif (``tk.Canvas`` sans dépendance externe)
et un contrôle de cohérence entre le registre et le journal horodaté.
"""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

from simulation import SimulationStats


@dataclass(frozen=True)
class AuditCheck:
    """Résultat de la vérification de cohérence entre compteurs et journal."""

    is_consistent: bool
    message: str
    before_after_lines: tuple[str, ...]


def build_audit_check(
    stats: SimulationStats,
    initial_stats: SimulationStats | None,
    logger_state_changes: int,
) -> AuditCheck:
    """Vérifie les invariants comptables entre le registre et le journal."""
    expected_changes = stats.real_lock_changes + stats.restored_files
    consistent = (
        stats.available_files + stats.locked_files == stats.total_files
        and stats.real_state_changes == expected_changes
        and stats.real_state_changes == logger_state_changes
    )

    if consistent:
        msg = (
            "Cohérence vérifiée : "
            f"{stats.available_files} dispo + {stats.locked_files} bloqué(s) = {stats.total_files} total | "
            f"Changements réels = {stats.real_state_changes} (journal = {logger_state_changes})."
        )
    else:
        msg = (
            "Incohérence détectée : vérifier le registre et le journal "
            f"(registre={stats.real_state_changes}, attendu={expected_changes}, "
            f"journal={logger_state_changes})."
        )

    if initial_stats is None:
        lines = ("Aucun instantané initial enregistré.",)
    else:
        lines = (
            f"Disponibles : {initial_stats.available_files} → {stats.available_files}",
            f"Bloqués (distincts) : {initial_stats.locked_files} → {stats.locked_files}",
            f"Restaurés : {initial_stats.restored_files} → {stats.restored_files}",
            f"Tentatives de blocage : {initial_stats.lock_attempts} → {stats.lock_attempts}",
            f"Changements d'état réels : {initial_stats.real_state_changes} → {stats.real_state_changes}",
        )

    return AuditCheck(is_consistent=consistent, message=msg, before_after_lines=lines)


class DashboardPanel(ttk.Frame):
    """Panneau graphique présentant les KPI, le graphique et l'audit."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=14)
        self._card_values: dict[str, tk.StringVar] = {}
        self._scenario_var = tk.StringVar(value="Aucun scénario chargé")
        self._profile_var = tk.StringVar(value="Profil non encore lu")
        self._audit_var = tk.StringVar(value="En attente de données...")
        self._state_badge_var = tk.StringVar(value="État initial")
        self._last_stats: SimulationStats | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # Bandeau de contexte.
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)

        ttk.Label(
            header,
            textvariable=self._scenario_var,
            font=("Segoe UI", 12, "bold"),
        ).grid(row=0, column=0, sticky="w")

        self._badge_label = tk.Label(
            header,
            textvariable=self._state_badge_var,
            font=("Segoe UI", 9, "bold"),
            bg="#E2E8F0",
            fg="#0F172A",
            padx=10,
            pady=4,
        )
        self._badge_label.grid(row=0, column=1, sticky="e")

        # 5 cartes KPI obligatoires.
        cards_frame = ttk.Frame(self)
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for col in range(5):
            cards_frame.columnconfigure(col, weight=1)

        card_specs = [
            ("available", "Disponibles", "#16A34A", "#F0FDF4"),
            ("locked", "Bloqués\n(distincts)", "#DC2626", "#FEF2F2"),
            ("restored", "Restaurés", "#2563EB", "#EFF6FF"),
            ("attempts", "Tentatives\nde blocage", "#D97706", "#FFFBEB"),
            ("changes", "Changements\nd'état réels", "#7C3AED", "#F5F3FF"),
        ]

        for col, (key, label_text, accent, bg_color) in enumerate(card_specs):
            var = tk.StringVar(value="0")
            self._card_values[key] = var
            card = tk.Frame(
                cards_frame,
                bg=bg_color,
                highlightbackground=accent,
                highlightthickness=2,
                padx=10,
                pady=12,
            )
            card.grid(row=0, column=col, sticky="nsew", padx=4)
            tk.Label(
                card,
                text=label_text,
                font=("Segoe UI", 9, "bold"),
                bg=bg_color,
                fg="#334155",
                justify="center",
            ).pack()
            tk.Label(
                card,
                textvariable=var,
                font=("Segoe UI", 24, "bold"),
                bg=bg_color,
                fg=accent,
            ).pack(pady=(6, 0))

        # Zone centrale : graphique Canvas + comparaison avant/après & audit.
        middle = ttk.Frame(self)
        middle.grid(row=2, column=0, sticky="nsew")
        middle.columnconfigure(0, weight=3)
        middle.columnconfigure(1, weight=2)
        middle.rowconfigure(0, weight=1)

        chart_box = ttk.LabelFrame(
            middle,
            text=" Comparaison visuelle (distincts vs tentatives) ",
            padding=10,
        )
        chart_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        chart_box.columnconfigure(0, weight=1)
        chart_box.rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            chart_box,
            bg="#FFFFFF",
            height=220,
            highlightthickness=0,
        )
        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._canvas.bind("<Configure>", lambda _event: self._redraw_chart())

        audit_box = ttk.LabelFrame(middle, text=" Avant / Après & Audit de cohérence ", padding=10)
        audit_box.grid(row=0, column=1, sticky="nsew")
        audit_box.columnconfigure(0, weight=1)
        audit_box.rowconfigure(1, weight=1)

        ttk.Label(
            audit_box,
            textvariable=self._profile_var,
            wraplength=290,
            foreground="#334155",
            justify="left",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self._before_after_text = tk.Text(
            audit_box,
            height=7,
            wrap="word",
            font=("Consolas", 9),
            bg="#F8FAFC",
            fg="#0F172A",
            relief="flat",
            padx=8,
            pady=8,
            state="disabled",
        )
        self._before_after_text.grid(row=1, column=0, sticky="nsew", pady=(0, 8))

        self._audit_label = tk.Label(
            audit_box,
            textvariable=self._audit_var,
            wraplength=290,
            justify="left",
            font=("Segoe UI", 9, "bold"),
            bg="#DCFCE7",
            fg="#166534",
            padx=8,
            pady=6,
        )
        self._audit_label.grid(row=2, column=0, sticky="ew")

    def update_stats(
        self,
        stats: SimulationStats,
        initial_stats: SimulationStats | None,
        logger_state_changes: int,
    ) -> AuditCheck:
        """Met à jour les cartes KPI, le graphique et le bandeau d'audit."""
        self._last_stats = stats
        self._scenario_var.set(stats.scenario_name)
        self._card_values["available"].set(str(stats.available_files))
        self._card_values["locked"].set(str(stats.locked_files))
        self._card_values["restored"].set(str(stats.restored_files))
        self._card_values["attempts"].set(str(stats.lock_attempts))
        self._card_values["changes"].set(str(stats.real_state_changes))

        if stats.stopped:
            self._state_badge_var.set("Simulation arrêtée")
            self._badge_label.configure(bg="#FEF3C7", fg="#92400E")
        elif stats.locked_files > 0:
            self._state_badge_var.set(f"{stats.locked_files} fichier(s) bloqué(s)")
            self._badge_label.configure(bg="#FEE2E2", fg="#991B1B")
        elif stats.all_restored_to_initial:
            self._state_badge_var.set("État initial vérifié")
            self._badge_label.configure(bg="#DCFCE7", fg="#166534")
        else:
            self._state_badge_var.set("Prêt")
            self._badge_label.configure(bg="#E2E8F0", fg="#0F172A")

        missing_label = (
            ", ".join(stats.missing_categories) if stats.missing_categories else "aucune"
        )
        self._profile_var.set(
            f"Profil fictif : {stats.profile_entries_processed} entrée(s) traitée(s) | "
            f"Catégorie(s) absente(s) : {missing_label}"
        )

        check = build_audit_check(stats, initial_stats, logger_state_changes)
        self._before_after_text.configure(state="normal")
        self._before_after_text.delete("1.0", tk.END)
        self._before_after_text.insert(tk.END, "\n".join(check.before_after_lines))
        self._before_after_text.configure(state="disabled")

        self._audit_var.set(check.message)
        if check.is_consistent:
            self._audit_label.configure(bg="#DCFCE7", fg="#166534")
        else:
            self._audit_label.configure(bg="#FEE2E2", fg="#991B1B")

        self._redraw_chart()
        return check

    def _redraw_chart(self) -> None:
        """Dessine un graphique en barres propre sur le Canvas Tkinter."""
        canvas = self._canvas
        canvas.delete("all")

        width = max(canvas.winfo_width(), 360)
        height = max(canvas.winfo_height(), 200)
        stats = self._last_stats

        bars = [
            ("Dispo.", stats.available_files if stats else 0, "#16A34A"),
            ("Bloqués\ndist.", stats.locked_files if stats else 0, "#DC2626"),
            ("Restaurés", stats.restored_files if stats else 0, "#2563EB"),
            ("Tentatives", stats.lock_attempts if stats else 0, "#D97706"),
            ("Chgts\nréels", stats.real_state_changes if stats else 0, "#7C3AED"),
        ]

        max_val = max([val for _label, val, _color in bars] + [1])
        pad_left = 36
        pad_right = 20
        pad_top = 28
        pad_bottom = 44
        plot_w = width - pad_left - pad_right
        plot_h = max(height - pad_top - pad_bottom, 60)
        base_y = pad_top + plot_h

        # Lignes horizontales de repère.
        canvas.create_line(pad_left, base_y, width - pad_right, base_y, fill="#64748B", width=1)
        canvas.create_line(pad_left, pad_top, pad_left, base_y, fill="#CBD5E1", width=1)
        canvas.create_text(pad_left - 8, pad_top, text=str(max_val), anchor="e", fill="#64748B", font=("Segoe UI", 8))
        canvas.create_text(pad_left - 8, base_y, text="0", anchor="e", fill="#64748B", font=("Segoe UI", 8))

        slot_w = plot_w / len(bars)
        bar_w = min(slot_w * 0.56, 62)

        for idx, (label, value, color) in enumerate(bars):
            cx = pad_left + slot_w * idx + slot_w / 2
            x0 = cx - bar_w / 2
            x1 = cx + bar_w / 2
            bar_h = (value / max_val) * plot_h
            y0 = base_y - bar_h

            canvas.create_rectangle(x0, y0, x1, base_y, fill=color, outline="")
            canvas.create_text(
                cx,
                y0 - 10,
                text=str(value),
                fill="#0F172A",
                font=("Segoe UI", 10, "bold"),
            )
            canvas.create_text(
                cx,
                base_y + 18,
                text=label,
                fill="#334155",
                font=("Segoe UI", 8),
                justify="center",
            )

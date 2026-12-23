"""Point d'entrée et interface graphique Tkinter pour P4 – Silent Execution.

Application pédagogique de simulation d'un rançongiciel entièrement fictive
et en mémoire (3LI - ESSTHS, année universitaire 2026/2027).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from browser_profile import STATUS_EMPTY, STATUS_MISSING
from calculator import CalculatorPanel
from dashboard import DashboardPanel
from file_registry import STATE_LOCKED
from scenarios import (
    ScenarioDefinition,
    get_scenario,
    list_scenarios,
    load_scenario_into_engine,
)
from simulation import SimulationEngine


EXPORTS_DIR = Path(__file__).resolve().parent / "exports"


class SilentExecutionApp(tk.Tk):
    """Fenêtre principale regroupant les 5 onglets du projet P4."""

    def __init__(self) -> None:
        super().__init__()
        self.title("P4 – Silent Execution | Simulation pédagogique (ESSTHS 3LI)")
        self.geometry("1120x720")
        self.minsize(960, 620)

        self.engine = SimulationEngine()
        self._scenarios: list[ScenarioDefinition] = list_scenarios()
        self._scenario_map: dict[str, ScenarioDefinition] = {
            sc.title: sc for sc in self._scenarios
        }
        self._current_scenario: ScenarioDefinition = self._scenarios[0]

        self._scenario_choice_var = tk.StringVar(value=self._current_scenario.title)
        self._target_id_var = tk.StringVar(value="F01")
        self._log_filter_var = tk.StringVar(value="")
        self._status_bar_var = tk.StringVar(value="Prêt — Environnement 100 % fictif et en mémoire.")
        self._log_summary_var = tk.StringVar(value="0 événement | 0 changement d'état réel")
        self._scenario_desc_var = tk.StringVar(value=self._current_scenario.description)

        self._configure_styles()
        self._build_header()
        self._build_notebook()
        self._build_status_bar()

        # Charge le scénario 1 par défaut sans déclencher de blocage.
        self.load_selected_scenario(self._current_scenario.scenario_id, show_notice=False)

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TNotebook.Tab", padding=(14, 7), font=("Segoe UI", 10, "bold"))
        style.configure("Treeview", rowheight=24, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground="#1E293B")

    def _build_header(self) -> None:
        header = tk.Frame(self, bg="#0F172A", padx=18, pady=12)
        header.pack(fill="x")

        title_lbl = tk.Label(
            header,
            text="P4 – Silent Execution  |  Simulation d'un rançongiciel",
            font=("Segoe UI", 15, "bold"),
            bg="#0F172A",
            fg="#F8FAFC",
        )
        title_lbl.pack(side="left")

        badge_lbl = tk.Label(
            header,
            text="ENVIRONNEMENT FICTIF & EN MÉMOIRE",
            font=("Segoe UI", 9, "bold"),
            bg="#166534",
            fg="#DCFCE7",
            padx=10,
            pady=4,
        )
        badge_lbl.pack(side="right")

    def _build_notebook(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(10, 4))

        self.home_tab = ttk.Frame(self.notebook, padding=18)
        self.calculator_tab = ttk.Frame(self.notebook)
        self.simulation_tab = ttk.Frame(self.notebook, padding=12)
        self.dashboard_tab = ttk.Frame(self.notebook)
        self.log_tab = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.home_tab, text="Accueil")
        self.notebook.add(self.calculator_tab, text="Calculatrice")
        self.notebook.add(self.simulation_tab, text="Simulation")
        self.notebook.add(self.dashboard_tab, text="Tableau de bord")
        self.notebook.add(self.log_tab, text="Journal")

        self._build_home_tab()
        self._build_calculator_tab()
        self._build_simulation_tab()
        self._build_dashboard_tab()
        self._build_log_tab()

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self, bg="#E2E8F0", padx=12, pady=5)
        bar.pack(fill="x", side="bottom")
        tk.Label(
            bar,
            textvariable=self._status_bar_var,
            bg="#E2E8F0",
            fg="#1E293B",
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(side="left")
        tk.Label(
            bar,
            text="3LI – ESSTHS | 2026/2027",
            bg="#E2E8F0",
            fg="#475569",
            font=("Segoe UI", 9),
            anchor="e",
        ).pack(side="right")

    def _build_home_tab(self) -> None:
        tab = self.home_tab
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

        intro_box = tk.Frame(tab, bg="#EFF6FF", highlightbackground="#2563EB", highlightthickness=1, padx=18, pady=16)
        intro_box.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

        tk.Label(
            intro_box,
            text="Bienvenue dans P4 – Silent Execution",
            font=("Segoe UI", 16, "bold"),
            bg="#EFF6FF",
            fg="#1E3A8A",
        ).pack(anchor="w")
        tk.Label(
            intro_box,
            text=(
                "Application Python pédagogique permettant de rejouer un incident de type rançongiciel "
                "à partir d'une calculatrice sécurisée (sans eval()), d'un profil navigateur fictif "
                "et d'un registre de fichiers entièrement en mémoire.\n"
                "Aucun vrai fichier, aucun navigateur réel et aucune donnée personnelle ne sont consultés ou modifiés."
            ),
            font=("Segoe UI", 10),
            bg="#EFF6FF",
            fg="#1E293B",
            justify="left",
            wraplength=980,
        ).pack(anchor="w", pady=(8, 0))

        # Carte gauche : scénarios prêts à l'emploi.
        sc_frame = ttk.LabelFrame(tab, text=" Scénarios de démonstration ", padding=14)
        sc_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))
        sc_frame.columnconfigure(0, weight=1)

        for idx, scenario in enumerate(self._scenarios):
            card = ttk.Frame(sc_frame, padding=(0, 6))
            card.grid(row=idx * 2, column=0, sticky="ew")
            card.columnconfigure(0, weight=1)
            ttk.Label(card, text=scenario.title, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
            ttk.Label(
                card,
                text=scenario.description,
                wraplength=440,
                foreground="#475569",
                justify="left",
            ).grid(row=1, column=0, sticky="w", pady=(2, 4))
            ttk.Button(
                card,
                text="Charger ce scénario",
                command=lambda sid=scenario.scenario_id: self._quick_load_and_open(sid),
            ).grid(row=2, column=0, sticky="w")
            if idx < len(self._scenarios) - 1:
                ttk.Separator(sc_frame, orient="horizontal").grid(row=idx * 2 + 1, column=0, sticky="ew", pady=4)

        # Carte droite : guide de démonstration rapide.
        guide_frame = ttk.LabelFrame(tab, text=" Guide rapide de démonstration ", padding=14)
        guide_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))

        steps_text = (
            "1. Chargez un scénario (Scénario 1, Scénario 2 ou Cas obligatoire F01).\n\n"
            "2. Ouvrez l'onglet « Calculatrice », effectuez un calcul réel "
            "(ex. 12 × 5 = 60), puis cliquez sur « Déclencher la simulation ».\n\n"
            "3. Inspectez l'onglet « Simulation » : testez les boutons Arrêter, "
            "Tenter blocage sur ID (répété sur F01) et Restaurer tout.\n\n"
            "4. Vérifiez l'onglet « Tableau de bord » : le compteur des fichiers bloqués "
            "compte les fichiers distincts, jamais le nombre de tentatives.\n\n"
            "5. Ouvrez l'onglet « Journal », filtrez par exemple sur F01, et exportez "
            "les preuves horodatées en JSON ou CSV."
        )
        ttk.Label(
            guide_frame,
            text=steps_text,
            wraplength=420,
            justify="left",
            font=("Segoe UI", 10),
        ).pack(anchor="w")

        nav_frame = ttk.Frame(guide_frame)
        nav_frame.pack(anchor="w", pady=(16, 0))
        ttk.Button(
            nav_frame,
            text="Aller à la calculatrice",
            command=lambda: self.notebook.select(self.calculator_tab),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            nav_frame,
            text="Ouvrir le tableau de bord",
            command=lambda: self.notebook.select(self.dashboard_tab),
        ).pack(side="left")

    def _build_calculator_tab(self) -> None:
        self.calculator_panel = CalculatorPanel(
            self.calculator_tab,
            on_trigger_simulation=self.trigger_from_calculator,
            on_expression_evaluated=self._on_calculator_expression,
        )
        self.calculator_panel.pack(fill="both", expand=True)

    def _build_simulation_tab(self) -> None:
        tab = self.simulation_tab
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(3, weight=1)

        # Sélection de scénario.
        top_box = ttk.LabelFrame(tab, text=" Sélection du scénario ", padding=10)
        top_box.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top_box.columnconfigure(1, weight=1)

        ttk.Label(top_box, text="Scénario :").grid(row=0, column=0, padx=(0, 8), sticky="w")
        combo = ttk.Combobox(
            top_box,
            textvariable=self._scenario_choice_var,
            values=[sc.title for sc in self._scenarios],
            state="readonly",
        )
        combo.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        combo.bind("<<ComboboxSelected>>", self._on_scenario_combo_changed)

        ttk.Button(
            top_box,
            text="Charger / Réinitialiser",
            command=self._reload_current_combo_scenario,
        ).grid(row=0, column=2, sticky="e")

        ttk.Label(
            top_box,
            textvariable=self._scenario_desc_var,
            foreground="#475569",
            wraplength=980,
            justify="left",
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 0))

        # Barre de commandes principales.
        actions_box = ttk.LabelFrame(tab, text=" Contrôles de la simulation ", padding=10)
        actions_box.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        tk.Button(
            actions_box,
            text="Lancer la simulation",
            command=lambda: self.run_current_scenario(trigger_source="espace_simulation"),
            bg="#DC2626",
            fg="#FFFFFF",
            activebackground="#B91C1C",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            actions_box,
            text="Lire le profil fictif",
            command=self.read_profile_action,
        ).pack(side="left", padx=4)

        ttk.Button(
            actions_box,
            text="Bloquer tous les disponibles",
            command=self.lock_all_available_action,
        ).pack(side="left", padx=4)

        tk.Button(
            actions_box,
            text="Arrêter",
            command=self.stop_action,
            bg="#D97706",
            fg="#FFFFFF",
            activebackground="#B45309",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=6)

        tk.Button(
            actions_box,
            text="Restaurer tout",
            command=self.restore_all_action,
            bg="#16A34A",
            fg="#FFFFFF",
            activebackground="#15803D",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=4)

        # Contrôle unitaire par ID (idéal pour tester F01 x2 ou F99 en direct).
        manual_box = ttk.LabelFrame(
            tab,
            text=" Action ciblée sur un identifiant fictif (ex. F01, F99) ",
            padding=10,
        )
        manual_box.grid(row=2, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(manual_box, text="Identifiant fictif :").pack(side="left", padx=(0, 6))
        ttk.Entry(manual_box, textvariable=self._target_id_var, width=14).pack(side="left", padx=(0, 8))
        ttk.Button(
            manual_box,
            text="Tenter blocage sur ID",
            command=self.attempt_lock_target_action,
        ).pack(side="left", padx=4)
        ttk.Button(
            manual_box,
            text="Restaurer ID",
            command=self.restore_target_action,
        ).pack(side="left", padx=4)

        # Deux tableaux côte à côte : profil navigateur et registre fictif.
        tables = ttk.Panedwindow(tab, orient="vertical")
        tables.grid(row=3, column=0, sticky="nsew")

        profile_frame = ttk.LabelFrame(tables, text=" Profil navigateur fictif ", padding=8)
        profile_frame.columnconfigure(0, weight=1)
        profile_frame.rowconfigure(0, weight=1)
        p_cols = ("categorie", "presente", "statut", "entrees", "observation")
        self.profile_tree = ttk.Treeview(profile_frame, columns=p_cols, show="headings", height=5)
        for col, title, width in (
            ("categorie", "Catégorie", 130),
            ("presente", "Présente", 80),
            ("statut", "Statut", 90),
            ("entrees", "Entrées traitées", 110),
            ("observation", "Observation", 520),
        ):
            self.profile_tree.heading(col, text=title)
            self.profile_tree.column(col, width=width, anchor="w" if col in ("categorie", "observation") else "center")
        self.profile_tree.tag_configure("missing", background="#FEE2E2", foreground="#991B1B")
        self.profile_tree.tag_configure("empty", background="#FEF3C7", foreground="#92400E")
        self.profile_tree.tag_configure("ok", background="#F0FDF4", foreground="#166534")
        self.profile_tree.grid(row=0, column=0, sticky="nsew")
        tables.add(profile_frame, weight=1)

        registry_frame = ttk.LabelFrame(tables, text=" Registre des fichiers fictifs en mémoire ", padding=8)
        registry_frame.columnconfigure(0, weight=1)
        registry_frame.rowconfigure(0, weight=1)
        r_cols = ("id", "nom", "categorie", "taille", "initial", "actuel", "tentatives", "chgts")
        self.registry_tree = ttk.Treeview(registry_frame, columns=r_cols, show="headings", height=7)
        for col, title, width in (
            ("id", "ID", 70),
            ("nom", "Nom fictif", 220),
            ("categorie", "Catégorie", 110),
            ("taille", "Taille (Ko)", 90),
            ("initial", "État initial", 100),
            ("actuel", "État actuel", 100),
            ("tentatives", "Tentatives", 90),
            ("chgts", "Chgts réels", 90),
        ):
            self.registry_tree.heading(col, text=title)
            self.registry_tree.column(col, width=width, anchor="w" if col in ("nom", "categorie") else "center")
        self.registry_tree.tag_configure("available", background="#F0FDF4", foreground="#166534")
        self.registry_tree.tag_configure("locked", background="#FEE2E2", foreground="#991B1B")

        r_scroll = ttk.Scrollbar(registry_frame, orient="vertical", command=self.registry_tree.yview)
        self.registry_tree.configure(yscrollcommand=r_scroll.set)
        self.registry_tree.grid(row=0, column=0, sticky="nsew")
        r_scroll.grid(row=0, column=1, sticky="ns")
        tables.add(registry_frame, weight=2)

    def _build_dashboard_tab(self) -> None:
        self.dashboard_panel = DashboardPanel(self.dashboard_tab)
        self.dashboard_panel.pack(fill="both", expand=True)

    def _build_log_tab(self) -> None:
        tab = self.log_tab
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(tab)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(toolbar, text="Filtrer (ID / action / texte) :").pack(side="left", padx=(0, 6))
        filter_entry = ttk.Entry(toolbar, textvariable=self._log_filter_var, width=26)
        filter_entry.pack(side="left", padx=(0, 6))
        filter_entry.bind("<KeyRelease>", lambda _event: self.refresh_log_view())

        ttk.Button(toolbar, text="Effacer filtre", command=self._clear_log_filter).pack(side="left", padx=(0, 12))
        ttk.Button(toolbar, text="Exporter JSON", command=self.export_json_dialog).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Exporter CSV", command=self.export_csv_dialog).pack(side="right")

        log_frame = ttk.Frame(tab)
        log_frame.grid(row=1, column=0, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        l_cols = ("id", "heure", "action", "cible", "avant", "apres", "chgt", "resultat", "details")
        self.log_tree = ttk.Treeview(log_frame, columns=l_cols, show="headings")
        for col, title, width in (
            ("id", "#", 45),
            ("heure", "Horodatage", 155),
            ("action", "Action", 170),
            ("cible", "ID / Cible", 110),
            ("avant", "Avant", 85),
            ("apres", "Après", 85),
            ("chgt", "Chgt réel", 75),
            ("resultat", "Résultat", 130),
            ("details", "Détails", 320),
        ):
            self.log_tree.heading(col, text=title)
            self.log_tree.column(col, width=width, anchor="w" if col in ("action", "details") else "center")

        self.log_tree.tag_configure("changed_lock", background="#FEE2E2", foreground="#991B1B")
        self.log_tree.tag_configure("changed_restore", background="#DCFCE7", foreground="#166534")
        self.log_tree.tag_configure("ignored", background="#FEF3C7", foreground="#92400E")
        self.log_tree.tag_configure("missing", background="#FDE68A", foreground="#78350F")

        y_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_tree.yview)
        x_scroll = ttk.Scrollbar(log_frame, orient="horizontal", command=self.log_tree.xview)
        self.log_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.log_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        ttk.Label(tab, textvariable=self._log_summary_var, foreground="#334155").grid(
            row=2, column=0, sticky="w", pady=(8, 0)
        )

    # ------------------------------------------------------------------ Actions

    def _quick_load_and_open(self, scenario_id: str) -> None:
        self.load_selected_scenario(scenario_id)
        self.notebook.select(self.simulation_tab)

    def _on_scenario_combo_changed(self, _event: object) -> None:
        selected = self._scenario_map.get(self._scenario_choice_var.get())
        if selected is not None:
            self.load_selected_scenario(selected.scenario_id)

    def _reload_current_combo_scenario(self) -> None:
        selected = self._scenario_map.get(self._scenario_choice_var.get())
        if selected is not None:
            self.load_selected_scenario(selected.scenario_id)

    def load_selected_scenario(self, scenario_id: str, show_notice: bool = True) -> None:
        """Charge un scénario dans le moteur et remet l'interface à son état initial."""
        scenario = get_scenario(scenario_id)
        self._current_scenario = scenario
        self._scenario_choice_var.set(scenario.title)
        self._scenario_desc_var.set(scenario.description)
        self._target_id_var.set(scenario.files[0]["file_id"] if scenario.files else "F01")

        load_scenario_into_engine(self.engine, scenario.scenario_id)
        self.calculator_panel.show_incident_result(
            f"Scénario chargé : {scenario.title}\n"
            f"Fichiers fictifs initiaux : {len(scenario.files)}\n"
            "Cliquez sur le bouton rouge ci-dessus pour déclencher la simulation."
        )
        self.refresh_all()
        if show_notice:
            self._status_bar_var.set(f"Scénario chargé : {scenario.title}")

    def _on_calculator_expression(self, expression: str, formatted_result: str) -> None:
        self._status_bar_var.set(f"Calculatrice : {expression} = {formatted_result}")

    def _format_incident_summary(self, source: str) -> str:
        stats = self.engine.get_stats()
        missing = ", ".join(stats.missing_categories) if stats.missing_categories else "aucune"
        return (
            f"=== Résultat de la simulation ({source}) ===\n"
            f"Scénario : {stats.scenario_name}\n"
            f"Entrées profil traitées : {stats.profile_entries_processed}\n"
            f"Catégorie(s) absente(s) : {missing}\n"
            f"Fichiers disponibles : {stats.available_files} / {stats.total_files}\n"
            f"Fichiers bloqués (distincts) : {stats.locked_files}\n"
            f"Tentatives de blocage : {stats.lock_attempts}\n"
            f"Changements d'état réels : {stats.real_state_changes}\n"
            f"Restauration initiale : {'OUI' if stats.all_restored_to_initial else 'NON (en attente)'}\n\n"
            "Consultez « Tableau de bord » et « Journal » pour les preuves."
        )

    def trigger_from_calculator(self) -> str:
        """Déclenche la simulation du scénario actif depuis la calculatrice."""
        self.run_current_scenario(trigger_source="calculatrice")
        return self._format_incident_summary("calculatrice")

    def run_current_scenario(self, trigger_source: str = "espace_simulation") -> None:
        """Exécute la séquence du scénario actif sans auto-restauration immédiate."""
        self.engine.run_incident_sequence(
            file_ids_to_lock=self._current_scenario.lock_sequence,
            auto_restore=False,
            trigger_source=trigger_source,
        )
        summary = self._format_incident_summary(trigger_source)
        self.calculator_panel.show_incident_result(summary)
        self.refresh_all()
        stats = self.engine.get_stats()
        self._status_bar_var.set(
            f"Incident simulé ({trigger_source}) : {stats.locked_files} bloqué(s) distinct(s) | "
            f"{stats.lock_attempts} tentative(s) | {stats.real_state_changes} changement(s) réel(s)."
        )

    def read_profile_action(self) -> None:
        report = self.engine.read_browser_profile()
        self.refresh_all()
        self._status_bar_var.set(
            f"Profil lu : {report.total_entries_processed} entrée(s) traitée(s), "
            f"{len(report.missing_categories)} catégorie(s) absente(s)."
        )

    def lock_all_available_action(self) -> None:
        results = self.engine.lock_all_available()
        self.refresh_all()
        changed = sum(1 for r in results if r.state_changed)
        self._status_bar_var.set(f"Blocage des disponibles terminé : {changed} fichier(s) bloqué(s).")

    def attempt_lock_target_action(self) -> None:
        target_id = self._target_id_var.get().strip()
        if not target_id:
            self._status_bar_var.set("Veuillez saisir un identifiant fictif (ex. F01).")
            return
        result = self.engine.attempt_lock(target_id)
        self.refresh_all()
        self._status_bar_var.set(result.message)

    def restore_target_action(self) -> None:
        target_id = self._target_id_var.get().strip()
        if not target_id:
            self._status_bar_var.set("Veuillez saisir un identifiant fictif (ex. F01).")
            return
        result = self.engine.restore_file(target_id)
        self.refresh_all()
        self._status_bar_var.set(result.message)

    def stop_action(self) -> None:
        self.engine.stop("Arrêt demandé depuis l'interface graphique.")
        self.refresh_all()
        self._status_bar_var.set("Simulation arrêtée (la restauration reste disponible).")

    def restore_all_action(self) -> None:
        results = self.engine.restore_all()
        self.calculator_panel.show_incident_result(self._format_incident_summary("restauration"))
        self.refresh_all()
        self._status_bar_var.set(
            f"Restauration terminée : {len(results)} fichier(s) ramené(s) à l'état initial."
        )

    def _clear_log_filter(self) -> None:
        self._log_filter_var.set("")
        self.refresh_log_view()

    def export_json_dialog(self) -> None:
        EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        default_name = f"journal_p4_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        path = filedialog.asksaveasfilename(
            title="Exporter le journal en JSON",
            initialdir=str(EXPORTS_DIR),
            initialfile=default_name,
            defaultextension=".json",
            filetypes=[("Fichiers JSON", "*.json"), ("Tous les fichiers", "*.*")],
        )
        if not path:
            return
        saved = self.engine.logger.export_json(path)
        self._status_bar_var.set(f"Journal exporté en JSON : {saved}")
        messagebox.showinfo("Export réussi", f"Le journal a été exporté vers :\n{saved}")

    def export_csv_dialog(self) -> None:
        EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        default_name = f"journal_p4_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path = filedialog.asksaveasfilename(
            title="Exporter le journal en CSV",
            initialdir=str(EXPORTS_DIR),
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("Fichiers CSV", "*.csv"), ("Tous les fichiers", "*.*")],
        )
        if not path:
            return
        saved = self.engine.logger.export_csv(path)
        self._status_bar_var.set(f"Journal exporté en CSV : {saved}")
        messagebox.showinfo("Export réussi", f"Le journal a été exporté vers :\n{saved}")

    # ------------------------------------------------------------ Rafraîchissement

    def refresh_all(self) -> None:
        """Synchronise le profil, le registre, le tableau de bord et le journal."""
        self.refresh_profile_view()
        self.refresh_registry_view()
        stats = self.engine.get_stats()
        self.dashboard_panel.update_stats(
            stats=stats,
            initial_stats=self.engine.initial_stats,
            logger_state_changes=self.engine.logger.count_state_changes(),
        )
        self.refresh_log_view()

    def refresh_profile_view(self) -> None:
        for row_id in self.profile_tree.get_children():
            self.profile_tree.delete(row_id)

        report = self.engine.last_profile_report
        if report is None:
            self.profile_tree.insert(
                "",
                tk.END,
                values=("(non lu)", "-", "en attente", 0, "Lancez la simulation ou cliquez sur « Lire le profil fictif »."),
            )
            return

        for cat in report.categories:
            if cat.status == STATUS_MISSING:
                tag = "missing"
            elif cat.status == STATUS_EMPTY:
                tag = "empty"
            else:
                tag = "ok"
            self.profile_tree.insert(
                "",
                tk.END,
                values=(
                    cat.category,
                    "oui" if cat.present else "non",
                    cat.status,
                    cat.entries_processed,
                    cat.message,
                ),
                tags=(tag,),
            )

    def refresh_registry_view(self) -> None:
        for row_id in self.registry_tree.get_children():
            self.registry_tree.delete(row_id)

        for record in self.engine.registry.list_files():
            tag = "locked" if record.state == STATE_LOCKED else "available"
            self.registry_tree.insert(
                "",
                tk.END,
                values=(
                    record.file_id,
                    record.name,
                    record.category,
                    record.size_kb,
                    record.initial_state,
                    record.state,
                    record.lock_attempts,
                    record.real_state_changes,
                ),
                tags=(tag,),
            )

    def refresh_log_view(self) -> None:
        for row_id in self.log_tree.get_children():
            self.log_tree.delete(row_id)

        needle = self._log_filter_var.get().strip().lower()
        entries = self.engine.logger.entries
        shown = 0

        for entry in entries:
            if needle:
                haystack = (
                    f"{entry.action} {entry.target_id} {entry.result} {entry.details}"
                ).lower()
                if needle not in haystack:
                    continue

            shown += 1
            if entry.action == "FICHIER_BLOQUE":
                tag = "changed_lock"
            elif entry.action == "FICHIER_RESTAURE":
                tag = "changed_restore"
            elif entry.action in ("BLOCAGE_IGNORE", "BLOCAGE_INTROUVABLE", "RESTAURATION_INTROUVABLE", "ACTION_IGNOREE"):
                tag = "ignored"
            elif entry.action == "CATEGORIE_ABSENTE":
                tag = "missing"
            else:
                tag = ""

            self.log_tree.insert(
                "",
                tk.END,
                values=(
                    f"{entry.id:03d}",
                    entry.timestamp,
                    entry.action,
                    entry.target_id,
                    entry.state_before or "-",
                    entry.state_after or "-",
                    "OUI" if entry.state_changed else "non",
                    entry.result,
                    entry.details,
                ),
                tags=(tag,) if tag else (),
            )

        self._log_summary_var.set(
            f"Affichés : {shown} / {len(entries)} événement(s) | "
            f"Changements d'état réels dans le journal : {self.engine.logger.count_state_changes()}"
        )


def main() -> None:
    """Lance l'application graphique P4 – Silent Execution."""
    app = SilentExecutionApp()
    app.mainloop()


if __name__ == "__main__":
    main()

"""Calculatrice sécurisée (sans ``eval()``) pour P4 – Silent Execution.

L'évaluation arithmétique passe par l'analyseur AST de la bibliothèque standard
avec une liste blanche stricte d'opérateurs : aucune exécution de code arbitraire
(ex. ``__import__``, appels de fonctions, accès aux attributs) n'est possible.
Le panneau Tkinter ``CalculatorPanel`` permet également de déclencher la
simulation fictive et d'afficher le résumé de l'incident directement dans son
interface.
"""

from __future__ import annotations

import ast
import math
import operator
import tkinter as tk
from tkinter import ttk
from typing import Callable


MAX_EXPRESSION_LENGTH = 100
MAX_EXPONENT = 1000


class CalculatorError(ValueError):
    """Erreur levée lorsqu'une expression arithmétique est invalide ou interdite."""


_BINARY_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _normalize_expression(expression: str) -> str:
    """Remplace les symboles typographiques usuels par les opérateurs Python."""
    return (
        expression.strip()
        .replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace(",", ".")
    )


def _eval_node(node: ast.AST) -> int | float:
    """Évalue récursivement un nœud AST autorisé."""
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant):
        # En Python, bool hérite de int : on l'exclut explicitement.
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise CalculatorError("Seuls les nombres entiers ou décimaux sont autorisés.")
        if not math.isfinite(node.value):
            raise CalculatorError("Nombre non fini non autorisé.")
        return node.value

    if isinstance(node, ast.UnaryOp):
        op_func = _UNARY_OPS.get(type(node.op))
        if op_func is None:
            raise CalculatorError("Opérateur unaire non autorisé.")
        result = op_func(_eval_node(node.operand))
        return result

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        op_func = _BINARY_OPS.get(op_type)
        if op_func is None:
            raise CalculatorError("Opérateur binaire non autorisé.")

        left = _eval_node(node.left)
        right = _eval_node(node.right)

        if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise CalculatorError("Division par zéro impossible.")

        if op_type is ast.Pow:
            if abs(right) > MAX_EXPONENT:
                raise CalculatorError(f"Exposant trop grand (limite : {MAX_EXPONENT}).")
            if abs(left) > 1e6 and right > 10:
                raise CalculatorError("Puissance trop grande : risque de dépassement.")

        try:
            result = op_func(left, right)
        except OverflowError as exc:
            raise CalculatorError("Dépassement de capacité numérique.") from exc
        except ZeroDivisionError as exc:
            raise CalculatorError("Division par zéro impossible.") from exc

        if isinstance(result, float) and not math.isfinite(result):
            raise CalculatorError("Résultat numérique non fini.")
        return result

    raise CalculatorError("Expression non autorisée (fonction, variable ou syntaxe interdite).")


def safe_evaluate(expression: str) -> int | float:
    """Évalue une expression arithmétique de manière sécurisée sans ``eval()``."""
    normalized = _normalize_expression(expression)
    if not normalized:
        raise CalculatorError("Veuillez saisir une expression.")
    if len(normalized) > MAX_EXPRESSION_LENGTH:
        raise CalculatorError(
            f"Expression trop longue (maximum {MAX_EXPRESSION_LENGTH} caractères)."
        )

    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as exc:
        raise CalculatorError("Syntaxe arithmétique invalide.") from exc

    return _eval_node(tree)


def format_result(value: int | float) -> str:
    """Formate proprement le résultat (ex. ``6.0 -> '6'``, ``0.1+0.2 -> '0.3'``)."""
    if isinstance(value, int):
        return str(value)
    if value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.12g}"


class CalculatorPanel(ttk.Frame):
    """Widget Tkinter combinant la calculatrice et le déclencheur de simulation."""

    def __init__(
        self,
        master: tk.Misc,
        on_trigger_simulation: Callable[[], str] | None = None,
        on_expression_evaluated: Callable[[str, str], None] | None = None,
    ) -> None:
        super().__init__(master, padding=14)
        self._on_trigger_simulation = on_trigger_simulation
        self._on_expression_evaluated = on_expression_evaluated
        self._expr_var = tk.StringVar(value="")
        self._result_var = tk.StringVar(value="0")
        self._status_var = tk.StringVar(value="Prêt — Évaluation sécurisée par AST (sans eval()).")
        self._history: list[str] = []

        self._build_ui()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        # Colonne gauche : calculatrice fonctionnelle.
        calc_frame = ttk.LabelFrame(self, text=" Calculatrice Python sécurisée ", padding=12)
        calc_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        for col in range(4):
            calc_frame.columnconfigure(col, weight=1)

        display_box = tk.Frame(calc_frame, bg="#0F172A", padx=12, pady=10, relief="flat")
        display_box.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 10))
        display_box.columnconfigure(0, weight=1)

        self._entry = tk.Entry(
            display_box,
            textvariable=self._expr_var,
            font=("Consolas", 13),
            bg="#0F172A",
            fg="#CBD5E1",
            insertbackground="#38BDF8",
            relief="flat",
            justify="right",
        )
        self._entry.grid(row=0, column=0, sticky="ew")
        self._entry.bind("<Return>", lambda _event: self.evaluate())
        self._entry.bind("<Escape>", lambda _event: self.clear())

        result_label = tk.Label(
            display_box,
            textvariable=self._result_var,
            font=("Segoe UI", 22, "bold"),
            bg="#0F172A",
            fg="#F8FAFC",
            anchor="e",
        )
        result_label.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        buttons = [
            ("C", 1, 0, self.clear),
            ("⌫", 1, 1, self.backspace),
            ("(", 1, 2, lambda: self.append_token("(")),
            (")", 1, 3, lambda: self.append_token(")")),
            ("7", 2, 0, lambda: self.append_token("7")),
            ("8", 2, 1, lambda: self.append_token("8")),
            ("9", 2, 2, lambda: self.append_token("9")),
            ("÷", 2, 3, lambda: self.append_token("÷")),
            ("4", 3, 0, lambda: self.append_token("4")),
            ("5", 3, 1, lambda: self.append_token("5")),
            ("6", 3, 2, lambda: self.append_token("6")),
            ("×", 3, 3, lambda: self.append_token("×")),
            ("1", 4, 0, lambda: self.append_token("1")),
            ("2", 4, 1, lambda: self.append_token("2")),
            ("3", 4, 2, lambda: self.append_token("3")),
            ("−", 4, 3, lambda: self.append_token("−")),
            ("%", 5, 0, lambda: self.append_token("%")),
            ("0", 5, 1, lambda: self.append_token("0")),
            (".", 5, 2, lambda: self.append_token(".")),
            ("+", 5, 3, lambda: self.append_token("+")),
        ]

        for label, row, col, command in buttons:
            btn = ttk.Button(calc_frame, text=label, command=command)
            btn.grid(row=row, column=col, sticky="nsew", padx=3, pady=3, ipady=6)

        equals_btn = tk.Button(
            calc_frame,
            text="=",
            command=self.evaluate,
            font=("Segoe UI", 12, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
        )
        equals_btn.grid(row=6, column=0, columnspan=4, sticky="ew", padx=3, pady=(6, 4), ipady=6)

        ttk.Label(calc_frame, textvariable=self._status_var, foreground="#475569").grid(
            row=7, column=0, columnspan=4, sticky="w", pady=(4, 0)
        )

        # Colonne droite : historique + déclencheur de simulation P4.
        side_frame = ttk.Frame(self)
        side_frame.grid(row=0, column=1, sticky="nsew")
        side_frame.columnconfigure(0, weight=1)
        side_frame.rowconfigure(1, weight=1)

        history_box = ttk.LabelFrame(side_frame, text=" Historique des calculs ", padding=8)
        history_box.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        history_box.columnconfigure(0, weight=1)

        self._history_list = tk.Listbox(
            history_box,
            height=6,
            font=("Consolas", 10),
            relief="flat",
            bg="#F8FAFC",
            fg="#0F172A",
        )
        self._history_list.grid(row=0, column=0, sticky="ew")

        incident_box = ttk.LabelFrame(
            side_frame,
            text=" Déclenchement de la simulation (P4) ",
            padding=10,
        )
        incident_box.grid(row=1, column=0, sticky="nsew")
        incident_box.columnconfigure(0, weight=1)
        incident_box.rowconfigure(2, weight=1)

        ttk.Label(
            incident_box,
            text=(
                "Simulation pédagogique 100 % fictive et en mémoire.\n"
                "Aucun vrai fichier ni aucune donnée personnelle n'est touché."
            ),
            wraplength=280,
            justify="left",
            foreground="#334155",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self._trigger_btn = tk.Button(
            incident_box,
            text="Déclencher la simulation depuis la calculatrice",
            command=self._handle_trigger,
            font=("Segoe UI", 10, "bold"),
            bg="#DC2626",
            fg="#FFFFFF",
            activebackground="#B91C1C",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            wraplength=260,
        )
        self._trigger_btn.grid(row=1, column=0, sticky="ew", ipady=8, pady=(0, 10))

        self._incident_text = tk.Text(
            incident_box,
            height=10,
            wrap="word",
            font=("Consolas", 9),
            bg="#0F172A",
            fg="#E2E8F0",
            relief="flat",
            padx=8,
            pady=8,
            state="disabled",
        )
        self._incident_text.grid(row=2, column=0, sticky="nsew")
        self.show_incident_result("Aucun incident simulé pour le moment.")

    def append_token(self, token: str) -> None:
        """Ajoute un caractère ou opérateur à l'expression en cours."""
        self._expr_var.set(self._expr_var.get() + token)

    def backspace(self) -> None:
        """Supprime le dernier caractère saisi."""
        current = self._expr_var.get()
        self._expr_var.set(current[:-1])

    def clear(self) -> None:
        """Réinitialise l'expression et l'affichage du résultat."""
        self._expr_var.set("")
        self._result_var.set("0")
        self._status_var.set("Affichage réinitialisé.")

    def evaluate(self) -> str | None:
        """Évalue l'expression saisie et met à jour l'historique."""
        expression = self._expr_var.get().strip()
        try:
            value = safe_evaluate(expression)
        except CalculatorError as exc:
            self._result_var.set("Erreur")
            self._status_var.set(str(exc))
            return None

        formatted = format_result(value)
        self._result_var.set(formatted)
        self._status_var.set(f"Calcul réussi : {expression} = {formatted}")
        self._history.insert(0, f"{expression} = {formatted}")
        self._history = self._history[:12]
        self._refresh_history()

        if self._on_expression_evaluated is not None:
            self._on_expression_evaluated(expression, formatted)
        return formatted

    def _refresh_history(self) -> None:
        self._history_list.delete(0, tk.END)
        for item in self._history:
            self._history_list.insert(tk.END, item)

    def _handle_trigger(self) -> None:
        if self._on_trigger_simulation is None:
            self.show_incident_result(
                "Mode autonome : lancez main.py pour exécuter la simulation complète."
            )
            return
        summary = self._on_trigger_simulation()
        self.show_incident_result(summary)

    def show_incident_result(self, summary: str) -> None:
        """Affiche le compte-rendu de l'incident simulé dans la calculatrice."""
        self._incident_text.configure(state="normal")
        self._incident_text.delete("1.0", tk.END)
        self._incident_text.insert(tk.END, summary)
        self._incident_text.configure(state="disabled")


def _run_standalone() -> None:
    """Permet de tester la calculatrice seule via ``python calculator.py``."""
    root = tk.Tk()
    root.title("P4 Silent Execution — Calculatrice (test autonome)")
    root.geometry("760x480")
    panel = CalculatorPanel(root)
    panel.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    _run_standalone()

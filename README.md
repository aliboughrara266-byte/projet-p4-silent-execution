# Projet P4 – Silent Execution

**Simulation pédagogique d’un rançongiciel en Python (données 100 % fictives et en mémoire)**

- **Formation** : 3LI – ESSTHS (année universitaire 2026/2027)
- **Cours** : Sécurité Informatique (responsable : Ala Eddine KHARRAT)
- **Modalité** : Travail individuel
- **Date limite** : 28 décembre 2026 à 23 h 59 (heure de Tunis)

---

## 1. Présentation et objectifs

**Silent Execution (P4)** est une application interactive Python/Tkinter permettant de comprendre et d'auditer les effets d'un incident de type rançongiciel **sans aucun malware réel ni accès aux vrais fichiers**.

L'application repose sur trois composants entièrement simulés :

1. **Un profil navigateur fictif en mémoire** contenant des identifiants, des cookies et un historique inventés (domaines réservés RFC 2606 : `.example.test`, `example.com`).
2. **Un registre de fichiers fictifs en mémoire** gérant des identifiants uniques (`F01`, `F02`, ...) et deux états : `disponible` et `bloqué`.
3. **Une calculatrice Python fonctionnelle et sécurisée** permettant de déclencher la simulation à la demande et d'afficher le résumé de l'incident.

### Garanties de sécurité

- Aucun vrai fichier n'est lu, chiffré, déplacé ou bloqué.
- Aucun profil navigateur réel (Chrome, Firefox, Edge) n'est consulté.
- Les modules cœur (`browser_profile.py`, `file_registry.py`, `simulation.py`, `scenarios.py`, `calculator.py`) n'importent **ni** `os`, `shutil`, `sqlite3`, `socket`, `subprocess`, `urllib`, `http`, `pathlib`, **ni** n'appellent `eval()`, `exec()` ou `open()` (garantie vérifiée par test statique AST).
- L'écriture sur disque n'intervient **que** lors d'un export explicite du journal simulé en JSON ou CSV.
- La calculatrice remplace `eval()` par un évaluateur AST à liste blanche stricte (`ast.parse(..., mode="eval")`).

---

## 2. Technologies utilisées

- **Python 3** (testé avec Python `3.15.0`)
- **Tkinter / ttk** (testé avec Tcl/Tk `9.0`) pour l'interface graphique et le graphique en barres natif (`tk.Canvas`)
- **Bibliothèque standard uniquement** : `ast`, `copy`, `csv`, `dataclasses`, `datetime`, `json`, `math`, `operator`, `pathlib`, `typing`, `unittest`
- **Formats d'export** : JSON (UTF-8) et CSV (UTF-8 avec BOM `utf-8-sig` compatible Excel)

Aucune installation de paquet externe (`pip`) n'est nécessaire.

---

## 3. Architecture du projet

```text
projet-p4-silent-execution/
├── main.py                              # Point d'entrée et interface graphique (5 onglets)
├── calculator.py                        # Calculatrice sécurisée (AST sans eval()) + déclencheur
├── simulation.py                        # Orchestration de la simulation et calcul des KPI
├── browser_profile.py                   # Profil navigateur fictif + gestion catégorie absente/vide
├── file_registry.py                     # Registre en mémoire (ID unique, états, transitions)
├── event_logger.py                      # Journal horodaté immuable + export JSON / CSV
├── dashboard.py                         # Tableau de bord statistique + Canvas + audit cohérence
├── scenarios.py                         # Scénario 1, Scénario 2 et cas obligatoire F01
├── exports/                             # Exemples de journaux horodatés générés (JSON / CSV)
│   ├── exemple_journal_scenario_1.json
│   ├── exemple_journal_scenario_1.csv
│   ├── exemple_journal_scenario_2.json
│   ├── exemple_journal_scenario_2.csv
│   ├── exemple_journal_f01_validation.json
│   └── exemple_journal_f01_validation.csv
├── tests/                               # Suite automatisée unittest (29 tests)
│   ├── test_event_logger.py
│   ├── test_file_registry.py
│   ├── test_browser_profile.py
│   ├── test_simulation.py
│   ├── test_calculator.py
│   ├── test_dashboard.py
│   └── test_end_to_end_validation.py
├── .gitignore
└── README.md
```

---

## 4. Installation et lancement

### Vérifier les prérequis

```powershell
python --version
python -c "import tkinter; print('Tkinter OK', tkinter.TkVersion)"
```

### Lancer l'application complète

```powershell
python main.py
```

### Lancer la calculatrice seule (mode autonome)

```powershell
python calculator.py
```

### Exécuter tous les tests automatisés (29 tests)

```powershell
python -m unittest discover -s tests -v
```

---

## 5. Fonctionnement de l'interface

L'application comporte 5 onglets :

1. **Accueil** : présentation, rappel de sécurité, chargement rapide des 3 scénarios et guide de démonstration.
2. **Calculatrice** : vraie calculatrice fonctionnelle (boutons + clavier + historique) intégrant le bouton **Déclencher la simulation depuis la calculatrice** et la zone de résultat de l'incident.
3. **Simulation** : sélection du scénario, boutons **Lancer la simulation**, **Lire le profil fictif**, **Bloquer tous les disponibles**, **Arrêter** et **Restaurer tout**, ainsi qu'une zone d'**action ciblée par identifiant** (`F01`, `F99`, etc.) pour tester des cas en direct. Les tableaux affichent l'état du profil fictif et du registre en mémoire.
4. **Tableau de bord** : 5 cartes KPI (**Disponibles**, **Bloqués distincts**, **Restaurés**, **Tentatives de blocage**, **Changements d'état réels**), graphique en barres comparatif (`tk.Canvas`), comparaison **Avant / Après** l'incident et contrôle automatique de cohérence registre/journal.
5. **Journal** : chronologie horodatée consultable avec filtrage instantané (ex. `F01`, `CATEGORIE_ABSENTE`) et export en **JSON** ou **CSV** dans `exports/`.

> **Comportement de sécurité du bouton Arrêter** : arrêter la simulation bloque immédiatement toute nouvelle lecture de profil ou tentative de blocage, tout en **autorisant la restauration** des fichiers déjà bloqués.

---

## 6. Scénarios de démonstration et résultats attendus

| Scénario | Profil navigateur fictif | Fichiers initiaux | Séquence exécutée | Avant restauration | Après restauration |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Scénario 1** (`scenario_1`) | Complet (`identifiants`: 3, `cookies`: 4, `historique`: 5 → **12 entrées**) | `F01`–`F05` (`5` disponibles) | `F01, F02, F03, F04, F05` | `5` bloqués, `0` dispo, `5` tentatives, `5` chgts réels | `0` bloqué, `5` dispo, `5` restaurés, `10` chgts réels |
| **Scénario 2** (`scenario_2`) | `cookies` **absente** (`identifiants`: 3, `cookies`: 0, `historique`: 5 → **8 entrées**) | `F01`–`F03` (`3` disponibles) | `F01, F02, F01, F99, F02` | `2` bloqués distincts, `1` dispo (`F03`), `5` tentatives, `2` chgts réels | `0` bloqué, `3` dispo, `2` restaurés, `4` chgts réels |
| **Cas obligatoire `F01`** (`f01_validation`) | Complet (**12 entrées**) | `F01` (`1` disponible) | `F01, F01` | `1` bloqué distinct, `0` dispo, `2` tentatives, `1` chgt réel | `0` bloqué, `1` dispo, `1` restauré, `2` chgts réels |

---

## 7. Cas de validation obligatoire (`F01`) et analyse critique

Dans un registre contenant uniquement `F01` (`disponible`) :

1. **Tentative de blocage #1 (`F01`)** : `disponible → bloqué` → `1` fichier indisponible distinct, `1` tentative, `1` changement d'état réel.
2. **Tentative de blocage #2 (`F01`)** : `bloqué → bloqué` → **toujours `1` fichier indisponible distinct** (et non `2`), `2` tentatives, `1` changement d'état réel (aucun nouveau changement).
3. **Restauration (`F01`)** : `bloqué → disponible` → `0` fichier indisponible, `1` restauré, `2` changements d'état réels au total.

Extrait réel du journal généré ([exports/exemple_journal_f01_validation.json](exports/exemple_journal_f01_validation.json)) :

```text
[#007] 2026-12-23 17:26:18.190 | FICHIER_BLOQUE        | F01    | SUCCES              | disponible -> bloqué | F01 est passé de 'disponible' à 'bloqué'.
[#008] 2026-12-23 17:26:18.190 | BLOCAGE_IGNORE        | F01    | IGNOREE_DEJA_BLOQUE | bloqué -> bloqué | F01 est déjà bloqué : aucun changement d'état.
[#009] 2026-12-23 17:26:18.190 | FICHIER_RESTAURE      | F01    | SUCCES              | bloqué -> disponible | F01 restauré de 'bloqué' vers 'disponible'.
[#010] 2026-12-23 17:26:18.190 | RESTAURATION_COMPLETE | SYSTEM | SUCCES              | Restauration terminée : 1 fichier(s) ramené(s) à leur état initial.
```

**Invariant vérifié automatiquement** :

```text
disponibles + bloqués_distincts == total_fichiers
changements_reels == blocages_reels + restaurations == total_changements_journal
```

---

## 8. Tests et cas inédit

La suite `tests/` vérifie **29 cas de test** :

- Immuabilité, filtrage et exports JSON/CSV du journal (`test_event_logger.py`).
- Unicité des identifiants, transitions réelles, protection par copie, double blocage `F01` et restauration vers `initial_state` (`test_file_registry.py`).
- Lecture complète, catégorie absente (`None` / clé manquante), catégorie vide (`[]`) et catégorie supplémentaire (`test_browser_profile.py`).
- Orchestration complète des scénarios 1, 2 et `f01_validation`, comportement du bouton **Arrêter** (`test_simulation.py`).
- Calculatrice arithmétique, priorités, division par zéro, limites numériques et blocage de payloads d'injection (`test_calculator.py`).
- Vérification d'audit avant/après et détection d'incohérence registre/journal (`test_dashboard.py`).
- Cas inédit (`identifiants` absent, `historique` vide, catégorie supplémentaire `favoris`, fichier `X02` initialement `bloqué`) et audit statique confirmant l'absence d'accès disque/réseau et d'`eval()` (`test_end_to_end_validation.py`).

---

## 9. Déclaration d'utilisation de l'IA

Conformément aux consignes du cours *Sécurité Informatique* (barème et règles de validation, page 5), j'indique explicitement avoir utilisé une assistance par intelligence artificielle durant la conception et le développement de ce projet :

- **Outils utilisés** :
  - **ChatGPT** pour la structuration initiale du plan de travail et de l'architecture du prompt.
  - **Antigravity (modèle Gemini)** pour l'accompagnement pédagogique étape par étape, l'aide à la rédaction modulaire des fichiers Python/Tkinter, la création des tests unitaires et la rédaction du `README.md`.
- **Rôle et vérification humaine** : l'architecture, le choix de sécurité (évaluateur AST sans `eval()`), la distinction stricte entre fichiers distincts et tentatives de blocage, l'exécution des tests automatisés ainsi que l'explication orale de la démonstration ont été relus, compris et validés localement.

"""
Paramètres centralisés du pipeline.

Pourquoi un fichier de config séparé ?
→ En Talend, tu aurais des "context variables" (dev/prod/test).
  Ici même principe : un seul endroit pour changer les chemins ou
  les règles, sans toucher au code métier.
"""

from pathlib import Path

# Racine du projet (remonte 2 niveaux depuis config/)
ROOT_DIR = Path(__file__).resolve().parent.parent

# --- Données d'entrée ---
DATA_DIR = ROOT_DIR / "data"

INPUT_FILES = {
    "drugs":           DATA_DIR / "drugs.csv",
    "pubmed_csv":      DATA_DIR / "pubmed.csv",
    "pubmed_json":     DATA_DIR / "pubmed.json",
    "clinical_trials": DATA_DIR / "clinical_trials.csv",
}

# --- Sortie ---
OUTPUT_DIR = ROOT_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "drug_graph.json"

# --- Règles métier ---
# Encodage attendu des fichiers source
FILE_ENCODING = "utf-8"

# Formats de dates acceptés (le pipeline les essaie dans l'ordre)
DATE_FORMATS = [
    "%d/%m/%Y",    # 01/01/2020
    "%Y-%m-%d",    # 2020-01-01
    "%d %B %Y",    # 1 January 2020
    "%d %b %Y",    # 27 April 2020 (abrégé)
]

# Format de date normalisé en sortie
DATE_OUTPUT_FORMAT = "%d/%m/%Y"

"""
Pipeline principal : orchestre Extract → Transform → Load.

Analogie Talend :
→ C'est le Job parent (Master Job) qui appelle les subjobs dans l'ordre.
  Chaque étape est une fonction indépendante, appelée séquentiellement.

Pourquoi cette structure est compatible DAG (Airflow, Prefect…) ?
→ Chaque fonction (extract_*, transform_*, load_*) peut devenir
  une Task dans un DAG. Les dépendances sont explicites (sorties
  d'une étape = entrées de la suivante). Il suffit de déplacer
  les appels dans des @task Airflow sans réécrire la logique.

Exemple Airflow :
    @task
    def extract():   return extract_all(settings)
    @task
    def transform(data): return build_drug_graph(**data)
    @task
    def load(graph): load_to_json(graph, settings.OUTPUT_FILE)
"""

import sys
import logging
from pathlib import Path

# Permet d'exécuter pipeline.py depuis la racine du projet
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from src.extractors import extract_drugs, extract_pubmed, extract_clinical_trials
from src.transformers import build_drug_graph
from src.loaders import load_to_json
from src.utils import get_logger

logger = get_logger(__name__)


# ─────────────────────────── STEP 1 : EXTRACT ────────────────────────────────

def step_extract() -> dict:
    """
    Étape 1 — Extraction de toutes les sources.

    Retourne un dict contenant les données brutes nettoyées.
    → En Airflow ce serait une Task qui pousse son résultat dans XCom.
    """
    logger.info("=== STEP 1 : EXTRACT ===")

    drugs = extract_drugs(settings.INPUT_FILES["drugs"])

    pubmed = extract_pubmed(
        csv_path=settings.INPUT_FILES["pubmed_csv"],
        json_path=settings.INPUT_FILES["pubmed_json"],
    )

    trials = extract_clinical_trials(settings.INPUT_FILES["clinical_trials"])

    return {"drugs": drugs, "pubmed": pubmed, "clinical_trials": trials}


# ────────────────────────── STEP 2 : TRANSFORM ───────────────────────────────

def step_transform(extracted: dict) -> list:
    """
    Étape 2 — Construction du graphe (logique métier).

    Reçoit les données extraites, retourne le graphe final.
    """
    logger.info("=== STEP 2 : TRANSFORM ===")

    return build_drug_graph(
        drugs=extracted["drugs"],
        pubmed_articles=extracted["pubmed"],
        clinical_trials=extracted["clinical_trials"],
    )


# ──────────────────────────── STEP 3 : LOAD ──────────────────────────────────

def step_load(graph: list) -> None:
    """
    Étape 3 — Écriture du JSON de sortie.
    """
    logger.info("=== STEP 3 : LOAD ===")
    load_to_json(graph, settings.OUTPUT_FILE)


# ─────────────────────────── ORCHESTRATION ───────────────────────────────────

def run_pipeline() -> None:
    """
    Point d'entrée principal — chaîne les 3 étapes.

    La gestion d'erreur est volontairement au niveau le plus haut :
    on laisse les exceptions remonter naturellement pour qu'un
    orchestrateur (Airflow, Prefect) puisse les capturer et alerter.
    """
    logger.info("▶ Démarrage du pipeline drug_graph")

    extracted = step_extract()
    graph     = step_transform(extracted)
    step_load(graph)

    logger.info("✓ Pipeline terminé — %d drugs traités", len(graph))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_pipeline()

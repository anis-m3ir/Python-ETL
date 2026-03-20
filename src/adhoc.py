"""
Traitement ad-hoc (partie 4 de l'énoncé) :
Trouver le journal qui mentionne le plus de médicaments DIFFÉRENTS.

Ce script est INDÉPENDANT du pipeline principal.
Il lit directement le JSON produit par pipeline.py.

Analogie Talend :
→ C'est un job Talend séparé (pas dans le workflow principal)
  qui lit le fichier de sortie comme source et fait un tAggregateRow
  + tSortRow + tFirstRow pour extraire le max.

Pourquoi "hors pipeline" ?
→ C'est une question d'analyse ponctuelle, pas un flux de production.
  La séparer évite de polluer le pipeline et facilite la réutilisation.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from src.utils import get_logger

logger = get_logger(__name__)


def find_journal_with_most_drugs(graph_path: Path) -> Optional[str]:
    """
    Lit le JSON du graphe et retourne le nom du journal
    qui mentionne le plus grand nombre de médicaments DIFFÉRENTS.

    Algorithme (équivalent Talend tAggregateRow) :
    1. Pour chaque drug, récupérer ses journaux
    2. Pour chaque journal, accumuler les drugs différents (set)
    3. Trier et retourner le max

    Retourne None si le fichier est vide ou inexistant.
    """
    if not graph_path.exists():
        logger.error("Fichier graphe introuvable : %s", graph_path)
        return None

    with open(graph_path, encoding="utf-8") as f:
        graph = json.load(f)

    # journal → set des drug names qui y sont mentionnés
    # defaultdict(set) : pas besoin d'initialiser manuellement
    journal_drugs: defaultdict = defaultdict(set)

    for drug_node in graph:
        drug_name = drug_node["drug"]

        for journal_entry in drug_node.get("journals", []):
            journal = journal_entry.get("journal", "").strip()
            if journal:
                journal_drugs[journal].add(drug_name)

    if not journal_drugs:
        logger.warning("Aucun journal trouvé dans le graphe.")
        return None

    # Tri décroissant par nombre de drugs différents
    ranked = sorted(journal_drugs.items(), key=lambda x: len(x[1]), reverse=True)

    # Affichage du classement complet
    logger.info("Classement des journaux par nombre de drugs différents :")
    for journal, drugs in ranked:
        logger.info("  %-60s → %d drugs : %s", journal, len(drugs), sorted(drugs))

    top_journal, top_drugs = ranked[0]
    return top_journal


if __name__ == "__main__":
    result = find_journal_with_most_drugs(settings.OUTPUT_FILE)
    if result:
        print(f"\n🏆 Journal avec le plus de drugs différents : {result}")
    else:
        print("Aucun résultat trouvé.")

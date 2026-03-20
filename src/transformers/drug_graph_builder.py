"""
Transformateur : construit le graphe drug ↔ publications.

C'est le COEUR MÉTIER du pipeline — l'équivalent de ton tMap principal
en Talend, celui qui fait la jointure et applique les règles de gestion.

Règles de gestion (énoncé) :
1. Un drug est mentionné dans un article PubMed ou essai clinique
   s'il apparaît dans le TITRE de la publication.
2. Un drug est mentionné par un journal s'il est mentionné dans
   une publication émise par ce journal.

Stratégie de matching :
→ Recherche insensible à la casse avec mot entier (word boundary \b)
  pour éviter "ATROPINE" qui matche "ATROPINES" ou "UNATROPINE".
→ En Talend tu aurais fait un StringHandling.CONTAINS() dans un tMap,
  mais ici on est plus précis avec les regex.
"""

import re
from typing import List, Dict

from src.utils import get_logger

logger = get_logger(__name__)


def _drug_in_title(drug_name: str, title: str) -> bool:
    """
    Vérifie si le nom du drug apparaît dans le titre (mot entier, insensible casse).

    Exemples :
        _drug_in_title("ATROPINE", "Use of atropine sulfate")  → True
        _drug_in_title("ATROPINE", "UNATROPINE compound")      → False  (mot entier)
        _drug_in_title("BETAMETHASONE", "...BETAMETHASONE...") → True
    """
    pattern = rf"\b{re.escape(drug_name)}\b"
    return bool(re.search(pattern, title, re.IGNORECASE))


def build_drug_graph(
    drugs: List[Dict],
    pubmed_articles: List[Dict],
    clinical_trials: List[Dict],
) -> List[Dict]:
    """
    Construit le graphe de liaisons pour chaque drug.

    Structure de sortie pour chaque drug :
    {
        "drug": "BETAMETHASONE",
        "atccode": "R01AD",
        "pubmed": [
            {"id": "10", "title": "...", "date": "01/01/2020", "journal": "..."}
        ],
        "clinical_trials": [
            {"id": "NCT04153396", "title": "...", "date": "...", "journal": "..."}
        ],
        "journals": [
            {"journal": "The journal of ...", "date": "01/01/2020"}
        ]
    }

    Analogie Talend :
    → Boucle externe = itération sur chaque drug (comme un tIterateToFlow)
    → Filtre pubmed/trials = le tFilterRow sur CONTAINS(title, drug)
    → Déduplication journals = tAggregateRow sur (journal, date)
    """
    graph = []

    for drug in drugs:
        drug_name = drug["drug"]
        logger.debug("Traitement du drug : %s", drug_name)

        # --- Mentions dans PubMed ---
        matched_pubmed = [
            {
                "id":      art["id"],
                "title":   art["title"],
                "date":    art["date"],
                "journal": art["journal"],
            }
            for art in pubmed_articles
            if _drug_in_title(drug_name, art["title"])
        ]

        # --- Mentions dans Clinical Trials ---
        matched_trials = [
            {
                "id":      trial["id"],
                "title":   trial["title"],
                "date":    trial["date"],
                "journal": trial["journal"],
            }
            for trial in clinical_trials
            if _drug_in_title(drug_name, trial["title"])
        ]

        # --- Journaux mentionnant le drug ---
        # Un journal est mentionné dès qu'il publie un article qui mentionne le drug.
        # On dédoublonne sur (journal, date) et on exclut les journaux vides.
        seen_journals: set = set()
        journals = []

        for publication in matched_pubmed + matched_trials:
            journal = publication.get("journal", "")
            date    = publication.get("date", "")

            if not journal:  # journal vide → on ignore
                continue

            key = (journal, date)
            if key not in seen_journals:
                seen_journals.add(key)
                journals.append({"journal": journal, "date": date})

        graph.append(
            {
                "drug":            drug_name,
                "atccode":         drug["atccode"],
                "pubmed":          matched_pubmed,
                "clinical_trials": matched_trials,
                "journals":        journals,
            }
        )

        logger.info(
            "Drug %-20s → %d pubmed | %d trials | %d journals",
            drug_name,
            len(matched_pubmed),
            len(matched_trials),
            len(journals),
        )

    return graph

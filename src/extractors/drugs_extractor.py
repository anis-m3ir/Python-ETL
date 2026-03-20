"""
Extracteur pour le référentiel des médicaments (drugs.csv).

Analogie Talend :
→ C'est ton tFileInputDelimited branché sur drugs.csv,
  suivi d'un tMap ou tJavaRow pour nettoyer.

Responsabilité unique : lire et valider les drugs.
Rien d'autre — pas de transformation métier ici.
"""

import csv
from pathlib import Path
from typing import List, Dict

from src.utils import get_logger, normalize_text

logger = get_logger(__name__)


def extract_drugs(filepath: Path) -> List[Dict[str, str]]:
    """
    Lit drugs.csv et retourne une liste de dicts normalisés.

    Chaque dict a la forme :
        {"atccode": "R01AD", "drug": "BETAMETHASONE"}

    Pourquoi retourner des dicts et pas un DataFrame ?
    → Cette fonction est réutilisable par d'autres pipelines sans
      dépendre de pandas. Un dict Python est universel.
    → Si le volume grossit, on peut swapper vers pandas/polars
      sans changer la signature de la fonction.
    """
    drugs: List[Dict[str, str]] = []

    logger.info("Extraction des drugs depuis : %s", filepath)

    with open(filepath, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:
            atccode = normalize_text(row.get("atccode", ""))
            drug    = normalize_text(row.get("drug", "")).upper()

            # Ligne invalide → on log et on passe (pas de crash)
            if not atccode or not drug:
                logger.warning("Ligne drug ignorée (champ vide) : %s", dict(row))
                continue

            drugs.append({"atccode": atccode, "drug": drug})

    logger.info("%d drugs extraits", len(drugs))
    return drugs

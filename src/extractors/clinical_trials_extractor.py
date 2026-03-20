"""
Extracteur pour clinical_trials.csv.

Analogie Talend :
→ tFileInputDelimited → tMap (nettoyage) → flux propre.

Cas particuliers dans ce fichier :
- Titres vides ("  ")
- IDs vides (ligne orpheline)
- Encodage cassé (\xc3\xb1, \xc3\x28) → on nettoie avec errors='replace'
- Formats de dates variés : "1 January 2020", "27 April 2020", "25/05/2020"
- Journaux vides
"""

import csv
from pathlib import Path
from typing import List, Dict, Optional

from src.utils import get_logger, normalize_date, normalize_text

logger = get_logger(__name__)


def _parse_trial_record(row: Dict) -> Optional[Dict]:
    """
    Valide et normalise un enregistrement clinical trial.
    Retourne None si le titre est vide (ligne inutilisable).
    """
    title = normalize_text(row.get("scientific_title", ""))
    if not title:
        logger.warning(
            "Essai clinique ignoré (titre vide) : id=%s", row.get("id", "?")
        )
        return None

    trial_id = normalize_text(row.get("id", "")) or None

    return {
        "id":      trial_id,
        "title":   title,
        "date":    normalize_date(row.get("date", "")),
        "journal": normalize_text(row.get("journal", "")),
    }


def extract_clinical_trials(filepath: Path) -> List[Dict]:
    """
    Lit clinical_trials.csv et retourne les enregistrements valides.

    On ouvre avec errors='replace' pour survivre aux octets invalides
    (\xc3\x28 n'est pas du UTF-8 valide) sans perdre tout le fichier.
    """
    records: List[Dict] = []
    logger.info("Extraction clinical trials depuis : %s", filepath)

    with open(filepath, encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed = _parse_trial_record(row)
            if parsed:
                records.append(parsed)

    logger.info("%d essais cliniques extraits", len(records))
    return records

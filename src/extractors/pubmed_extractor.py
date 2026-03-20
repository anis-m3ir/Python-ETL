"""
Extracteur PubMed : fusionne pubmed.csv et pubmed.json.

Analogie Talend :
→ Deux tFileInput (un CSV, un JSON) → tUnite pour merger les flux
  → tMap pour normaliser → tDuplicateRow pour dédoublonner.

Points délicats dans les données :
- pubmed.json : id peut être int, str, ou ""
- pubmed.csv  : ligne vide en fin de fichier (ligne avec juste une tab)
- Dates mixtes : "01/01/2019" et "2020-01-01"
- Doublons possibles entre les deux sources (même id)
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Optional

from src.utils import get_logger, normalize_date, normalize_text

logger = get_logger(__name__)


def _parse_pubmed_record(raw: Dict) -> Optional[Dict]:
    """
    Valide et normalise un enregistrement PubMed (peu importe la source).

    Retourne None si la ligne est inutilisable (titre vide).
    C'est la 'règle de rejet' — en Talend tu aurais un flux rejet
    branché sur un tLogRow ou tFileOutputDelimited.
    """
    title = normalize_text(raw.get("title", ""))
    if not title:
        logger.warning("Article PubMed ignoré (titre vide) : id=%s", raw.get("id"))
        return None

    # Normalisation de l'id : on veut toujours une string propre
    raw_id = raw.get("id", "")
    article_id = str(raw_id).strip() if raw_id != "" else None

    return {
        "id":      article_id,
        "title":   title,
        "date":    normalize_date(raw.get("date", "")),
        "journal": normalize_text(raw.get("journal", "")),
    }


def extract_pubmed_csv(filepath: Path) -> List[Dict]:
    """Lit pubmed.csv ligne par ligne."""
    records = []
    logger.info("Extraction PubMed CSV depuis : %s", filepath)

    with open(filepath, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Ligne fantôme (tab seule en fin de fichier)
            if not any((v or "").strip() for v in row.values()):
                continue
            parsed = _parse_pubmed_record(row)
            if parsed:
                records.append(parsed)

    logger.info("%d articles extraits depuis CSV", len(records))
    return records


def extract_pubmed_json(filepath: Path) -> List[Dict]:
    """
    Lit pubmed.json.

    Particularité : le JSON est un array avec une virgule trailing
    sur le dernier élément → json.load() standard plante.
    On utilise un fallback avec regex pour nettoyer si nécessaire.
    """
    logger.info("Extraction PubMed JSON depuis : %s", filepath)

    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    # Supprime la virgule trailing avant le ] final (JSON invalide)
    import re
    content = re.sub(r",\s*\]", "]", content)

    try:
        raw_list = json.loads(content)
    except json.JSONDecodeError as e:
        logger.error("Impossible de parser pubmed.json : %s", e)
        return []

    records = []
    for raw in raw_list:
        parsed = _parse_pubmed_record(raw)
        if parsed:
            records.append(parsed)

    logger.info("%d articles extraits depuis JSON", len(records))
    return records


def extract_pubmed(csv_path: Path, json_path: Path) -> List[Dict]:
    """
    Point d'entrée unique : fusionne les deux sources et dédoublonne.

    Analogie Talend : le tUnite suivi du tDuplicateRow.
    On garde la première occurrence en cas de doublon sur l'id.
    """
    csv_records  = extract_pubmed_csv(csv_path)
    json_records = extract_pubmed_json(json_path)

    all_records: List[Dict] = []
    seen_ids: set = set()

    for record in csv_records + json_records:
        rid = record["id"]
        if rid and rid in seen_ids:
            logger.debug("Doublon PubMed ignoré : id=%s", rid)
            continue
        if rid:
            seen_ids.add(rid)
        all_records.append(record)

    logger.info("%d articles PubMed après déduplication", len(all_records))
    return all_records

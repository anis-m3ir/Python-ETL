"""
Loader : écrit le graphe final en JSON.

Analogie Talend :
→ C'est ton tFileOutputJSON (ou tAdvancedFileOutputXML en mode JSON).
→ Responsabilité unique : persister les données. Pas de logique métier ici.

Pourquoi séparer le loader ?
→ Demain on veut écrire dans S3, BigQuery ou une API REST ?
  On remplace uniquement ce fichier, sans toucher au pipeline ou au transformer.
"""

import json
from pathlib import Path
from typing import List, Dict

from src.utils import get_logger

logger = get_logger(__name__)


def load_to_json(graph: List[Dict], output_path: Path) -> None:
    """
    Sérialise le graphe en JSON lisible (indentation 2).

    ensure_ascii=False : garde les caractères accentués tels quels
    au lieu de les encoder en unicode escape.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2, ensure_ascii=False)

    logger.info("Graphe écrit dans : %s (%d drugs)", output_path, len(graph))

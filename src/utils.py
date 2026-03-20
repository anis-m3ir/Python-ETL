"""
Utilitaires partagés par tout le pipeline.

Pourquoi ici ?
→ En Talend tu aurais des "routines Java" réutilisables entre jobs.
  Ce module joue le même rôle : fonctions génériques indépendantes
  du métier, importables par n'importe quelle étape du pipeline.
"""

import logging
import re
from datetime import datetime
from typing import Optional

from config.settings import DATE_FORMATS, DATE_OUTPUT_FORMAT


def get_logger(name: str) -> logging.Logger:
    """
    Crée un logger standardisé pour tout le projet.

    Pourquoi centraliser le logger ?
    → Si demain tu veux envoyer les logs dans un système centralisé
      (Datadog, CloudWatch…), tu modifies un seul endroit.
    → Chaque module passe son __name__ pour savoir d'où vient le log.
    """
    logger = logging.getLogger(name)

    if not logger.handlers:  # évite les doublons si appelé plusieurs fois
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

    return logger


def normalize_date(raw: str) -> Optional[str]:
    """
    Normalise n'importe quel format de date vers DD/MM/YYYY.

    Pourquoi cette fonction ?
    → Les sources ont des formats incohérents :
        "01/01/2020", "2020-01-01", "1 January 2020", "27 April 2020"
    → En Talend tu aurais utilisé TalendDate.formatDate() dans un tMap.
      Ici on itère sur les formats connus jusqu'à trouver le bon.

    Retourne None si la date est vide ou non reconnue (log d'avertissement).
    """
    if not raw or not raw.strip():
        return None

    cleaned = raw.strip()

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).strftime(DATE_OUTPUT_FORMAT)
        except ValueError:
            continue

    # Aucun format reconnu → on log mais on ne plante pas le pipeline
    _logger = get_logger(__name__)
    _logger.warning("Format de date non reconnu : '%s'", raw)
    return raw  # on garde la valeur brute plutôt que de perdre la ligne


def normalize_text(text: str) -> str:
    """
    Nettoyage basique d'une chaîne : strip + espaces multiples.

    Utilisé avant chaque comparaison drug ↔ titre pour éviter
    les faux négatifs dus à des espaces parasites.
    """
    return re.sub(r"\s+", " ", text.strip()) if text else ""

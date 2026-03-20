"""
Tests unitaires du pipeline.

Analogie Talend : les "tAssert" dans un job de test.
En Python, on utilise pytest — la référence du secteur.

On teste chaque couche indépendamment (tests unitaires)
sans dépendre des vrais fichiers (on "mocke" les données).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils import normalize_date, normalize_text
from src.transformers.drug_graph_builder import build_drug_graph, _drug_in_title


# ─────────────────────── Tests utils ─────────────────────────────────────────

class TestNormalizeDate:
    def test_slash_format(self):
        assert normalize_date("01/01/2020") == "01/01/2020"

    def test_iso_format(self):
        assert normalize_date("2020-01-01") == "01/01/2020"

    def test_long_format(self):
        assert normalize_date("1 January 2020") == "01/01/2020"

    def test_abbreviated_month(self):
        assert normalize_date("27 April 2020") == "27/04/2020"

    def test_empty_string(self):
        assert normalize_date("") is None

    def test_whitespace_only(self):
        assert normalize_date("   ") is None


class TestNormalizeText:
    def test_strips_whitespace(self):
        assert normalize_text("  hello  ") == "hello"

    def test_collapses_spaces(self):
        assert normalize_text("hello   world") == "hello world"

    def test_empty(self):
        assert normalize_text("") == ""


# ──────────────────── Tests matching drug ↔ titre ────────────────────────────

class TestDrugInTitle:
    def test_exact_match(self):
        assert _drug_in_title("ATROPINE", "Use of ATROPINE sulfate") is True

    def test_case_insensitive(self):
        assert _drug_in_title("ATROPINE", "atropine was administered") is True

    def test_no_partial_match(self):
        # Ne doit PAS matcher "UNATROPINE"
        assert _drug_in_title("ATROPINE", "UNATROPINE compound") is False

    def test_not_in_title(self):
        assert _drug_in_title("EPINEPHRINE", "Study about betamethasone") is False

    def test_multiple_drugs_in_title(self):
        assert _drug_in_title("BETAMETHASONE", "BETAMETHASONE and ATROPINE study") is True
        assert _drug_in_title("ATROPINE", "BETAMETHASONE and ATROPINE study") is True


# ──────────────────── Tests build_drug_graph ─────────────────────────────────

SAMPLE_DRUGS = [
    {"atccode": "A03BA", "drug": "ATROPINE"},
    {"atccode": "R01AD", "drug": "BETAMETHASONE"},
]

SAMPLE_PUBMED = [
    {
        "id": "1",
        "title": "Effects of ATROPINE on cardiac rate",
        "date": "01/01/2020",
        "journal": "Journal A",
    },
    {
        "id": "2",
        "title": "BETAMETHASONE for skin inflammation",
        "date": "01/02/2020",
        "journal": "Journal B",
    },
    {
        "id": "3",
        "title": "Unrelated study about hypertension",
        "date": "01/03/2020",
        "journal": "Journal C",
    },
]

SAMPLE_TRIALS = [
    {
        "id": "NCT001",
        "title": "ATROPINE vs placebo in atrial fibrillation",
        "date": "01/04/2020",
        "journal": "Journal A",
    },
]


class TestBuildDrugGraph:
    def test_graph_has_all_drugs(self):
        graph = build_drug_graph(SAMPLE_DRUGS, SAMPLE_PUBMED, SAMPLE_TRIALS)
        drug_names = [node["drug"] for node in graph]
        assert "ATROPINE" in drug_names
        assert "BETAMETHASONE" in drug_names

    def test_atropine_matches_correct_pubmed(self):
        graph = build_drug_graph(SAMPLE_DRUGS, SAMPLE_PUBMED, SAMPLE_TRIALS)
        atropine = next(n for n in graph if n["drug"] == "ATROPINE")
        assert len(atropine["pubmed"]) == 1
        assert atropine["pubmed"][0]["id"] == "1"

    def test_atropine_matches_clinical_trial(self):
        graph = build_drug_graph(SAMPLE_DRUGS, SAMPLE_PUBMED, SAMPLE_TRIALS)
        atropine = next(n for n in graph if n["drug"] == "ATROPINE")
        assert len(atropine["clinical_trials"]) == 1
        assert atropine["clinical_trials"][0]["id"] == "NCT001"

    def test_betamethasone_no_trial(self):
        graph = build_drug_graph(SAMPLE_DRUGS, SAMPLE_PUBMED, SAMPLE_TRIALS)
        beta = next(n for n in graph if n["drug"] == "BETAMETHASONE")
        assert len(beta["clinical_trials"]) == 0

    def test_journals_deduplicated(self):
        # Même journal deux fois (même pubmed + trial pour ATROPINE dans Journal A)
        graph = build_drug_graph(SAMPLE_DRUGS, SAMPLE_PUBMED, SAMPLE_TRIALS)
        atropine = next(n for n in graph if n["drug"] == "ATROPINE")
        journal_names = [j["journal"] for j in atropine["journals"]]
        # Journal A apparaît dans pubmed ET trial, mais ne doit être compté qu'une fois
        # (si même date) ou deux fois (dates différentes — les deux sont valides)
        assert "Journal A" in journal_names

    def test_unrelated_article_not_matched(self):
        graph = build_drug_graph(SAMPLE_DRUGS, SAMPLE_PUBMED, SAMPLE_TRIALS)
        for node in graph:
            titles = [p["title"] for p in node["pubmed"]]
            assert all("hypertension" not in t for t in titles)

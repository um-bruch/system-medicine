"""Regression tests for the inventory WS-N044 follow-ups (2026-11-22).

Isolated: in-memory SQLite and tmp files only. The original database
(`data/system_medizin.db`), the cache and the manifest are never read or written.
Weights/scores are uncalibrated engine values, not clinical probabilities.

Covers INV-004 (GAF NOT qualifier), INV-005 (cache/DB snapshot binding mechanics),
INV-003/INV-002 (engine semantics, characterisation) and INV-001 (bonus divergence,
pinned as CURRENT code behaviour - the decision between paper formula and code is open).
"""
import os
import sqlite3
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from database import (  # noqa: E402
    init_db, insert_gene, insert_pathway, link_gene_pathway,
)
from engine.exclusion import ExclusionEngine, ProbabilisticExclusionEngine  # noqa: E402
from ingestion.gene_ontology import import_go_annotations  # noqa: E402
from ingestion.manifest import Manifest  # noqa: E402


def memory_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    init_db(conn)
    return conn


# --- INV-004: GAF qualifier / aspect / essentiality ------------------------------

def gaf_row(symbol, qualifier, go_id, aspect):
    cols = ["UniProtKB", "P00001", symbol, qualifier, go_id, "PMID:1", "IDA", "", aspect,
            "name", "", "protein", "taxon:9606", "20260101", "UniProt", "", ""]
    return "\t".join(cols) + "\n"


def test_gaf_not_rows_are_not_positive_edges_and_essentiality_stays_zero(tmp_path):
    conn = memory_conn()
    for sym in ("AAA", "BBB", "CCC", "DDD"):
        insert_gene(conn, sym, sym + " protein")
    for i, name in enumerate(("proc1", "proc2", "func3", "comp4"), start=1):
        conn.execute("INSERT INTO functional_pathways (name, description, external_id) VALUES (?,?,?)",
                     (name, "", f"GO:000000{i}"))
    conn.commit()

    gaf = tmp_path / "toy.gaf"
    gaf.write_text(
        "!gaf-version: 2.2\n"
        + gaf_row("AAA", "involved_in", "GO:0000001", "P")        # positive -> imported
        + gaf_row("BBB", "NOT|involved_in", "GO:0000001", "P")    # negated -> NOT an edge
        + gaf_row("AAA", "not|involved_in", "GO:0000002", "P")    # lower case NOT, too
        + gaf_row("CCC", "enables", "GO:0000003", "F")            # aspect F -> filtered
        + gaf_row("DDD", "located_in", "GO:0000004", "C"),        # aspect C -> filtered
        encoding="utf-8")

    n = import_go_annotations(conn, str(gaf))

    rows = conn.execute(
        "SELECT g.symbol, gp.relation, gp.is_essential FROM gene_pathways gp "
        "JOIN genes_proteins g ON g.id = gp.gene_id").fetchall()
    assert n == 1
    assert [(r["symbol"], r["relation"], r["is_essential"]) for r in rows] == [("AAA", "annotiert", 0)]
    assert import_go_annotations.last_stats == {"imported": 1, "skipped_not": 2, "skipped_aspect": 2}
    assert import_go_annotations.parser_version.startswith("go_annotations/2")

    # GO annotations never feed the exclusion logic (is_essential = 0)
    result = ExclusionEngine(conn).run_exclusion()
    assert result["excluded_genes"] == [] and result["candidate_genes"] == []


# --- INV-003: binary exclusion semantics (characterisation, synthetic graph) -------

def graph_with(edges):
    """edges: list of (gene, pathway_name, status, essential)."""
    conn = memory_conn()
    genes, paths = {}, {}
    for gene, pname, status, essential in edges:
        genes.setdefault(gene, insert_gene(conn, gene, gene))
        paths.setdefault(pname, insert_pathway(conn, pname, status=status))
        link_gene_pathway(conn, genes[gene], paths[pname], is_essential=essential)
    conn.commit()
    return conn


def decisions(conn):
    r = ExclusionEngine(conn).run_exclusion()
    return ({g["symbol"] for g in r["excluded_genes"]}, {g["symbol"] for g in r["candidate_genes"]})


def test_essential_gene_in_intact_and_unknown_pathway_stays_candidate():
    conn = graph_with([("G1", "pA", "intakt", True), ("G1", "pB", "unbekannt", True)])
    assert decisions(conn) == (set(), {"G1"})            # unknown pathway keeps the gene a candidate


def test_essential_gene_in_two_intact_pathways_is_excluded():
    conn = graph_with([("G2", "pA", "intakt", True), ("G2", "pB", "intakt", True)])
    assert decisions(conn) == ({"G2"}, set())


def test_non_essential_edge_is_ignored():
    conn = graph_with([("G3", "pA", "gestoert", False)])
    assert decisions(conn) == (set(), set())


def test_orphan_gene_without_essential_edge_is_neither_excluded_nor_candidate():
    conn = memory_conn()
    insert_gene(conn, "G4", "orphan")
    conn.commit()
    assert decisions(conn) == (set(), set())


# --- INV-002 / INV-001: probabilistic score semantics (CURRENT code, pinned) ------------

def confidence_for(n_intact, n_unknown=0):
    edges = [("GX", f"i{k}", "intakt", True) for k in range(n_intact)]
    edges += [("GX", f"u{k}", "unbekannt", True) for k in range(n_unknown)]
    conn = graph_with(edges)
    scores = ProbabilisticExclusionEngine(conn).run_probabilistic_exclusion()["gene_scores"]
    return scores[0]["exclusion_confidence"]


# independent expectation: product of path confidences (0.95 intact, 0.5 unknown) times bonus
@pytest.mark.parametrize("n,expected", [(1, 0.76), (2, 0.812), (3, 0.857), (4, 0.815), (5, 0.774), (6, 0.735)])
def test_exclusion_confidence_all_intact_matches_documented_formula(n, expected):
    assert confidence_for(n) == pytest.approx(expected, abs=1e-3)


def test_score_is_not_monotone_in_number_of_intact_pathways():
    assert confidence_for(3) > confidence_for(6)          # documented in the engine docstring


def test_bonus_without_intact_pathway_is_the_code_value_not_the_paper_value():
    """OPEN DECISION INV-001/F01: code gives bonus 0.5 at n_intact = 0 (score 0.25 for one
    unknown pathway); the paper formula min(1, .7+.1n) would give 0.7 (score 0.35).
    This test pins the CURRENT code. Change it only together with a deliberate decision."""
    assert confidence_for(0, n_unknown=1) == pytest.approx(0.25, abs=1e-3)


# --- INV-005: cache and DB snapshot binding (mechanics only) -----------------------------

def manifest_with_cache(tmp_path, content=b"abc"):
    import hashlib
    cache = tmp_path / "src.tsv"
    cache.write_bytes(content)
    m = Manifest(str(tmp_path / "manifest.json"))
    m.mark_downloaded("src", "https://example.invalid/src", hashlib.sha256(content).hexdigest(), len(content))
    return m, cache


def test_verify_cache_states(tmp_path):
    m, cache = manifest_with_cache(tmp_path)
    assert m.verify_cache("unknown", str(cache))["status"] == "not_in_manifest"
    assert m.verify_cache("src", str(tmp_path / "gone.tsv"))["status"] == "missing_cache"
    assert m.verify_cache("src", str(cache))["status"] == "ok"
    cache.write_bytes(b"abcd")                            # stale cache, different size
    assert m.verify_cache("src", str(cache))["status"] == "size_mismatch"
    cache.write_bytes(b"xyz")                             # same size, different content
    assert m.verify_cache("src", str(cache))["status"] == "sha256_mismatch"


def test_db_snapshot_binding_detects_foreign_or_changed_db(tmp_path):
    m = Manifest(str(tmp_path / "manifest.json"))
    db = tmp_path / "a.db"
    db.write_bytes(b"SQLite format 3\x00" + b"1" * 64)
    assert m.verify_db_snapshot(str(db))["status"] == "unbound"
    m.bind_db_snapshot(str(db))
    assert m.verify_db_snapshot(str(db))["status"] == "ok"
    other = tmp_path / "b.db"                             # new/foreign DB file
    other.write_bytes(b"SQLite format 3\x00" + b"2" * 64)
    assert m.verify_db_snapshot(str(other))["status"] == "foreign_or_changed_db"
    assert m.verify_db_snapshot(str(tmp_path / "missing.db"))["status"] == "missing_db"
    m2 = Manifest(str(tmp_path / "manifest.json"))        # persisted
    assert m2.verify_db_snapshot(str(db))["status"] == "ok"


def test_mark_imported_records_parser_version(tmp_path):
    m, _ = manifest_with_cache(tmp_path)
    m.mark_imported("src", 5, parser_version="p/1")
    info = m.get_source_info("src")
    assert info["imported"] is True and info["parser_version"] == "p/1" and info["record_count"] == 5

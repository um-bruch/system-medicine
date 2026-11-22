"""Gene Ontology: Biologische Prozesse als Pfad-Ergaenzung."""
import csv
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ingestion import parse_obo
from database import insert_data_source

# Provenienz (INV-005): wird vom IngestionManager im Manifest mitgeschrieben.
PARSER_VERSION = "go_annotations/2 (2026-11-22: GAF-Zeilen mit Qualifier NOT werden uebersprungen)"


def import_go_terms(conn, filepath: str) -> int:
    """Importiert GO:BP Terme als ergaenzende Pfade.
    
    Filtert nach namespace 'biological_process'.
    """
    terms = parse_obo(filepath)
    count = 0
    
    for term in terms:
        if term["namespace"] != "biological_process":
            continue
        
        name = term["name"]
        term_id = term["id"]
        description = term.get("def", "")
        
        if not name or not term_id.startswith("GO:"):
            continue
        
        conn.execute(
            "INSERT OR IGNORE INTO functional_pathways "
            "(name, description, external_id) VALUES (?, ?, ?)",
            (name, description[:500] if description else "", term_id)
        )
        count += 1
        
        if count % 2000 == 0:
            conn.commit()
    
    insert_data_source(conn, "gene_ontology", filepath, "", "", count)
    conn.commit()
    return count


def import_go_annotations(conn, filepath: str) -> int:
    """Importiert GO-Annotationen (Gen -> GO:BP Term).
    
    GAF Format: Tab-separiert, !-Kommentare.
    Spalte 2: Gen-Symbol (DB_Object_Symbol)
    Spalte 4: GO-ID
    Spalte 8: Aspect (P=biological_process)
    
    Performance: Lookup-Dicts statt pro-Zeile SQL-Queries.

    INV-004/F04 (2026-11-22): Zeilen mit Qualifier NOT (Spalte 4, z. B. 'NOT|involved_in')
    behaupten, dass das Gen NICHT beteiligt ist. Sie werden NICHT als positive
    'annotiert'-Kante importiert, sondern gezaehlt (import_go_annotations.last_stats).
    Grenze: Evidenzcode (Spalte 7), With/From, Referenz und Annotation-Extension werden
    nicht gespeichert (das Schema hat dafuer keine Spalten); Aspekte F/C werden gefiltert;
    is_essential bleibt 0 (GO belegt Beteiligung, nicht Essentialitaet). Diese Aenderung
    wirkt nur auf kuenftige Importe; die vorhandene Datenbank wird nicht veraendert.
    """
    count = 0
    
    stats = {"imported": 0, "skipped_not": 0, "skipped_aspect": 0}
    import_go_annotations.last_stats = stats
    import_go_annotations.parser_version = PARSER_VERSION

    # Lookup-Dicts im Speicher aufbauen
    gene_lookup = {}  # symbol -> gene_db_id
    for row in conn.execute("SELECT id, symbol FROM genes_proteins").fetchall():
        gene_lookup[row["symbol"]] = row["id"]
    
    pathway_lookup = {}  # go_id -> pathway_db_id
    for row in conn.execute(
        "SELECT id, external_id FROM functional_pathways WHERE external_id LIKE 'GO:%'"
    ).fetchall():
        pathway_lookup[row["external_id"]] = row["id"]
    
    batch = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("!"):
                continue
            
            parts = line.strip().split("\t")
            if len(parts) < 9:
                continue
            
            qualifier = parts[3] if len(parts) > 3 else ""
            if "NOT" in [q.strip().upper() for q in qualifier.split("|")]:
                stats["skipped_not"] += 1  # negierte Annotation: Gen ist NICHT beteiligt
                continue

            symbol = parts[2]
            go_id = parts[4]
            aspect = parts[8]
            
            # Nur biological_process
            if aspect != "P":
                stats["skipped_aspect"] += 1
                continue
            
            gene_id = gene_lookup.get(symbol)
            if not gene_id:
                continue
            
            pathway_id = pathway_lookup.get(go_id)
            if not pathway_id:
                continue
            
            # is_essential bleibt auf DEFAULT 0 (nicht explizit gesetzt).
            # Das ist korrekt: GO-Annotationen zeigen Gen-Pathway-Beteiligung,
            # nicht Essentialitaet. Essentialitaet wird durch separate
            # Datenquellen oder manuelle Kuration bestimmt. Die
            # Ausschlusslogik (ExclusionEngine) filtert nach is_essential=1,
            # daher werden reine GO-Annotationen dort nicht beruecksichtigt.
            batch.append((gene_id, pathway_id, "annotiert"))
            stats["imported"] += 1
            count += 1
            
            if len(batch) >= 5000:
                conn.executemany(
                    "INSERT OR IGNORE INTO gene_pathways "
                    "(gene_id, pathway_id, relation) VALUES (?, ?, ?)",
                    batch
                )
                conn.commit()
                batch.clear()
    
    if batch:
        conn.executemany(
            "INSERT OR IGNORE INTO gene_pathways "
            "(gene_id, pathway_id, relation) VALUES (?, ?, ?)",
            batch
        )
    insert_data_source(conn, "go_annotations", filepath, "", "", count)
    conn.commit()
    return count

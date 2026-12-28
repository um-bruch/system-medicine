# System-Medizin (System Medicine) <!-- last-checked: 2026-07-27 -->

> **NACHTRAGS-HINWEIS (Stand 2026-09-27):** Dieses Dokument enthält 2 Nachträge.
> Alle finden: Suche nach `NACHTRAG [`. Schwerste Stufe: PRÄZISIERT.

[![DOI](https://doi.org/10.5281/zenodo.19429347.svg)](https://doi.org/10.5281/zenodo.19429347)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/GUI-PySide6-green.svg)](https://doc.qt.io/qtforpython/)
[![System Medicine smoke tests](https://github.com/um-bruch/system-medicine/actions/workflows/tests.yml/badge.svg)](https://github.com/um-bruch/system-medicine/actions/workflows/tests.yml)
[![German README](https://img.shields.io/badge/README-Deutsch-de.svg)](README_de.md)

A **functional-pathway-centric medical knowledge graph** for rare-disease differential-diagnosis research, pathway exclusion logic, and auditable biomedical graph reasoning.

> [!NOTE]
> **LLM & AI Agent Context:** This repository contains a functional-pathway-centric medical knowledge graph prototype. Architectural details, graph exclusion algorithms, and dataset scope are documented in [`llms.txt`](llms.txt) and [`WHITEPAPER.md`](WHITEPAPER.md).

> **Research tool only.** This is not a clinical decision support system, not a medical device, and must not be used for diagnosis, treatment, triage, or any other medical decision.

> **Note on project status:** We are currently unable to actively develop this software and concept further due to time constraints. We would be happy if someone picks this up and are glad to support anyone who does. Feel free to fork, open issues, or reach out.

## Start Here

| Need | Open |
|------|------|
| Understand the research idea | [`WHITEPAPER.md`](WHITEPAPER.md) |
| Cite the software record | [Zenodo v0.7](https://doi.org/10.5281/zenodo.21311232) / [concept DOI](https://doi.org/10.5281/zenodo.19429347) |
| Inspect the implementation | [`engine/`](engine/) and [`database.py`](database.py) |
| Run the prototype | `python main.py`, then load demo data in the setup wizard |
| Check source health | `python -m compileall -q engine ingestion gui main.py database.py config.py` and `python -m pytest -q` |
| Machine-readable repo context | [`llms.txt`](llms.txt) |

## What is System-Medizin?

System-Medizin models the human body as a network of **functional pathways** (biological processes) linked through genes, proteins, laboratory values, anatomical locations, cell types, and clinical diagnoses. Instead of isolated symptom matching, the graph-based approach enables:

- **Exclusion Logic:** If a functional pathway is demonstrated intact in a research scenario, genes essential for that pathway can be marked as lower-priority candidate causes under explicit assumptions.
- **Probabilistic Analysis:** Confidence scores for gene exclusion based on pathway evidence, redundancy, and multi-pathway reinforcement.

> **NACHTRAG [P 2026-09-27] — PRÄZISIERT**
> The displayed confidence values are heuristic, not calibrated clinical probabilities; more intact linked pathways do not always increase the score. Formula/code differences and the restricted analysis domain are recorded in an internal working note that is not part of this repository.
> **Evidence:** internal working note §F01/F02/F03 (not part of this repository).
- **Pattern Detection:** Automatic recognition of known measurement signatures (e.g. hemolysis, lupus, sepsis, Cushing's).
- **Diagnostic Research Queries:** From abnormal measurements via suspect pathways to candidate genes and research-only follow-up hypotheses.

## Data Coverage (v0.4)

| Category | Count |
|----------|-------|
| Functional Pathways | 51 |
| Laboratory Parameters | 151 |
| Genes/Proteins | 70 |
| Diagnoses | 68 |
| Measurement Signatures | 42 |
| Body Locations | 28 |
| Cell Types | 25 |
| Graph Edges | 696 |

**Covered domains:** Hematology, hepatology, nephrology, endocrinology (thyroid, HPA axis, gonads, PTH), immunology (complement, T-cells, NK-cells, IgE/allergy), cardiology, oncology markers, blood gas analysis, rheumatology, hemostasis (including thrombophilia and fibrinolysis), pulmonology, gastroenterology (IBD, celiac, pancreatic insufficiency), infectiology (hepatitis serology), autoimmunology (Hashimoto, Graves', PBC, AIH), urine diagnostics, neurology markers, osteology, copper metabolism, and allergology.

## Getting Started

### Requirements

- Python 3.10+
- Windows / Linux / macOS

### Installation

```bash
git clone https://github.com/um-bruch/system-medicine.git
cd system-medicine
pip install -r requirements.txt
```

### Run

```bash
python main.py
```

On Windows you can also double-click `START.bat`.

On first launch a **Setup Wizard** appears. Click "Load Demo Data" to populate all data panels (hemolysis scenario, clinical lab panels, extended systems).

## Architecture

```mermaid
graph TD
    A["Entry Point (main.py)"] --> B["PySide6 GUI (gui/)"]
    B --> C["Graph Explorer (graph_view.py)"]
    B --> D["Exclusion Analysis (exclusion_panel.py)"]
    B --> E["Diagnostic Query (data_panel.py)"]

    C & D & E --> F["Reasoning & Query Engine (engine/)"]
    F --> F1["Exclusion Logic (exclusion.py)"]
    F --> F2["Graph Traversal (query.py)"]
    F --> F3["Explanations (reasoning.py)"]

    F1 & F2 & F3 --> G["SQLite Database Layer (database.py)"]
    H["Public Data Ingestion (ingestion/)"] -->|Reactome, GO, UniProt, HGNC, Uberon, Cell Ontology| G
```

```text
system-medicine/
  main.py              # Entry point
  config.py            # Paths, data sources, colors
  database.py          # SQLite schema, CRUD helpers
  engine/
    exclusion.py       # Binary + probabilistic exclusion logic
    query.py           # Graph traversal, diagnostic queries, pattern detection
    reasoning.py       # Human-readable explanations
  gui/
    app.py             # Main window (4 tabs)
    theme.py           # Dark theme stylesheet
    setup_wizard.py    # First-run wizard with demo data
    graph_view.py      # NetworkX graph explorer
    exclusion_panel.py # Exclusion analysis (binary + probabilistic)
    data_panel.py      # Diagnostic query + data browser
  ingestion/
    manager.py         # Download orchestration
    downloader.py      # HTTP downloads with caching
    manifest.py        # Data source manifest
    hgnc.py            # HGNC gene nomenclature parser
    uberon.py          # Uberon anatomy ontology parser
    cell_ontology.py   # Cell Ontology parser
    uniprot.py         # UniProt protein data parser
    reactome.py        # Reactome pathway data parser
    gene_ontology.py   # Gene Ontology parser
    seed_data.py       # Demo/seed data (hemolysis scenario)
  paper/               # Methodology paper (EN + DE PDFs)
  data/                # Runtime data (DB, cache) -- in .gitignore
```

## Features

| Tab | Function |
|-----|----------|
| **Graph Explorer** | Interactive visualization of the knowledge graph with NetworkX |
| **Exclusion Analysis** | Set pathway status, run binary + probabilistic gene exclusion |
| **Diagnostic Query** | Enter abnormal measurements, identify suspect pathways and genes, pattern detection |
| **Data Browser** | Browse all DB tables including measurement signatures |

## Data Sources

This tool integrates exclusively **public, open-access** biological databases:

- [Reactome](https://reactome.org/) -- Pathway data (CC BY 4.0)

> **NACHTRAG [P 2026-09-27] — PRÄZISIERT**
> The official Reactome license page accessed on 2026-09-27 distinguishes CC0 data from CC BY 4.0 illustrations and separately licensed software. This clarification does not retrospectively determine the license of the historical download.
> **Evidence:** internal working note §F08 (not part of this repository).
- [Gene Ontology](http://geneontology.org/) -- Biological process annotations (CC BY 4.0)
- [UniProt](https://www.uniprot.org/) -- Protein data (CC BY 4.0)
- [HGNC](https://www.genenames.org/) -- Gene nomenclature (CC0)
- [Uberon](http://uberon.github.io/) -- Anatomy ontology (CC BY 3.0)
- [Cell Ontology](https://obophenotype.github.io/cell-ontology/) -- Cell type ontology (CC BY 4.0)

> **NACHTRAG [C 2026-11-22] — PRÄZISIERT (INV-008/F08: licence and version matrix per snapshot)**
> The line "Reactome ... (CC BY 4.0)" above is imprecise: per the official Reactome licence page (read 2026-11-22) the **data** files and files derived from them are CC0, **illustrations/icons/art** are CC BY 4.0, **software** is Apache-2.0 (FoamTree special licence). This tool imports only the pathway and mapping text files, not illustrations.
>
> | Source (manifest key) | Local snapshot | Licence per current official statement | Checked |
> |---|---|---|---|
> | Reactome (`reactome_pathways`, `reactome_uniprot`) | downloaded 2026-03-05 (`current` release, release number not recorded) | data CC0 | reactome.org/license, 2026-11-22 |
> | Gene Ontology (`gene_ontology`, `go_annotations`) | downloaded 2026-03-05 (`go-basic.obo`, `goa_human.gaf.gz`, release not recorded) | CC BY 4.0 (as stated above) | not re-checked 2026-11-22 |
> | UniProt (`uniprot_human`) | downloaded 2026-03-05 | CC BY 4.0 | official licence page, 2026-10-08 (internal source check, not part of this repository) |
> | HGNC (`hgnc`) | downloaded 2026-03-05 | CC0 (HGNC: "all data ... Creative Commons Zero") | genenames.org licence statement via search result, 2026-11-22 |
> | Uberon (`uberon`) | downloaded 2026-03-05 (`basic.obo`) | CC BY 3.0 | Ontobee/Bioregistry listing, 2026-11-22 (secondary registries) |
> | Cell Ontology (`cell_ontology`) | downloaded 2026-03-05 (`cl-basic.obo`) | CC BY 4.0 | Ontobee/Bioregistry listing, 2026-11-22 (secondary registries) |
>
> The table states the **current** terms; it does not prove the terms at the March 2026 download date, the release numbers, or which snapshot the shipped database was built from (INV-005/INV-008 remain open). It is not an overall compliance PASS.
> **Evidence:** internal working notes §F08 and INV-005/INV-008 (not part of this repository). `data/manifest.json` is created locally by the ingestion and is not shipped.

## Methodology

The formal exclusion model (binary and probabilistic variants), assumptions, limitations, and validation framework are described in the accompanying concept paper:

> Geiger, L. (2026). *Functional Pathway-Centric Medical Knowledge Graph with Exclusion Logic for Rare Disease Differential Diagnosis.* Zenodo v0.7. https://doi.org/10.5281/zenodo.21311232

The `paper/` directory contains the English, German, and combined PDF/LaTeX package. `CITATION.cff` contains the recommended citation metadata for GitHub and citation tools.

## Search Context

Useful discovery phrases for this repository:

- functional pathway-centric medical knowledge graph
- rare disease differential diagnosis research prototype
- pathway exclusion logic for candidate gene review
- public biomedical knowledge graph with Reactome, Gene Ontology, UniProt, HGNC, Uberon, and Cell Ontology
- research-only PySide6 and SQLite system medicine prototype

## Contributing

Contributions are welcome. Areas where help is especially valued:

- **Pathway expansion:** Adding new functional pathways with gene/measurement links
- **OMIM/HPO integration:** Connecting disease-gene associations from OMIM and phenotype data from HPO
- **Benchmark cases:** Curating validated rare-disease cases for systematic evaluation
- **Pathway weight calibration:** Data-driven calibration of exclusion confidence weights

Please open an issue first to discuss larger changes.

## License

MIT License -- see [LICENSE](LICENSE).

## Disclaimer

This software is a **research prototype** for exploring pathway-centric exclusion logic. It is **not validated for clinical use** and must not be used for diagnosis, treatment, triage, patient management, or any other medical decision. Always consult qualified healthcare professionals.

> **Rechtlicher Hinweis / Legal Notice**
>
> Dieses Projekt ist **kein Medizinprodukt** im Sinne der MDR (EU) 2017/745 / IVDR (EU) 2017/746. Es ist **nicht klinisch validiert**, **nicht durch BfArM oder eine Benannte Stelle geprüft**, **nicht zertifiziert**. Es verarbeitet Daten ausschließlich zu Forschungs- und Softwareentwicklungszwecken. Eine klinische oder diagnostische Nutzung ist ausdrücklich **nicht** die Zweckbestimmung. Entscheidungen über Diagnose und Therapie bleiben qualifizierten Fachpersonen vorbehalten.
>
> This project is **not a medical device** within the meaning of MDR (EU) 2017/745 / IVDR (EU) 2017/746. It is **not clinically validated**, **not approved by BfArM or any Notified Body**, **not certified**. Data is processed exclusively for research and software development purposes. Clinical or diagnostic use is explicitly **not** the intended purpose. Decisions about diagnosis and therapy remain reserved for qualified professionals.
>
> Unentgeltliche Open-Source-Schenkung (§§ 516 ff. BGB). Haftung auf Vorsatz und grobe Fahrlässigkeit beschränkt (§ 521 BGB). Nutzung auf eigenes Risiko. / Unpaid open-source donation. Liability limited to intent and gross negligence. Use at own risk.

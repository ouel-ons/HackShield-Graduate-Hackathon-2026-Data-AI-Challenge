# DeepCore — VeriClaim

**HackShield Graduate Hackathon 2026 · Data & AI Track**

An evidence-driven, local-first prototype for automobile insurance claim assessment. VeriClaim extracts structured evidence from claim forms, repair documents and synthetic damage images, retrieves applicable policy clauses, identifies contradictions and produces explainable coverage decisions or review recommendations.

> Research prototype using fictional insurance data. Not a production claims adjudication system. Fraud signals indicate reasons for review, not proof of fraud.

## Results at a glance

| Metric | Official development set | Additional synthetic benchmark |
|---|---:|---:|
| Claims | 4 | 20 |
| Coverage accuracy | 100% | 100% |
| Routing accuracy | 100% | 100% |
| Risk classification accuracy | 100% | 100% |
| Automatic routing | 50% | 60% |
| Human review | 25% | 20% |
| Fraud review | 25% | 20% |
| Invalid citation references | 0 / 51 | 0 / 244 |
| Required clause recall | 100% | 100% |
| Processing failures | 0 | 0 |
| Mean processing latency | 3.34 ms | 3.87 ms |
| P95 processing latency | 4.35 ms | 6.54 ms |

All 16 robustness scenarios passed. Across both claim sets, 14 of 24 claims were routed automatically, five to human review and five to fraud review. The combined mean processing latency was 3.78 ms. External API charges were zero. These are synthetic regression results, not estimates of real-world accuracy.

## Architecture

```mermaid
flowchart TD
    A[Claim dossier] --> B[Validation and normalization]
    B --> F[Form specialist]
    B --> D[Document specialist: PDF / TXT / OCR]
    B --> V[Image specialist: synthetic SVG / raster quality]
    B --> R[Policy lookup and BM25 clause retrieval]
    F --> E[Structured evidence]
    D --> E
    V --> E
    R --> E
    E --> G[Fraud signal scoring]
    E --> H[Consistency audit]
    E --> S[Validated EvidenceStore]
    G --> S
    H --> S
    S --> I[Blind arbiter]
    I --> J[Citation validation]
    J --> K[Automatic decision]
    J --> L[Human review]
    J --> M[Fraud review]
    J --> N[Reject invalid output]
```

The Python orchestrator coordinates extraction and validation deterministically. The arbiter receives the validated EvidenceStore, rather than raw documents or the original claim object. Every emitted decision citation is checked against existing evidence identifiers and, where applicable, the corresponding contract clause. Structured fraud traces preserve signal weights and supporting evidence IDs outside the official EvidenceStore schema.

## Features

- Pydantic input models, attachment validation and official JSON Schema validation.
- Form extraction, native PDF/TXT parsing, and local English/French Tesseract OCR fallback for scanned PDFs.
- Synthetic SVG damage annotation extraction and raster image quality checks. Unsupported real photographs require review; the experimental detector is not deployed.
- BM25 lexical retrieval using bm25s with Lucene scoring, supplemented by deterministic retrieval of applicable clauses.
- Policy validity, coverage and deductible checks.
- Explainable fraud signals, consistency checks and conservative review routing.
- Local FastAPI service, Streamlit dashboard, JSON outputs and reproducible evaluation scripts.

## Installation

Requirements: Python 3.12, uv, and Tesseract with English and French language packs. The following system commands target Ubuntu/WSL2.

```bash
sudo apt update
sudo apt install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-fra libgl1 libglib2.0-0
uv sync --frozen
tesseract --list-langs
```

No external LLM credentials are required for the operational pipeline. The lockfile also includes dependencies used for local ML experimentation.

## Run the prototype

```bash
make run
make demo
make claim CLAIM=CLM-SYN-003
uv run python main.py --claim-id CLM-SYN-001 --json
```

Default input: `data/synthetic-dataset/claims.json` and `policies.json`. Default output: `results/decisions.json`.

To launch the dashboard, use two terminals:

```bash
make api
```

```bash
make dashboard
```

Open `http://127.0.0.1:8501`. API documentation is available at `http://127.0.0.1:8000/docs`.

### API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/claims` | List registered claims |
| GET | `/claims/{claim_id}` | Claim details |
| POST | `/claims/{claim_id}/analyze` | Process a claim |
| POST | `/analyze/batch` | Process a batch |

The service is intended for local demonstration, not public deployment.


## Intelligence Studio

VeriClaim provides an interactive Next.js dashboard for claim
investigation, explainable fraud assessment, evidence visualization,
review routing, and benchmark analysis.

### Quick start

Requirements: Python, uv, Node.js and npm.

```bash
make install
make frontend-install
```

Start the backend:

```bash
make api
```

In another terminal:

```bash
make frontend
```

Open http://localhost:3000.

The Streamlit dashboard remains available through `make dashboard`.

## Demonstration cases

| Claim | Coverage | Route | Reason |
|---|---|---|---|
| CLM-SYN-001 | Covered | Automatic | Consistent collision evidence; €1,850 repair minus €300 deductible = €1,550 |
| CLM-SYN-002 | Undetermined | Human review | Missing repair evidence |
| CLM-SYN-003 | Undetermined | Fraud review | Contradictory amount and date; heuristic score 0.75 |
| CLM-SYN-004 | Not covered | Automatic | Mechanical failure excluded by the synthetic contract |

## Fraud and coverage reasoning

The fraud detector identifies material discrepancies in repair amounts, dates and conflicting document totals. Signal weights are aggregated into a bounded heuristic score. Material inconsistencies can trigger review even below the high-risk threshold. Missing evidence alone is not proof of fraud. OCR-derived fields require human verification and are excluded from independent fraud-signal generation.

The arbiter evaluates validated evidence and applicable contract clauses C-01 through C-05. Coverage and review routing are separate outputs. Compensation is calculated only for covered automatic decisions.

## Evaluation and reproducibility

```bash
make check
make evaluate
make evaluate-holdout
make coverage
```

The official benchmark contains four development cases. The additional benchmark contains twenty authored scenarios with separate reference labels; it reuses synthetic image fixtures and is not independently annotated or blinded. Predictions are generated before loading reference labels. The robustness suite covers missing, corrupted, contradictory and invalid inputs.

Fraud-review classification across both benchmarks: 5 true positives, 14 true negatives, 0 false positives and 0 false negatives (19 evaluated samples; five unknown-risk samples excluded). Precision, recall and F1 were 1.0 on these synthetic labels only.

Measured environment: Python 3.12.3, Linux/WSL2 x86_64, CPU execution. Claim-processing latency excludes application startup, dashboard rendering and scanned-document OCR benchmarking. No external model calls were made during the claim benchmarks.

Reports:

- `results/evaluation.json` — official metrics
- `results/perturbations.json` — robustness scenarios
- `results/predictions.csv` — official predictions
- `results/final/holdout-evaluation.json` — additional benchmark metrics
- `results/final/holdout-predictions.json` — additional predictions
- `results/vision-training.json` and `results/vision-evaluation.json` — ML experiment results

## Experimental vehicle damage detection

A separate CPU-based YOLO11n pilot used the VehiDE vehicle damage dataset, converting polygon annotations to bounding boxes. The pilot used three epochs, 320-pixel inputs and requested splits of 500 training, 100 validation and 100 test images.

| Pilot test metric | Result |
|---|---:|
| Precision | 88.49% |
| Recall | 3.17% |
| mAP@50 | 1.78% |
| mAP@50–95 | 0.61% |
| CPU inference per image | 12.04 ms |

Low recall and mAP make the detector unsuitable for operational insurance decisions. A larger V2 experiment was interrupted; no completed V2 performance claim is made. Model weights and external images are not intended for inclusion in the repository.

Dataset source: [VehiDE on Kaggle](https://www.kaggle.com/datasets/hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection). Verify dataset and model licensing before downloading or redistributing artifacts. The core demo does not require this dataset.

## Repository structure

```text
src/                 Core processing engine
  agents/            Form, document, OCR and image extraction
  retrieval/         BM25 index and contract reasoning
  fraud/             Fraud signals and scoring
  decision/          Consistency auditor and blind arbiter
  api.py             Local REST API
  orchestrator.py    Deterministic pipeline
contracts/           Official EvidenceStore schema
data/                Synthetic fixtures and benchmark inputs
dashboard/           Streamlit interface
evaluation/          Metrics, robustness and benchmark scripts
scripts/             Experimental dataset and ML tooling
tests/               Automated regression tests
results/             Measured evaluation artifacts
```

## Limitations and future work

- Synthetic claim accuracy cannot establish production performance; independent real-world validation is required.
- Fraud scores and confidence values are not calibrated probabilities.
- Citation checks validate identifiers and clause mappings, not independently assessed semantic entailment.
- SVG annotations are synthetic fixtures, not real photographic damage recognition.
- OCR fallback targets fully scanned PDFs; mixed scanned/native documents and photographed repair estimates need further integration.
- Blind arbitration is an interface-level boundary, not complete process or filesystem isolation.
- The outside-root robustness scenario was rejected for its unsupported extension; that result alone does not establish path-traversal protection.
- The local API lacks production authentication and the review queue is not a persistent case-management system.
- Zero external API charges exclude local compute and infrastructure costs.

Future work includes independently annotated claim evaluation, calibrated risk scoring, stronger provenance and isolation, validated photographic damage detection and persistent reviewer feedback.

## Team and challenge

**DeepCore** — HackShield Graduate Hackathon 2026, Data & AI track.

Challenge organized by AXA GBS Morocco, École Centrale Casablanca and SecDojo. Original challenge materials and the official evidence schema are retained in the repository.

Submission branch: `BRANCH_DeepCore`.


"""Central project configuration."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data"
CONTRACTS_DIR = ROOT_DIR / "contracts"
RESULTS_DIR = ROOT_DIR / "results"

SYNTHETIC_DIR = DATA_DIR / "synthetic-dataset"
SAMPLE_DIR = DATA_DIR / "sample-claim"

CLAIMS_PATH = SYNTHETIC_DIR / "claims.json"
POLICIES_PATH = SYNTHETIC_DIR / "policies.json"

POLICY_CONTRACT_PATH = SYNTHETIC_DIR / "contracts/auto-policy-synthetic.md"

EVIDENCE_SCHEMA_PATH = CONTRACTS_DIR / "evidence-store.schema.json"

EXPECTED_RESULTS_PATH = SYNTHETIC_DIR / "expected-results.json"

MAX_ATTACHMENT_SIZE = 20 * 1024 * 1024
MAX_JSON_SIZE = 10 * 1024 * 1024

SUPPORTED_IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".svg"}

SUPPORTED_DOCUMENTS = {".pdf", ".txt"}

SUPPORTED_AUDIO = {".wav", ".mp3", ".ogg", ".m4a"}

FRAUD_REVIEW_THRESHOLD = 0.65
MIN_EVIDENCE_CONFIDENCE = 0.60

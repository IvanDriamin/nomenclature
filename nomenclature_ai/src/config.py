from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "nomenclature_model.joblib"
REQUIRED_COLUMNS = ("Полное наименование МТР", "Замены")
TOP_K = 5
RANDOM_STATE = 42

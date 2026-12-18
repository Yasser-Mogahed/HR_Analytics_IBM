from pathlib import Path
REPO_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = REPO_ROOT / "streamlit_app"
DATA_DIR, OUTPUTS_DIR, ASSETS_DIR = REPO_ROOT / "Data", REPO_ROOT / "outputs", APP_DIR / "assets"

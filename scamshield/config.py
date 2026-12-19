from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
INDIA = ROOT / "data" / "india"
CACHE = ROOT / "data" / "cache"
MODELS = ROOT / "models"
RESULTS = ROOT / "results"

SMS_FILE = RAW / "SMSSpamCollection"
PHISH_FILE = RAW / "PhiUSIIL_Phishing_URL_Dataset.csv"


def tranco_file():
    files = sorted(RAW.glob("tranco*.csv"))
    return files[0] if files else RAW / "tranco_Q2ZV4.csv"


SEED = 42
INDIA_WEIGHT = 4.0  # sample weight of India-style messages when adapting the text model
DECISION_THRESHOLD = 0.5

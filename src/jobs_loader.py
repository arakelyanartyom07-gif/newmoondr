import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_jobs() -> dict:
    with open(BASE_DIR / "jobs.json", encoding="utf-8") as file:
        return json.load(file)
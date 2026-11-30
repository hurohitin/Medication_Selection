import os
import csv
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
TRAINING_DATA_PATH = os.path.join(DATA_DIR, "training_data.csv")
CONTRAINDICATIONS_PATH = os.path.join(DATA_DIR, "contraindications.csv")

_CONTRAINDICATIONS = None


def _load_contraindications() -> dict:
    global _CONTRAINDICATIONS
    if _CONTRAINDICATIONS is not None:
        return _CONTRAINDICATIONS

    _CONTRAINDICATIONS = {}
    if not os.path.exists(CONTRAINDICATIONS_PATH):
        print(f"Файл противопоказаний не найден: {CONTRAINDICATIONS_PATH}")
        return _CONTRAINDICATIONS

    with open(CONTRAINDICATIONS_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            drug = (row.get("drug_name") or "").strip()
            cons_str = (row.get("contraindications") or "").strip()
            if drug and cons_str:
                cons_list = [c.strip() for c in cons_str.split(";") if c.strip()]
                _CONTRAINDICATIONS[drug] = cons_list

    print(f"Загружено противопоказаний для {len(_CONTRAINDICATIONS)} препаратов.")
    return _CONTRAINDICATIONS


def get_drugs_df() -> pd.DataFrame:
    return pd.read_csv(TRAINING_DATA_PATH)


def get_contraindications(drug_name: str) -> list:
    data = _load_contraindications()
    if drug_name in data:
        return data[drug_name]
    for k, v in data.items():
        if k.lower() == drug_name.lower():
            return v
    return []
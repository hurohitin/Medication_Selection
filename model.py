import os
import re
import csv
import torch
import numpy as np
import pandas as pd
from transformers import AutoTokenizer, AutoModel

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

MODEL_NAME_EN = "sentence-transformers/all-MiniLM-L6-v2"
CACHE_PATH = os.path.join(DATA_DIR, "embeddings_cache.npz")
TRAINING_DATA_PATH = os.path.join(DATA_DIR, "training_data.csv")
TRANSLATIONS_PATH = os.path.join(DATA_DIR, "symptom_translations.csv")
DRUG_TRANSLATIONS_PATH = os.path.join(DATA_DIR, "drug_translations.csv")

NON_DRUG_PATTERNS = [

    "cbt", "therapy", "counseling", "lifestyle", "behavioral", "psychotherapy",
    "group therapy", "support group", "motivational", "психо",

    "surgery", "surgical", "cholecystectomy", "excision", "drainage",
    "incision", "transfusion", "dialysis", "endoscopic", "biopsy",
    "hemostasis", "ligation", "appendectomy", "replacement", "decompression",
    "discectomy", "tympanoplasty", "tympanostomy", "curettage", "peels",
    "операция", "удаление", "иссечение", "дренирование", "пункция",

    "monitor", "ultrasound", "ecg", "mri", "ct ", "x-ray", "screening",
    "histopathology", "follow-up", "reassurance", "мониторинг", "узи",

    "ssris", "nsaids", "нпвс", "antibiotics", "антибиотики",
    "corticosteroids", "кортикостероиды", "anticholinergics", "антихолинергики",
    "analgesics", "анальгетики", "antihistamines", "антигистаминные",
    "antipyretics", "жаропонижающие", "diuretics", "диуретики",
    "beta-blockers", "бета-блокаторы", "ace inhibitors", "ингибиторы",
    "opioids", "опиоиды", "statins", "статины",
    "antipsychotics", "антипсихотики", "antidepressants", "антидепрессанты",
    "benzodiazepines", "бензодиазепины", "bronchodilators", "бронходилататоры",
    "expectorants", "отхаркивающие", "decongestants", "деконгестанты",
    "laxatives", "слабительные", "antiemetics", "противорвотные",
    "prokinetics", "прокинетики", "местные анестетики", "нервные блокады",
    "натальные", "интраназальные", "деконгестанты", "антациды",

    "rest", "avoid", "hydration", "iv fluids", "npo", "fasting",
    "diet", "dietary", "nutrition", "supplement", "vitamin",
    "probiotic", "fiber", "mineral", "iron", "zinc", "folic",
    "weight loss", "physical activity", "exercise", "physiotherapy",
    "occupational", "speech", "wound care", "cold", "warm", "ice pack",
    "heat therapy", "immobilization", "splinting", "crutches", "brace",
    "oxygen", "cpap", "nebuliz", "humidified", "saline",
    "dental", "fluoride", "toothpaste", "mouthwash", "shampoo",
    "moisturizer", "petroleum", "emollient", "bandage", "compression",
    "фитиль", "тампон", "полоскание", "компресс", "ванна", "массаж",
    "упражнение", "манёвр", "проба", "устройство", "аппарат", "раствор",
    "подгузник", "смена",

    "в некоторых случаях", "при инфекции", "при тяжёлых случаях",
    "при необходимости", "если необходимо", "только если", "if ", "for ",
    "от боли", "смазывающие", "прохладные"
]


def expand_drug_name(drug_name: str) -> list:
    match = re.search(r'(?:e\.g\.,?|eg\.,?|например,?)\s*(.+)', drug_name, re.IGNORECASE)
    if not match:
        return [drug_name]
    examples_str = match.group(1).rstrip(')').strip()
    drugs = [d.strip() for d in examples_str.split(',') if d.strip()]
    clean_drugs = []
    for d in drugs:
        low = d.lower()
        if low.startswith("if ") or " if " in low or "for " in low:
            continue
        if low in ("bacterial", "viral", "infection", "needed", "severe", "pain"):
            continue
        clean_drugs.append(d)
    return clean_drugs if clean_drugs else [drug_name]


def clean_drug_name(name: str) -> str:
    cleaned = re.sub(r'\s*\([^)]*\)', '', name)
    cleaned = re.sub(r'\s*(от боли|для облегчения|при необходимости|при инфекции|при тяжёлых случаях)', '', cleaned,
                     flags=re.IGNORECASE)
    return cleaned.strip()


def is_non_drug(name: str) -> bool:
    low = name.lower().strip()
    if not low or len(low) < 3:
        return True

    for p in NON_DRUG_PATTERNS:
        if p in low:
            return True

    if low.endswith(("ые", "ие", "ики", "иды", "озы", "аты", "ины", "аты", "иты", "оны")):
        return True

    if any(x in low for x in ["if ", "e.g.", "eg.", "if needed", "if bacterial"]):
        return True

    if low.startswith(("анти", "противо", "против", "нестероид", "иммуно", "интраназальные", "назальные")):
        return True

    return False


class SymptomMatcher:
    def __init__(self):
        print(f"Загрузка модели {MODEL_NAME_EN}...")
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME_EN)
        self.model = AutoModel.from_pretrained(MODEL_NAME_EN)
        self.model.eval()
        print("Модель загружена.")

        print(f"Загрузка {TRAINING_DATA_PATH}...")
        self.df = pd.read_csv(TRAINING_DATA_PATH)
        print(f"Строк в датасете: {len(self.df)}")

        self.translations = {}
        if os.path.exists(TRANSLATIONS_PATH):
            with open(TRANSLATIONS_PATH, encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    ru = (row.get("ru") or "").strip().lower()
                    en = (row.get("en") or "").strip()
                    if ru and en:
                        self.translations[ru] = en
            print(f"Загружено переводов симптомов RU->EN: {len(self.translations)}")

        self.translations_en_ru = {}
        for ru, en in self.translations.items():
            if en not in self.translations_en_ru:
                self.translations_en_ru[en] = ru
        print(f"Обратный словарь симптомов EN->RU: {len(self.translations_en_ru)}")

        self.drug_translations = {}
        if os.path.exists(DRUG_TRANSLATIONS_PATH):
            with open(DRUG_TRANSLATIONS_PATH, encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    en = (row.get("en") or "").strip().lower()
                    ru = (row.get("ru") or "").strip()
                    if en and ru:
                        self.drug_translations[en] = ru
            print(f"Загружено переводов препаратов: {len(self.drug_translations)}")
        else:
            print(f"Словарь препаратов не найден: {DRUG_TRANSLATIONS_PATH}")

        self.unique_symptoms = (
            self.df["symptoms_text"].drop_duplicates().reset_index(drop=True)
        )
        print(f"Уникальных текстов симптомов: {len(self.unique_symptoms)}")

        self._load_or_compute_embeddings()

    def _get_embedding(self, text: str) -> np.ndarray:
        inputs = self.tokenizer(
            text, return_tensors="pt", truncation=True,
            padding=True, max_length=128
        )
        with torch.no_grad():
            outputs = self.model(**inputs)
        emb = outputs.last_hidden_state.mean(dim=1).squeeze(0).numpy()
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm
        return emb

    def _load_or_compute_embeddings(self):
        if os.path.exists(CACHE_PATH):
            print(f"Загрузка кэша эмбеддингов из {CACHE_PATH}...")
            data = np.load(CACHE_PATH, allow_pickle=True)
            cached_emb = data["embeddings"]
            cached_texts = data["texts"]
            if len(cached_texts) == len(self.unique_symptoms):
                self.symptom_embeddings = cached_emb
                print("Кэш актуален.")
                return
            print("Кэш устарел. Пересчитываем...")

        print(f"Вычисление эмбеддингов для {len(self.unique_symptoms)} текстов...")
        embeddings = []
        for i, text in enumerate(self.unique_symptoms):
            embeddings.append(self._get_embedding(str(text)))
            if (i + 1) % 500 == 0:
                print(f"  Обработано {i + 1}/{len(self.unique_symptoms)}")

        self.symptom_embeddings = np.vstack(embeddings).astype(np.float32)
        np.savez_compressed(
            CACHE_PATH,
            embeddings=self.symptom_embeddings,
            texts=self.unique_symptoms.values
        )
        print(f"Эмбеддинги сохранены в {CACHE_PATH}")

    def _translate_to_en(self, text: str) -> str:
        if not self.translations:
            return text
        result = text.lower()
        for ru in sorted(self.translations, key=len, reverse=True):
            if ru in result:
                result = result.replace(ru, self.translations[ru])
        return result

    def translate_example_to_ru(self, text: str) -> str:
        if not self.translations_en_ru:
            return text
        result = text.lower()
        for en in sorted(self.translations_en_ru, key=len, reverse=True):
            if en in result:
                result = result.replace(en, self.translations_en_ru[en])
        return result

    def translate_drug_to_ru(self, drug_name: str) -> str:
        return self.drug_translations.get(drug_name.lower(), drug_name)

    def find_drugs(self, user_symptoms: str, top_texts: int = 30, top_drugs: int = 15):
        translated = self._translate_to_en(user_symptoms)
        if translated != user_symptoms.lower():
            print(f"Перевод ввода: '{user_symptoms}' -> '{translated}'")

        user_emb = self._get_embedding(translated)
        similarities = self.symptom_embeddings @ user_emb

        top_idx = np.argsort(similarities)[::-1][:top_texts]
        top_scores = similarities[top_idx]

        drug_scores = {}
        for idx, score in zip(top_idx, top_scores):
            if score <= 0:
                continue
            sym_text = self.unique_symptoms.iloc[idx]
            drug_rows = self.df[self.df["symptoms_text"] == sym_text]

            for drug_raw in drug_rows["drug_name"].unique():
                if is_non_drug(drug_raw):
                    continue
                for drug in expand_drug_name(drug_raw):
                    drug = clean_drug_name(drug)
                    if is_non_drug(drug):
                        continue
                    if drug not in drug_scores:
                        drug_scores[drug] = {"score": 0.0, "count": 0, "examples": []}
                    drug_scores[drug]["score"] += float(score)
                    drug_scores[drug]["count"] += 1
                    if len(drug_scores[drug]["examples"]) < 2:
                        drug_scores[drug]["examples"].append(sym_text[:80] + "...")

        for info in drug_scores.values():
            info["avg_score"] = info["score"] / info["count"]

        ranked = sorted(drug_scores.items(), key=lambda x: x[1]["avg_score"], reverse=True)

        results = []
        for drug, info in ranked[:top_drugs]:
            results.append({
                "drug_name": drug,
                "drug_name_ru": self.translate_drug_to_ru(drug),
                "score": info["avg_score"],
                "examples": info["examples"],
                "examples_ru": [self.translate_example_to_ru(ex) for ex in info["examples"]],
            })
        return results
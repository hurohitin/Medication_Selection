import pandas as pd
import ast
import re

SYMPTOMS_PATH = "data/Diseases_and_Symptoms_dataset.csv"
MEDICATIONS_PATH = "data/medications.csv"
OUTPUT_PATH = "data/training_data.csv"

def normalize_name(s: str) -> str:
    s = str(s).strip().lower()
    s = re.sub(r"\s+", " ", s)
    s = s.replace("_", " ")
    return s

def main():
    print("Загрузка Diseases_and_Symptoms_dataset.csv...")
    df_symptoms = pd.read_csv(SYMPTOMS_PATH)
    print(f"Загружено строк: {len(df_symptoms)}")
    print(f"Первые 5 колонок: {list(df_symptoms.columns[:5])}")

    disease_col = "diseases"
    if disease_col not in df_symptoms.columns:
        candidates = [c for c in df_symptoms.columns if "disease" in c.lower()]
        if not candidates:
            raise ValueError("Не найдена колонка с болезнями!")
        disease_col = candidates[0]
    print(f"Используем колонку болезни: '{disease_col}'")

    symptom_cols = [c for c in df_symptoms.columns if c != disease_col]
    print(f"Количество симптомов: {len(symptom_cols)}")

    def row_to_symptoms(row):
        present = [col for col in symptom_cols if row[col] == 1]
        return ", ".join(present) if present else ""

    print("Преобразование бинарных признаков в текст...")
    df_symptoms["symptoms_text"] = df_symptoms.apply(row_to_symptoms, axis=1)

    df_merged = df_symptoms[["symptoms_text", disease_col]].copy()
    df_merged = df_merged.rename(columns={disease_col: "disease"})

    before = len(df_merged)
    df_merged = df_merged[df_merged["symptoms_text"] != ""]
    print(f"Удалено строк без симптомов: {before - len(df_merged)}")

    df_merged["disease_norm"] = df_merged["disease"].apply(normalize_name)
    print(f"Уникальных болезней в основном датасете: {df_merged['disease_norm'].nunique()}")
    print("Примеры болезней:", df_merged["disease_norm"].drop_duplicates().head(5).tolist())

    print("\nЗагрузка medications.csv...")
    df_meds = pd.read_csv(MEDICATIONS_PATH)
    print(f"Колонки: {list(df_meds.columns)}")

    disease_med_col = "Disease"
    med_col = "Medication"

    rows_expanded = []
    parse_errors = 0
    for _, row in df_meds.iterrows():
        disease = str(row[disease_med_col]).strip()
        meds_raw = row[med_col]

        if isinstance(meds_raw, str):
            try:
                meds_list = ast.literal_eval(meds_raw)
                if not isinstance(meds_list, list):
                    meds_list = [str(meds_list)]
            except (ValueError, SyntaxError):
                cleaned = meds_raw.strip("[]").replace("'", "").replace('"', "")
                meds_list = [m.strip() for m in cleaned.split(",") if m.strip()]
                parse_errors += 1
        elif isinstance(meds_raw, list):
            meds_list = meds_raw
        else:
            meds_list = [str(meds_raw)]

        for med in meds_list:
            med = str(med).strip()
            if med:
                rows_expanded.append({"disease_norm": normalize_name(disease),
                                      "drug_name": med})

    df_meds_expanded = pd.DataFrame(rows_expanded)
    print(f"Лекарств после разворачивания: {len(df_meds_expanded)}")
    if parse_errors:
        print(f"  (из них {parse_errors} строк распарсено fallback-методом)")
    print(f"Уникальных болезней в medications: {df_meds_expanded['disease_norm'].nunique()}")
    print("Примеры болезней:", df_meds_expanded["disease_norm"].drop_duplicates().head(5).tolist())

    set_a = set(df_merged["disease_norm"].unique())
    set_b = set(df_meds_expanded["disease_norm"].unique())
    common = set_a & set_b
    print(f"\nБолезней в основном датасете: {len(set_a)}")
    print(f"Болезней в medications: {len(set_b)}")
    print(f"Общих (по нормализованному имени): {len(common)}")

    if len(common) == 0:
        print("\nПересечений нет! Названия болезней в двух файлах не совпадают.")
        print("Примеры из основного:", sorted(set_a)[:10])
        print("Примеры из medications:", sorted(set_b)[:10])
        print("Нужна ручная таблица соответствий (mapping). Останов.")
        return

    if len(common) < 10:
        print("Пересечений мало, проверьте названия:")
        print("Общие:", sorted(common))

    print("\nОбъединение данных...")
    df_final = df_merged.merge(df_meds_expanded, on="disease_norm", how="inner")
    print(f"Итоговых строк: {len(df_final)}")
    print(f"Уникальных болезней: {df_final['disease_norm'].nunique()}")
    print(f"Уникальных лекарств: {df_final['drug_name'].nunique()}")

    df_final = df_final[["symptoms_text", "drug_name"]].drop_duplicates()
    df_final.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\nГотово! Сохранено {len(df_final)} строк в {OUTPUT_PATH}")
    print(f"Пример:\n{df_final.head()}")

if __name__ == "__main__":
    main()
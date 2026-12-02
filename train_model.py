"""Train the adult BMI classifier (kept separate from pediatric ML).
Usage: python train_model.py data/nutrition/adult_nutrition_original.csv
"""
import os, sys
import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

COLUMNS = {"age": "Age", "gender": None, "height": "Height", "weight": "Weight", "label": "BmiClass"}
AGE_UNIT = "years"
HEIGHT_UNIT = "m"
LABEL_MAP = {"Underweight": "Undernutrition", "Normal Weight": "Normal", "Overweight": "Overnutrition",
             "Obese Class 1": "Overnutrition", "Obese Class 2": "Overnutrition", "Obese Class 3": "Overnutrition"}
ALL_FEATURES = ["age_months", "sex", "height_cm", "weight_kg", "bmi"]
BASE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    raw = pd.read_csv(path)
    df = pd.DataFrame({"age": pd.to_numeric(raw[COLUMNS["age"]], errors="coerce"),
                       "height": pd.to_numeric(raw[COLUMNS["height"]], errors="coerce"),
                       "weight": pd.to_numeric(raw[COLUMNS["weight"]], errors="coerce"),
                       "label": raw[COLUMNS["label"]].astype(str).str.strip()})
    df["age_months"] = df.age * (12 if AGE_UNIT == "years" else 1)
    df["height_cm"] = df.height * (100 if HEIGHT_UNIT == "m" else 1)
    df["weight_kg"] = df.weight
    df["label"] = df.label.map(LABEL_MAP).fillna(df.label)
    df["bmi"] = df.weight_kg / (df.height_cm / 100) ** 2
    features = [x for x in ALL_FEATURES if x != "sex"]
    df = df.dropna(subset=features + ["label"])
    df = df[df.age_months >= 229]
    df = df[df.height_cm.between(100, 230) & df.weight_kg.between(20, 300)]
    print(f"Adult rows retained: {len(df)}")
    return df, features


def main(path):
    df, features = load(path)
    if len(df) < 20 or df.label.nunique() < 2:
        raise SystemExit("Not enough valid adult rows/classes to train.")
    X, y = df[features], df.label
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.2, stratify=y, random_state=42)
    models = {"Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
              "Random Forest": RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=42),
              "Gradient Boosting": GradientBoostingClassifier(random_state=42)}
    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    best_name, best_score = None, -1
    for name, model in models.items():
        score = cross_val_score(model, Xtr, ytr, cv=cv, scoring="f1_macro").mean()
        print(f"{name}: CV macro-F1={score:.3f}")
        if score > best_score: best_name, best_score = name, score
    best = models[best_name].fit(Xtr, ytr)
    pred = best.predict(Xte)
    print(f"Best: {best_name}; test macro-F1={f1_score(yte, pred, average='macro'):.3f}")
    print(classification_report(yte, pred, zero_division=0))
    print(confusion_matrix(yte, pred, labels=sorted(y.unique())))
    joblib.dump({"model": best, "features": features, "classes": list(best.classes_),
                 "age_range": (float(df.age_months.min()), float(df.age_months.max()))},
                os.path.join(BASE, "nutrition_model.joblib"))
    print("Saved nutrition_model.joblib")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])

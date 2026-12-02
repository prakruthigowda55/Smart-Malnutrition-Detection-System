"""Train optional pediatric ML model from a real, labelled child dataset.

CSV required columns: age_months, sex, height_cm, weight_kg, category.
sex: boys/girls or male/female; category: Normal/Undernutrition/Overnutrition.
Optional WHO columns: WAZ, HAZ, WHZ, BAZ.
Never use the adult BMI CSV as child training data.
"""
import argparse
import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

BASE = os.path.dirname(os.path.abspath(__file__))
FEATURES = ["age_months", "sex", "height_cm", "weight_kg", "bmi"]


def main(path):
    raw = pd.read_csv(path)
    required = {"age_months", "sex", "height_cm", "weight_kg", "category"}
    missing = required - set(raw.columns)
    if missing:
        raise SystemExit(f"Missing columns: {sorted(missing)}")
    df = raw.copy()
    df["sex"] = df["sex"].astype(str).str.strip().str.lower().map(
        {"boys": 1, "boy": 1, "male": 1, "m": 1, "girls": 0, "girl": 0, "female": 0, "f": 0})
    for c in ["age_months", "height_cm", "weight_kg"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["category"] = df["category"].astype(str).str.strip()
    df["bmi"] = df["weight_kg"] / (df["height_cm"] / 100) ** 2
    df = df[df["age_months"].between(0, 228) & df["height_cm"].between(40, 230) & df["weight_kg"].between(1, 200)]
    df = df.dropna(subset=FEATURES + ["category"])
    df = df[df["category"].isin(["Normal", "Undernutrition", "Overnutrition"])]
    if len(df) < 30 or df["category"].nunique() < 2:
        raise SystemExit("Need at least 30 valid child records and at least two classes; more data is strongly recommended.")
    counts = df["category"].value_counts()
    if counts.min() < 2:
        raise SystemExit("Each class needs at least two records for stratified evaluation.")
    X, y = df[FEATURES], df["category"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    candidates = {
        "Random Forest": RandomForestClassifier(n_estimators=400, class_weight="balanced", random_state=42),
        "Extra Trees": ExtraTreesClassifier(n_estimators=400, class_weight="balanced", random_state=42),
        "Logistic Regression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced")),
    }
    folds = min(5, int(y_train.value_counts().min()))
    if folds < 2:
        raise SystemExit("Not enough training records per class for cross-validation.")
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)
    best_name, best_score, best = None, -1, None
    for name, model in candidates.items():
        score = cross_val_score(model, X_train, y_train, cv=cv, scoring="f1_macro").mean()
        print(f"{name}: CV macro-F1={score:.3f}")
        if score > best_score:
            best_name, best_score, best = name, score, model
    best.fit(X_train, y_train)
    pred = best.predict(X_test)
    print(f"\nSelected: {best_name}; held-out macro-F1={f1_score(y_test, pred, average='macro'):.3f}")
    print(classification_report(y_test, pred, zero_division=0))
    print("Confusion matrix labels:", sorted(y.unique()))
    print(confusion_matrix(y_test, pred, labels=sorted(y.unique())))
    out = os.path.join(BASE, "models", "child_nutrition_model.joblib")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    joblib.dump({"model": best, "features": FEATURES,
                 "classes": list(best.classes_),
                 "age_range": (float(df.age_months.min()), float(df.age_months.max())),
                 "training_rows": int(len(df)), "model_name": best_name}, out)
    print("Saved:", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", help="Path to real labelled child dataset")
    main(p.parse_args().csv)

"""Optional ML predictions. Adult model filename/feature contract remains compatible.
Child model is separate and is only used when a properly labelled child model exists.
"""
import os
import joblib
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
_ADULT_PATH = os.path.join(BASE, "nutrition_model.joblib")
_CHILD_PATH = os.path.join(BASE, "models", "child_nutrition_model.joblib")
_CACHE = {}


def _load(path, key):
    if key not in _CACHE:
        if not os.path.exists(path):
            return None
        _CACHE[key] = joblib.load(path)
    return _CACHE[key]


def predict(sex, age_months, weight_kg, height_cm, who_metrics=None):
    """Return (label, probabilities), or None if the relevant model is absent/out of range."""
    child = age_months <= 228
    path, key = (_CHILD_PATH, "child") if child else (_ADULT_PATH, "adult")
    bundle = _load(path, key)
    if bundle is None:
        return None
    lo, hi = bundle.get("age_range", (0, 10**6))
    if not lo <= age_months <= hi:
        return None
    values = {
        "age_months": age_months,
        "sex": 1 if sex == "boys" else 0,
        "height_cm": height_cm,
        "weight_kg": weight_kg,
        "bmi": weight_kg / (height_cm / 100) ** 2,
    }
    if who_metrics:
        values.update({
            "WAZ": who_metrics.get("WAZ"),
            "HAZ": who_metrics.get("HAZ"),
            "WHZ": who_metrics.get("WHZ"),
            "BAZ": who_metrics.get("BMI-for-age z"),
        })
    features = bundle["features"]
    if any(values.get(f) is None or pd.isna(values.get(f)) for f in features):
        return None
    row = pd.DataFrame([{f: values[f] for f in features}])
    model = bundle["model"]
    label = model.predict(row)[0]
    probs = dict(zip(model.classes_, model.predict_proba(row)[0])) if hasattr(model, "predict_proba") else {}
    return label, probs

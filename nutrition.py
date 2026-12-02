"""Nutrition assessment: WHO child standards/reference for ages 0-19; adult BMI unchanged."""
from who_zscore import compute_zscores

# Adult cutoffs retained from the user's original project.
SEVERE_UNDER = 16.0
MODERATE_UNDER = 17.0
NORMAL_FROM = 18.5
ADULT_WHO = (25.0, 30.0)
ADULT_ASIAN = (23.0, 25.0)


def bmi(weight_kg, height_cm):
    if height_cm <= 0:
        raise ValueError("Height must be greater than zero.")
    return weight_kg / ((height_cm / 100) ** 2)


def _result(category, severity, method, metrics, flags, advice):
    return {"category": category, "severity": severity, "method": method,
            "metrics": metrics, "flags": flags, "advice": advice}


ADVICE = {
    ("Undernutrition", "Severe"): "Urgent assessment by a paediatrician or health facility is recommended, especially if the child is unwell or has bilateral pitting oedema.",
    ("Undernutrition", "Moderate"): "Arrange review with a paediatrician or trained health worker and assess feeding, illness and growth history.",
    ("Undernutrition", "Mild"): "Review dietary quality and feeding practices with a qualified health worker; monitor the child's growth trajectory.",
    ("Overnutrition", "Overweight"): "Discuss healthy, age-appropriate food habits and activity with a paediatrician; avoid restrictive diets for children.",
    ("Overnutrition", "Obese"): "Arrange a paediatric assessment for a family-centred, age-appropriate care plan.",
    ("Normal", "Normal"): "The measured growth indicators are within the selected screening thresholds. Continue routine growth monitoring and balanced feeding.",
}


def _child_under5(sex, age_months, weight_kg, height_cm, measure, oedema):
    z = compute_zscores(sex, age_months, weight_kg, height_cm, measure=measure, oedema=oedema)
    flags = []
    waz, haz, whz = z.get("WAZ"), z.get("HAZ"), z.get("WHZ")
    if haz is not None and haz < -2:
        flags.append(f"Stunting (height-for-age z-score: {haz:.2f})")
    if whz is not None and whz < -2:
        flags.append(f"Wasting (weight-for-length/height z-score: {whz:.2f})")
    if waz is not None and waz < -2:
        flags.append(f"Underweight (weight-for-age z-score: {waz:.2f})")
    if oedema:
        flags.append("Bilateral pitting oedema reported: urgent clinical assessment is required; weight-based z-scores may be invalid.")

    # WHO severe acute malnutrition screening: WHZ < -3; oedema is a danger sign.
    if oedema or any(v is not None and v < -3 for v in (waz, haz, whz)):
        cat, sev = "Undernutrition", "Severe"
    elif any(v is not None and v < -2 for v in (waz, haz, whz)):
        cat, sev = "Undernutrition", "Moderate"
    elif whz is not None and whz > 3:
        cat, sev = "Overnutrition", "Obese"
        flags.append(f"High weight-for-length/height (z-score: {whz:.2f})")
    elif whz is not None and whz > 2:
        cat, sev = "Overnutrition", "Overweight"
        flags.append(f"High weight-for-length/height (z-score: {whz:.2f})")
    else:
        cat, sev = "Normal", "Normal"
    metrics = {"BMI": bmi(weight_kg, height_cm)}
    metrics.update({k: v for k, v in z.items() if v is not None})
    return _result(cat, sev, "WHO Child Growth Standards (0-59 months)", metrics, flags, ADVICE[(cat, sev)])


def _child_5_19(sex, age_months, weight_kg, height_cm, oedema):
    z = compute_zscores(sex, age_months, weight_kg, height_cm, measure="H", oedema=oedema)
    baz, haz = z.get("BAZ"), z.get("HAZ")
    flags = []
    if haz is not None and haz < -2:
        flags.append(f"Low height-for-age (z-score: {haz:.2f})")
    if baz is not None and baz < -2:
        flags.append(f"Thinness (BMI-for-age z-score: {baz:.2f})")
    if oedema:
        flags.append("Oedema reported: seek prompt clinical assessment; BMI-based classification may be unreliable.")
    if baz is None:
        raise ValueError("WHO BMI-for-age z-score could not be calculated for these measurements.")
    if oedema or baz < -3:
        cat, sev = "Undernutrition", "Severe"
    elif baz < -2:
        cat, sev = "Undernutrition", "Moderate"
    elif baz > 2:
        cat, sev = "Overnutrition", "Obese"
    elif baz > 1:
        cat, sev = "Overnutrition", "Overweight"
    else:
        cat, sev = "Normal", "Normal"
    metrics = {"BMI": bmi(weight_kg, height_cm), "BMI-for-age z": baz}
    if haz is not None:
        metrics["Height-for-age z"] = haz
    if z.get("WAZ") is not None:
        metrics["Weight-for-age z"] = z["WAZ"]
    return _result(cat, sev, "WHO 2007 Growth Reference (5-19 years)", metrics, flags, ADVICE[(cat, sev)])


def _adult_assess(age_months, weight_kg, height_cm, asian_cutoffs=False):
    adult_advice = {
        ("Undernutrition", "Severe"): "Please see a doctor or health facility promptly for a full assessment.",
        ("Undernutrition", "Moderate"): "Increase energy- and protein-rich foods and consult a health worker or dietitian.",
        ("Undernutrition", "Mild"): "Improve diet quality and portions, and re-check in a few weeks.",
        ("Overnutrition", "Overweight"): "Focus on balanced meals and regular physical activity; monitor over time.",
        ("Overnutrition", "Obese"): "Consult a doctor or dietitian for a supervised plan.",
        ("Normal", "Normal"): "Nutrition status looks healthy. Keep up balanced eating and regular check-ups.",
    }
    b = bmi(weight_kg, height_cm)
    over, obese = ADULT_ASIAN if asian_cutoffs else ADULT_WHO
    if b < SEVERE_UNDER:
        cat, sev = "Undernutrition", "Severe"
    elif b < MODERATE_UNDER:
        cat, sev = "Undernutrition", "Moderate"
    elif b < NORMAL_FROM:
        cat, sev = "Undernutrition", "Mild"
    elif b < over:
        cat, sev = "Normal", "Normal"
    elif b < obese:
        cat, sev = "Overnutrition", "Overweight"
    else:
        cat, sev = "Overnutrition", "Obese"
    method = "BMI (adult, Asian/Indian cutoffs)" if asian_cutoffs else "BMI (adult, WHO cutoffs)"
    return _result(cat, sev, method, {"BMI": b}, [], adult_advice[(cat, sev)])


def assess(sex, age_months, weight_kg, height_cm, asian_cutoffs=False,
           measure=None, oedema=False):
    """Assess a child (0-228 completed months) or adult (229+ months).

    sex: 'boys' or 'girls'. Under 24 months, measure='L' means recumbent length;
    from 24 months, measure='H' means standing height. For adults the original
    BMI classification is retained unchanged.
    """
    if sex not in {"boys", "girls"}:
        raise ValueError("sex must be 'boys' or 'girls'.")
    if age_months < 0 or age_months > 1200:
        raise ValueError("Age is outside the supported range.")
    if weight_kg <= 0 or height_cm <= 0:
        raise ValueError("Weight and height must be greater than zero.")
    if age_months < 60:
        if not 45 <= height_cm <= 120:
            raise ValueError("For children under 5, length/height must be between 45 and 120 cm.")
        expected = "L" if age_months < 24 else "H"
        measure = (measure or expected).upper()
        if measure != expected:
            raise ValueError(f"For this age, use {'recumbent length (L)' if expected == 'L' else 'standing height (H)'}.")
        return _child_under5(sex, age_months, weight_kg, height_cm, measure, oedema)
    if age_months <= 228:
        return _child_5_19(sex, age_months, weight_kg, height_cm, oedema)
    return _adult_assess(age_months, weight_kg, height_cm, asian_cutoffs)

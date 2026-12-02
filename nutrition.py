from __future__ import annotations

from typing import Any

from who_zscore import compute_zscores


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    """Calculate BMI from kilograms and centimetres."""
    weight = float(weight_kg)
    height = float(height_cm)

    if weight <= 0:
        raise ValueError("Weight must be greater than zero.")

    if height <= 0:
        raise ValueError("Height must be greater than zero.")

    height_m = height / 100.0
    return weight / (height_m * height_m)


def _adult_assessment(
    weight_kg: float,
    height_cm: float,
    asian_cutoffs: bool,
) -> dict[str, Any]:
    bmi_value = calculate_bmi(weight_kg, height_cm)

    if asian_cutoffs:
        # Asian/Indian adult screening cutoffs:
        # <18.5 underweight; 18.5–<23 normal; 23–<25 overweight; >=25 obesity.
        if bmi_value < 16:
            category = "Undernutrition"
            severity = "Severe"
            advice = "Seek assessment from a qualified healthcare professional."
        elif bmi_value < 18.5:
            category = "Undernutrition"
            severity = "Underweight"
            advice = "Discuss nutrition and weight concerns with a healthcare professional."
        elif bmi_value < 23:
            category = "Normal"
            severity = "No BMI risk category identified"
            advice = "Maintain balanced nutrition and regular physical activity."
        elif bmi_value < 25:
            category = "Overnutrition"
            severity = "Overweight range"
            advice = "Discuss healthy eating and activity goals with a healthcare professional."
        else:
            category = "Overnutrition"
            severity = "Obesity range"
            advice = "Consider a healthcare assessment and a sustainable nutrition plan."

    else:
        # Adult BMI categories using standard WHO thresholds.
        if bmi_value < 16:
            category = "Undernutrition"
            severity = "Severe underweight range"
            advice = "Seek assessment from a qualified healthcare professional."
        elif bmi_value < 18.5:
            category = "Undernutrition"
            severity = "Underweight range"
            advice = "Discuss nutrition and weight concerns with a healthcare professional."
        elif bmi_value < 25:
            category = "Normal"
            severity = "Normal BMI range"
            advice = "Maintain balanced nutrition and regular physical activity."
        elif bmi_value < 30:
            category = "Overnutrition"
            severity = "Overweight range"
            advice = "Discuss healthy eating and activity goals with a healthcare professional."
        else:
            category = "Overnutrition"
            severity = "Obesity range"
            advice = "Consider a healthcare assessment and a sustainable nutrition plan."

    return {
        "category": category,
        "severity": severity,
        "method": "Adult BMI screening",
        "bmi": round(bmi_value, 2),
        "metrics": {"BMI": round(bmi_value, 2)},
        "flags": [],
        "advice": advice,
        "is_adult": True,
    }


def _format_zscore(value: float | None) -> str:
    return "Not available" if value is None else f"{value:.2f}"


def _child_assessment(
    sex: str,
    age_months: int | float,
    weight_kg: float,
    height_cm: float,
    measure: str,
    oedema: bool,
) -> dict[str, Any]:
    result = compute_zscores(
        sex=sex,
        age_months=age_months,
        weight_kg=weight_kg,
        height_cm=height_cm,
        measure=measure,
        oedema=oedema,
    )

    waz = result["waz"]  # weight-for-age
    haz = result["haz"]  # height/length-for-age
    whz = result["whz"]  # weight-for-length/height
    baz = result["baz"]  # BMI-for-age

    flags: list[str] = []
    metrics = {
        "BMI": _format_zscore(result["bmi"]),
        "Weight-for-age z-score (WAZ)": _format_zscore(waz),
        "Height/length-for-age z-score (HAZ)": _format_zscore(haz),
        "Weight-for-length/height z-score (WHZ)": _format_zscore(whz),
        "BMI-for-age z-score (BAZ)": _format_zscore(baz),
    }

    # Edema can make weight-based z-scores misleading. Do not classify from
    # those values when oedema is reported.
    if oedema:
        return {
            "category": "Needs clinical assessment",
            "severity": "Bilateral pitting oedema reported",
            "method": result["method"],
            "metrics": metrics,
            "flags": ["Bilateral pitting oedema requires prompt clinical assessment."],
            "advice": (
                "Please seek prompt assessment from a qualified healthcare "
                "professional. This app cannot diagnose or manage oedema."
            ),
            "is_adult": False,
        }

    if haz is not None and haz < -2:
        flags.append("Low height/length-for-age (possible stunting).")

    if waz is not None and waz < -2:
        flags.append("Low weight-for-age (underweight indicator).")

    if age_months < 60:
        # Under-five acute wasting is assessed using weight-for-length/height.
        if whz is None:
            category = "Unable to classify"
            severity = "WHO weight-for-length/height z-score unavailable"
            advice = "Check the child's age, sex, measurement position, height, and weight."
        elif whz < -3:
            category = "Undernutrition"
            severity = "Severe wasting range (WHZ < -3)"
            advice = "Seek prompt assessment from a qualified healthcare professional."
        elif whz < -2:
            category = "Undernutrition"
            severity = "Wasting range (WHZ < -2)"
            advice = "Arrange assessment with a qualified healthcare professional."
        elif whz > 2:
            category = "Possible overnutrition"
            severity = "High weight-for-length/height range (WHZ > +2)"
            advice = "Discuss growth and feeding with a qualified healthcare professional."
        else:
            category = "Normal"
            severity = "No wasting range identified by WHZ"
            advice = "Continue age-appropriate feeding and routine growth monitoring."

    else:
        # Ages 5–19: WHO BMI-for-age (BAZ) reference.
        if baz is None:
            category = "Unable to classify"
            severity = "WHO BMI-for-age z-score unavailable"
            advice = "Check the child's age, sex, standing height, and weight."
        elif baz < -3:
            category = "Undernutrition"
            severity = "Severe thinness range (BAZ < -3)"
            advice = "Arrange prompt assessment with a qualified healthcare professional."
        elif baz < -2:
            category = "Undernutrition"
            severity = "Thinness range (BAZ < -2)"
            advice = "Arrange assessment with a qualified healthcare professional."
        elif baz > 2:
            category = "Overnutrition"
            severity = "Obesity range (BAZ > +2)"
            advice = "Discuss growth and nutrition with a qualified healthcare professional."
        elif baz > 1:
            category = "Overnutrition"
            severity = "Overweight range (BAZ > +1)"
            advice = "Discuss growth and nutrition with a qualified healthcare professional."
        else:
            category = "Normal"
            severity = "No thinness or overweight range identified by BAZ"
            advice = "Continue balanced nutrition and routine growth monitoring."

    return {
        "category": category,
        "severity": severity,
        "method": result["method"],
        "metrics": metrics,
        "flags": flags,
        "advice": advice,
        "is_adult": False,
    }


def assess(
    sex: str,
    age_months: int | float,
    weight_kg: float,
    height_cm: float,
    asian_cutoffs: bool = False,
    measure: str = "H",
    oedema: bool = False,
) -> dict[str, Any]:
    """
    Route to the correct screening method.

    0–59 months: WHO Anthro.
    60–228 months: WHO AnthroPlus.
    229 months and older: adult BMI.
    """
    age = float(age_months)

    if age < 0:
        raise ValueError("Age cannot be negative.")

    if age < 60:
        return _child_assessment(
            sex=sex,
            age_months=age,
            weight_kg=weight_kg,
            height_cm=height_cm,
            measure=measure,
            oedema=oedema,
        )

    if age <= 228:
        return _child_assessment(
            sex=sex,
            age_months=age,
            weight_kg=weight_kg,
            height_cm=height_cm,
            measure="H",
            oedema=oedema,
        )

    return _adult_assessment(
        weight_kg=weight_kg,
        height_cm=height_cm,
        asian_cutoffs=asian_cutoffs,
    )
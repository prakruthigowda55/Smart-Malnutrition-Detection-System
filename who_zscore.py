from __future__ import annotations

import math
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any


R_SCRIPT = Path(__file__).with_name("who_calc.R")

# Find Rscript through PATH first, then check your known installation folders.
def find_rscript() -> str | None:
    rscript_from_path = shutil.which("Rscript")
    if rscript_from_path:
        return rscript_from_path

    possible_paths = [
        Path(r"C:\Users\prakr\R-4.6.2\bin\Rscript.exe"),
        Path(r"C:\Users\prakr\R-4.6.2\bin\x64\Rscript.exe"),
    ]

    for path in possible_paths:
        if path.is_file():
            return str(path)

    return None


def _to_number(value: Any) -> float | None:
    """Convert an R output value to a finite float, or None."""
    if value is None:
        return None

    text = str(value).strip()

    if not text or text.upper() in {"NA", "NAN", "NULL", "N/A"}:
        return None

    try:
        number = float(text)
    except (TypeError, ValueError):
        return None

    return number if math.isfinite(number) else None


def compute_zscores(
    sex: str,
    age_months: int | float,
    weight_kg: float,
    height_cm: float,
    measure: str = "H",
    oedema: bool = False,
) -> dict[str, Any]:
    """
    Calculate WHO growth z-scores for ages below 19 years.

    sex: "m"/"male"/"boy" or "f"/"female"/"girl"
    age_months: age in completed months
    measure: "L" for recumbent length, "H" for standing height
    oedema: whether bilateral pitting oedema is present
    """
    rscript = find_rscript()

    if not rscript:
        raise RuntimeError(
            "Rscript was not found. Checked PATH and these locations:\n"
            r"C:\Users\prakr\R-4.6.2\bin\Rscript.exe" "\n"
            r"C:\Users\prakr\R-4.6.2\bin\x64\Rscript.exe" "\n"
            "Confirm Rscript.exe exists there or add the correct R bin folder "
            "to your Windows PATH."
        )

    if not R_SCRIPT.exists():
        raise FileNotFoundError(
            f"WHO calculation script not found: {R_SCRIPT}\n"
            "Create who_calc.R in the same folder as who_zscore.py."
        )

    sex_text = str(sex).strip().lower()

    if sex_text in {"m", "male", "boy", "boys"}:
        sex_code = "m"
    elif sex_text in {"f", "female", "girl", "girls"}:
        sex_code = "f"
    else:
        raise ValueError("Sex must be male/boy or female/girl.")

    try:
        age = float(age_months)
        weight = float(weight_kg)
        height = float(height_cm)
    except (TypeError, ValueError) as exc:
        raise ValueError("Age, weight, and height must be numeric.") from exc

    if not math.isfinite(age) or age < 0:
        raise ValueError("Age in months must be a valid non-negative number.")

    if not math.isfinite(weight) or weight <= 0:
        raise ValueError("Weight must be greater than zero.")

    if not math.isfinite(height) or height <= 0:
        raise ValueError("Height must be greater than zero.")

    if age >= 229:
        raise ValueError(
            "WHO child z-scores are not calculated for ages 229 months or older. "
            "Use the adult BMI assessment."
        )

    measure_code = str(measure).strip().upper()

    if measure_code not in {"L", "H"}:
        raise ValueError("Measure must be 'L' or 'H'.")

    if age >= 60 and measure_code != "H":
        raise ValueError(
            "For ages 5–19 years, enter standing height and select 'H'."
        )

    oedema_code = "y" if bool(oedema) else "n"

    command = [
        rscript,
        str(R_SCRIPT),
        sex_code,
        str(age),
        str(weight),
        str(height),
        measure_code,
        oedema_code,
    ]

    # Ensure R's own bin folder is available to the R process as well.
    r_bin = str(Path(rscript).parent)
    env = os.environ.copy()
    env["PATH"] = r_bin + os.pathsep + env.get("PATH", "")

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env=env,
    )

    if completed.returncode != 0:
        details = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(
            "WHO R calculation failed.\n"
            f"Rscript used: {rscript}\n"
            f"Details: {details}\n"
            "Check that setup_who.R completed successfully."
        )

    parsed: dict[str, str] = {}

    for line in completed.stdout.splitlines():
        if "\t" not in line:
            continue

        key, value = line.split("\t", maxsplit=1)
        parsed[key.strip()] = value.strip()

    if "method" not in parsed:
        raise RuntimeError(
            "Could not read WHO results from R.\n"
            f"Rscript used: {rscript}\n"
            f"R output: {completed.stdout}"
        )

    return {
        "method": parsed["method"],
        "bmi": _to_number(parsed.get("bmi")),
        "waz": _to_number(parsed.get("waz")),
        "haz": _to_number(parsed.get("haz")),
        "whz": _to_number(parsed.get("whz")),
        "baz": _to_number(parsed.get("baz")),
    }
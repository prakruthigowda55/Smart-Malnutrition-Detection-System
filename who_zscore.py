"""WHO child growth z-scores through the WHO-maintained R packages.

0-59 months: WHO Child Growth Standards via R package `anthro`.
60-227 months: WHO 2007 reference via R package `anthroplus`.

Requires R and the R packages installed using setup_who.R.
"""
from __future__ import annotations
import shutil
import subprocess

_R_CODE = r'''
args <- commandArgs(trailingOnly=TRUE)
sex <- args[[1]]
age <- as.numeric(args[[2]])
weight <- as.numeric(args[[3]])
height <- as.numeric(args[[4]])
measure <- args[[5]]
oedema <- args[[6]]
if (age < 60) {
  suppressPackageStartupMessages(library(anthro))
  z <- anthro::anthro_zscores(
    sex=sex, age=age, is_age_in_month=TRUE,
    weight=weight, lenhei=height, measure=measure, oedema=oedema
  )
  vals <- c(WAZ=z$zwei[1], HAZ=z$zlen[1], WHZ=z$zwfl[1], BAZ=z$zbmi[1])
} else {
  suppressPackageStartupMessages(library(anthroplus))
  z <- anthroplus::anthroplus_zscores(
    sex=sex, age_in_months=age,
    height_in_cm=height, weight_in_kg=weight, oedema=oedema
  )
  vals <- c(WAZ=z$zwfa[1], HAZ=z$zhfa[1], BAZ=z$zbfa[1])
}
cat(paste(names(vals), ifelse(is.na(vals), "NA", sprintf("%.6f", vals)), sep="=", collapse="\n"))
'''


def compute_zscores(sex: str, age_months: int, weight_kg: float, height_cm: float,
                    measure: str | None = None, oedema: bool = False) -> dict[str, float | None]:
    """Return WHO WAZ/HAZ/WHZ/BAZ. sex='boys'/'girls'; measure='L' or 'H'."""
    rscript = shutil.which("Rscript") or shutil.which("Rscript.exe")
    if not rscript:
        raise RuntimeError("Rscript was not found. Install R, add it to PATH, then run setup_who.R.")
    sex_code = "m" if sex == "boys" else "f"
    if measure is None:
        measure = "L" if age_months < 24 else "H"
    measure = measure.upper()
    if measure not in {"L", "H"}:
        raise ValueError("measure must be 'L' (recumbent length) or 'H' (standing height).")
    cmd = [rscript, "-e", _R_CODE, sex_code, str(int(age_months)),
           str(float(weight_kg)), str(float(height_cm)), measure, "y" if oedema else "n"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if p.returncode:
        detail = (p.stderr or p.stdout).strip()
        raise RuntimeError("WHO R calculation failed. Check that anthro and anthroplus are installed. " + detail[-1200:])
    out: dict[str, float | None] = {}
    for line in p.stdout.strip().splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = None if v.strip() == "NA" else float(v)
    if not out:
        raise RuntimeError("WHO R calculation returned no z-scores.")
    return out

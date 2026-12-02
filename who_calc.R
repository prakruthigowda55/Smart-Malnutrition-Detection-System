# Usage:
# Rscript who_calc.R SEX AGE_MONTHS WEIGHT_KG HEIGHT_CM MEASURE OEDEMA
#
# SEX: m or f
# MEASURE: L = recumbent length, H = standing height
# OEDEMA: y or n

args <- commandArgs(trailingOnly = TRUE)

if (length(args) != 6) {
  stop(
    "Expected 6 arguments: SEX AGE_MONTHS WEIGHT_KG HEIGHT_CM MEASURE OEDEMA"
  )
}

sex <- tolower(trimws(args[1]))
age_months <- suppressWarnings(as.numeric(args[2]))
weight_kg <- suppressWarnings(as.numeric(args[3]))
height_cm <- suppressWarnings(as.numeric(args[4]))
measure <- toupper(trimws(args[5]))
oedema <- tolower(trimws(args[6]))

if (!(sex %in% c("m", "f"))) {
  stop("SEX must be m or f.")
}

if (!is.finite(age_months) || age_months < 0) {
  stop("AGE_MONTHS must be a valid non-negative number.")
}

if (!is.finite(weight_kg) || weight_kg <= 0) {
  stop("WEIGHT_KG must be greater than zero.")
}

if (!is.finite(height_cm) || height_cm <= 0) {
  stop("HEIGHT_CM must be greater than zero.")
}

if (!(measure %in% c("L", "H"))) {
  stop("MEASURE must be L or H.")
}

if (!(oedema %in% c("y", "n"))) {
  stop("OEDEMA must be y or n.")
}

# Print one key-value pair per line so Python can parse the output.
print_result <- function(values) {
  for (name in names(values)) {
    value <- values[[name]]

    if (is.character(value)) {
      output <- value
    } else if (length(value) == 0 || is.na(value) || !is.finite(value)) {
      output <- "NA"
    } else {
      output <- sprintf("%.6f", as.numeric(value))
    }

    cat(name, "\t", output, "\n", sep = "")
  }
}

if (!requireNamespace("anthro", quietly = TRUE)) {
  stop("R package 'anthro' is missing. Run setup_who.R first.")
}

if (!requireNamespace("anthroplus", quietly = TRUE)) {
  stop("R package 'anthroplus' is missing. Run setup_who.R first.")
}

if (age_months < 60) {
  # WHO Child Growth Standards: younger than 60 months.
  result <- anthro::anthro_zscores(
    sex = sex,
    age = age_months,
    is_age_in_month = TRUE,
    weight = weight_kg,
    lenhei = height_cm,
    measure = measure,
    oedema = oedema
  )

  output <- list(
    method = "WHO Anthro (under 5 years)",
    bmi = result$cbmi[1],
    waz = result$zwei[1],
    haz = result$zlen[1],
    whz = result$zwfl[1],
    baz = result$zbmi[1]
  )

} else if (age_months <= 228) {
  # WHO 2007 reference: 5 to 19 years.
  # AnthroPlus expects standing height in cm.
  if (measure != "H") {
    stop("For ages 5–19 years, enter standing height (measure H).")
  }

  result <- anthroplus::anthroplus_zscores(
    sex = sex,
    age_in_months = age_months,
    height_in_cm = height_cm,
    weight_in_kg = weight_kg,
    oedema = oedema
  )

  output <- list(
    method = "WHO AnthroPlus (5–19 years)",
    bmi = result$cbmi[1],
    waz = result$zwfa[1],
    haz = result$zhfa[1],
    whz = NA_real_,
    baz = result$zbfa[1]
  )

} else {
  stop("WHO child references are for ages up to 228 months. Use adult BMI.")
}

print_result(output)
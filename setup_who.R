# Install WHO R packages used by the malnutrition assessment system.

options(repos = c(CRAN = "https://cloud.r-project.org"))

if (!requireNamespace("anthro", quietly = TRUE)) {
  install.packages("anthro")
}

if (!requireNamespace("anthroplus", quietly = TRUE)) {
  install.packages("anthroplus")
}

if (!requireNamespace("anthro", quietly = TRUE)) {
  stop("The WHO 'anthro' package could not be installed.")
}

if (!requireNamespace("anthroplus", quietly = TRUE)) {
  stop("The WHO 'anthroplus' package could not be installed.")
}

cat("WHO anthro and anthroplus packages are installed.\n")
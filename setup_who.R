# Install WHO-maintained reference calculation packages from CRAN.
if (!requireNamespace("anthro", quietly = TRUE)) install.packages("anthro", repos = "https://cloud.r-project.org")
if (!requireNamespace("anthroplus", quietly = TRUE)) install.packages("anthroplus", repos = "https://cloud.r-project.org")
cat("Installed packages:\n")
cat("anthro:", as.character(packageVersion("anthro")), "\n")
cat("anthroplus:", as.character(packageVersion("anthroplus")), "\n")

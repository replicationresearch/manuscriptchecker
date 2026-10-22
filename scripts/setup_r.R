# One-time setup / update for the metacheck R package.
# metacheck is published as a precompiled binary on R-universe, so we install
# directly from there (no source compilation / Rtools needed). The development
# version is built from the GitHub dev branch with `pak`.
# Usage:
#   Rscript setup_r.R                -> install stable binary from R-universe if missing
#   Rscript setup_r.R update         -> (re)install the latest stable binary
#   Rscript setup_r.R dev            -> install the dev version from GitHub (dev branch)
#   Rscript setup_r.R dev update     -> (re)install the dev version from GitHub
args <- commandArgs(trailingOnly = TRUE)
update <- "update" %in% args
dev <- "dev" %in% args

repo <- Sys.getenv("METACHECK_STABLE_REPO", "https://scienceverse.r-universe.dev")
dev_ref <- Sys.getenv("METACHECK_DEV_REF", "scienceverse/metacheck@dev")
options(repos = c(UNIVERSE = repo, CRAN = "https://cloud.r-project.org"))

install_stable <- function() {
  install.packages("metacheck", repos = repo, type = "binary", quiet = TRUE)
}

install_dev <- function() {
  if (!requireNamespace("remotes", quietly = TRUE)) {
    cat("Installing remotes (needed to install the dev version from GitHub)...\n")
    install.packages("remotes", repos = "https://cloud.r-project.org", quiet = TRUE)
  }
  cat(sprintf("Installing metacheck dev version from GitHub (%s)...\n", dev_ref))
  # remotes does a plain source install (R CMD INSTALL), which for this
  # pure-R package needs no Rtools. `pak` would try to build a binary and fail
  # when Rtools is missing.
  remotes::install_github(dev_ref, upgrade = "never", quiet = TRUE)
}

report <- function() {
  cat("metacheck:",
      if (requireNamespace("metacheck", quietly = TRUE)) {
        as.character(packageVersion("metacheck"))
      } else {
        "NOT INSTALLED"
      },
      "\n")
}

if (dev) {
  if (update || !requireNamespace("metacheck", quietly = TRUE)) {
    install_dev()
  } else {
    cat("Dev version of metacheck already installed.\n")
  }
  report()
} else {
  if (update || !requireNamespace("metacheck", quietly = TRUE)) {
    if (update) {
      cat("Installing the latest metacheck binary from R-universe...\n")
    } else {
      cat("metacheck not found - installing from R-universe...\n")
    }
    install_stable()
  }
  report()
}
